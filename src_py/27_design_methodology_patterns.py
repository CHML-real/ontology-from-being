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
# # 27. Ontology design methodology and patterns
#
# **Learning goals**
# - Explain the stages of ontology development (scope → competency questions → reuse → glossary → taxonomy → relations and axioms → instances → validation).
# - Write good **competency questions** and know how to turn them into tests.
# - Know the conventions for naming, documentation and modularization.
# - Organize the solutions that kept recurring in Parts I–III as **design patterns** (n-ary relation, part–whole, role, type–token, measurement, time indexing, provenance), and write functions that generate the patterns as triples.
# - Build a simple **ontology linter** that finds common **anti-patterns** automatically.
#
# ---
#
# ## Introduction
#
# So far we've learned philosophical distinctions (Part I), logic and reasoning (Part II) and standard tools (Part III).
# But sit down in front of an empty file and the question remains: "where do I start?"
# This chapter answers that. The capstone in chapters 28–29 follows this chapter's procedure step by step.

# %% [markdown]
# ## 1. The development procedure
#
# Well-known methodologies include METHONTOLOGY (Fernández-López et al., 1997), NeOn (Suárez-Figueroa et al., 2012) and, widely used as an introduction, Noy & McGuinness's "Ontology Development 101" (2001).
# The details differ, but the core stages are similar. Here they are, linked to this repo's chapters.
#
# | Stage | What to do | Output | Related chapters |
# |---|---|---|---|
# | 1. Scope | what the ontology is for, what is out of scope | scope document | 02 |
# | 2. Competency questions | the questions it must be able to answer | CQ list (= requirements = tests) | this chapter |
# | 3. Reuse | upper ontologies, existing standard vocabularies | reuse list | 17, this chapter |
# | 4. Glossary | collect domain terms, define them, align to BFO | glossary table | 05, 17 |
# | 5. Taxonomy | is-a hierarchy, disjointness | class hierarchy | 05, 07, 18 |
# | 6. Relations and axioms | properties, domains/ranges, characteristics, defined classes | OWL file | 09, 22–24 |
# | 7. Instances | real or test data | ABox | 19 |
# | 8. Validation | reasoner consistency, CQ tests, SHACL, OntoClean | test results | 16, 18, 25–26 |
#
# These stages **repeat rather than finishing in one pass**. When a CQ test fails, fix the axioms; when a new requirement appears, add CQs. The same rhythm as test-driven development (TDD) in software.

# %% [markdown]
# ## 2. Competency questions
#
# Proposed by Grüninger and Fox (1995). First write, in natural language, **"the questions this ontology must be able to answer"**.
# CQs play three roles.
# 1. **Scope**: concepts that appear in no CQ are not built yet. (Prevents over-engineering.)
# 2. **Requirements**: each CQ reveals the classes and properties it needs.
# 3. **Tests**: translate each CQ into SPARQL with its expected answer and you have an automatic test.
#
# **What makes a good CQ**
# - Specific: "Equipment information?" (✘) → "Which cutting devices are inside the containment building?" (✔)
# - A clear answer shape: a list, yes/no, or a number
# - Deliberately include CQs that need inference: if there are only lookups, a DB is enough, not an ontology
# - Collect them separately per user (field staff, regulators, analysts)
#
# ### Practice 1: pulling vocabulary out of CQs
#
# Nouns in CQs become candidate classes; verbs and relational phrases become candidate properties. A very simple extractor gives a feel for it.

# %%
import re
from collections import Counter

CQS = [
    "Which components are inside the containment building?",
    "Which cutting devices can cut component X?",
    "Which cutting operations require remote cutting?",
    "What is the total mass of waste pieces produced, by waste class?",
    "Which diamond wire saw cut which component?",
    "Was any cutting operation performed with a cutting device whose inspection had expired?",
]
CANDIDATE_TERMS = ["containment building", "component", "cutting device", "cutting operation", "waste class",
                   "waste piece", "diamond wire saw", "inspection", "mass", "remote cutting"]
RELATION_CUES = {"inside": "locatedIn", "can cut": "canCut", "produced": "produced",
                 "cut which": "hasCut / targets", "performed with": "usesDevice", "require": "(rule: dose threshold)"}

term_count = Counter(t for cq in CQS for t in CANDIDATE_TERMS if t in cq.lower())
rel_found = {cue: prop for cue, prop in RELATION_CUES.items() if any(cue in cq.lower() for cq in CQS)}
print("candidate classes (occurrences):", dict(term_count.most_common()))
print("candidate properties:", rel_found)

# %% [markdown]
# In practice a person has to refine this (chapter 31 tries giving this drafting work to an LLM).
# Still, starting from CQs means you build "only as much as needed", and you can say **why** each concept exists.

# %% [markdown]
# ## 3. Standard vocabularies to reuse
#
# Don't reinvent the wheel. Commonly used standard vocabularies:
#
# | Vocabulary | Use | Relation to this repo |
# |---|---|---|
# | **BFO** | top-level categories | ch. 17; ch. 28 uses its IRIs directly |
# | **RO** (OBO Relation Ontology) | standard relations such as part_of, participates_in | ch. 17 relation table |
# | **IAO** | information entities (documents, data) | ch. 11, 17 generically dependent continuants |
# | **QUDT / OM** | physical quantities and units | ch. 03 measurement pattern |
# | **PROV-O** | provenance, generating activities, agents | ch. 19, 21 provenance records |
# | **SKOS** | thesauri, terminologies | ch. 02, 22 |
# | **Dublin Core (dcterms)** | title, creator, date, license | documentation |
# | **schema.org** | general web content | for search engines |
# | **IOF Core** | industry and manufacturing (BFO-based) | when extending to industrial domains |
#
# There are two ways to reuse: import the whole thing with `owl:imports`, or reference only the items you need by IRI (the MIREOT principle: bring in the minimum of external items). Chapter 28 does the latter.

# %% [markdown]
# ## 4. Naming and documentation
#
# **Naming conventions**
# - Classes: singular, CamelCase starting with a capital — `WireSaw`, `CuttingOperation` (plural `WireSaws` ✘)
# - Properties: camelCase starting lowercase, verb phrases — `hasPart`, `locatedIn`, `usesDevice`
# - Pair up inverses — `hasPart` / `partOf`
# - Put units in datatype property names, or use the measurement pattern — `massKg`, or a measurement individual
# - Some use meaningless IDs in IRIs (`OBI_0000070`): the IRI survives even if the name changes. Then `rdfs:label` is essential
#
# **Documentation conventions**: for every class and property
# - `rdfs:label` (with language tags)
# - `skos:definition` or `rdfs:comment` — **a definition sentence in genus + differentia form** (chapter 05)
# - where useful, `skos:example`, `rdfs:seeAlso`, `dcterms:source`

# %% [markdown]
# ## 5. Design patterns (Ontology Design Patterns)
#
# Ontology design patterns (ODPs) are proven solutions to recurring modeling problems (ontologydesignpatterns.org).
# We organize solutions met repeatedly in Parts I–III as patterns, and write **functions that produce each pattern as triples**. Turning patterns into functions keeps modeling consistent.

# %%
from rdflib import Graph, Namespace, Literal, BNode
from rdflib.namespace import RDF, RDFS, XSD, OWL

EX = Namespace("http://example.org/decom#")

def pattern_nary_event(g, event, event_type, **roles):
    """[n-ary relation / event pattern] (ch. 11, 19) make the event an individual and link participants with role properties."""
    g.add((EX[event], RDF.type, EX[event_type]))
    for role, value in roles.items():
        g.add((EX[event], EX[role], EX[value] if isinstance(value, str) and not value.startswith('"') else Literal(value)))

def pattern_part_whole(g, part, whole):
    """[part–whole pattern] (ch. 09, 24) assert only direct parts; leave transitive partOf to inference."""
    g.add((EX[part], EX.directPartOf, EX[whole]))

def pattern_role(g, bearer, role_type, role_id, start=None, basis=None):
    """[role pattern] (ch. 11, 17, 18) a role is an individual borne by the bearer, not a subclass."""
    g.add((EX[bearer], EX.bearerOf, EX[role_id]))
    g.add((EX[role_id], RDF.type, EX[role_type]))
    if start: g.add((EX[role_id], EX.since, Literal(start, datatype=XSD.date)))
    if basis: g.add((EX[role_id], EX.basedOn, EX[basis]))

def pattern_measurement(g, meas_id, bearer, quantity, value, unit, at=None, method=None):
    """[measurement pattern] (ch. 03) make the measurement an individual to attach context (time, method, unit) to the value."""
    g.add((EX[meas_id], RDF.type, EX.Measurement))
    g.add((EX[meas_id], EX.ofBearer, EX[bearer]))
    g.add((EX[meas_id], EX.quantityKind, EX[quantity]))
    g.add((EX[meas_id], EX.numericValue, Literal(value, datatype=XSD.decimal)))
    g.add((EX[meas_id], EX.unit, EX[unit]))
    if at: g.add((EX[meas_id], EX.measuredAt, Literal(at, datatype=XSD.dateTime)))
    if method: g.add((EX[meas_id], EX.method, Literal(method, lang="en")))

def pattern_type_token(g, model, item, **model_props):
    """[type–token pattern] (ch. 07) keep the equipment model (type) and the individual unit (token) as separate individuals, linked."""
    g.add((EX[model], RDF.type, EX.EquipmentModel))
    for p, v in model_props.items(): g.add((EX[model], EX[p], Literal(v)))
    g.add((EX[item], EX.instanceOfModel, EX[model]))

def pattern_time_indexed(g, rel_id, subject, prop, obj, start, end=None):
    """[time-indexed relation pattern] (ch. 10) make a relation that changes over time an individual with a validity period."""
    g.add((EX[rel_id], RDF.type, EX.TimeIndexedSituation))
    g.add((EX[rel_id], EX.subject, EX[subject]))
    g.add((EX[rel_id], EX.relation, EX[prop]))
    g.add((EX[rel_id], EX.object, EX[obj]))
    g.add((EX[rel_id], EX.validFrom, Literal(start, datatype=XSD.date)))
    if end: g.add((EX[rel_id], EX.validUntil, Literal(end, datatype=XSD.date)))

def pattern_provenance(g, fact_graph_id, source_doc, activity, agent):
    """[provenance pattern] (ch. 19, 21, simplified PROV-O) record which document, activity and agent a batch of facts came from."""
    g.add((EX[fact_graph_id], EX.wasDerivedFrom, EX[source_doc]))
    g.add((EX[fact_graph_id], EX.wasGeneratedBy, EX[activity]))
    g.add((EX[activity], EX.wasAssociatedWith, EX[agent]))

g = Graph(); g.bind("ex", EX)
pattern_nary_event(g, "op1", "CuttingOperation", hasAgent="kim", usesDevice="saw1", targets="wall3")
pattern_part_whole(g, "wire1", "saw1")
pattern_role(g, "pipe7", "WasteStatus", "pipe7_waste_role", start="2026-12-05", basis="judgement_doc_331")
pattern_measurement(g, "m1", "pipe7", "SurfaceDoseRate", "0.8", "mSv_per_h", at="2026-12-04T10:00:00", method="portable dosimeter")
pattern_type_token(g, "DWS3000", "saw1", manufacturer="Company A", discontinued="false")
pattern_time_indexed(g, "loc_saw1_1", "saw1", "locatedIn", "roomA", "2026-11-01", "2026-12-09")
pattern_time_indexed(g, "loc_saw1_2", "saw1", "locatedIn", "auxBldg", "2026-12-10")
pattern_provenance(g, "batch_2026_12_04", "field_report_17", "data_entry_77", "lee")
print(g.serialize(format="turtle"))

# %% [markdown]
# When to use each pattern:
#
# | Pattern | Problem | Solution | Cost |
# |---|---|---|---|
# | n-ary relation / event | a relation among 3+ things, or information attached to a relation | make the relation an individual | more nodes, queries one level deeper |
# | part–whole | bills of materials, spatial containment | directPartOf + transitive partOf | needs inference |
# | role | status or use changes | role individual + bearerOf | harder to ask directly by class |
# | measurement | value with time, method, uncertainty, unit | measurement individual | simple lookups get more complex |
# | type–token | confusing model attributes with unit attributes | model individual + instanceOfModel | two levels to manage |
# | time indexing | relations that change over time | situation individuals with periods | "current value" queries need a date condition |
# | provenance | who said it, where | named graphs + PROV | management cost |
#
# Use patterns everywhere and the model gets heavy. **Use a pattern only when a CQ demands it.** If no CQ asks for "saw1's location history", the single line `saw1 locatedIn roomA` is enough.

# %% [markdown]
# ## 6. Anti-patterns and an ontology linter
#
# Let's collect the mistakes met in Parts I–III into an automatic checker. Real tools (OOPS! etc.) check dozens of pitfalls; here we focus on the ones this repo covered.
#
# | Anti-pattern | Ch. | How to check |
# |---|---|---|
# | plural class name / starts lowercase | this ch. | naming rules |
# | no label or definition | this ch. | rdfs:label, skos:definition present |
# | is-a cycle | 05 | graph cycle detection |
# | a role/status-named class over a kind of object / an object under a role | 18 | name hints + hierarchy |
# | a part as a subclass | 07, 09 | name contains Part, Component etc. but linked with subClassOf |
# | an individual treated as a class (both class and instance, intent unmarked) | 07 | appears in both type and subClassOf |
# | several domains | 22 | two or more domains on one property |
# | inverse missing | 24 | a hasX with no inverseOf |

# %%
import networkx as nx
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")

sample_ontology = """
@prefix ex: <http://example.org/decom#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .

ex:Equipment a owl:Class ; rdfs:label "equipment"@en ; skos:definition "a role played by an object used in work"@en .
ex:WireSaw a owl:Class ; rdfs:subClassOf ex:Equipment ; rdfs:label "wire saw"@en .
ex:wireSaws a owl:Class ; rdfs:subClassOf ex:WireSaw .
ex:WirePart a owl:Class ; rdfs:subClassOf ex:WireSaw ; rdfs:label "wire part"@en .
ex:WasteRole a owl:Class ; rdfs:label "waste role"@en .
ex:SteelPipe a owl:Class ; rdfs:subClassOf ex:WasteRole ; rdfs:label "steel pipe"@en .
ex:A a owl:Class ; rdfs:subClassOf ex:B . ex:B a owl:Class ; rdfs:subClassOf ex:A .
ex:DWS3000 a owl:Class ; rdfs:subClassOf ex:WireSaw ; a ex:EquipmentModel .
ex:hasAgent a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation , ex:Inspection .
ex:hasPart a owl:ObjectProperty ; rdfs:label "has part"@en .
"""
onto = Graph().parse(data=sample_ontology, format="turtle")

def lint(g):
    issues = []
    classes = set(g.subjects(RDF.type, OWL.Class))
    name = lambda x: str(x).split("#")[-1]
    for c in sorted(classes):
        n = name(c)
        if not n[0].isupper(): issues.append(("naming", n, "class names should be CamelCase starting with a capital"))
        if n.endswith("s") and not n.endswith("ss"): issues.append(("naming", n, "class names should be singular (looks plural)"))
        if (c, RDFS.label, None) not in g: issues.append(("docs", n, "no rdfs:label"))
        if (c, SKOS.definition, None) not in g and (c, RDFS.comment, None) not in g:
            issues.append(("docs", n, "no definition (skos:definition / rdfs:comment)"))
        if any(k in n for k in ["Part", "Component"]) and (c, RDFS.subClassOf, None) in g:
            parent = name(g.value(c, RDFS.subClassOf))
            if parent not in ("Component", "Part", "PhysicalObject"):
                issues.append(("part/is-a", n, f"is this a part of '{parent}' modeled as a subclass? consider partOf"))
        if (c, RDF.type, None) in g and any(t != OWL.Class for t in g.objects(c, RDF.type)):
            issues.append(("levels", n, "a class that is also an instance of another class (check punning is intended, ch. 07)"))
    for c in classes:
        for parent in g.objects(c, RDFS.subClassOf):
            pn = name(parent)
            if any(k in pn for k in ["Role", "Status", "Equipment"]) and not any(k in name(c) for k in ["Role", "Status", "Equipment"]):
                issues.append(("rigidity (ch.18)", name(c), f"kind class under '{pn}', which looks like a role/status → consider the role pattern"))
    G = nx.DiGraph([(s, o) for s, o in g.subject_objects(RDFS.subClassOf)])
    for cyc in nx.simple_cycles(G):
        issues.append(("cycle (ch.05)", " → ".join(name(x) for x in cyc), "is-a cycle: the same concept, or a direction error"))
    for p in set(g.subjects(RDF.type, OWL.ObjectProperty)):
        doms = list(g.objects(p, RDFS.domain))
        if len(doms) > 1:
            issues.append(("domain (ch.22)", name(p), f"{len(doms)} domains = intersection. Use a common superclass"))
        if name(p).startswith("has") and (p, OWL.inverseOf, None) not in g and (None, OWL.inverseOf, p) not in g:
            issues.append(("inverse (ch.24)", name(p), "no inverse declared"))
    return issues

for kind, target, msg in sorted(lint(onto)):
    print(f"[{kind:16s}] {target:20s} {msg}")

# %% [markdown]
# A small ontology produced more than ten issues. This linter is a **heuristic** relying on name hints, so it has false positives (e.g. treating Equipment as a role follows chapter 18's discussion).
# Still, run it before a review meeting and it quickly narrows down the points people need to discuss.

# %% [markdown]
# ## 7. Modularization and versioning
#
# As an ontology grows, it needs splitting.
# - Separate files for the **upper module** (BFO alignment), the **domain core** (equipment, components, operations), **application modules** (rules for a particular site), and **data** (ABox)
# - Link them with `owl:imports`
# - Mark versions with `owl:versionIRI` and `owl:versionInfo`, separate from the ontology IRI
# - **Keep TBox and ABox in different files**: schemas change slowly, data changes quickly (chapter 14)
# - **Keep originals and inference results in different files**: chapter 24, section 7
# - Under Git, Turtle gives readable diffs (the same reason this repo keeps `.py` files alongside the notebooks)

# %% [markdown]
# ## Key points
#
# 1. Procedure: scope → **competency questions** → reuse → glossary and alignment → taxonomy → relations and axioms → instances → validation. Iterate.
# 2. **CQs = scope + requirements + tests.** Specific, with a clear answer shape, including questions that need inference.
# 3. Reuse standard vocabularies (BFO, RO, IAO, QUDT, PROV-O, SKOS, dcterms).
# 4. Naming: classes in singular CamelCase, properties as camelCase verb phrases. A label and a **genus + differentia definition** for everything.
# 5. **Design patterns**: n-ary event, part–whole, role, measurement, type–token, time indexing, provenance. Use only when a CQ demands it.
# 6. Filter anti-patterns early with a **linter**, and focus on the points that need human judgment.
#
# ## Questions to think about
#
# 1. How would competency questions differ if collected from field workers, radiation safety officers and regulatory reviewers? What if their requirements conflict?
# 2. The more patterns you use, the more accurate but heavier the model gets. What criteria decide how far is appropriate?
#
# ## Exercises
#
# **Exercise 27-1.** Write 6 CQs for a domain you care about (e.g. exam questions, chemistry experiments, characters in a novel) and mark which ones need inference.
#
# **Exercise 27-2.** Add two checks to `lint`: (a) warn if a property name starts with a capital, (b) warn if a class has no parent and isn't aligned to any BFO class.
#
# **Exercise 27-3.** Write a SPARQL query that finds "saw1's location as of 2026-12-05" from the location history built with `pattern_time_indexed`.

# %%
# Space for exercises 27-1 to 27-3
