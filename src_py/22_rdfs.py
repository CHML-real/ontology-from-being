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
# # 22. RDFS — a first step toward putting meaning into a vocabulary
#
# **Learning goals**
# - Know RDF Schema's core vocabulary (`rdfs:Class`, `subClassOf`, `subPropertyOf`, `domain`, `range`, `label`, `comment`).
# - Implement the RDFS **entailment rules** yourself and compare with a standard reasoner (`owlrl`).
# - Confirm that `rdfs:domain`/`range` are **inference rules, not constraints**, and know the trap of declaring several domains.
# - See chapter 20's UNION query collapse into a single line after RDFS inference.
# - Understand why RDFS can never produce a contradiction (it has no negation).
#
# ---
#
# ## Introduction
#
# In chapter 20, section 5, to "find every cutting device" we listed WireSaw and PlasmaTorch with UNION. In chapter 21 we built the inverse relation by hand with CONSTRUCT.
# Knowledge like this (a wire saw is a cutting device; the inverse of hasPart is partOf) shouldn't be repeated in every query; it should be written **once, in the vocabulary itself**.
#
# RDFS (RDF Schema) is the first step. It lets you write **hierarchies** of classes and properties, and **the kinds of thing** a property connects.
# Chapter 07's instance-of/subclass-of distinction is standardized here as `rdf:type` and `rdfs:subClassOf`.

# %% [markdown]
# ## 1. The RDFS vocabulary
#
# | Term | Meaning | Example | Parts I–II |
# |---|---|---|---|
# | `rdf:type` | is an instance of (∈) | `ex:saw1 rdf:type ex:WireSaw` | ch. 07 instance-of |
# | `rdfs:Class` | a class | `ex:WireSaw a rdfs:Class` | ch. 03 universals |
# | `rdfs:subClassOf` | subclass (⊆) | `ex:WireSaw rdfs:subClassOf ex:CuttingDevice` | ch. 07 subclass-of, ch. 13 ⊑ |
# | `rdfs:subPropertyOf` | subproperty | `ex:usesPrimaryTool rdfs:subPropertyOf ex:usesTool` | ch. 13 role inclusion (H) |
# | `rdfs:domain` | the property's subject is of this class | `ex:usesTool rdfs:domain ex:Operation` | |
# | `rdfs:range` | the property's object is of this class | `ex:usesTool rdfs:range ex:Tool` | |
# | `rdfs:label` | a human-readable name | `"wire saw"@en` | ch. 02 glossary |
# | `rdfs:comment` | a description | a definition sentence | ch. 02 glossary |
# | `rdfs:seeAlso` | further reading | | |

# %% [markdown]
# ## 2. RDFS entailment rules
#
# W3C's RDF 1.1 Semantics captures the meaning of RDFS in a set of **rules** (numbered as in the standard). The core six are:
#
# | Rule | Condition | Conclusion |
# |---|---|---|
# | rdfs2 (domain) | `p rdfs:domain C`, `x p y` | `x rdf:type C` |
# | rdfs3 (range) | `p rdfs:range C`, `x p y` | `y rdf:type C` |
# | rdfs5 (subproperty transitivity) | `p subPropertyOf q`, `q subPropertyOf r` | `p subPropertyOf r` |
# | rdfs7 (subproperty inheritance) | `p subPropertyOf q`, `x p y` | `x q y` |
# | rdfs9 (type inheritance) | `C subClassOf D`, `x type C` | `x type D` |
# | rdfs11 (subclass transitivity) | `C subClassOf D`, `D subClassOf E` | `C subClassOf E` |
#
# rdfs9 is chapter 07's combination rule "a∈A, A⊆B → a∈B", and rdfs11 is the transitivity of subclass-of.
# Applying these rules repeatedly until no new triple appears is called **saturation** or **forward chaining** — the same method as chapter 15's EL classifier.

# %% [markdown]
# ## 3. Practice 1: building an RDFS reasoner yourself

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS
import owlrl

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")

def rdfs_closure(g, verbose=False):
    """Apply the six core RDFS rules until saturation. Returns the added triples with their justifications."""
    g = Graph() + g
    added = []
    while True:
        new = set()
        dom = list(g.subject_objects(RDFS.domain)); rng = list(g.subject_objects(RDFS.range))
        subP = list(g.subject_objects(RDFS.subPropertyOf)); subC = list(g.subject_objects(RDFS.subClassOf))
        for p, C in dom:
            for x, y in g.subject_objects(p):
                new.add(((x, RDF.type, C), f"rdfs2: domain of {p.n3(g.namespace_manager)}"))
        for p, C in rng:
            for x, y in g.subject_objects(p):
                if not isinstance(y, Literal):
                    new.add(((y, RDF.type, C), f"rdfs3: range of {p.n3(g.namespace_manager)}"))
        for p, q in subP:
            for q2, r in subP:
                if q == q2: new.add(((p, RDFS.subPropertyOf, r), "rdfs5: subproperty transitivity"))
            for x, y in g.subject_objects(p):
                new.add(((x, q, y), f"rdfs7: {p.n3(g.namespace_manager)} ⊑ {q.n3(g.namespace_manager)}"))
        for C, D in subC:
            for x in g.subjects(RDF.type, C):
                new.add(((x, RDF.type, D), f"rdfs9: {C.n3(g.namespace_manager)} ⊑ {D.n3(g.namespace_manager)}"))
            for D2, E in subC:
                if D == D2: new.add(((C, RDFS.subClassOf, E), "rdfs11: subclass transitivity"))
        fresh = {}
        for t, why in sorted(new, key=lambda x: x[1]):
            if t not in g and t not in fresh:
                fresh[t] = why        # record a single justification per triple
        fresh = list(fresh.items())
        if not fresh:
            return g, added
        for t, why in fresh:
            g.add(t); added.append((t, why))

schema_and_data = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

# --- schema (the TBox) ---
ex:WireSaw     rdfs:subClassOf ex:CuttingDevice .
ex:PlasmaTorch rdfs:subClassOf ex:CuttingDevice .
ex:CuttingDevice rdfs:subClassOf ex:Equipment .
ex:usesTool    rdfs:domain ex:Operation ; rdfs:range ex:Equipment .
ex:usesPrimaryTool rdfs:subPropertyOf ex:usesTool .

# --- data (the ABox) ---
ex:saw1   a ex:WireSaw .
ex:torch1 a ex:PlasmaTorch .
ex:op1    ex:usesPrimaryTool ex:saw9 .
"""
g0 = Graph().parse(data=schema_and_data, format="turtle"); g0.bind("ex", EX)
g1, added = rdfs_closure(g0)
print(f"{len(g0)} triples originally → {len(g1)} after inference")
for (s, p, o), why in sorted(added, key=lambda x: str(x[0])):
    print(f"  + {s.n3(g0.namespace_manager):18s} {p.n3(g0.namespace_manager):18s} {o.n3(g0.namespace_manager):18s} ← {why}")

# %% [markdown]
# **Reading the result.**
# - `saw1 a CuttingDevice`, `saw1 a Equipment`: rdfs9 chained twice.
# - `op1 usesTool saw9`: rdfs7 (subproperty inheritance).
# - `op1 a Operation`, `saw9 a Equipment`: rdfs2 and rdfs3 applied to that result in turn. **We wrote no type at all for saw9**, yet it was inferred to be equipment.
# - The key is that rules **chain**. Chapter 21's CONSTRUCT had to repeat this chaining by hand.

# %% [markdown]
# ## 4. Comparing with a standard reasoner: owlrl
#
# The `owlrl` package is a pure-Python reasoner implementing all the W3C standard RDFS and OWL-RL rules. Let's compare its results with ours.

# %%
g_std = Graph() + g0
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g_std)

ours = {t for t in g1 if str(t[0]).startswith(str(EX))}
theirs = {t for t in g_std if str(t[0]).startswith(str(EX))}
print("Are all of our reasoner's results in the standard result?", ours <= theirs)
extra = sorted(theirs - ours)
print(f"{len(extra)} triples produced only by the standard reasoner (examples):")
for s, p, o in extra[:8]:
    print("   ", s.n3(g0.namespace_manager), p.n3(g0.namespace_manager), o.n3(g0.namespace_manager))

# %% [markdown]
# The standard reasoner includes all our results, plus **trivial (axiomatic) triples** like "ex:usesTool is an rdf:Property", "ex:WireSaw is an rdfs:Class" and "every class is a subclass of itself".
# The standard rules include more meta-level rules like these. In practice such triples are filtered out when viewing results.

# %% [markdown]
# ## 5. Trap 1: domain and range are not constraints
#
# If you're used to databases, it's easy to read `rdfs:domain ex:Operation` as "the subject of this property **must** be an operation (otherwise reject)".
# RDFS works **the other way round**. It **infers**: "whatever the subject of this property is, **it is an operation**".

# %%
oops = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:usesTool rdfs:domain ex:Operation ; rdfs:range ex:Equipment .
ex:coffeeBreak ex:usesTool ex:mug .          # data someone wrote by mistake
""", format="turtle"); oops.bind("ex", EX)
_, added = rdfs_closure(oops)
for (s, p, o), why in added:
    print(f"  + {s.n3(oops.namespace_manager)} {p.n3(oops.namespace_manager)} {o.n3(oops.namespace_manager)}   ← {why}")
print("\n→ Instead of raising an error, it concludes 'the coffee break is an operation and the mug is equipment'.")

# %% [markdown]
# Philosophically, RDFS axioms are **claims about the world**. We claimed "everything with usesTool is an operation", so if the coffee break has usesTool, the coffee break **must be** an operation.
# There's no way to say the data is wrong, because the open world (chapter 14) plus RDFS has no negation.
# Data quality checks are SHACL's job (chapter 25).

# %% [markdown]
# ## 6. Trap 2: declaring several domains
#
# Suppose you think a property "is used for both operations and inspections" and write two domains.

# %%
multi = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:hasAgent rdfs:domain ex:CuttingOperation , ex:Inspection .
ex:insp1 ex:hasAgent ex:park .
""", format="turtle"); multi.bind("ex", EX)
_, added = rdfs_closure(multi)
for (s, p, o), why in added:
    print(f"  + {s.n3(multi.namespace_manager)} {p.n3(multi.namespace_manager)} {o.n3(multi.namespace_manager)}")
print("\n→ insp1 is an inspection and has also become a 'cutting operation'. Several domains = intersection, not union!")

# %% [markdown]
# Each domain declaration is an independent claim, so two of them say "the subject is a cutting operation **and also** an inspection" (intersection).
# If the intent is "a cutting operation **or** an inspection" (union), there are two fixes.
# 1. Create a common superclass and use it as the domain: `ex:hasAgent rdfs:domain ex:Activity`, `ex:CuttingOperation rdfs:subClassOf ex:Activity`, `ex:Inspection rdfs:subClassOf ex:Activity`
# 2. Use OWL's `owl:unionOf` (chapter 23).
#
# In most cases the first is cleaner. It is also the work of finding the "common genus" from chapter 04.

# %% [markdown]
# ## 7. The effect of RDFS inference: simpler queries
#
# Now attach a schema to the data of chapters 19–21, run inference, and ask chapter 20's questions again.

# %%
kg = Graph().parse(DATA / "decom_sample.ttl", format="turtle"); kg.bind("ex", EX)
schema = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:WireSaw     rdfs:subClassOf ex:CuttingDevice .
ex:PlasmaTorch rdfs:subClassOf ex:CuttingDevice .
ex:CuttingRobot rdfs:subClassOf ex:Equipment .
ex:CuttingDevice rdfs:subClassOf ex:Equipment .
ex:CuttingOperation rdfs:subClassOf ex:Activity .
ex:Inspection  rdfs:subClassOf ex:Activity .
ex:SteelPipe rdfs:subClassOf ex:Component . ex:ConcreteWall rdfs:subClassOf ex:Component . ex:Insulation rdfs:subClassOf ex:Component .
ex:hasAgent  rdfs:domain ex:Activity ; rdfs:range ex:Person .
ex:usesTool  rdfs:domain ex:CuttingOperation ; rdfs:range ex:Equipment .
ex:targets   rdfs:domain ex:CuttingOperation ; rdfs:range ex:Component .
ex:usesTool  rdfs:subPropertyOf ex:involves .
ex:targets   rdfs:subPropertyOf ex:involves .
ex:inspects  rdfs:subPropertyOf ex:involves .
""", format="turtle")
inferred = Graph() + kg + schema
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(inferred)
inferred.bind("ex", EX)
print(f"data {len(kg)} + schema {len(schema)} → {len(inferred)} triples after inference")

P = "PREFIX ex: <http://example.org/decom#>\n"
print("\n[cutting devices — now one line, no UNION]")
for r in inferred.query(P + "SELECT ?d WHERE { ?d a ex:CuttingDevice }"):
    print("  ", r.d.n3(inferred.namespace_manager))

print("\n[every activity involving saw2 — operations and inspections alike, thanks to the involves superproperty]")
for r in inferred.query(P + "SELECT ?act ?type WHERE { ?act ex:involves ex:saw2 ; a ?type . ?type <http://www.w3.org/2000/01/rdf-schema#subClassOf> ex:Activity . FILTER(?type != ex:Activity) }"):
    print("  ", r.act.n3(inferred.namespace_manager), r.type.n3(inferred.namespace_manager))

# %% [markdown]
# - "Cutting devices", which needed a UNION in chapter 20, became the single line `?d a ex:CuttingDevice`. When a new kind of device appears, add one `subClassOf` line to the schema and the query stays the same.
# - The superproperty `involves` found "operations that used saw2" and "activities that inspected saw2" in one go.
#
# **Moving knowledge from queries into the vocabulary** is the core value of the Semantic Web. People writing queries don't need to know the domain knowledge.

# %% [markdown]
# ## 8. Limits of RDFS
#
# What RDFS **cannot** do:
# - **Negation, disjointness**: you can't write "a wire saw is not a plasma torch" → contradictions never arise (you can never get chapter 14's "no")
# - **Definitions (necessary and sufficient conditions)**: you can't write "DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(...)" → no automatic classification as in chapter 15
# - **Property characteristics**: transitivity, inverses, symmetry, functionality
# - **Number restrictions**: "an operation uses exactly one tool"
# - **Local ranges**: constraints that depend on the class, like "the parts of a wire saw are wires or pulleys" (RDFS ranges are global)
#
# All of these are OWL's territory, covered in chapter 23 (class axioms) and chapter 24 (property axioms).
#
# For reference, the W3C standard for chapter 02's thesaurus level is **SKOS** (`skos:broader`, `skos:narrower`, `skos:altLabel`).
# Unlike rdfs:subClassOf, SKOS broader doesn't guarantee is-a (chapter 02, section 3). Use SKOS for managing terminologies and RDFS/OWL for logical classification.

# %% [markdown]
# ## Key points
#
# 1. RDFS = a vocabulary for class and property **hierarchies** (subClassOf, subPropertyOf) and property **domains/ranges**.
# 2. **Chaining the entailment rules** (rdfs2, 3, 5, 7, 9, 11) to saturation yields new triples.
# 3. **domain/range are inference rules, not constraints.** Faulty data isn't rejected; odd types get inferred.
# 4. Several domains mean **intersection**. For union, use a common superclass.
# 5. After RDFS inference, queries get simpler. **Moving knowledge from queries into the vocabulary** is the core value.
# 6. RDFS has no negation, definitions, property characteristics or number restrictions → OWL.
#
# ## Questions to think about
#
# 1. What are the pros and cons of **storing** inference results in the graph (materialization) versus **computing** them at query time? What if the data changes often?
# 2. What happens when a robot appears as the agent of `hasAgent`, whose `rdfs:range` is `ex:Person`? Is that a problem with the schema or with the data?
#
# ## Exercises
#
# **Exercise 22-1.** Add rule rdfs4 (the subject and IRI object of any triple are rdfs:Resource) to `rdfs_closure` and see how much the number of result triples grows. Think about why rules like this get filtered out in practice.
#
# **Exercise 22-2.** Write a schema that fixes section 6's problem with a common superclass, and check that insp1 is no longer inferred to be a cutting operation.
#
# **Exercise 22-3.** Predict which individuals in the data will be inferred to be FacilityZones if you add `ex:locatedIn rdfs:range ex:FacilityZone` to section 7's schema, then check. Any surprises?

# %%
# Space for exercises 22-1 to 22-3
