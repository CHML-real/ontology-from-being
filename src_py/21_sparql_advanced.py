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
# # 21. Advanced SPARQL — paths, aggregates, building graphs, updates
#
# **Learning goals**
# - Compute mereology (chapter 09) and inheritance of location at query time with **property paths** (`+`, `*`, `/`, `^`, `|`).
# - Produce numbers for reports with **aggregates** (GROUP BY, COUNT, SUM, HAVING) and **subqueries**.
# - Compute and inject values inside queries with BIND and VALUES.
# - Turn query results into a new graph with **CONSTRUCT**, and understand that this is a primitive form of "rule-based inference".
# - Change graphs with **SPARQL UPDATE** (INSERT, DELETE), and query named graphs with the GRAPH keyword.
#
# ---
#
# ## Introduction
#
# Some questions are hard to answer with chapter 20's basic queries.
# - "All the parts of the parts of the … parts of the robot arm"? → the path length isn't known in advance
# - "Cumulative cut area per tool?" → rows need grouping and summing
# - "I want to **store this query result as new facts**" → the result should be a graph, not a table
#
# This chapter covers the SPARQL 1.1 features for questions like these.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal, URIRef, Dataset
from rdflib.namespace import RDF, RDFS

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
kg = Graph().parse(DATA / "decom_sample.ttl", format="turtle")
kg.bind("ex", EX)

PREFIX = """
PREFIX ex:   <http://example.org/decom#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
"""

def q(query, graph=kg):
    res = graph.query(PREFIX + query)
    if res.type == "ASK":
        print("ASK →", res.askAnswer); return
    if res.type == "CONSTRUCT":
        return res.graph
    rows = list(res)
    names = [str(v) for v in res.vars]
    fmt = lambda x: "" if x is None else (str(x) if isinstance(x, Literal) else x.n3(graph.namespace_manager))
    widths = [max(len(n), *(len(fmt(r[i])) for r in rows)) if rows else len(n) for i, n in enumerate(names)]
    print(" | ".join(n.ljust(w) for n, w in zip(names, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(" | ".join(fmt(x).ljust(w) for x, w in zip(r, widths)))
    print(f"({len(rows)} rows)\n")

# %% [markdown]
# ## 1. Property paths
#
# You can combine predicates into **paths**, much like regular expressions.
#
# | Path | Meaning | Example |
# |---|---|---|
# | `p1/p2` | p1 then p2 (sequence) | `ex:hasPart/ex:hasPart` (part of a part) |
# | `p+` | p repeated one or more times | `ex:hasPart+` (all proper parts) |
# | `p*` | p repeated zero or more times | `ex:partOf*` (including itself) |
# | `p?` | p zero or one time | |
# | `^p` | p in reverse | `^ex:hasPart` = partOf |
# | `p1\|p2` | p1 or p2 | `rdfs:label\|ex:name` |
#
# `+` and `*` compute chapter 09's **transitivity** at query time.

# %%
print("[all parts of robot1 — hasPart+]")
q("""
SELECT ?part ?type WHERE {
  ex:robot1 ex:hasPart+ ?part .
  OPTIONAL { ?part a ?type }
}""")

print("[every whole containing bead1 — reverse ^hasPart+]")
q("""
SELECT ?whole WHERE { ex:bead1 ^ex:hasPart+ ?whole . }""")

# %% [markdown]
# The data only records **direct parts**: `robot1 hasPart arm1`, `arm1 hasPart saw1`, `saw1 hasPart wire1`, `wire1 hasPart bead1`. `+` follows the chain to the end.
# Chapter 09's "direct parts (single-level BOM) vs. exploded BOM" distinction is the difference between `ex:hasPart` and `ex:hasPart+`.

# %%
print("[everything inside the containment building — locatedIn/partOf*]")
q("""
SELECT ?thing ?room WHERE {
  ?thing ex:locatedIn ?room .
  ?room ex:partOf* ex:containment .
}
ORDER BY ?room ?thing""")

# %% [markdown]
# This query expresses chapter 09's chain "locatedIn ∘ partOf → locatedIn" (if you're in a room, you're also in the building the room belongs to) as a query.
# Because it uses `partOf*` (zero or more), things located **directly** in the containment building are included too.
#
# But this knowledge lives **inside the query**. Someone else asking "what's inside the containment building?" gets a wrong answer if they don't know this path. Chapter 24 shows how to declare the chain as an OWL axiom (`owl:propertyChainAxiom`) and **put it into the vocabulary**.

# %% [markdown]
# ## 2. Aggregation: GROUP BY and aggregate functions
#
# Almost the same as SQL. `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `GROUP_CONCAT`, `SAMPLE`.

# %%
print("[number of operations and cumulative cut area per tool]")
q("""
SELECT ?tool (COUNT(?op) AS ?ops) (SUM(?area) AS ?totalArea) WHERE {
  ?op a ex:CuttingOperation ; ex:usesTool ?tool ; ex:cutAreaM2 ?area .
}
GROUP BY ?tool
ORDER BY DESC(?totalArea)""")

print("[which tools were used on each target — GROUP_CONCAT]")
q("""
SELECT ?target (COUNT(?op) AS ?n) (GROUP_CONCAT(DISTINCT STRAFTER(STR(?tool), "#"); separator=", ") AS ?tools) WHERE {
  ?op ex:targets ?target ; ex:usesTool ?tool .
}
GROUP BY ?target""")

print("[saws with 3 or more diamond beads — HAVING]")
q("""
SELECT ?saw (COUNT(?bead) AS ?beads) WHERE {
  ?saw a ex:WireSaw ; ex:hasPart+ ?bead .
  ?bead a ex:DiamondBead .
}
GROUP BY ?saw
HAVING (COUNT(?bead) >= 3)""")

# %% [markdown]
# `HAVING` is a condition applied **after** grouping (FILTER applies before).
# The last query uses a property path (`hasPart+`) together with aggregation to count beads without knowing the "saw → wire → bead" structure.

# %% [markdown]
# ## 3. Subqueries
#
# To use an aggregate result as a condition again, like "operations with a cut area above average", you need a subquery.

# %%
q("""
SELECT ?op ?area ?avg WHERE {
  ?op ex:cutAreaM2 ?area .
  { SELECT (AVG(?a) AS ?avg) WHERE { ?x ex:cutAreaM2 ?a } }
  FILTER (?area > ?avg)
}""")

# %% [markdown]
# ## 4. BIND and VALUES
#
# - **BIND**: binds a computed value to a variable.
# - **VALUES**: puts a list of values directly into the query (like injecting a small table).

# %%
print("[BIND: work mode by dose rate — the threshold is a teaching assumption]")
q("""
SELECT ?comp ?dose ?mode WHERE {
  ?comp ex:doseRate ?dose .
  BIND (IF(?dose > 1.0, "remote work", "hands-on OK") AS ?mode)
}""")

print("[VALUES: only operations of the listed tools]")
q("""
SELECT ?tool ?op ?t WHERE {
  VALUES ?tool { ex:saw2 ex:torch1 }
  ?op ex:usesTool ?tool ; ex:startedAt ?t .
}""")

# %% [markdown]
# BIND's decision rule ("dose rate > 1 means remote work") is a **business rule**. The capstone (chapter 28) manages numeric rules like this in a separate "rule layer".
# OWL has trouble expressing rules like numeric comparisons, so in practice OWL (classification) and SPARQL/SHACL (numeric rules) are often used together.

# %% [markdown]
# ## 5. CONSTRUCT — building a new graph from query results
#
# If SELECT returns a table, CONSTRUCT returns **triples (a graph)**. The query **creates** new facts.
#
# Example 1: skip the operation node and link "the tool cut the target" directly

# %%
derived = q("""
CONSTRUCT { ?tool ex:hasCut ?target }
WHERE     { ?op ex:usesTool ?tool ; ex:targets ?target . }""")
derived.bind("ex", EX)
print(derived.serialize(format="turtle"))

# %% [markdown]
# Example 2: build the inverse relation (hasPart → partOf)

# %%
inverse = q("""
CONSTRUCT { ?part ex:partOf ?whole }
WHERE     { ?whole ex:hasPart ?part . }""")
print("number of partOf triples created:", len(inverse))

before = len(kg)
kg += derived
kg += inverse
print(f"merged into the original graph: {before} → {len(kg)} triples")

# %% [markdown]
# CONSTRUCT is a rule of the form **"IF pattern THEN new triples"** — a primitive form of inference.
#
# But its limits are clear.
# 1. Rules have to be written **by hand, query by query**.
# 2. Chaining rules (the output of rule A as the condition of rule B) requires **running them repeatedly**.
# 3. There's no way to check whether rules contradict each other.
#
# RDFS/OWL (chapters 22–24) declare rules as **the meaning of the vocabulary** (e.g. `owl:inverseOf`) and let the reasoner take care of chaining and contradiction checks.
# The completion rules we built in chapter 15 (CR1–CR6) were exactly this kind of "automatic chaining".

# %% [markdown]
# ## 6. SPARQL UPDATE — changing graphs
#
# SPARQL 1.1 includes an update language too: `INSERT DATA`, `DELETE DATA`, and pattern-based `DELETE/INSERT ... WHERE`.

# %%
upd = Graph().parse(DATA / "decom_sample.ttl", format="turtle"); upd.bind("ex", EX)

# 1) insert new facts
upd.update(PREFIX + """
INSERT DATA {
  ex:op5 a ex:CuttingOperation ; ex:usesTool ex:saw2 ; ex:targets ex:rvInsul ;
         ex:hasAgent ex:lee ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ; ex:cutAreaM2 "0.9"^^xsd:decimal .
}""")

# 2) pattern-based change: move saw2 to the auxiliary building (delete old location + add new)
upd.update(PREFIX + """
DELETE { ex:saw2 ex:locatedIn ?old }
INSERT { ex:saw2 ex:locatedIn ex:auxBldg }
WHERE  { ex:saw2 ex:locatedIn ?old }""")

# 3) flag devices whose inspection has expired (as of 2026-12-01)
upd.update(PREFIX + """
INSERT { ?dev ex:status "inspection needed"@en }
WHERE  { ?dev ex:inspectionValidUntil ?d . FILTER (?d < "2026-12-01"^^xsd:date) }""")

q("""
SELECT ?dev ?room ?status WHERE {
  VALUES ?dev { ex:saw1 ex:saw2 }
  ?dev ex:locatedIn ?room .
  OPTIONAL { ?dev ex:status ?status }
}""", graph=upd)

# %% [markdown]
# Pattern-based UPDATE is powerful, but **it erases history**. Where saw2 used to be is gone.
# Recall chapter 10's persistence problem. If location changes over time, a model that records "where, from when to when" (relocation events, validity periods) is better than overwriting.

# %% [markdown]
# ## 7. Querying named graphs — GRAPH
#
# In chapter 19 we split graphs by source. SPARQL's `GRAPH ?g { ... }` lets you ask which graph a fact came from as well.

# %%
ds = Dataset(); ds.bind("ex", EX)
ds.graph(URIRef("http://example.org/graph/maintenance")).parse(data="""
@prefix ex: <http://example.org/decom#> .
ex:saw1 ex:operatingHours 1240 . ex:saw2 ex:operatingHours 860 .""", format="turtle")
ds.graph(URIRef("http://example.org/graph/fieldlog")).parse(data="""
@prefix ex: <http://example.org/decom#> .
ex:saw1 ex:operatingHours 1300 .""", format="turtle")

for row in ds.query(PREFIX + """
SELECT ?g ?dev ?h WHERE { GRAPH ?g { ?dev ex:operatingHours ?h } }
ORDER BY ?dev ?g"""):
    print(f"  {row.dev.n3(ds.namespace_manager):8s} {row.h:>5}  ← {row.g}")

print("\n[devices whose value differs between sources]")
for row in ds.query(PREFIX + """
SELECT ?dev ?h1 ?h2 WHERE {
  GRAPH ?g1 { ?dev ex:operatingHours ?h1 }
  GRAPH ?g2 { ?dev ex:operatingHours ?h2 }
  FILTER (STR(?g1) < STR(?g2) && ?h1 != ?h2)
}"""):
    print(f"  {row.dev.n3(ds.namespace_manager)}: {row.h1} vs {row.h2}")

# %% [markdown]
# Detecting conflicts between sources is a core data-quality task, and chapter 32's LLM claim verification uses the same approach.

# %% [markdown]
# ## Key points
#
# 1. **Property paths** `+`, `*`, `/`, `^`, `|` compute transitive relations (mereology) and relation chains at query time.
# 2. **GROUP BY + aggregate functions**, **HAVING** (conditions after grouping) and **subqueries** produce figures for reports.
# 3. **BIND** computes values, **VALUES** injects them. Numeric business rules can be expressed as queries.
# 4. **CONSTRUCT** is an "IF pattern THEN triples" rule. But it has no chaining or contradiction checks → why RDFS/OWL reasoners are needed.
# 5. **SPARQL UPDATE** can change graphs, but overwriting erases history.
# 6. **GRAPH** queries by source and detects conflicts between sources.
#
# ## Questions to think about
#
# 1. What are the pros and cons of keeping knowledge **inside queries** (property paths, CONSTRUCT) versus **inside the vocabulary** (OWL axioms)? Which is easier to maintain, and for whom?
# 2. Is it better to store the "inspection needed" flag in the data with UPDATE, or compute it with a query every time? What if the reference date changes?
#
# ## Exercises
#
# **Exercise 21-1.** Write a query giving, per worker, the number of operations, the targets cut (GROUP_CONCAT) and the cumulative cut area.
#
# **Exercise 21-2.** Use CONSTRUCT to create `ex:workedWith` triples for "pairs of workers who worked in the same room on the same day". (Treat the room containing the operation's target as the place of work.)
#
# **Exercise 21-3.** Redo section 6's relocation so that history is kept: instead of overwriting, INSERT an event `ex:move1 a ex:Relocation ; ex:moved ex:saw2 ; ex:from ... ; ex:to ... ; ex:at ...`, and write a query computing "saw2's current location" from the most recent relocation event.

# %%
# Space for exercises 21-1 to 21-3
