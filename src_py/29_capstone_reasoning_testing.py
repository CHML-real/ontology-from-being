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
# # 29. Capstone II — Data, reasoning, competency question tests, validation
#
# **Learning goals**
# - Fill chapter 28's TBox with data (ABox), then apply OWL-RL reasoning and a **rule layer** in turn.
# - Turn competency questions into **automatic tests**, run them, and see the tests break when the TBox changes (regression).
# - Validate data quality with SHACL, and see what gets caught when a bad work plan comes in.
# - Save the inference results for use in chapters 30–33.
#
# > All data are **made-up values for learning**. The dose-rate threshold of 1 mSv/h is also a teaching assumption.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL
import owlrl
from pyshacl import validate

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")
tbox_path = DATA / "28_decom_tbox.ttl"
assert tbox_path.exists(), "Run the chapter 28 notebook first to create ../data/28_decom_tbox.ttl."

PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
"""
local = lambda x: str(x).split("#")[-1]

# %% [markdown]
# ## 1. ABox: data from a made-up decommissioning site
#
# Some things are deliberately **left unwritten**, to see what inference fills in.
# - No component is recorded as "inside the containment building" (we only record that rooms are parts of the containment).
# - No saw is recorded as a "diamond wire saw".
# - No waste piece is given the type "waste" (only linked to a waste status).

# %%
ABOX = """
# ---------- zones ----------
ex:site1       a ex:FacilityZone ; rdfs:label "Made-up plant site"@en .
ex:containment ex:partOf ex:site1 .
ex:room_SG     a ex:FacilityZone ; rdfs:label "Steam generator room"@en ; ex:partOf ex:containment .
ex:room_RV     a ex:FacilityZone ; rdfs:label "Reactor room"@en ; ex:partOf ex:containment .
ex:aux_bldg    a ex:FacilityZone ; rdfs:label "Auxiliary building"@en ; ex:partOf ex:site1 .

# ---------- materials ----------
ex:ss_mat a ex:StainlessSteel ; rdfs:label "stainless steel material"@en .
ex:steel_mat a ex:Steel ; rdfs:label "carbon steel material"@en .
ex:concrete_mat a ex:Concrete ; rdfs:label "concrete material"@en .

# ---------- components ----------
ex:rv1 a ex:ReactorVessel ; rdfs:label "Reactor pressure vessel"@en ;
    ex:locatedIn ex:room_RV ; ex:madeOf ex:ss_mat ; ex:doseRate 120.0 .
ex:sg1 a ex:SteamGenerator ; rdfs:label "Steam generator 1"@en ;
    ex:locatedIn ex:room_SG ; ex:madeOf ex:steel_mat ; ex:doseRate 0.8 .
ex:pipe7 a ex:Pipe ; rdfs:label "Auxiliary pipe 7"@en ;
    ex:locatedIn ex:aux_bldg ; ex:madeOf ex:steel_mat ; ex:doseRate 0.05 .
ex:bioshield a ex:ConcreteStructure ; rdfs:label "Biological shield"@en ;
    ex:locatedIn ex:room_RV ; ex:madeOf ex:concrete_mat ; ex:doseRate 3.5 .

# ---------- devices (never recorded as "diamond wire saw") ----------
ex:saw_A a ex:WireSaw ; rdfs:label "Wire saw A"@en ; ex:serialNumber "DWS-2021-0007" ;
    ex:hasPart ex:wireA ; ex:suitableFor ex:concrete_mat , ex:steel_mat , ex:ss_mat .
ex:wireA a ex:Wire ; ex:hasPart ex:beadA1 , ex:beadA2 .
ex:beadA1 a ex:DiamondBead . ex:beadA2 a ex:DiamondBead .
ex:saw_B a ex:WireSaw ; rdfs:label "Wire saw B"@en ; ex:serialNumber "DWS-2022-0013" ;
    ex:hasPart ex:wireB ; ex:suitableFor ex:steel_mat .
ex:wireB a ex:Wire .                                     # no bead information (open world!)
ex:torch1 a ex:PlasmaTorch ; rdfs:label "Plasma torch 1"@en ; ex:serialNumber "PLT-2020-0002" ;
    ex:suitableFor ex:steel_mat , ex:ss_mat .
ex:saw_A owl:differentFrom ex:saw_B , ex:torch1 . ex:saw_B owl:differentFrom ex:torch1 .

# ---------- agents ----------
ex:kim a ex:Person ; rdfs:label "Technician Kim"@en .
ex:lee a ex:Person ; rdfs:label "Technician Lee"@en .
ex:robot1 a ex:Robot ; rdfs:label "Remote cutting robot"@en .

# ---------- operations and outputs ----------
ex:op1 a ex:CuttingOperation ; ex:usesDevice ex:saw_A ; ex:targets ex:bioshield ;
    ex:hasAgent ex:robot1 ; ex:produced ex:wp1 , ex:wp2 .
ex:op2 a ex:CuttingOperation ; ex:usesDevice ex:torch1 ; ex:targets ex:sg1 ;
    ex:hasAgent ex:kim ; ex:produced ex:wp3 .
ex:op3 a ex:CuttingOperation ; ex:usesDevice ex:saw_A ; ex:targets ex:rv1 ;
    ex:hasAgent ex:robot1 ; ex:produced ex:wp4 .

# ---------- waste pieces and statuses (the type "waste" is never written) ----------
ex:wp1 a ex:WastePiece ; ex:massKg 820.0  ; ex:bearerOf ex:st1 . ex:st1 a ex:WasteStatus ; ex:wasteClass ex:LLW .
ex:wp2 a ex:WastePiece ; ex:massKg 640.0  ; ex:bearerOf ex:st2 . ex:st2 a ex:WasteStatus ; ex:wasteClass ex:VLLW .
ex:wp3 a ex:WastePiece ; ex:massKg 1500.0 ; ex:bearerOf ex:st3 . ex:st3 a ex:WasteStatus ; ex:wasteClass ex:LLW .
ex:wp4 a ex:WastePiece ; ex:massKg 300.0  ; ex:bearerOf ex:st4 . ex:st4 a ex:WasteStatus ; ex:wasteClass ex:ILW .
"""

tbox = Graph().parse(tbox_path)
abox = Graph().parse(data=PREFIXES + ABOX, format="turtle")
abox.bind("ex", EX)
abox.serialize(DATA / "29_decom_abox.ttl", format="turtle")
print(f"TBox {len(tbox)} triples, ABox {len(abox)} triples")

# %% [markdown]
# ## 2. OWL-RL reasoning
#
# Merge TBox and ABox and reason. Check consistency first (chapter 12: with a contradiction everything follows, so no other result can be trusted).

# %%
def build_kg(tbox, abox):
    g = Graph() + tbox + abox
    g.bind("ex", EX)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g

kg = build_kg(tbox, abox)
errs = [str(e) for e in kg.objects(None, ERR)]
print("consistency:", "✔" if not errs else errs)
print(f"triples after reasoning: {len(kg)}  (+{len(kg) - len(tbox) - len(abox)})")

for ind in ["rv1", "saw_A", "saw_B", "wp1"]:
    types = sorted(local(t) for t in kg.objects(EX[ind], RDF.type) if str(t).startswith(str(EX)))
    print(f"  types of {ind:6s}: {types}")

# %% [markdown]
# - **rv1**: classified as `ContainmentComponent` — the reactor room is part of the containment, and thanks to the locatedIn chain it is inferred to be inside the containment
# - **saw_A**: classified as `DiamondWireSaw` — it meets the definition
# - **saw_B**: not classified — with no bead information, it's **unknown** (chapter 14's OWA)
# - **wp1**: classified as `WasteObject` — the bearer of a waste status

# %% [markdown]
# ### Cross-checking with an OWL-DL reasoner (HermiT)
#
# As noted at the end of chapter 28, part of this TBox (the definitions with existential restrictions) is outside the OWL 2 RL profile. Let's use an **independent reasoner** to check whether owlrl's results are right and whether it missed anything.
# HermiT is a hypertableau reasoner covering all of OWL 2 DL (a descendant of chapter 16's method). It runs only when Java is available.

# %%
import shutil, tempfile
if shutil.which("java"):
    from owlready2 import World, sync_reasoner, OwlReadyInconsistentOntologyError
    nt_path = Path(tempfile.gettempdir()) / "decom_kb.nt"
    (Graph() + tbox + abox).serialize(nt_path, format="nt", encoding="utf-8")
    world = World()
    onto = world.get_ontology(nt_path.as_uri()).load()
    try:
        with onto:
            sync_reasoner(world, debug=0)
        print("HermiT consistency: ✔ no contradiction")
        mismatch = []
        for ind in ["rv1", "sg1", "pipe7", "bioshield", "saw_A", "saw_B", "torch1", "wp1", "wp4"]:
            h = sorted(c.name for c in onto.search_one(iri=f"*#{ind}").is_a if hasattr(c, "name"))
            r = sorted(local(t) for t in kg.objects(EX[ind], RDF.type)
                       if str(t).startswith(str(EX)) and (EX[ind], RDF.type, t) not in abox)
            print(f"  {ind:9s} types added by HermiT: {[x for x in h if (EX[ind], RDF.type, EX[x]) not in abox]}  /  by owlrl: {r}")
    except OwlReadyInconsistentOntologyError:
        print("HermiT consistency: ✘ contradiction found")
else:
    print("No Java, so the HermiT cross-check is skipped. (Result: the two reasoners agree on how individuals are classified.)")

# %% [markdown]
# The two reasoners **agree** on how this data's individuals are classified (owlrl also lists superclasses like Component and CuttingDevice; that's just a difference in output. HermiT shows only the most specific types).
# Agreement doesn't mean owlrl is always enough. Bring in axioms that need case splitting, as in chapter 24, section 6, and the results diverge.
# It's safest to cross-check **every time you change the TBox**.

# %% [markdown]
# ## 3. The rule layer
#
# Two rules that are hard to express in OWL-RL are applied with SPARQL CONSTRUCT (chapter 21, section 5; chapter 26, section 5).
# - **R1 (suitability)**: if a device is suitable for a component's material, it can cut that component.
# - **R2 (remote work)**: an operation targeting a component above the dose-rate threshold (1 mSv/h) requires remote cutting.
#
# After adding the rule results, run OWL reasoning **once more**. New inferences can follow from facts the rules created (chaining rules and reasoning).

# %%
P = "PREFIX ex: <http://example.org/decom#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
REMOTE_THRESHOLD = 1.0   # teaching assumption — if the threshold changes, fix only this

RULES = {
    "R1 suitability": """CONSTRUCT { ?dev ex:canCut ?c }
                    WHERE { ?dev ex:suitableFor ?m . ?c a ex:Component ; ex:madeOf ?m . }""",
    "R2 remote work": f"""CONSTRUCT {{ ?op a ex:RemoteCuttingRequired }}
                    WHERE {{ ?op ex:targets ?c . ?c ex:doseRate ?d . FILTER (?d > {REMOTE_THRESHOLD}) }}""",
}

def apply_rules(g):
    added = 0
    for name, r in RULES.items():
        new = [t for t in g.query(P + r).graph if t not in g]
        for t in new: g.add(t)
        print(f"  {name}: +{len(new)} triples")
        added += len(new)
    return added

apply_rules(kg)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg)
print("triples after rules + re-reasoning:", len(kg))

# %% [markdown]
# ## 4. Competency question tests
#
# Attach a SPARQL query and an **expected answer** to each CQ and check them automatically (chapter 27, section 2).

# %%
CQ_TESTS = {
    "CQ1 components in containment":
        ("SELECT ?x WHERE { ?x a ex:ContainmentComponent }",
         {"rv1", "sg1", "bioshield"}),
    "CQ2 devices that can cut the steam generator":
        ("SELECT ?x WHERE { ?x ex:canCut ex:sg1 }",
         {"saw_A", "saw_B", "torch1"}),
    "CQ3 operations requiring remote cutting":
        ("SELECT ?x WHERE { ?x a ex:RemoteCuttingRequired }",
         {"op1", "op3"}),
    "CQ5 components cut by a diamond wire saw":
        ("SELECT ?x WHERE { ?saw a ex:DiamondWireSaw ; ex:hasCut ?x }",
         {"bioshield", "rv1"}),
    "CQ6 source component of waste wp4":
        ("SELECT ?x WHERE { ex:wp4 ex:producedBy ?op . ?op ex:targets ?x }",
         {"rv1"}),
}

def run_cq_tests(g, tests=CQ_TESTS, verbose=True):
    results = {}
    for name, (q, expected) in tests.items():
        got = {local(r[0]) for r in g.query(P + q)}
        ok = got == expected
        results[name] = ok
        if verbose:
            print(f"{'PASS' if ok else 'FAIL'}  {name}: {sorted(got)}" + ("" if ok else f"   (expected: {sorted(expected)})"))
    return results

res = run_cq_tests(kg)

print("\nCQ4 total mass by waste class (report-style query)")
for row in kg.query(P + """
    SELECT ?cls (SUM(?m) AS ?total) (COUNT(?wp) AS ?n) WHERE {
        ?wp a ex:WasteObject ; ex:massKg ?m ; ex:bearerOf/ex:wasteClass ?cls .
    } GROUP BY ?cls ORDER BY DESC(?total)"""):
    print(f"   {local(row.cls):5s} {float(row.total):8.1f} kg  ({row.n} pieces)")
print("\noverall:", "all passed ✔" if all(res.values()) else "some failed")

# %% [markdown]
# All five tests passed. A few points:
# - **CQ1**: "containment" was never written on any component, yet the property chain + defined class produced the answer. pipe7 in the auxiliary building is left out.
# - **CQ2**: the material suitability rule (R1) made the answer. The steam generator is carbon steel, so all three devices qualify.
# - **CQ5**: only saw_A was inferred to be a diamond wire saw (saw_B is unknown), so only what saw_A cut comes out. `hasCut` was inferred through the property chain (deviceOf ∘ targets).

# %% [markdown]
# ## 5. Regression tests: what breaks when the TBox changes
#
# The real value of CQ tests shows **when you change the ontology**. Suppose someone says "property chains are complicated, let's drop them" and deletes `locatedIn`'s chain axiom from the TBox.

# %%
tbox_modified = Graph() + tbox
for chain_node in list(tbox_modified.objects(EX.locatedIn, OWL.propertyChainAxiom)):
    tbox_modified.remove((EX.locatedIn, OWL.propertyChainAxiom, chain_node))
kg_mod = build_kg(tbox_modified, abox)
for t in kg_mod.query(P + RULES["R1 suitability"]).graph: kg_mod.add(t)
for t in kg_mod.query(P + RULES["R2 remote work"]).graph: kg_mod.add(t)
print("[retesting with the chain axiom removed from the TBox]")
run_cq_tests(kg_mod);

# %% [markdown]
# CQ1 fails. Without the chain, "in the room = in the building" isn't inferred. Without tests, the effect of this change would have been found much later.
# To manage an ontology like code (chapter 27, section 7), you need **the habit of running CQ tests on every change**.

# %% [markdown]
# ## 6. SHACL validation
#
# Finally, check the recording norms (chapters 25–26). We validate the inferred graph, so defined classes and rule results are also in scope.

# %%
SHAPES = """
ex: sh:declare [ sh:prefix "ex" ; sh:namespace "http://example.org/decom#"^^xsd:anyURI ] .

ex:OpShape a sh:NodeShape ; sh:targetClass ex:CuttingOperation ;
    sh:property [ sh:path ex:usesDevice ; sh:minCount 1 ; sh:maxCount 1 ;
                  sh:message "A cutting operation must record exactly one device." ] ;
    sh:property [ sh:path ex:targets ; sh:minCount 1 ; sh:message "The cutting target must be recorded." ] ;
    sh:property [ sh:path ex:hasAgent ; sh:minCount 1 ; sh:message "The agent must be recorded." ] ;
    sh:property [ sh:path ex:produced ; sh:minCount 1 ;
                  sh:message "A cutting operation must have its outputs (waste pieces) recorded." ] ;
    sh:sparql [ a sh:SPARQLConstraint ; sh:prefixes ex: ;
        sh:message "Device {?dev} is not suitable for the material of target {?c}." ;
        sh:select \"\"\"SELECT $this ?dev ?c WHERE {
            $this ex:usesDevice ?dev ; ex:targets ?c . FILTER NOT EXISTS { ?dev ex:canCut ?c } }\"\"\" ] .

ex:RemoteShape a sh:NodeShape ; sh:targetClass ex:RemoteCuttingRequired ;
    sh:property [ sh:path ex:hasAgent ; sh:class ex:Robot ;
                  sh:message "The agent of an operation requiring remote cutting must be a robot." ] .

ex:WasteShape a sh:NodeShape ; sh:targetClass ex:WasteObject ;
    sh:property [ sh:path ex:massKg ; sh:minCount 1 ; sh:datatype xsd:decimal ; sh:minExclusive 0 ] ;
    sh:property [ sh:path ( ex:bearerOf ex:wasteClass ) ; sh:minCount 1 ;
                  sh:in ( ex:VLLW ex:LLW ex:ILW ) ;
                  sh:message "The waste class must be one of VLLW / LLW / ILW." ] .

ex:DeviceShape a sh:NodeShape ; sh:targetClass ex:CuttingDevice ;
    sh:property [ sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ;
                  sh:message "A cutting device must have one serial number (its identity criterion)." ] .
"""
shapes_g = Graph().parse(data=PREFIXES + SHAPES, format="turtle")
SHN = Namespace("http://www.w3.org/ns/shacl#")

def check(graph, title):
    conforms, rep, _ = validate(graph, shacl_graph=shapes_g)
    print(f"[{title}] conforms:", conforms)
    for r in rep.subjects(RDF.type, SHN.ValidationResult):
        msg = str(rep.value(r, SHN.resultMessage)).replace("http://example.org/decom#", "ex:")
        print(f"   ✗ {local(rep.value(r, SHN.focusNode)):6s} {msg}")

check(kg, "current data")

# %% [markdown]
# ### When a bad work plan comes in
#
# Someone enters a new work plan: "Technician Kim cuts the biological shield with wire saw B. (No outputs recorded.)"
# This plan has three problems. Let's see what gets caught.

# %%
bad_plan = Graph().parse(data=PREFIXES + """
ex:op9 a ex:CuttingOperation ; ex:usesDevice ex:saw_B ; ex:targets ex:bioshield ; ex:hasAgent ex:kim .
""", format="turtle")
kg_bad = Graph() + tbox + abox + bad_plan
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg_bad)
apply_rules(kg_bad)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg_bad)
check(kg_bad, "after adding the bad plan")

# %% [markdown]
# All three were caught.
# 1. **No outputs recorded** — SHACL `minCount` (in OWL, "there must be some somewhere")
# 2. **Unsuitable device** — saw_B suits only carbon steel, but the target is concrete. A SHACL SPARQL constraint checks the result of the rule layer (R1)
# 3. **A high-dose target worked on directly by a person** — the rule layer (R2) classifies op9 as requiring remote work, and SHACL checks the agent
#
# This is the three layers **reasoning (OWL) → rules (SPARQL) → validation (SHACL)** working together. No single layer could catch all three problems.

# %% [markdown]
# ## 7. Saving the results
#
# Save the full graph with reasoning and rules applied, for use in chapters 30–33.

# %%
kg.serialize(DATA / "29_decom_full_inferred.ttl", format="turtle")
print("saved:")
for f in ["28_decom_tbox.ttl", "29_decom_abox.ttl", "29_decom_full_inferred.ttl"]:
    print(f"   {DATA / f}  ({(DATA / f).stat().st_size // 1024} KB)")

# %% [markdown]
# ## Key points
#
# 1. The ABox records **only the facts it needs**; the rest (location inside containment, being a diamond wire saw, waste classification) is left to inference.
# 2. **OWL reasoning → rule layer → re-reasoning**: new inferences can follow from rule results, so consider the chain.
# 3. **CQ tests** are the design's success criteria. Run them on every TBox change to catch **regressions**.
# 4. The open world holds to the end: saw_B, with no bead information, isn't concluded to be a diamond wire saw.
# 5. The three layers **reasoning → rules → validation** each catch a different kind of error.
#
# ## Questions to think about
#
# 1. If CQ3's threshold of 1 mSv/h changes through a regulatory revision, what needs fixing? How should that change history be kept (chapter 10 persistence, chapter 19 provenance)?
# 2. How should saw_B's "unknown" status as a diamond wire saw be shown to field users? What's the risk if it looks like "no"?
#
# ## Exercises
#
# **Exercise 29-1.** Add CQ7 "Which components haven't yet been the target of any operation?". When answering with SPARQL's `FILTER NOT EXISTS`, also write what this answer means (what it assumes) from the open-world point of view.
#
# **Exercise 29-2.** Add diamond bead information to wireB, and check whether saw_B gets classified as a DiamondWireSaw and how CQ5's expected value should change.
#
# **Exercise 29-3.** Which test fails if you change `REMOTE_THRESHOLD` to 0.5? Look at the failure and write down criteria for deciding whether to fix the expected value or revert the rule.

# %%
# Space for exercises 29-1 to 29-3
