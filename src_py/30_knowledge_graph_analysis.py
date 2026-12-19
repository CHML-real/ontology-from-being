# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # 30. Knowledge graph analysis — seeing, measuring, explaining
#
# **Learning goals**
# - Move an RDF graph into a general graph library (networkx) to **visualize** it, showing asserted and inferred facts apart.
# - Find the graph's key individuals with **centrality**, and interpret what that means in domain language.
# - Turn inference results into "explanations" a person can check, using **paths** between two individuals.
# - Do **impact analysis** (if this device breaks, what is affected?) by graph traversal.
# - Understand the difference between an ontology (a graph with meaning) and plain graph analysis.
#
# ---
#
# ## Introduction
#
# What we built up to chapter 29 is a **knowledge graph**. Individuals are nodes, relations are edges, and the ontology (TBox) fixes what they mean.
# The term "knowledge graph" spread after Google brought it into search in 2012, but the essence is the same as what this repo built: **schema (ontology) + data (facts) + inference**.
#
# This chapter analyzes the knowledge graph as a "graph": look at it in pictures, find important nodes, and explain by following paths.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL
import networkx as nx
import matplotlib.pyplot as plt

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
full_path, abox_path, tbox_path = DATA / "29_decom_full_inferred.ttl", DATA / "29_decom_abox.ttl", DATA / "28_decom_tbox.ttl"
assert full_path.exists(), "Run the chapter 28 and 29 notebooks first."

kg = Graph().parse(full_path)
asserted = Graph().parse(abox_path) + Graph().parse(tbox_path)
local = lambda x: str(x).split("#")[-1]
print(f"full inferred graph {len(kg)} triples / asserted facts {len(asserted)} triples")

# %% [markdown]
# ## 1. From RDF to networkx
#
# An RDF graph mixes schema triples (class definitions, axioms) with trivial inference results (everything is an owl:Thing, etc.).
# For analysis, pick only **meaningful relations between individuals**. Which relations you pick is the analysis's point of view.

# %%
RELATIONS = {
    EX.partOf: "partOf", EX.locatedIn: "locatedIn", EX.madeOf: "madeOf", EX.usesDevice: "usesDevice",
    EX.targets: "targets", EX.produced: "produced", EX.hasAgent: "hasAgent", EX.canCut: "canCut",
    EX.suitableFor: "suitableFor", EX.hasPart: "hasPart", EX.bearerOf: "bearerOf",
}
INDIVIDUALS = {s for s in kg.subjects(RDF.type, None)
               if isinstance(s, URIRef) and str(s).startswith(str(EX))
               and (s, RDF.type, OWL.Class) not in kg and (s, RDF.type, OWL.ObjectProperty) not in kg
               and (s, RDF.type, OWL.DatatypeProperty) not in kg}

def to_networkx(graph, relations, nodes):
    G = nx.MultiDiGraph()
    for s, p, o in graph:
        if p in relations and s in nodes and o in nodes and s != o:
            G.add_edge(local(s), local(o), rel=relations[p], inferred=(s, p, o) not in asserted)
    return G

G = to_networkx(kg, RELATIONS, INDIVIDUALS)
n_inf = sum(1 for *_, d in G.edges(data=True) if d["inferred"])
print(f"{G.number_of_nodes()} nodes, {G.number_of_edges()} edges ({n_inf} of them inferred)")

# %% [markdown]
# ## 2. Visualization: asserted versus inferred
#
# Color by individual type, and draw inferred edges as red dashed lines. The inverse (hasPart) duplicates partOf, so it's left out of the picture.

# %%
def kind_color(n):
    types = {local(t) for t in kg.objects(EX[n], RDF.type)}
    if "Component" in types: return "#e8a87c"
    if "CuttingDevice" in types: return "#85c1e9"
    if "CuttingOperation" in types: return "#a3d9a5"
    if "Material" in types: return "#d7bde2"
    if "WastePiece" in types: return "#f7dc6f"
    if types & {"Person", "Robot"}: return "#f5b7b1"
    return "#e5e7e9"

SHOW = {"rv1", "sg1", "pipe7", "bioshield", "containment", "room_RV", "room_SG", "aux_bldg",
        "saw_A", "saw_B", "torch1", "op1", "op2", "op3", "ss_mat", "steel_mat", "concrete_mat",
        "kim", "robot1", "wp1", "wp4"}
V = nx.MultiDiGraph()
for u, v, d in G.edges(data=True):
    if u in SHOW and v in SHOW and d["rel"] not in ("hasPart",):
        V.add_edge(u, v, **d)

plt.figure(figsize=(14, 10))
pos = nx.kamada_kawai_layout(nx.Graph(V))
nx.draw_networkx_nodes(V, pos, node_color=[kind_color(n) for n in V.nodes], node_size=1500)
nx.draw_networkx_labels(V, pos, font_size=8)
solid = [(u, v) for u, v, d in V.edges(data=True) if not d["inferred"]]
dashed = [(u, v) for u, v, d in V.edges(data=True) if d["inferred"]]
nx.draw_networkx_edges(V, pos, edgelist=solid, arrows=True, arrowsize=12, node_size=1500, alpha=0.7)
nx.draw_networkx_edges(V, pos, edgelist=dashed, arrows=True, arrowsize=9, node_size=1500, style="dashed",
                       edge_color="#c0392b", alpha=0.45, connectionstyle="arc3,rad=0.12")
nx.draw_networkx_edge_labels(V, pos, edge_labels={(u, v): d["rel"] for u, v, d in V.edges(data=True) if not d["inferred"]},
                             font_size=6)
plt.title("Decommissioning KG (solid: asserted, red dashed: inferred)\n"
          "orange=component, blue=device, green=operation, purple=material, yellow=waste, pink=agent")
plt.axis("off"); plt.show()
print(f"in the picture: {len(solid)} asserted edges, {len(dashed)} inferred edges")

# %% [markdown]
# The red dashed lines are relations nobody wrote, made by the reasoner and the rules (the location chain, can-cut, etc.).
# **Showing inferred facts apart** matters. Users want to know "who entered this?", and inferred facts must be checkable by following their basis (the axioms).

# %% [markdown]
# ## 3. Centrality: the graph's key individuals
#
# Centrality measures from graph theory quantify "which nodes matter" from several angles.
# - **Degree centrality**: nodes with many connections
# - **Betweenness centrality**: nodes that often sit on shortest paths between others = "bridges"
#
# The numbers mean nothing by themselves, though. They must be **interpreted in domain language**.

# %%
UG = nx.Graph()
for u, v, d in G.edges(data=True):
    if d["rel"] != "hasPart":
        UG.add_edge(u, v)
deg = nx.degree_centrality(UG)
btw = nx.betweenness_centrality(UG)
print(f"{'individual':14s} {'degree':>10s} {'betweenness':>12s}")
for n in sorted(UG.nodes, key=lambda x: -btw[x])[:8]:
    print(f"{n:14s} {deg[n]:10.3f} {btw[n]:12.3f}")

# %% [markdown]
# **Interpretation.**
# - **saw_A** has by far the highest betweenness. It's the "bridge" linking several operations (op1, op3) and several components and materials. If saw_A breaks, or saw_A's information is wrong, much of the graph is affected (checked in section 5).
# - The operation nodes (op1–op3) are high too. An event node is a hub tying together device, target, agent and outputs (a structural effect of chapter 11's event semantics).
# - **sg1** is the highest among components because it receives many inferred canCut edges: all three devices can cut it.
# - So individuals with high betweenness become **priorities for data quality and risk management**.
#
# These numbers change completely depending on the relations we chose (RELATIONS in section 1). Don't forget that choosing relations is choosing a point of view.

# %% [markdown]
# ## 4. Explaining with paths
#
# The answer to "why can saw_A cut rv1?" is a **path** on the graph.
# Unfolding an inferred edge (canCut) into a **path of asserted facts** is chapter 15's "tracing the basis", done at the knowledge graph level.

# %%
AG = nx.Graph()      # undirected graph of asserted facts only
for s, p, o in asserted:
    if p in RELATIONS and isinstance(o, URIRef) and str(s).startswith(str(EX)) and str(o).startswith(str(EX)):
        AG.add_edge(local(s), local(o), rel=RELATIONS[p], s=local(s), o=local(o))

def explain(a, b, max_len=4):
    """Short paths of asserted facts linking a and b, as readable sentences."""
    paths = list(nx.all_simple_paths(AG, a, b, cutoff=max_len))
    if not paths:
        return [f"No path of asserted facts links {a} and {b} (not a contradiction, just 'no basis')."]
    out = []
    for path in sorted(paths, key=len)[:3]:
        steps = []
        for x, y in zip(path, path[1:]):
            d = AG[x][y]
            steps.append(f"{d['s']} --{d['rel']}--> {d['o']}")
        out.append(" ; ".join(steps))
    return out

print("[Why can saw_A cut rv1?]")
for e in explain("saw_A", "rv1"): print("  ", e)
print("\n[Why is rv1 inside the containment?]")
for e in explain("rv1", "containment"): print("  ", e)
print("\n[Where did wp4 come from?]")
for e in explain("wp4", "rv1"): print("  ", e)

# %% [markdown]
# In the first question's paths, "saw_A --suitableFor--> ss_mat ; rv1 --madeOf--> ss_mat" is rule R1's basis.
# When several paths come out (e.g. one through operation op3), that is **another basis**: "saw_A actually cut rv1 in op3, so it can cut it" is empirical support.
#
# The third path, though (saw_A → concrete → shield → same reactor room → rv1), is **not a basis**. Being in the same room has nothing to do with whether it can be cut.
# Graph paths don't know meaning, so they find accidental connections like this too. That's why in practice you **limit path length** or accept only **allowed combinations of relations** as a basis (e.g. suitableFor+madeOf, usesDevice+targets) (exercise 30-3).
#
# Path explanations show **the decisive difference between an LLM's answer and a knowledge graph's answer**. A knowledge graph can give a checkable basis for "why?" (chapter 32).

# %% [markdown]
# ## 5. Impact analysis
#
# "If saw_A breaks, what is affected?"
# Find the individuals reachable from saw_A **along particular relations**. Here too, which relations to follow is the key.

# %%
def impact_of_device(dev):
    ops = [local(o) for o in kg.subjects(EX.usesDevice, EX[dev])]
    comps = sorted({local(c) for op in ops for c in kg.objects(EX[op], EX.targets)})
    alternatives = {}
    for c in comps:
        alts = sorted(local(d) for d in kg.subjects(EX.canCut, EX[c]) if local(d) != dev)
        alternatives[c] = alts
    return ops, comps, alternatives

ops, comps, alts = impact_of_device("saw_A")
print("if saw_A breaks")
print("   affected operations:", ops)
print("   affected components:", comps)
for c, a in alts.items():
    flag = "  ← no alternative device!" if not a else ""
    print(f"   alternative devices for {c}: {a}{flag}")

# %% [markdown]
# The **biological shield (bioshield)** is concrete, so no device other than saw_A can cut it. That's the first risk to check in equipment planning.
# This analysis is possible only on top of the inferred `canCut` (rule R1). With a plain database, you'd have to hand-write the material suitability join every time.

# %% [markdown]
# ## 6. Ego graphs: looking around one individual
#
# Cut out just the **neighborhood** of one individual and you see "everything" about it at a glance. This is how chapter 33's GraphRAG chooses context to give an LLM.

# %%
ego = nx.ego_graph(UG, "rv1", radius=2)
print(f"2-hop neighborhood of rv1: {ego.number_of_nodes()} nodes")
plt.figure(figsize=(8, 6))
pos = nx.spring_layout(ego, seed=2)
nx.draw(ego, pos, with_labels=True, node_color=[kind_color(n) for n in ego.nodes], node_size=1300, font_size=8)
plt.title("Ego graph of rv1 (radius 2)")
plt.show()

# %% [markdown]
# ## 7. Graph analysis versus ontology
#
# networkx knows only nodes and edges. It **doesn't know meaning** like "partOf is transitive" or "WireSaw and PlasmaTorch are disjoint".
# That's why all of this chapter's analysis ran on **a graph where inference had already been done**.
#
# | | Graph analysis (networkx) | Ontology reasoning (OWL) |
# |---|---|---|
# | Knows | connection structure | meaning of relations, classes, axioms |
# | Strengths | centrality, paths, clusters, visualization | classification, contradiction detection, new facts |
# | Weaknesses | counts meaningless connections the same | unsuited to large-scale structural analysis |
#
# The usual approach is to use both in order: **complete the graph by inference, then analyze it with graph algorithms.**

# %% [markdown]
# ## Key points
#
# 1. Knowledge graph = **schema (ontology) + data + inference**. Choosing **which relations to look at** before analysis is your point of view.
# 2. In visualizations, show **asserted and inferred facts apart**.
# 3. Numbers like centrality mean something only **interpreted in domain language** (betweenness = data quality priority).
# 4. **Path explanations** can show the basis for inference results. This is the decisive difference from LLM answers.
# 5. **Impact analysis** is powerful on top of inferred relations (finding components with no alternative device).
# 6. Graph algorithms don't know meaning → **complete by inference, then analyze**.
#
# ## Questions to think about
#
# 1. If a high-centrality individual exists because of a data-entry mistake (a wrong link), how could you tell?
# 2. When there are several path explanations, in what order should they be shown to users? (Shortest? Most asserted facts? Rule-based paths first?)
#
# ## Exercises
#
# **Exercise 30-1.** Extend `impact_of_device` to print separately, when a device breaks, **operations that can be replanned with an alternative device** and **operations that can't be replanned**.
#
# **Exercise 30-2.** Remove `canCut` and `suitableFor` from RELATIONS and recompute centrality. How does the ranking change, and what does that mean?
#
# **Exercise 30-3.** Write a function that labels each path `explain` returns, e.g. "rule basis" (suitableFor+madeOf) or "empirical basis" (usesDevice+targets).

# %%
# Space for exercises 30-1 to 30-3
