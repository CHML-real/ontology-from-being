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
# # 28. Capstone I — Modeling a decommissioning cutting ontology (TBox)
#
# **Learning goals**
# - Following chapter 27's procedure, build an ontology of one real domain from scratch in the order **scope → competency questions → glossary → taxonomy → relations and axioms**.
# - Explain the reasons for each design decision by linking them to chapters in Parts I–III.
# - Check the finished TBox with **OntoClean, the linter and a reasoner consistency check**, and save it to a file.
#
# This chapter builds the schema (TBox); chapter 29 adds data (ABox) and does reasoning, testing and validation.
#
# > The domain description and data in this chapter are **a made-up example for learning** and have nothing to do with real facilities, figures or regulatory standards.

# %% [markdown]
# ## Step 1. Scope
#
# **Purpose**: support the **planning and recording of cuts** of components to be decommissioned.
# - What is where, and what is it made of?
# - Which devices can cut it?
# - Who cut what with which device, and what waste came out?
# - Is remote work needed?
#
# **Out of scope**: the full licensing process, cost and schedule, worker dose management, steps after waste disposal.
# Stating what is out of scope matters. With a blurry scope, an ontology grows without end (chapter 27).

# %% [markdown]
# ## Step 2. Competency questions
#
# | ID | Question | Answer shape | Needs inference? |
# |---|---|---|---|
# | CQ1 | Which components are inside the containment building? | list | yes (location chain) |
# | CQ2 | Which cutting devices can cut component X? | list | yes (material suitability rule) |
# | CQ3 | Which operations require remote cutting? | list | yes (dose threshold rule) |
# | CQ4 | What is the total mass of waste produced, by waste class? | table | yes (waste classification: a defined class) |
# | CQ5 | Which diamond wire saw cut which component? | list | yes (defined class + property chain) |
# | CQ6 | Which component, and which operation, did waste piece W come from? | list | no (tracing) |
#
# Five of the six need inference. If plain lookups could answer them, a database would have been enough.

# %% [markdown]
# ## Step 3. Reuse
#
# - **BFO**: top-level categories. We reference the real BFO IRIs (`http://purl.obolibrary.org/obo/BFO_...`) directly (chapter 17).
# - Relations follow the spirit of OBO RO, but for ease of learning they get simple names in the `ex:` namespace.
# - Documentation: `rdfs:label`, `skos:definition`.

# %% [markdown]
# ## Step 4. Glossary and BFO alignment
#
# Each term was aligned with chapter 17's decision procedure.
#
# | Term | Name | BFO category | Reason |
# |---|---|---|---|
# | component (pressure vessel, steam generator, pipe, concrete structure) | Component … | object | a single unified object |
# | material (steel, stainless steel, concrete) | Material … | object aggregate (stuff) | a component is "made of" it (ch. 09's constitution relation) |
# | facility zone (site, building, room) | FacilityZone | site | a space enclosed by objects |
# | cutting device (wire saw, plasma torch) | CuttingDevice … | object | a kind (rigid). "Equipment" is a role |
# | wire, diamond bead | Wire, DiamondBead | object | parts of a device |
# | person | Person | object | |
# | cutting operation | CuttingOperation | process | an event (ch. 11) |
# | waste piece | WastePiece | object | the output of an operation |
# | waste status | WasteStatus | role | a status coming from a regulatory judgment (ch. 11, 17, 18) |
# | waste class (VLLW, LLW, ILW) | WasteClass | (list of values) | category values for judgment results |
# | surface dose rate | doseRate (datatype property) | value of a quality | a datatype property for simplicity (ch. 27's measurement pattern is omitted since no CQ needs it) |

# %% [markdown]
# ## Step 5. Taxonomy and an OntoClean check
#
# Before writing the TBox, check the core hierarchy with OntoClean first (chapter 18).

# %%
META = {  # (R, I, U, D)
    "Object":            ("+R", "+I", "+U", "-D"),
    "Component":         ("+R", "+I", "+U", "-D"),
    "ReactorVessel":     ("+R", "+I", "+U", "-D"),
    "SteamGenerator":    ("+R", "+I", "+U", "-D"),
    "Pipe":              ("+R", "+I", "+U", "-D"),
    "ConcreteStructure": ("+R", "+I", "+U", "-D"),
    "CuttingDevice":     ("+R", "+I", "+U", "-D"),
    "WireSaw":           ("+R", "+I", "+U", "-D"),
    "PlasmaTorch":       ("+R", "+I", "+U", "-D"),
    "WastePiece":        ("+R", "+I", "+U", "+D"),   # depends on the operation that produced it
    "Role":              ("-R", "-I", "-U", "+D"),
    "WasteStatus":       ("-R", "-I", "-U", "+D"),
}
TAXONOMY = [
    ("Component", "Object"), ("ReactorVessel", "Component"), ("SteamGenerator", "Component"),
    ("Pipe", "Component"), ("ConcreteStructure", "Component"),
    ("CuttingDevice", "Object"), ("WireSaw", "CuttingDevice"), ("PlasmaTorch", "CuttingDevice"),
    ("WastePiece", "Object"), ("WasteStatus", "Role"),
]
def ontoclean_check(pairs):
    bad = []
    for p, q in pairs:
        (Rp, Ip, Up, Dp), (Rq, Iq, Uq, Dq) = META[p], META[q]
        if Rq == "~R" and Rp != "~R": bad.append(f"rigidity violation {p} ⊑ {q}")
        if Iq == "+I" and Ip != "+I": bad.append(f"identity violation {p} ⊑ {q}")
        if Dq == "+D" and Dp != "+D": bad.append(f"dependence violation {p} ⊑ {q}")
    return bad
print(ontoclean_check(TAXONOMY) or "OntoClean passed ✔")

# %% [markdown]
# A record of the designs we deliberately avoided:
# - **No `SteelPipe ⊑ RadioactiveWaste`.** Waste is a `WasteStatus` role (chapter 18).
# - **No `WireSaw ⊑ Equipment`.** No CQ in this scope needs "equipment", so it isn't there at all (chapter 27: don't build what no CQ asks for).
# - **No `Wire ⊑ WireSaw`.** A wire is a part of a saw (chapters 07, 09).

# %% [markdown]
# ## Step 6. Relations and axioms (OWL, Turtle)
#
# Now we write the TBox in Turtle. Each block has a comment naming the chapter behind it.

# %%
TBOX = """
@prefix ex:   <http://example.org/decom#> .
@prefix bfo:  <http://purl.obolibrary.org/obo/> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

<http://example.org/decom> a owl:Ontology ;
    rdfs:label "Nuclear decommissioning cutting ontology (for learning)"@en ;
    owl:versionInfo "0.1" ;
    dcterms:description "Capstone of chapter 28 in the ontology-from-being repo. A made-up example, unrelated to real facilities."@en .

# ===== BFO top-level references (ch. 17) =====
bfo:BFO_0000030 a owl:Class ; rdfs:label "object" .
bfo:BFO_0000029 a owl:Class ; rdfs:label "site" .
bfo:BFO_0000015 a owl:Class ; rdfs:label "process" .
bfo:BFO_0000023 a owl:Class ; rdfs:label "role" .
bfo:BFO_0000027 a owl:Class ; rdfs:label "object aggregate" .
# continuants and occurrents are disjoint; independent continuants (objects) and roles are disjoint (ch. 17, sec. 6)
bfo:BFO_0000030 owl:disjointWith bfo:BFO_0000015 , bfo:BFO_0000023 .
bfo:BFO_0000029 owl:disjointWith bfo:BFO_0000015 .

# ===== Components (ch. 05 genus + differentia, ch. 18 backbone) =====
ex:Component a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ;
    rdfs:label "component"@en ;
    skos:definition "An object making up the facility being decommissioned, which is a target of cutting and demolition."@en .
ex:ReactorVessel a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "reactor pressure vessel"@en ;
    skos:definition "A component that is the pressure-boundary vessel holding the reactor core."@en .
ex:SteamGenerator a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "steam generator"@en ;
    skos:definition "A heat-exchange component that makes secondary-loop steam from primary-loop heat."@en .
ex:Pipe a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "pipe"@en ;
    skos:definition "A tube-shaped component that carries fluid."@en .
ex:ConcreteStructure a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "concrete structure"@en ;
    skos:definition "A component such as a wall, floor or shield made of concrete."@en .
[] a owl:AllDisjointClasses ; owl:members ( ex:ReactorVessel ex:SteamGenerator ex:Pipe ex:ConcreteStructure ) .

# ===== Materials (ch. 09: constitution differs from parthood) =====
ex:Material a owl:Class ; rdfs:subClassOf bfo:BFO_0000027 ; rdfs:label "material"@en ;
    skos:definition "An amount of stuff making up a component or device."@en .
ex:Steel a owl:Class ; rdfs:subClassOf ex:Material ; rdfs:label "steel"@en ;
    skos:definition "A metal material whose main constituent is iron."@en .
ex:StainlessSteel a owl:Class ; rdfs:subClassOf ex:Steel ; rdfs:label "stainless steel"@en ;
    skos:definition "Steel containing chromium, which resists corrosion."@en .
ex:Concrete a owl:Class ; rdfs:subClassOf ex:Material ; rdfs:label "concrete"@en ;
    skos:definition "A material made by hardening cement, aggregate and water."@en .
ex:Steel owl:disjointWith ex:Concrete .

# ===== Facility zones =====
ex:FacilityZone a owl:Class ; rdfs:subClassOf bfo:BFO_0000029 ; rdfs:label "facility zone"@en ;
    skos:definition "A space enclosed by the facility's structures."@en .

# ===== Cutting devices and parts (ch. 18: a device is a kind; "equipment" is a role, so it is left out) =====
ex:CuttingDevice a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "cutting device"@en ;
    skos:definition "An object designed to separate a target into two or more pieces."@en .
ex:WireSaw a owl:Class ; rdfs:subClassOf ex:CuttingDevice ; rdfs:label "wire saw"@en ;
    skos:definition "A cutting device that cuts its target with a moving wire."@en .
ex:PlasmaTorch a owl:Class ; rdfs:subClassOf ex:CuttingDevice ; rdfs:label "plasma torch"@en ;
    skos:definition "A cutting device that cuts metal by melting it with a plasma arc."@en .
ex:WireSaw owl:disjointWith ex:PlasmaTorch .
ex:Wire a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "wire"@en ;
    skos:definition "A high-strength steel wire part mounted on a wire saw."@en .
ex:DiamondBead a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "diamond bead"@en ;
    skos:definition "A bead of diamond grit threaded on a wire to form the cutting surface."@en .

ex:Person a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "person"@en ;
    skos:definition "A human who takes part in work."@en .
ex:Robot a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "remote-controlled robot"@en ;
    skos:definition "A machine that performs work while operated remotely."@en .

# ===== Operations and outputs (ch. 11 events, ch. 19 n-ary relations) =====
ex:CuttingOperation a owl:Class ; rdfs:subClassOf bfo:BFO_0000015 ; rdfs:label "cutting operation"@en ;
    skos:definition "A process that separates a component with a cutting device."@en .
ex:WastePiece a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "waste piece"@en ;
    skos:definition "An object that came into being through a cutting operation."@en .

# ===== Waste status and class (ch. 11, 17, 18: waste is a status, not a kind) =====
ex:WasteStatus a owl:Class ; rdfs:subClassOf bfo:BFO_0000023 ; rdfs:label "waste status"@en ;
    skos:definition "A role by which an object is treated as radioactive waste under a regulatory judgment."@en .
ex:WasteClass a owl:Class ; rdfs:label "waste class"@en ;
    skos:definition "A radioactivity-level category assigned to a waste status."@en .
ex:VLLW a ex:WasteClass ; rdfs:label "very low level"@en .
ex:LLW  a ex:WasteClass ; rdfs:label "low level"@en .
ex:ILW  a ex:WasteClass ; rdfs:label "intermediate level"@en .
ex:VLLW owl:differentFrom ex:LLW , ex:ILW . ex:LLW owl:differentFrom ex:ILW .

# ===== Relations: mereology and location (ch. 09, 24) =====
ex:partOf a owl:ObjectProperty , owl:TransitiveProperty ; owl:inverseOf ex:hasPart ;
    rdfs:label "part of"@en ; skos:definition "The component–integral whole relation (transitive)."@en .
ex:hasPart a owl:ObjectProperty ; rdfs:label "has part"@en .
ex:locatedIn a owl:ObjectProperty ; rdfs:label "located in"@en ;
    owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) ;
    skos:definition "An object is inside a facility zone. If a room is part of a building, what is in the room is also in the building."@en .

# ===== Relations: material and suitability =====
ex:madeOf a owl:ObjectProperty ; rdfs:range ex:Material ; rdfs:label "made of"@en .
ex:suitableFor a owl:ObjectProperty ; rdfs:domain ex:CuttingDevice ; rdfs:range ex:Material ;
    rdfs:label "suitable for"@en ; skos:definition "A cutting device is suitable for cutting a given material."@en .
ex:canCut a owl:ObjectProperty ; rdfs:label "can cut"@en ;
    skos:definition "Derived in the rule layer: a device can cut a component if it is suitable for the component's material."@en .

# ===== Relations: participants in an operation (ch. 11 thematic roles, ch. 17 participation) =====
ex:usesDevice a owl:ObjectProperty , owl:FunctionalProperty ;
    rdfs:domain ex:CuttingOperation ; rdfs:range ex:CuttingDevice ; owl:inverseOf ex:deviceOf ;
    rdfs:label "uses device"@en ; skos:definition "One operation uses one device (functional)."@en .
ex:deviceOf a owl:ObjectProperty .
ex:targets a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:range ex:Component ;
    rdfs:label "targets"@en .
ex:hasAgent a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:label "has agent"@en .
ex:produced a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:range ex:WastePiece ;
    owl:inverseOf ex:producedBy ; rdfs:label "produced"@en .
ex:producedBy a owl:ObjectProperty .
# components a device has cut: device ←usesDevice─ operation ─targets→ component (ch. 24 property chain)
ex:hasCut a owl:ObjectProperty ; owl:propertyChainAxiom ( ex:deviceOf ex:targets ) ;
    rdfs:label "has cut"@en .

# ===== Relations: status =====
ex:bearerOf a owl:ObjectProperty ; rdfs:range ex:WasteStatus ; rdfs:label "bearer of"@en .
ex:wasteClass a owl:ObjectProperty ; rdfs:domain ex:WasteStatus ; rdfs:range ex:WasteClass ;
    rdfs:label "waste class"@en .

# ===== Datatype properties =====
# functional datatype properties: one target has (at one time) one value — the basis of ch. 32's numeric checks (ch. 10, 24)
ex:doseRate a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:decimal ;
    rdfs:label "surface dose rate (mSv/h)"@en ; skos:definition "A representative dose rate at the component's surface. Unit mSv/h."@en .
ex:massKg a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:decimal ;
    rdfs:label "mass (kg)"@en ; skos:definition "The mass of an object. Unit kg."@en .
ex:serialNumber a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:string ;
    rdfs:label "serial number"@en ; skos:definition "The manufacturer's serial number, the identity criterion for a device."@en .

# ===== Defined classes (ch. 05, 15, 23) =====
ex:DiamondWireSaw a owl:Class ; rdfs:label "diamond wire saw"@en ;
    skos:definition "A wire saw that has as a part a wire carrying diamond beads."@en ;
    owl:equivalentClass [ owl:intersectionOf ( ex:WireSaw
        [ a owl:Restriction ; owl:onProperty ex:hasPart ;
          owl:someValuesFrom [ owl:intersectionOf ( ex:Wire
              [ a owl:Restriction ; owl:onProperty ex:hasPart ; owl:someValuesFrom ex:DiamondBead ] ) ] ] ) ] .

ex:ContainmentComponent a owl:Class ; rdfs:label "component in containment"@en ;
    skos:definition "A component located inside the containment building."@en ;
    owl:equivalentClass [ owl:intersectionOf ( ex:Component
        [ a owl:Restriction ; owl:onProperty ex:locatedIn ; owl:hasValue ex:containment ] ) ] .

ex:WasteObject a owl:Class ; rdfs:label "object with waste status"@en ;
    skos:definition "An object that is the bearer of a waste status."@en ;
    owl:equivalentClass [ owl:intersectionOf ( bfo:BFO_0000030
        [ a owl:Restriction ; owl:onProperty ex:bearerOf ; owl:someValuesFrom ex:WasteStatus ] ) ] .

ex:RemoteCuttingRequired a owl:Class ; rdfs:subClassOf ex:CuttingOperation ;
    rdfs:label "operation requiring remote cutting"@en ;
    skos:definition "A cutting operation targeting a component above the dose-rate threshold (classified in the rule layer)."@en .

# the individual the remote-work definition refers to (the containment zone name is used in the data)
ex:containment a ex:FacilityZone ; rdfs:label "containment building"@en .
"""

# %% [markdown]
# Reasons for some design decisions:
#
# - **`usesDevice` as a functional property**: the business identity criterion "one operation = one device" (chapter 11, section 5). Chapter 32's LLM verification uses it to judge contradictions (chapter 24, section 4).
# - **`differentFrom` on the waste class values**: there is no UNA (chapter 14), so the classes must be stated to be different for contradictions to be caught.
# - **`canCut` and `RemoteCuttingRequired` aren't defined in the TBox but derived in a "rule layer"**: the material-suitability join and the numeric threshold are hard to express in OWL-RL (chapter 26, section 5). Chapter 29 fills them in with SPARQL rules.
# - **`WasteObject` as a defined class**: a waste piece needn't be given the type "waste" directly; if it bears a waste status, it is classified automatically.
#
# ### A note on profiles (the limits of OWL 2 RL)
#
# This TBox is valid **OWL 2 DL**, but not all of it lies within **OWL 2 RL** syntax.
# In OWL 2 RL, both sides of `owl:equivalentClass` must be class expressions RL allows, and an existential restriction like `∃hasPart.(…)` can't appear on the **superclass side (the ⊒ direction)**.
# So `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)` falls outside the RL profile.
#
# saw_A still gets classified as a DiamondWireSaw with `owlrl` in chapter 29, because owlrl simply runs **the RL rules that apply** (the direction that lifts an individual meeting the conditions into the class).
# The other direction ("if it's a DiamondWireSaw, there's a wire with diamond beads") isn't inferred by RL rules.
# So this repo **distinguishes "the inference we wanted came out" from "every logical consequence of the ontology was computed"**.
# The recommended setup in practice (chapter 29, section 2 actually cross-checks this):
# - OWL-RL reasoner: fast rule inference over large data
# - OWL-DL reasoner (HermiT etc.): cross-checking consistency and classification
# - profile conformance checks: which axioms fall outside which profile
# - SHACL: validating business constraints

# %% [markdown]
# ## Step 7 (part). Checking the TBox
#
# Before adding data, check the TBox itself.
# 1. Parsing and basic statistics
# 2. **Consistency** with a reasoner (first, because from a contradiction everything follows)
# 3. The key items of chapter 27's linter (missing labels and definitions, is-a cycles)
# 4. Print the inferred class hierarchy

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, OWL
import owlrl
import networkx as nx

DATA = Path("../data"); DATA.mkdir(exist_ok=True)
EX = Namespace("http://example.org/decom#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")

tbox = Graph().parse(data=TBOX, format="turtle")
n_classes = len([c for c in tbox.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and str(c).startswith(str(EX))])
n_obj = len(set(tbox.subjects(RDF.type, OWL.ObjectProperty)))
n_data = len(set(tbox.subjects(RDF.type, OWL.DatatypeProperty)))
print(f"{len(tbox)} triples / {n_classes} domain classes / {n_obj} object properties / {n_data} datatype properties")

reasoned = Graph() + tbox
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(reasoned)
errs = list(reasoned.objects(None, ERR))
print("consistency (by OWL-RL rules):", "✔ no contradiction" if not errs else f"✘ {errs}")

# %%
issues = []
for c in tbox.subjects(RDF.type, OWL.Class):
    if not isinstance(c, URIRef) or not str(c).startswith(str(EX)): continue
    n = str(c).split("#")[-1]
    if (c, RDFS.label, None) not in tbox: issues.append(f"{n}: no label")
    if (c, SKOS.definition, None) not in tbox: issues.append(f"{n}: no definition")
G = nx.DiGraph([(s, o) for s, o in tbox.subject_objects(RDFS.subClassOf) if isinstance(o, URIRef)])
cycles = list(nx.simple_cycles(G))
print("linter:", issues or "all labels and definitions present ✔", "/ cycles:", cycles or "none ✔")

# %% [markdown]
# ### The inferred class hierarchy
#
# From the `subClassOf` after inference, keep only direct superclasses and print a tree (chapter 15, section 9's transitive reduction).
# Check where the reasoner places the defined classes (DiamondWireSaw etc.).

# %%
BFO_LABEL = {str(s): str(o) for s, o in tbox.subject_objects(RDFS.label) if "obolibrary" in str(s)}
def nm(x):
    s = str(x)
    return f"BFO:{BFO_LABEL.get(s, s.split('/')[-1])}" if "obolibrary" in s else s.split("#")[-1]

named = {c for c in reasoned.subjects(RDF.type, OWL.Class)
         if isinstance(c, URIRef) and (str(c).startswith(str(EX)) or "obolibrary" in str(c))}
H = nx.DiGraph()
for c in named:
    for sup in reasoned.objects(c, RDFS.subClassOf):
        if sup in named and sup != c:
            H.add_edge(nm(c), nm(sup))
H.add_nodes_from(nm(c) for c in named)
H = nx.transitive_reduction(H)

def print_tree(node, depth=0):
    print("    " * depth + ("└─ " if depth else "") + node)
    for child in sorted(H.predecessors(node)):
        print_tree(child, depth + 1)

for root in sorted(n for n in H.nodes if H.out_degree(n) == 0):
    print_tree(root)

# %% [markdown]
# The defined class `DiamondWireSaw` settled **under WireSaw** even though we never wrote a subClassOf (WireSaw is in its defining intersection).
# `ContainmentComponent` went under Component too. This is chapter 15's "classification", done by a standard reasoner.
#
# `WasteClass`, on the other hand, stays at the top, not aligned under BFO. A class is a "category of values", and BFO has no natural place for it (BFO doesn't cover abstract objects, chapter 17, section 7). In practice such things are sometimes aligned as information entities (IAO). That's left as an exercise.

# %%
tbox.serialize(DATA / "28_decom_tbox.ttl", format="turtle")
print("saved:", DATA / "28_decom_tbox.ttl", "→ read in chapter 29.")

# %% [markdown]
# ## Summary: Parts I–III in this TBox
#
# | Design decision | Basis |
# |---|---|
# | BFO IRIs referenced; object/process/role disjoint | ch. 17 upper ontology |
# | devices are kinds; no "equipment" | ch. 18 OntoClean rigidity |
# | waste split into piece (object) and status (role) | ch. 03 substance/accident, ch. 11 roles, ch. 18 |
# | the cutting operation as an individual | ch. 11 event semantics, ch. 19 n-ary relations |
# | transitive partOf, locatedIn chain, separate madeOf | ch. 09 mereology, ch. 24 |
# | DiamondWireSaw defined by genus + differentia | ch. 05, 15, 23 |
# | functional usesDevice, differentFrom on classes | ch. 10 identity, ch. 14 UNA, ch. 24 |
# | numeric and join rules in a rule layer outside the TBox | ch. 26 division of labor |
# | a label and definition for everything | ch. 02 explicitness, ch. 27 documentation |
#
# ## Questions to think about
#
# 1. Can a "remote-controlled robot" (Robot) be an agent (hasAgent)? Does a robot have intentions? What would need to change to fit chapter 11's definition of an agent?
# 2. If a CQ appears that needs `Equipment` in this TBox (e.g. "equipment rental status"), how should it be added without violating OntoClean?
#
# ## Exercises
#
# **Exercise 28-1.** Add `ex:AbrasiveWaterJet` as a cutting technology. Include a label, a definition and disjointness declarations, and rerun the consistency check.
#
# **Exercise 28-2.** Propose two ways to align `WasteClass` with BFO: (a) treating it as an information entity, (b) treating it as kinds of role (subclasses of WasteStatus: VLLWStatus etc.). For each, write how the CQ4 query changes.
#
# **Exercise 28-3.** Add an operation ordering (`ex:precedes`, transitive and irreflexive) to the TBox and write a CQ7 that uses it.

# %%
# Space for exercises 28-1 to 28-3
