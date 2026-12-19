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
# # 19. The RDF data model — writing the world as triples
#
# **Learning goals**
# - Understand RDF's basic unit, the **triple (subject, predicate, object)**, and the notion of a graph.
# - Explain the differences between **IRIs, literals and blank nodes** in terms of Part I's philosophy (names, values, existential quantification).
# - Build graphs with `rdflib`, query them with patterns, and serialize them in several formats (Turtle, N-Triples, JSON-LD).
# - Experience **merging graphs from different sources without schema alignment**, and know its benefits and risks (blank nodes, IRI clashes).
# - Record **provenance** with named graphs.
#
# ---
#
# ## Introduction
#
# In Part II we represented knowledge with Python tuples and dicts. Good enough for practice, but to exchange knowledge with other systems you need a **standard format**.
# On the web, that standard is **RDF (Resource Description Framework)**. It started as a W3C Recommendation in 1999 and was consolidated as RDF 1.1 in 2014.
#
# RDF's idea is remarkably simple: **write all knowledge as three-slot sentences, "subject – predicate – object".**
# In chapter 04 Aristotle saw every judgment as "S is P"; in chapter 12 post-Frege logic generalized that to relations R(a, b). RDF is a format for writing exactly these **binary relations** on the web.
#
# ```
# <saw1>    <hasPart>    <wire1> .
# subject   predicate    object
# ```

# %% [markdown]
# ## 1. Three kinds of node
#
# Each slot of a triple can hold one of three kinds of thing.
#
# ### (1) IRIs — globally unique names
# Names in the form of web addresses, like `http://example.org/decom#saw1`.
# - **Philosophical meaning**: chapter 08 said "a name (constant) must denote an object in the domain". Using an IRI commits you to that object being in the domain.
# - **Globality**: an IRI is meant to denote one object worldwide. So if you see the same IRI in another company's data, you can treat it as the same object. (Conversely, the same object may have different IRIs — exactly the absence of UNA from chapter 14.)
# - **Prefixes**: writing long IRIs every time is tedious, so they're abbreviated, e.g. `ex:` = `http://example.org/decom#`, giving `ex:saw1`.
#
# ### (2) Literals — values
# **Values** such as strings, numbers and dates. They can only appear in the object slot.
# - datatypes: `"35.0"^^xsd:decimal`, `"2026-12-01T09:00:00"^^xsd:dateTime`
# - language tags: `"Containment building"@en`, `"Bâtiment réacteur"@fr`
# - **Philosophical meaning**: the values of chapter 03's quantities and qualities, the values of chapter 17's qualities. A literal is a value, not an object, so you can't attach properties to a literal. If you want to attach information to a value (measurement time, uncertainty), make the measurement an individual as in chapter 03, section 4.
#
# ### (3) Blank nodes — unnamed objects
# Temporary names used only inside a graph, like `_:b1`. They say "there is something" without naming it.
# - **Philosophical meaning**: this is Quine's **existential quantification ∃x** itself (chapter 08). "saw1 has **some** motor, and its power is 30 kW" = ∃x (hasPart(saw1, x) ∧ Motor(x) ∧ power(x, 30)).

# %% [markdown]
# ## 2. Practice 1: a first graph with rdflib

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal, BNode, URIRef
from rdflib.namespace import RDF, RDFS, XSD

DATA = Path("../data"); DATA.mkdir(exist_ok=True)
EX = Namespace("http://example.org/decom#")

g = Graph()
g.bind("ex", EX)            # register the ex: prefix for serialization

# add triples: (subject, predicate, object)
g.add((EX.saw1, RDF.type, EX.WireSaw))
g.add((EX.saw1, RDFS.label, Literal("Diamond wire saw #1", lang="en")))
g.add((EX.saw1, RDFS.label, Literal("Scie à fil diamanté n°1", lang="fr")))
g.add((EX.saw1, EX.hasPart, EX.wire1))
g.add((EX.wire1, RDF.type, EX.Wire))
g.add((EX.wire1, EX.lengthMeter, Literal("35.0", datatype=XSD.decimal)))

# blank node: a motor whose name we don't know
motor = BNode()
g.add((EX.saw1, EX.hasPart, motor))
g.add((motor, RDF.type, EX.Motor))
g.add((motor, EX.powerKW, Literal(30, datatype=XSD.integer)))

print(f"number of triples: {len(g)}")
for s, p, o in g:
    print("  ", s.n3(g.namespace_manager), p.n3(g.namespace_manager), o.n3(g.namespace_manager))

# %% [markdown]
# `RDF.type` is `rdf:type`, chapter 07's **instance-of**. In Turtle it's abbreviated to `a`.
# A graph is a **set** of triples, so it has no order. The printing order may differ from run to run.

# %% [markdown]
# ## 3. Turtle syntax
#
# Turtle is an RDF format that's easy for humans to read and write. Know a handful of abbreviations and you can read most of it.
#
# | Symbol | Meaning | Example |
# |---|---|---|
# | `.` | end of triple | `ex:saw1 a ex:WireSaw .` |
# | `;` | same subject, different predicate | `ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .` |
# | `,` | same subject and predicate, different object | `ex:wire1 ex:hasPart ex:bead1 , ex:bead2 .` |
# | `[ ... ]` | blank node | `ex:saw1 ex:hasPart [ a ex:Motor ] .` |
# | `a` | `rdf:type` | |

# %%
print(g.serialize(format="turtle"))

# %% [markdown]
# Notice the blank node shown nested in brackets, like `[ a ex:Motor ; ex:powerKW 30 ]`. It says "there is such a thing" without a name.
#
# The same graph can be serialized in other formats. Different formats, **the same set of triples**.

# %%
print("=== N-Triples (one triple per line, no prefixes) ===")
print(g.serialize(format="nt")[:500], "...")
print("\n=== JSON-LD (JSON familiar to web developers) ===")
print(g.serialize(format="json-ld", indent=2)[:600], "...")

# %% [markdown]
# - **N-Triples**: the simplest, good for bulk processing and line-oriented tools (grep, sort).
# - **JSON-LD**: widely used in web APIs and by search engines (schema.org).
# - **Turtle**: best for humans to write and read. This repo mostly uses Turtle.

# %% [markdown]
# ## 4. Practice 2: reading a file and pattern queries
#
# The repo's `data/decom_sample.ttl` has fictional decommissioning-site data used in chapters 19–21. Let's read it and look around.

# %%
kg = Graph()
kg.parse(DATA / "decom_sample.ttl", format="turtle")
kg.bind("ex", EX)
print("number of triples:", len(kg))

# leaving some of subject/predicate/object as None (anything) gives a pattern query
print("\n[every fact about saw1]")
for p, o in kg.predicate_objects(EX.saw1):
    print("  ", p.n3(kg.namespace_manager), o.n3(kg.namespace_manager))

print("\n[instances of WireSaw]  (?, rdf:type, ex:WireSaw)")
for s in kg.subjects(RDF.type, EX.WireSaw):
    print("  ", s.n3(kg.namespace_manager), "-", kg.value(s, RDFS.label))

print("\n[saw1's labels, by language tag]")
for l in kg.objects(EX.saw1, RDFS.label):
    print(f"   @{l.language}: {l}")
print("   English only:", [str(l) for l in kg.objects(EX.saw1, RDFS.label) if l.language == "en"])

# %% [markdown]
# `triples((s, p, o))`, `subjects(p, o)`, `objects(s, p)` and `value(s, p)` are rdflib's basic query functions.
# They're enough for simple lookups, but once it gets complicated — "wire saws in the containment building with three or more diamond beads" — you need **SPARQL** (chapter 20).

# %% [markdown]
# ## 5. Practice 3: merging graphs — RDF's biggest strength
#
# To merge two relational databases you first have to align their table structures. With RDF it's **just a union**.
# Shared IRIs become the points of contact and things link up naturally.

# %%
# source 1: data managed by the maintenance team (Turtle text)
maintenance_ttl = """
@prefix ex: <http://example.org/decom#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:saw1 ex:lastMaintenance "2026-11-20"^^xsd:date ; ex:operatingHours 1240 .
ex:saw2 ex:lastMaintenance "2026-10-02"^^xsd:date ; ex:operatingHours 860 .
"""
# source 2: radiation protection team data
rad_ttl = """
@prefix ex: <http://example.org/decom#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:saw1 ex:surfaceContamination "12.5"^^xsd:decimal .
ex:roomA ex:areaDoseRate "2.1"^^xsd:decimal .
"""
merged = Graph()
for src in [kg, Graph().parse(data=maintenance_ttl, format="turtle"), Graph().parse(data=rad_ttl, format="turtle")]:
    merged += src
merged.bind("ex", EX)
print(f"merged graph: {len(merged)} triples (= {len(kg)} + maintenance 4 + radiation 2)")
print("\n[maintenance and radiation info about saw1 after merging]")
for p in [EX.lastMaintenance, EX.operatingHours, EX.surfaceContamination, EX.locatedIn]:
    print(f"   {p.n3(merged.namespace_manager):24s} {merged.value(EX.saw1, p)}")

# %% [markdown]
# Three departments' data merged into one without a schema meeting, and for saw1 we can see its location (site data), maintenance history (maintenance team) and contamination (radiation team) at once.
#
# ### Merging risk 1: blank nodes
# If two graphs each say "saw1 has some motor" (a blank node), after merging it looks as if **there are two motors**. Blank nodes have no names, so we can't tell whether they're the same (chapter 10's identity problem).

# %%
g_a = Graph().parse(data='@prefix ex: <http://example.org/decom#> . ex:saw1 ex:hasPart [ a ex:Motor ] .', format="turtle")
g_b = Graph().parse(data='@prefix ex: <http://example.org/decom#> . ex:saw1 ex:hasPart [ a ex:Motor ] .', format="turtle")
both = g_a + g_b
motors = [o for o in both.objects(EX.saw1, EX.hasPart) if (o, RDF.type, EX.Motor) in both]
print("number of saw1's motors after merging:", len(motors), "← could be the same motor or different motors")

# %% [markdown]
# So in data that will be shared, it's good to **give important objects IRIs** (an IRI for the motor based on its serial number).
#
# ### Merging risk 2: IRI clashes
# Conversely, if two companies use `http://example.org/decom#saw1` for **different saws**, the two saws get mixed into one the moment you merge.
# The web convention that prevents this is **minting IRIs only under a domain you own** (something like `https://my-company.example/id/equipment/DWS-2021-0007`).
# `example.org` is a domain reserved for examples, so this repo uses it only for teaching.

# %% [markdown]
# ## 6. Practice 4: recording provenance with named graphs
#
# After merging, it becomes hard to tell "who said this?". RDF 1.1's **Dataset** keeps provenance by putting triples into **named graphs**.
# Each triple effectively gets a fourth slot (the graph name), so these are called **quads**.

# %%
from rdflib import Dataset

ds = Dataset()
ds.bind("ex", EX)
g_maint = ds.graph(URIRef("http://example.org/graph/maintenance"))
g_rad   = ds.graph(URIRef("http://example.org/graph/radiation"))
g_maint.parse(data=maintenance_ttl, format="turtle")
g_rad.parse(data=rad_ttl, format="turtle")
# different sources giving different values for the same fact
g_rad.add((EX.saw1, EX.operatingHours, Literal(1300)))

print("Who says what about saw1's operating hours?")
for s, p, o, ctx in ds.quads((EX.saw1, EX.operatingHours, None, None)):
    print(f"   {o}  ← source: {ctx}")

# %% [markdown]
# The maintenance team says 1,240 hours; the radiation team says 1,300. Without named graphs we'd only know that saw1 has two operating-hour values, with no basis for deciding which to trust.
# When chapter 32 verifies claims extracted by an LLM, it records "which document did this claim come from?" in the same way.

# %% [markdown]
# ## 7. n-ary relations revisited
#
# In chapter 11 we represented "Kim cut the wall with a saw in the containment building yesterday" (a 5-place relation) with an event node.
# RDF allows only binary relations, so this approach is **mandatory**. `ex:op1` in `data/decom_sample.ttl` is exactly such an event node.

# %%
print("[event op1 — Davidsonian representation]")
for p, o in sorted(kg.predicate_objects(EX.op1)):
    print(f"   {p.n3(kg.namespace_manager):16s} {o.n3(kg.namespace_manager)}")

# %% [markdown]
# Because the event is a node, we can attach as much as we like later, such as "work permit number" or "dose after the job".
# This is one of the basic patterns of modeling in RDF, summarized again as the "n-ary relation pattern" in chapter 27.

# %%
# finally, save the merged graph to a file
merged.serialize(DATA / "19_merged.ttl", format="turtle")
print("saved:", DATA / "19_merged.ttl")

# %% [markdown]
# ## Key points
#
# 1. RDF = **a set of (subject, predicate, object) triples**. A format for writing Aristotle's judgments and Frege's relations on the web.
# 2. **IRIs** (global names, existential commitment), **literals** (values, with datatypes and language tags), **blank nodes** (unnamed objects, ∃x).
# 3. Turtle abbreviations: `;` (same subject), `,` (same subject and predicate), `[ ]` (blank node), `a` (rdf:type). Different formats, same set of triples.
# 4. RDF graphs **merge by union.** Shared IRIs are the contact points. But blank nodes have unclear identity, and IRI clashes are dangerous.
# 5. Record provenance with **named graphs (quads)**.
# 6. Express n-ary relations by making **event (relation) nodes**.
#
# ## Questions to think about
#
# 1. If you published your company's equipment data as RDF, how would you design the IRI scheme? (Serial-number-based / asset-number-based / random UUIDs.) How does it connect to chapter 10's identity criteria?
# 2. Where should the unit (kg) of the literal `"500"^^xsd:decimal` go? In the predicate name (massKg)? In a separate triple? On a measurement individual?
#
# ## Exercises
#
# **Exercise 19-1.** In `kg`, find wires that have diamond beads, and print the saw that has each wire along with the number of beads (using only `subjects` and `objects`, no SPARQL).
#
# **Exercise 19-2.** Add a "field log" graph to the dataset in section 6 recording saw1's operating hours as 1,250, and write code that averages the three sources. Think about whether averaging is always right.
#
# **Exercise 19-3.** To solve the blank-node motor problem, give the motor an IRI such as `ex:motor_SN-4411`, rebuild the two graphs, merge them, and count the motors.

# %%
# Space for exercises 19-1 to 19-3
