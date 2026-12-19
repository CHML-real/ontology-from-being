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
# # 24. OWL property axioms, identity, and reasoners
#
# **Learning goals**
# - Distinguish object properties, datatype properties and annotation properties.
# - Declare property characteristics (transitive, symmetric, asymmetric, functional, inverse functional, inverse, property chains) and check what they infer.
# - Declare **identity criteria** (chapter 10) with **owl:sameAs / differentFrom** and functional properties, and apply them to data integration.
# - Know the differences between the OWL 2 profiles (EL, QL, RL, DL), and compare directly the results of a rule-based reasoner (owlrl) and a tableau reasoner (HermiT).
#
# ---
#
# ## Introduction
#
# Chapter 23 was about axioms on classes; this chapter is about axioms on **relations (properties)**.
# Mereology in chapter 09 taught us "a part of a part is a part" (transitivity) and "if you're in a room you're in the building" (relation chains), and chapter 21 wrote these into each query as property paths.
# In OWL you **declare such characteristics once, on the property itself**.
#
# Chapter 10's identity problem also gets a formal tool here: you can declare "same serial number → same device" as an axiom.

# %%
from rdflib import Graph, Namespace, URIRef, BNode
from rdflib.namespace import RDF, RDFS, OWL
import owlrl

EX = Namespace("http://example.org/decom#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")
PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
"""
def local(x): return str(x).split("#")[-1]

def reason(ttl):
    g = Graph(); g.bind("ex", EX)
    g.parse(data=PREFIXES + ttl, format="turtle")
    before = set(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g, before

def new_facts(g, before, preds=None):
    out = []
    for s, p, o in set(g) - before:
        if not (str(s).startswith(str(EX)) and str(o).startswith(str(EX))): continue
        if s == o and p in (OWL.sameAs, RDFS.subPropertyOf, RDFS.subClassOf, OWL.equivalentClass, OWL.equivalentProperty): continue
        if preds and p not in preds: continue
        out.append(f"{local(s)} {g.namespace_manager.normalizeUri(p)} {local(o)}")
    return sorted(out)

def errors(g): return [str(o).replace(str(EX), "ex:") for o in g.objects(None, ERR)]

# %% [markdown]
# ## 1. Three kinds of property
#
# | Kind | Object | Example | Used in reasoning? |
# |---|---|---|---|
# | `owl:ObjectProperty` | individual (IRI) | `ex:hasPart`, `ex:locatedIn` | yes |
# | `owl:DatatypeProperty` | literal (value) | `ex:massKg`, `ex:serialNumber` | yes |
# | `owl:AnnotationProperty` | anything | `rdfs:label`, `rdfs:comment`, `ex:source` | **no** (descriptive) |
#
# Reasoners ignore annotation properties. Use them for **metadata** such as human-readable descriptions, sources, authors and versions.
# In chapter 03's terms, object properties are **relations** and datatype properties are **values of quantities and qualities**.

# %% [markdown]
# ## 2. Property characteristics
#
# | Characteristic | Axiom | Meaning | Example |
# |---|---|---|---|
# | transitive | `p a owl:TransitiveProperty` | p(a,b), p(b,c) → p(a,c) | partOf (ch. 09) |
# | symmetric | `p a owl:SymmetricProperty` | p(a,b) → p(b,a) | adjacentTo, connectedTo |
# | asymmetric | `p a owl:AsymmetricProperty` | p(a,b) → ¬p(b,a) | properPartOf |
# | irreflexive | `p a owl:IrreflexiveProperty` | ¬p(a,a) | properPartOf, precedes |
# | functional | `p a owl:FunctionalProperty` | at most one value | hasSerialNumber, birthDate |
# | inverse functional | `p a owl:InverseFunctionalProperty` | same value → same subject | serialNumber → an identity criterion |
# | inverse | `p owl:inverseOf q` | p(a,b) ↔ q(b,a) | hasPart / partOf |
# | subproperty | `p rdfs:subPropertyOf q` | p(a,b) → q(a,b) | directPartOf ⊑ partOf |
# | property chain | `t owl:propertyChainAxiom (p q)` | p(a,b), q(b,c) → t(a,c) | locatedIn ∘ partOf → locatedIn |
# | disjoint properties | `p owl:propertyDisjointWith q` | p(a,b) and q(a,b) can't both hold | inputOf / outputOf |

# %% [markdown]
# ## 3. Practice 1: mereology in OWL
#
# We write chapter 09's conclusions ("keep direct parts and transitive parts", "inherit location through relation chains") as OWL axioms.

# %%
g, before = reason("""
ex:directPartOf rdfs:subPropertyOf ex:partOf .
ex:partOf a owl:TransitiveProperty ; owl:inverseOf ex:hasPart .
ex:locatedIn owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) .
ex:properPartOf a owl:AsymmetricProperty , owl:IrreflexiveProperty .
ex:adjacentTo a owl:SymmetricProperty .

ex:bead1  ex:directPartOf ex:wire1 .
ex:wire1  ex:directPartOf ex:saw1 .
ex:saw1   ex:directPartOf ex:robot1 .
ex:robot1 ex:locatedIn ex:roomA .
ex:roomA  ex:partOf ex:floor2 .
ex:floor2 ex:partOf ex:containment .
ex:roomA  ex:adjacentTo ex:roomB .
""")
print("[partOf — transitivity]")
for f in new_facts(g, before, {EX.partOf}): print("  ", f)
print("[hasPart — inverse]")
for f in new_facts(g, before, {EX.hasPart}): print("  ", f)
print("[locatedIn — property chain]")
for f in new_facts(g, before, {EX.locatedIn}): print("  ", f)
print("[adjacentTo — symmetry]")
for f in new_facts(g, before, {EX.adjacentTo}): print("  ", f)

# %% [markdown]
# We wrote only three direct-part relations, and:
# - subproperty → partOf; transitivity → the bead is part of the robot; inverse → the robot has the bead as a part
# - chain → the robot is on floor 2 and in the containment building too (what chapter 21 queried with the `locatedIn/partOf*` path has now become a **fact**)
# - symmetry → roomB is adjacent to roomA
#
# Now anyone asking "what's inside the containment building?" just writes the single line `?x ex:locatedIn ex:containment`. The knowledge has moved from queries into the vocabulary.

# %% [markdown]
# ### Catching errors with asymmetric and irreflexive properties

# %%
g, _ = reason("""
ex:properPartOf a owl:AsymmetricProperty , owl:IrreflexiveProperty .
ex:wire1 ex:properPartOf ex:saw1 .
ex:saw1  ex:properPartOf ex:wire1 .    # proper parts of each other?
ex:bead9 ex:properPartOf ex:bead9 .    # a proper part of itself?
""")
for e in errors(g): print("contradiction:", e[:120])

# %% [markdown]
# Apply chapter 09's antisymmetry axiom (parts of each other → the same) to "proper part" and you get asymmetry. It catches data-entry mistakes (direction written backwards).

# %% [markdown]
# ## 4. Identity: sameAs, differentFrom, and identity criteria
#
# Chapter 10 said "state by which criterion things are the same". OWL lets you declare that criterion as **a property characteristic**.
#
# - **InverseFunctionalProperty**: "same value → same object" → serial numbers, national IDs, asset numbers
# - **FunctionalProperty**: "this object has at most one value" → if two values are recorded, they are inferred to be the same
# - **owl:hasKey**: declare an identity criterion from a combination of properties (also usable with datatype properties)
#
# Once a reasoner gets `a owl:sameAs b`, by Leibniz's indiscernibility of identicals (chapter 10) every fact about a applies to b and vice versa.

# %%
g, before = reason("""
ex:serialNumber a owl:InverseFunctionalProperty .

ex:asset_DB_0042  ex:serialNumber "DWS-2021-0007" ; ex:lastInspection "2026-11-02" ; ex:owner ex:decom_team1 .
ex:field_log_saw1 ex:serialNumber "DWS-2021-0007" ; ex:operatingHours 1240 ; ex:locatedIn ex:roomA .
ex:field_log_saw2 ex:serialNumber "DWS-2022-0013" ; ex:locatedIn ex:roomB .
""")
same = sorted({tuple(sorted((local(s), local(o)))) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))})
print("inferred identities:", same)
print("\nmerge effect — information now visible from asset_DB_0042:")
for p, o in sorted(g.predicate_objects(EX.asset_DB_0042)):
    if p not in (OWL.sameAs, RDF.type):
        print(f"   {g.namespace_manager.normalizeUri(p):20s} {local(o) if isinstance(o, URIRef) else o}")

# %% [markdown]
# The reasoner concluded that the two records in the asset DB and the field log are **the same saw**, and the location and operating hours became visible from the asset DB side too.
# This is OWL-based **entity resolution** — chapter 10's data integration exercise done the standard way.
#
# **Caution**: choose the wrong identity criterion and the reasoner merges two different objects. Like the "saw whose nameplate was moved" in chapter 10's exercise, you need to check that the criterion really guarantees identity.

# %% [markdown]
# ### Functional properties and UNA — if you want a contradiction
#
# In chapter 23, section 8, a cardinality restriction produced sameAs instead of a contradiction. Functional properties behave the same way.

# %%
g, _ = reason("""
ex:usesDevice a owl:FunctionalProperty .
ex:op2 ex:usesDevice ex:torch1 .
ex:op2 ex:usesDevice ex:saw_B .
""")
print("without differentFrom:", "contradiction" if errors(g) else "no contradiction →",
      sorted({tuple(sorted((local(s), local(o)))) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))}))

g, _ = reason("""
ex:usesDevice a owl:FunctionalProperty .
ex:op2 ex:usesDevice ex:torch1 .
ex:op2 ex:usesDevice ex:saw_B .
ex:torch1 owl:differentFrom ex:saw_B .
""")
print("with differentFrom:", errors(g)[0][:100] if errors(g) else "no contradiction")

# %% [markdown]
# This pattern is decisive in chapter 32. When an LLM claims "op2 used saw_B" but the record says torch1, judging that a **contradiction** requires
# (1) usesDevice to be functional and (2) the devices to be stated as different. Otherwise the reasoner concludes "saw_B is another name for torch1".
#
# In practice you declare all individuals from one source different at once with `owl:AllDifferent`, or use a reasoner setting that assumes UNA from the start.

# %% [markdown]
# ## 5. OWL 2 profiles
#
# Full OWL 2 (DL) is very hard to reason with (N2EXPTIME). So **sublanguages (profiles)** cut out for particular uses are defined.
#
# | Profile | What it allows | Reasoning complexity | Good for | Typical reasoner |
# |---|---|---|---|---|
# | **OWL 2 EL** | ⊓, ∃, property chains, transitivity (little ⊔, ∀ or negation) | polynomial | classification with very many classes (SNOMED CT) | ELK (chapter 15's method) |
# | **OWL 2 QL** | the part translatable to relational DBs | logspace in data size | ontology queries over existing DBs (OBDA) | Ontop |
# | **OWL 2 RL** | the part implementable as rules (IF-THEN) | polynomial | rule reasoning over large data | owlrl, RDFox, GraphDB |
# | **OWL 2 DL** | everything (SROIQ(D)) | N2EXPTIME | precise models that truly need the expressiveness | HermiT, Pellet (chapter 16's method) |
#
# `owlrl`, which this repo mostly uses, implements the rules of the **RL profile**. So it doesn't do inferences that need case splitting (those involving ⊔ and ¬).
#
# One more caution: owlrl **does not check** whether the input is inside the RL profile; it just applies whatever RL rules apply.
# So if axioms outside RL are mixed in (e.g. chapter 23's equivalentClass with an existential restriction), **only some consequences** are computed. Even if the results look plausible, you can't claim "everything was inferred".
# For an important ontology, cross-check with a DL reasoner (chapter 29) and use a profile checker (e.g. the OWL API's profile checker, ROBOT's `validate-profile`) to see which axioms fall outside the profile.

# %% [markdown]
# ## 6. Practice 2: owlrl (RL) vs. HermiT (DL)
#
# Let's give both reasoners a problem that needs case splitting.
#
# - CuttingDevice ≡ WireSaw ⊔ PlasmaTorch
# - dev9 is a cutting device and is **not** a plasma torch
# - Question: is dev9 a wire saw? → logically **yes** (chapter 16's ⊔-rule: the plasma torch branch clashes, so only the wire saw branch remains)

# %%
g, _ = reason("""
ex:CuttingDevice owl:equivalentClass [ owl:unionOf ( ex:WireSaw ex:PlasmaTorch ) ] .
ex:dev9 a ex:CuttingDevice , [ owl:complementOf ex:PlasmaTorch ] .
""")
print("[owlrl, RL] types of dev9:", sorted(local(t) for t in g.objects(EX.dev9, RDF.type) if str(t).startswith(str(EX))))

# %% [markdown]
# owlrl **cannot** infer that dev9 is a wire saw. RL's rules have no case-splitting rule like "union + one side excluded → the other side".
#
# Now let's solve the same problem with the (hyper)tableau reasoner HermiT. HermiT runs on Java, so the cell below runs **only if Java is installed**. If not, skipping it doesn't affect later chapters.

# %%
import shutil
if shutil.which("java"):
    from owlready2 import get_ontology, Thing, sync_reasoner, Not
    onto = get_ontology("http://example.org/hermit_compare.owl")
    with onto:
        class WireSaw(Thing): pass
        class PlasmaTorch(Thing): pass
        class CuttingDevice(Thing):
            equivalent_to = [WireSaw | PlasmaTorch]
        dev9 = CuttingDevice("dev9")
        dev9.is_a.append(Not(PlasmaTorch))
    sync_reasoner(debug=0)
    print("[HermiT, DL] types of dev9:", dev9.is_a)
else:
    print("No Java, so skipping the HermiT example. (Result: HermiT infers that dev9 is a WireSaw.)")

# %% [markdown]
# HermiT infers that dev9 is a **WireSaw** — exactly the case splitting our own tableau did in chapter 16.
#
# **Which reasoner should you use?**
# - Lots of data, and axioms mostly subclasses, domains, inverses, transitivity, chains and definitions (⊓, ∃) → an **RL/EL reasoner** (fast and predictable)
# - Precise reasoning entangled with ⊔, ¬ and cardinality, with modest data → a **DL reasoner**
# - Chapters 28–32 of this repo are designed so RL (owlrl) is enough. In practice, too, large knowledge graphs mostly use RL-family reasoners.

# %% [markdown]
# ## 7. Practice 3: "materializing" reasoner results
#
# Storing inference results in the graph is called **materialization**. Queries get faster, but whenever the source data changes you have to reason again.
# Storing the original and the inferred results **separately** makes management easier.

# %%
from pathlib import Path
DATA = Path("../data")

base = Graph().parse(data=PREFIXES + """
ex:partOf a owl:TransitiveProperty ; owl:inverseOf ex:hasPart .
ex:locatedIn owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) .
ex:robot1 ex:locatedIn ex:roomA . ex:roomA ex:partOf ex:containment .
ex:bead1 ex:partOf ex:wire1 . ex:wire1 ex:partOf ex:saw1 .
""", format="turtle")
full = Graph() + base
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(full)
inferred_only = Graph()
for t in full - base:
    s, p, o = t
    if str(s).startswith(str(EX)) and not (s == o and p in (OWL.sameAs,)) and str(p).startswith(str(EX)):
        inferred_only.add(t)
inferred_only.bind("ex", EX)
base.serialize(DATA / "24_base.ttl", format="turtle")
inferred_only.serialize(DATA / "24_inferred.ttl", format="turtle")
print(f"original {len(base)} triples → 24_base.ttl")
print(f"inferred domain facts {len(inferred_only)} triples → 24_inferred.ttl")
print(inferred_only.serialize(format="turtle"))

# %% [markdown]
# ## Key points
#
# 1. Kinds of property: **object properties** (relations), **datatype properties** (values), **annotation properties** (descriptions, no reasoning).
# 2. Characteristics: transitive, symmetric, asymmetric, irreflexive, functional, inverse functional, inverse, subproperty, **property chains**. They put mereology and location inheritance into the vocabulary.
# 3. **Inverse functional properties / hasKey = declaring identity criteria.** When sameAs is inferred, information merges (indiscernibility of identicals).
# 4. Without UNA, functional properties and cardinality produce sameAs. **If you want a contradiction, state differentFrom.**
# 5. **Profiles**: EL (classification), QL (queries over DBs), RL (rules, large data), DL (everything). owlrl is RL and doesn't case-split.
# 6. Inference results are easier to manage when **materialized separately** from the original.
#
# ## Questions to think about
#
# 1. You declared `ex:serialNumber` inverse functional, but a contractor's data formats serials differently ("DWS-2021-0007" vs. "DWS20210007"), so the same device isn't linked. Where should this be fixed?
# 2. Is the property chain `locatedIn ∘ partOf → locatedIn` always true? Think of cases where it gives odd conclusions, like "the water in a pipe is inside the flange that is part of the pipe".
#
# ## Exercises
#
# **Exercise 24-1.** Declare `ex:precedes` (job order) transitive and irreflexive, add a cyclic schedule op1 → op2 → op3 → op1, and check that a contradiction is detected. Explain why.
#
# **Exercise 24-2.** Write Turtle declaring the combination (manufacturer, model name, year of manufacture, serial number) as the identity criterion for equipment with `owl:hasKey`. (In OWL-RL, hasKey applies only to named individuals.)
#
# **Exercise 24-3.** Add a "field log 2" to section 4's entity-resolution example: a record with the same serial number but location roomB. After merging, saw1 has two locations. What axiom would you need to catch this as a contradiction?

# %%
# Space for exercises 24-1 to 24-3
