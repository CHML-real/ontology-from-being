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
# # 20. SPARQL basics — asking graphs with patterns
#
# **Learning goals**
# - Understand the basic structure of a SPARQL query (PREFIX, SELECT, WHERE) and the principle of **graph pattern matching**.
# - See that variables play the same role as Quine's "variables" in chapter 08, and read query results as "the values of the variables that make the pattern true".
# - Use FILTER, OPTIONAL, UNION, ORDER BY, LIMIT, DISTINCT and ASK.
# - Understand that SPARQL's negation (FILTER NOT EXISTS, MINUS) works the **closed-world** way, compared with chapter 14's OWA.
#
# ---
#
# ## Introduction
#
# In chapter 19 we queried graphs with functions like `subjects()` and `objects()`. Combine just two or three conditions and the code gets complicated.
# Just as SQL is the query language of relational databases, **SPARQL** is the query language of RDF graphs (W3C Recommendation 2008, SPARQL 1.1 in 2013).
#
# The core idea of SPARQL is **"draw the shape of the graph you want to find"**. Write triple patterns with variables, and it finds every way the pattern fits.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal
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

def q(query, graph=kg, show=True):
    """Run a query and print the results as a table."""
    res = graph.query(PREFIX + query)
    if res.type == "ASK":
        print("ASK →", res.askAnswer); return res.askAnswer
    rows = list(res)
    if show:
        names = [str(v) for v in res.vars]
        fmt = lambda x: "" if x is None else (str(x) if isinstance(x, Literal) else x.n3(graph.namespace_manager))
        widths = [max(len(n), *(len(fmt(r[i])) for r in rows)) if rows else len(n) for i, n in enumerate(names)]
        print(" | ".join(n.ljust(w) for n, w in zip(names, widths)))
        print("-+-".join("-" * w for w in widths))
        for r in rows:
            print(" | ".join(fmt(x).ljust(w) for x, w in zip(r, widths)))
        print(f"({len(rows)} rows)\n")
    return rows

# %% [markdown]
# ## 1. Basic structure and graph patterns
#
# ```sparql
# PREFIX ex: <http://example.org/decom#>       # prefix declaration
# SELECT ?saw ?label                            # variables to return
# WHERE {                                       # graph pattern
#   ?saw a ex:WireSaw .                         #   triple pattern 1
#   ?saw rdfs:label ?label .                    #   triple pattern 2
# }
# ```
#
# - `?saw` and `?label` are **variables**. Like chapter 08's variables, they take graph nodes as values so that the pattern comes out true.
# - The triple patterns inside WHERE must **all hold at once** (conjunction, ∧). The same variable must take the same value.
# - Each result row is **one combination of variable values** satisfying the pattern.
#
# In logic, this query computes "{(s, l) | WireSaw(s) ∧ label(s, l)}".

# %%
q("""
SELECT ?saw ?label WHERE {
  ?saw a ex:WireSaw ;
       rdfs:label ?label .
}""")

# %% [markdown]
# There are two saws but three rows. saw1 has two labels (English and French), so there are **two combinations for saw1**.
# Pattern matching doesn't "find objects", it finds **combinations of variable values**. Remember this and it's easy to find the cause when the number of rows is not what you expected.

# %% [markdown]
# ## 2. Connecting several patterns (joins)
#
# When the same variable appears in several triples, it forms a **path** through the graph. Let's follow "saw → wire → bead".

# %%
q("""
SELECT ?saw ?wire ?bead WHERE {
  ?saw  a ex:WireSaw ; ex:hasPart ?wire .
  ?wire a ex:Wire ;    ex:hasPart ?bead .
  ?bead a ex:DiamondBead .
}
ORDER BY ?saw ?bead""")

# %% [markdown]
# Drawn as a picture, the query is a graph fragment shaped like `?saw —hasPart→ ?wire —hasPart→ ?bead`, and SPARQL found every place that shape appears in the data graph.
# That's **graph pattern matching**. A query that would need several table joins in SQL is written in SPARQL like drawing a path.

# %% [markdown]
# ## 3. FILTER — adding conditions
#
# Triple patterns only say "this relation holds". Conditions such as comparing values, searching strings or picking a language go in FILTER.

# %%
print("[components with a dose rate above 1 mSv/h]")
q("""
SELECT ?comp ?label ?dose WHERE {
  ?comp ex:doseRate ?dose ; rdfs:label ?label .
  FILTER (?dose > 1.0)
}""")

print("[things whose English label contains 'saw']")
q("""
SELECT ?x ?label WHERE {
  ?x rdfs:label ?label .
  FILTER (lang(?label) = "en" && CONTAINS(LCASE(?label), "saw"))
}""")

print("[operations started on or after Dec 3]")
q("""
SELECT ?op ?t WHERE {
  ?op a ex:CuttingOperation ; ex:startedAt ?t .
  FILTER (?t >= "2026-12-03T00:00:00"^^xsd:dateTime)
}
ORDER BY ?t""")

# %% [markdown]
# Commonly used FILTER functions:
# - comparison: `=`, `!=`, `<`, `>`, `<=`, `>=` (numbers and dates compare according to their datatype)
# - logic: `&&`, `||`, `!`
# - strings: `CONTAINS`, `STRSTARTS`, `REGEX(?x, "pattern", "i")`, `STR`, `LCASE`
# - RDF-specific: `lang(?x)`, `datatype(?x)`, `isIRI(?x)`, `isLiteral(?x)`, `BOUND(?x)`

# %% [markdown]
# ## 4. OPTIONAL — fetch it if it's there, fine if it isn't
#
# Say we want every device with its location, and its inspection deadline **only for devices that have one**.
# Adding the deadline pattern directly makes devices without a deadline (torch1, robot1) **vanish** from the result. Wrapping it in OPTIONAL keeps them.

# %%
print("[without OPTIONAL]")
q("""
SELECT ?dev ?room ?until WHERE {
  ?dev ex:locatedIn ?room .
  ?dev ex:inspectionValidUntil ?until .
}""")

print("[with OPTIONAL]")
q("""
SELECT ?dev ?room ?until WHERE {
  ?dev ex:locatedIn ?room .
  OPTIONAL { ?dev ex:inspectionValidUntil ?until }
  FILTER (?dev != ex:pipe7 && ?dev != ex:wall3 && ?dev != ex:rvInsul)
}""")

# %% [markdown]
# OPTIONAL corresponds to SQL's LEFT OUTER JOIN. If there's no value, the variable stays **unbound** and shows as an empty cell.
#
# **A philosophical caution.** An empty cell does not mean "there is no inspection deadline" but "**it isn't written in this graph**". We can't tell whether torch1 really has no deadline or the record is missing.
# Remember chapter 14's OWA/CWA distinction. When showing results to people, it's good to distinguish "none" from "not recorded".

# %% [markdown]
# ## 5. UNION — this or that
#
# We want every **cutting device**, wire saw or plasma torch, but the data doesn't state a superclass `CuttingDevice`.
# (Chapter 22 solves this properly with RDFS inference. Here we handle it by hand with UNION.)

# %%
q("""
SELECT ?dev ?type WHERE {
  { ?dev a ex:WireSaw . BIND(ex:WireSaw AS ?type) }
  UNION
  { ?dev a ex:PlasmaTorch . BIND(ex:PlasmaTorch AS ?type) }
}""")

# %% [markdown]
# UNION corresponds to chapter 13's ⊔ (union). But every time a new kind of cutting device (a water jet) is added, the query has to change.
# That's the motivation for the principle "**put knowledge in the vocabulary (ontology), not in queries**". Once chapter 22 declares `WireSaw rdfs:subClassOf CuttingDevice`, the query becomes a single line, `?dev a ex:CuttingDevice`.

# %% [markdown]
# ## 6. Ordering, deduplication, limits, ASK

# %%
print("[workers — deduplicated, sorted by name]")
q("""
SELECT DISTINCT ?person ?name WHERE {
  ?op ex:hasAgent ?person . ?person rdfs:label ?name .
}
ORDER BY ?name""")

print("[the 2 operations with the largest cut area]")
q("""
SELECT ?op ?area WHERE { ?op ex:cutAreaM2 ?area . }
ORDER BY DESC(?area)
LIMIT 2""")

print("[ASK: has a plasma torch ever cut a wall?]")
q("""
ASK { ?op ex:usesTool ?t . ?t a ex:PlasmaTorch . ?op ex:targets ?w . ?w a ex:ConcreteWall . }""")

# %% [markdown]
# ASK returns only **yes/no** instead of rows. "Is there at least one match for this pattern?" = chapter 08's **∃**.
# Here "no" means "there is no such record in this graph" (once again, a closed-world answer).

# %% [markdown]
# ## 7. Negation: FILTER NOT EXISTS and MINUS
#
# Let's find "devices never used in a cutting operation".

# %%
print("[FILTER NOT EXISTS]")
q("""
SELECT ?dev WHERE {
  ?dev ex:locatedIn ?room .
  { ?dev a ex:WireSaw } UNION { ?dev a ex:PlasmaTorch } UNION { ?dev a ex:CuttingRobot }
  FILTER NOT EXISTS { ?op ex:usesTool ?dev }
}""")

print("[MINUS — same result]")
q("""
SELECT ?dev WHERE {
  ?dev ex:locatedIn ?room .
  { ?dev a ex:WireSaw } UNION { ?dev a ex:PlasmaTorch } UNION { ?dev a ex:CuttingRobot }
  MINUS { ?op ex:usesTool ?dev }
}""")

# %% [markdown]
# Both return robot1.
#
# **This is closed-world negation.** SPARQL counts a negation as true "if no such triple **can be found** in the graph" (negation as failure).
# Chapter 14's OWA reasoner would answer that "robot1 was never used in an operation" **does not follow (unknown)**.
#
# | | SPARQL `FILTER NOT EXISTS` | OWL reasoning `¬∃usedIn.Operation` |
# |---|---|---|
# | meaning | can't be found in this data | there is no such thing in any model |
# | world assumption | closed world | open world |
# | answer for robot1 | yes (never used) | unknown |
#
# Both are useful. The SPARQL way is right for an inventory check; the OWL way is safe for knowledge integration.
# What matters is **knowing which question you're asking**.

# %% [markdown]
# ## 8. Practice: turning business questions into SPARQL
#
# Let's combine everything so far to answer a few real business questions.

# %%
print("Q1. Which tools did Technician Kim use, and where are they now?")
q("""
SELECT DISTINCT ?tool ?toolName ?roomName WHERE {
  ?op ex:hasAgent ex:kim ; ex:usesTool ?tool .
  ?tool rdfs:label ?toolName . FILTER (lang(?toolName) = "en")
  OPTIONAL { ?tool ex:locatedIn ?room . ?room rdfs:label ?roomName }
}""")

print("Q2. Which operations used a tool whose inspection had already expired on the start date?")
q("""
SELECT ?op ?tool ?until ?t WHERE {
  ?op ex:usesTool ?tool ; ex:startedAt ?t .
  ?tool ex:inspectionValidUntil ?until .
  FILTER (SUBSTR(STR(?t), 1, 10) > STR(?until))      # "2026-12-03T13:30:00" → "2026-12-03"
}""")

print("Q3. Was the same target cut with different tools?")
q("""
SELECT ?target ?tool1 ?tool2 WHERE {
  ?op1 ex:targets ?target ; ex:usesTool ?tool1 .
  ?op2 ex:targets ?target ; ex:usesTool ?tool2 .
  FILTER (STR(?tool1) < STR(?tool2))
}""")

# %% [markdown]
# Q2 cut the first 10 characters (the date) from the operation's start time (xsd:dateTime) and compared them with the inspection deadline (xsd:date) — a common trick for comparing values of different datatypes. saw2's inspection was valid until Nov 30, but it was used on Dec 3.
# Q3's `STR(?tool1) < STR(?tool2)` is a common trick to avoid getting the same pair twice as (a, b) and (b, a).
#
# A rule like Q2 is better registered as a **data validation rule** than re-run as a query every time. Chapters 25–26 turn the same rule into a SHACL shape.

# %% [markdown]
# ## Key points
#
# 1. SPARQL = **graph pattern matching**. Write triple patterns with variables and it returns every **combination of variable values** that satisfies them.
# 2. Variables are Quine's variables, WHERE patterns are conjunction (∧), UNION is disjunction (∨/⊔), ASK is existence (∃).
# 3. **FILTER** for value conditions, **OPTIONAL** for optional information (empty = not recorded ≠ none), **ORDER BY/LIMIT/DISTINCT** to tidy results.
# 4. SPARQL's negation (**FILTER NOT EXISTS, MINUS**) is **closed-world** (negation as failure). It differs from negation in OWL.
# 5. The nuisance of listing superclasses by hand with UNION disappears once **knowledge goes into the vocabulary** (chapter 22, RDFS).
#
# ## Questions to think about
#
# 1. What misunderstandings could arise if cells left empty by OPTIONAL were shown as "none" on a user's screen? What should be shown instead?
# 2. What tables and joins would you need to write Q1 in SQL? Which one better reveals the structure of the business question?
#
# ## Exercises
#
# **Exercise 20-1.** Write a query that shows, for each operation (op), the worker's name, the tool's name and the target's name in one row.
#
# **Exercise 20-2.** Write a query that finds everything located in rooms that are **direct** parts of the containment building. (Chapter 21's property paths show how to find parts of parts.)
#
# **Exercise 20-3.** Use FILTER NOT EXISTS to find "components with no recorded dose rate", and write a sentence on how a report should phrase this answer to avoid misunderstanding from an OWA point of view.

# %%
# Space for exercises 20-1 to 20-3
