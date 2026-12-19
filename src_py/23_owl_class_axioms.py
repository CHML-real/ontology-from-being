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
# # 23. OWL class axioms — definitions, constraints, disjointness
#
# **Learning goals**
# - Understand that OWL 2 is the description logic SROIQ(D) written in RDF syntax, and move between **DL notation ↔ Turtle ↔ Manchester syntax**.
# - Use the class constructors (intersection, union, complement, existential restriction, value restriction, hasValue, cardinality, enumeration).
# - Classify individuals automatically with **defined classes (equivalentClass)**, and detect contradictions with **disjointness (disjointWith)**.
# - Distinguish **what an OWL-RL reasoner (`owlrl`) can and cannot do** (the limits of a rule-based profile).
#
# ---
#
# ## Introduction
#
# The end of chapter 22 listed the limits of RDFS: no negation or disjointness, so no contradictions; no definitions (necessary and sufficient conditions), so no automatic classification.
# **OWL (Web Ontology Language)** became a W3C Recommendation in 2004 to get past these limits, and was extended as OWL 2 in 2009.
#
# OWL 2's logical substance is **SROIQ(D)** from chapter 13. In other words, OWL is not a new logic but **a way of writing the description logic of chapters 13–16 as RDF triples**.
# This chapter covers axioms about classes; chapter 24 covers axioms about properties.

# %% [markdown]
# ## 1. A table of three notations
#
# The same content can be written three ways. Papers use DL notation, files use Turtle, and people editing by hand (in Protégé etc.) mostly use Manchester syntax.
#
# | Meaning | DL (ch. 13) | OWL Turtle | Manchester syntax |
# |---|---|---|---|
# | subclass | C ⊑ D | `C rdfs:subClassOf D` | `C SubClassOf: D` |
# | equivalence (definition) | C ≡ D | `C owl:equivalentClass D` | `C EquivalentTo: D` |
# | intersection | C ⊓ D | `[owl:intersectionOf (C D)]` | `C and D` |
# | union | C ⊔ D | `[owl:unionOf (C D)]` | `C or D` |
# | complement | ¬C | `[owl:complementOf C]` | `not C` |
# | existential restriction | ∃r.C | `[a owl:Restriction; owl:onProperty r; owl:someValuesFrom C]` | `r some C` |
# | value restriction | ∀r.C | `[... owl:allValuesFrom C]` | `r only C` |
# | specific value | ∃r.{a} | `[... owl:hasValue a]` | `r value a` |
# | cardinality | ≥n r.C | `[... owl:minQualifiedCardinality n; owl:onClass C]` | `r min n C` |
# | enumeration | {a, b} | `[owl:oneOf (a b)]` | `{a, b}` |
# | disjointness | C ⊓ D ⊑ ⊥ | `C owl:disjointWith D` | `DisjointClasses: C, D` |
#
# Restrictions are written as unnamed classes (blank nodes): **anonymous classes** like "things that have at least one wire via hasPart".

# %% [markdown]
# ## 2. Setup: a reasoning helper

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

def reason(ttl):
    g = Graph(); g.bind("ex", EX)
    g.parse(data=PREFIXES + ttl, format="turtle")
    before = set(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g, before

def types_of(g, ind):
    return sorted(local(t) for t in g.objects(EX[ind], RDF.type) if str(t).startswith(str(EX)))

def local(x): return str(x).split("#")[-1]

def errors(g):
    return [str(o).replace(str(EX), "ex:") for o in g.objects(None, ERR)]

# %% [markdown]
# ## 3. Defining with intersection — genus + differentia (chapter 05)
#
# Define "a diamond wire saw = a wire saw that has a wire carrying diamond beads" in OWL.
#
# - DL: `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`
# - Manchester: `DiamondWireSaw EquivalentTo: WireSaw and (hasPart some (Wire and (hasPart some DiamondBead)))`

# %%
g, _ = reason("""
ex:DiamondWireSaw owl:equivalentClass [
    owl:intersectionOf ( ex:WireSaw
        [ a owl:Restriction ; owl:onProperty ex:hasPart ;
          owl:someValuesFrom [ owl:intersectionOf ( ex:Wire
              [ a owl:Restriction ; owl:onProperty ex:hasPart ; owl:someValuesFrom ex:DiamondBead ] ) ] ] ) ] .

ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .
ex:wire1 a ex:Wire ; ex:hasPart ex:bead1 .
ex:bead1 a ex:DiamondBead .

ex:saw2 a ex:WireSaw ; ex:hasPart ex:wire2 .
ex:wire2 a ex:Wire .                         # no bead information
""")
for s in ["saw1", "saw2"]:
    print(f"{s}: {types_of(g, s)}")

# %% [markdown]
# - **saw1** was recorded only as "WireSaw", but it meets the definition, so it was **automatically classified** as `DiamondWireSaw` (the "realization" we implemented in chapter 15).
# - **saw2** was **not** classified. It isn't recorded as having no beads; there is simply **no** bead information, so we **don't know** whether it is a diamond wire saw (chapter 14's OWA). The reasoner doesn't assert what it doesn't know.
#
# > **Profile caution.** An axiom like this, with an existential restriction (∃) on one side of `equivalentClass`, is strictly outside the OWL 2 **RL** profile (RL allows ∃ only on the subclass side).
# > owlrl still applies the "classify if the conditions are met" direction, so saw1 gets classified, but it does not infer the other direction ("if it's a DiamondWireSaw, there is such a wire").
# > Getting the result you wanted is not the same as computing every logical consequence. Chapter 24 compares RL and DL reasoners directly.

# %% [markdown]
# ## 4. Union and complement
#
# - "Cutting device = wire saw or plasma torch" → `CuttingDevice ≡ WireSaw ⊔ PlasmaTorch`
# - "Non-metal material = material that is not metal" → `NonMetal ≡ Material ⊓ ¬Metal`

# %%
g, _ = reason("""
ex:CuttingDevice owl:equivalentClass [ owl:unionOf ( ex:WireSaw ex:PlasmaTorch ) ] .
ex:saw1 a ex:WireSaw .
ex:torch1 a ex:PlasmaTorch .
ex:dev9 a ex:CuttingDevice .
""")
for s in ["saw1", "torch1", "dev9"]:
    print(f"{s}: {types_of(g, s)}")

# %% [markdown]
# saw1 and torch1 are classified as `CuttingDevice` (each member of a union → the union).
# dev9, though, is recorded only as `CuttingDevice`. Logically dev9 is "a wire saw or a plasma torch", but **we don't know which**, so it's right that neither is inferred.
#
# This shows one limit of OWL-RL. An inference like "if dev9 is **not** a plasma torch, it is a wire saw" needs chapter 16's **case splitting**, which rule-based OWL-RL doesn't do (compared with HermiT in chapter 24).

# %% [markdown]
# ## 5. hasValue — defining with a specific individual
#
# Used to define a class by its relation to a **specific individual**, as in "equipment in the containment building".

# %%
g, _ = reason("""
ex:ContainmentEquipment owl:equivalentClass [
    owl:intersectionOf ( ex:Equipment [ a owl:Restriction ; owl:onProperty ex:locatedIn ; owl:hasValue ex:containment ] ) ] .
ex:saw1 a ex:Equipment ; ex:locatedIn ex:containment .
ex:torch1 a ex:Equipment ; ex:locatedIn ex:auxBldg .
ex:saw3 a ex:ContainmentEquipment .          # the other direction: is the location inferred from the class?
""")
for s in ["saw1", "torch1", "saw3"]:
    print(f"{s}: types {types_of(g, s)}, location {[local(o) for o in g.objects(EX[s], EX.locatedIn)]}")

# %% [markdown]
# - saw1 → classified. torch1 → not classified.
# - **saw3** was only recorded as "containment equipment", yet **its location was inferred to be the containment building**. Equivalence (≡) works both ways; "if it's containment equipment, it's in the containment building" (the necessary condition) is included.
#
# These are the two faces of a defined class. Meet the conditions and you're classified (sufficient); belong to the class and the conditions are inferred (necessary).

# %% [markdown]
# ## 6. Disjointness — detecting contradictions
#
# In OWL the only way to say "that's wrong" is a **contradiction** (chapter 12: unsatisfiable). Disjointness axioms are the main example.
# Let's put chapters 17–18's conclusions ("objects and roles are disjoint", "a steel pipe has a waste status rather than being waste") in as axioms.

# %%
g, _ = reason("""
ex:PhysicalObject owl:disjointWith ex:Role .
ex:SteelPipe rdfs:subClassOf ex:PhysicalObject .
ex:WasteStatus rdfs:subClassOf ex:Role .

ex:pipe7 a ex:SteelPipe , ex:WasteStatus .      # chapter 18's faulty modeling, as is
""")
print("[faulty modeling]", "contradiction found!" if errors(g) else "consistent")
for e in errors(g): print("   ", e)

g, _ = reason("""
ex:PhysicalObject owl:disjointWith ex:Role .
ex:SteelPipe rdfs:subClassOf ex:PhysicalObject .
ex:WasteStatus rdfs:subClassOf ex:Role .
ex:hasStatus rdfs:range ex:Role .

ex:pipe7 a ex:SteelPipe ; ex:hasStatus ex:pipe7_status .
ex:pipe7_status a ex:WasteStatus .
""")
print("\n[correct modeling]", "contradiction found!" if errors(g) else "consistent ✔")

# %% [markdown]
# Disjointness axioms are **negative knowledge**. Chapter 14 said "to get a 'no' under OWA you must state negative knowledge".
# Without the disjointness axiom, pipe7 being both a steel pipe and a waste status would simply have been allowed.
#
# **Practical advice**: sibling classes under the same superclass are mostly disjoint (wire saw ⊥ plasma torch). **Making a habit of stating this** raises model quality a lot.
# OWL 2's `owl:AllDisjointClasses` declares several classes pairwise disjoint at once.

# %% [markdown]
# ## 7. Value restrictions (allValuesFrom) and their limits
#
# "A plasma torch can cut only metal" → `PlasmaTorch ⊑ ∀canCut.Metal`
# Together with "concrete is not metal", data saying "a plasma torch cuts concrete" should show up as a contradiction (what we checked with the tableau in chapter 16, section 7).

# %%
g, _ = reason("""
ex:PlasmaTorch rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:canCut ; owl:allValuesFrom ex:Metal ] .
ex:Concrete owl:disjointWith ex:Metal .

ex:torch1 a ex:PlasmaTorch ; ex:canCut ex:wall3 , ex:pipe7 .
ex:wall3 a ex:Concrete .
""")
print("types of pipe7:", types_of(g, "pipe7"), "← inferred to be metal by the ∀ restriction")
print("contradictions:", errors(g) or "none")

# %% [markdown]
# - pipe7 was said to be cuttable by the plasma torch, so it was **inferred to be metal** — the ∀ restriction says "everything it cuts is metal".
# - wall3 is inferred to be metal for the same reason, and since concrete and metal are disjoint, a **contradiction** was detected.
#
# Remember the warning from chapter 13, section 4. **Defining** a class with a ∀ restriction alone (≡ ∀canCut.Metal) makes even things that cut nothing members of the class (vacuous truth). ∀ is safe as a **necessary condition (⊑)**, as above.

# %% [markdown]
# ## 8. Cardinality — and the open-world trap
#
# "An operation uses exactly one primary tool" → `CuttingOperation ⊑ =1 usesTool`
# A database would reject an operation recorded with two tools. What does OWL do?

# %%
g, _ = reason("""
ex:CuttingOperation rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:usesTool ; owl:maxCardinality "1"^^xsd:nonNegativeInteger ] .
ex:op9 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A .
""")
same = [(local(s), local(o)) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))]
print("contradictions:", errors(g) or "none")
print("inferred identities:", same)

# %% [markdown]
# Instead of a contradiction, the conclusion is **"saw1 and saw_A are the same tool"**!
# OWL has no unique name assumption (chapter 14, section 6), so if "at most one tool" and two names are recorded, the consistent interpretation is that **the two names denote the same thing**.
# If you want a contradiction, you must state that the two tools are **different**.

# %%
g, _ = reason("""
ex:CuttingOperation rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:usesTool ; owl:maxCardinality "1"^^xsd:nonNegativeInteger ] .
ex:op9 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A .
ex:saw1 owl:differentFrom ex:saw_A .
""")
print("contradiction after adding differentFrom:", errors(g)[:1] or "none")

# %% [markdown]
# The other side of cardinality, `minCardinality` (at least n), is even more surprising. "Every wire saw has at least one wire" — and if a saw has no wire information, OWL thinks "**there must be a wire somewhere**". No contradiction, no warning.
# From Quine's point of view (chapter 08), existential constraints create commitments but do not **require the data** to show the thing.
# Catching missing records needs SHACL's `sh:minCount` (chapter 25).

# %% [markdown]
# ## 9. Enumeration (oneOf) and closed lists
#
# When a value must be one of a fixed list (e.g. waste classes VLLW, LLW, ILW, HLW), you can enumerate the class with `owl:oneOf`.

# %%
g, _ = reason("""
ex:WasteClass owl:equivalentClass [ owl:oneOf ( ex:VLLW ex:LLW ex:ILW ex:HLW ) ] .
ex:hasWasteClass rdfs:range ex:WasteClass .
ex:drum1 ex:hasWasteClass ex:LLW .
ex:drum2 ex:hasWasteClass ex:MediumLevel .    # a value not on the list
""")
print("types of LLW:", types_of(g, "LLW"))
print("types of MediumLevel:", types_of(g, "MediumLevel"))
same = [(local(s), local(o)) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))]
print("contradictions:", errors(g) or "none", "/ sameAs:", same or "none")

# %% [markdown]
# MediumLevel, though not on the list, is inferred to be a WasteClass because of the range, and **there is no contradiction**. Why?
# Without UNA, the interpretation "MediumLevel is really another name for one of VLLW, LLW, ILW, HLW" is possible.
# (OWL-RL's rules can't pin down which sameAs in this case, so they infer nothing.)
# Checking against a closed list is far more natural with **SHACL's `sh:in`** (chapter 25).

# %% [markdown]
# ## 10. Summary: a feel for OWL class axioms
#
# | What you want | What happens in OWL | Better tool |
# |---|---|---|
# | automatic classification by conditions | ✔ works well with equivalentClass | OWL |
# | detecting confusion between kinds | ✔ disjointWith detects contradictions | OWL |
# | inferring the kind of values | ✔ allValuesFrom (used with ⊑) | OWL |
# | enforcing "exactly one" | ✘ sameAs gets inferred (no UNA) | SHACL `sh:maxCount` |
# | requiring "at least one" record | ✘ assumes there is one somewhere | SHACL `sh:minCount` |
# | enforcing a value list | ✘ assumes it may be another name | SHACL `sh:in` |
#
# OWL is strong at **reasoning about the world** and weak at **validating data**. Chapter 26 sums up the division of labor.

# %% [markdown]
# ## Key points
#
# 1. OWL 2 = SROIQ(D) written in RDF. You should be able to move between DL notation ↔ Turtle ↔ Manchester syntax.
# 2. Constructors: intersectionOf (⊓), unionOf (⊔), complementOf (¬), someValuesFrom (∃), allValuesFrom (∀), hasValue, cardinality, oneOf.
# 3. **equivalentClass** works both ways: meet the conditions → classified (sufficient); in the class → conditions inferred (necessary).
# 4. **disjointWith** is the key to detecting contradictions. Make a habit of stating disjointness between siblings.
# 5. Use ∀ with ⊑; don't define with it via ≡ (vacuous truth).
# 6. Without UNA, cardinality and enumeration produce **sameAs instead of contradictions**. Validate with SHACL.
# 7. OWL-RL (owlrl) is rule-based and doesn't do inferences that need case splitting.
#
# ## Questions to think about
#
# 1. Using many defined classes makes the reasoner classify individuals into many classes automatically. When does this confuse users? How should it be explained (chapter 15's justifications)?
# 2. Decide whether "every piece of equipment has exactly one owner" should be an OWL axiom, a SHACL shape, or both. What does each mean?
#
# ## Exercises
#
# **Exercise 23-1.** Define "cutting operation requiring remote work ≡ CuttingOperation ⊓ ∃targets.HighDoseComponent" and check that an operation targeting a HighDoseComponent gets classified.
#
# **Exercise 23-2.** Declare WireSaw, PlasmaTorch and AbrasiveWaterJet disjoint with `owl:AllDisjointClasses`, and check that recording one device as two of these kinds is detected as a contradiction.
#
# **Exercise 23-3.** In section 8's maxCardinality example, what further axiom would you need to get a contradiction from just the information that `saw1` and `saw_A` have different serial numbers (`ex:serialNumber`)? (Hint: chapter 24's functional properties.)

# %%
# Space for exercises 23-1 to 23-3
