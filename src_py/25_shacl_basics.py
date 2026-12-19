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
# # 25. SHACL basics — checking that data follows the rules
#
# **Learning goals**
# - Explain the difference in roles between OWL (reasoning about the world) and SHACL (validating data).
# - Understand the structure of a **shapes graph** and a **data graph**, **target declarations**, and **node shapes vs. property shapes**.
# - Write cardinality, datatype, class, value range, string pattern, value list and language constraints.
# - Read a validation report and make use of severities and messages.
# - Build logical combinations and closed shapes with sh:or, sh:not and sh:closed.
#
# ---
#
# ## Introduction
#
# Chapters 23–24 showed several times that OWL is weak at validating data.
# - An operation recorded with two tools → not a contradiction, but "the two tools are the same" (chapter 23, section 8)
# - A saw with no wire information → "there's a wire somewhere" (chapter 23, section 8)
# - A waste class not on the list → "probably another name for one on the list" (chapter 23, section 9)
# - A coffee break with usesTool → "the coffee break is an operation" (chapter 22, section 5)
#
# All because of the open-world assumption and the absence of UNA. OWL makes **claims about the world**, so it doesn't raise errors when data is incomplete.
#
# But a business needs **recording norms** such as "a work record **must** name exactly one tool" and "the class **must** be one of these".
# That's what W3C standardized in 2017 as **SHACL (Shapes Constraint Language)**.
#
# Restating chapter 14's summary: **inference under OWA (OWL), validation under CWA (SHACL).**

# %% [markdown]
# ## 1. The structure of SHACL
#
# SHACL deals with two graphs.
# - **Data graph**: the data to validate
# - **Shapes graph**: definitions of the "shapes" the data must follow. Also written in RDF.
#
# There are two kinds of shape.
# - **Node shape (sh:NodeShape)**: "nodes like this must have this shape"
# - **Property shape (sh:PropertyShape)**: "this property of the node must have values like this" (usually written inside a node shape as `sh:property [...]`)
#
# **Which nodes a shape applies to** is set by its target declaration.
#
# | Target | Applies to |
# |---|---|
# | `sh:targetClass ex:C` | instances of C (rdf:type C, including subclasses) |
# | `sh:targetNode ex:a` | the specific node a |
# | `sh:targetSubjectsOf ex:p` | every node that is a subject of p |
# | `sh:targetObjectsOf ex:p` | every node that is an object of p |

# %%
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF
from pyshacl import validate

EX = Namespace("http://example.org/decom#")
SH = Namespace("http://www.w3.org/ns/shacl#")
PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
"""

def run(data_ttl, shapes_ttl, inference="none", ont_ttl=None, show=True):
    data = Graph().parse(data=PREFIXES + data_ttl, format="turtle")
    shapes = Graph().parse(data=PREFIXES + shapes_ttl, format="turtle")
    ont = Graph().parse(data=PREFIXES + ont_ttl, format="turtle") if ont_ttl else None
    conforms, report, _ = validate(data, shacl_graph=shapes, ont_graph=ont, inference=inference)
    rows = []
    nm = report.namespace_manager
    for r in report.subjects(RDF.type, SH.ValidationResult):
        v = lambda p: report.value(r, p)
        short = lambda x: x.n3(nm).replace("<http://example.org/decom#", "ex:").rstrip(">") if x is not None else ""
        val = v(SH.value)
        val_s = "" if val is None else (short(val) if isinstance(val, URIRef) else str(val))
        rows.append((str(v(SH.resultSeverity)).split("#")[-1], short(v(SH.focusNode)), short(v(SH.resultPath)),
                     val_s, str(v(SH.resultMessage) or "")))
    if show:
        print("conforms:", conforms)
        for sev, focus, path, val, msg in sorted(rows, key=lambda r: (r[1], r[2])):
            print(f"  [{sev:9s}] {focus:12s} {path:16s} value={val[:20]:20s} {msg}")
    return conforms, rows

# %% [markdown]
# ## 2. A first shape: cardinality and datatype
#
# "Every cutting operation has **exactly one** tool and **at least one** cut area, and the area is **a decimal greater than 0**."

# %%
shapes = """
ex:CuttingOperationShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:usesTool ;
        sh:minCount 1 ; sh:maxCount 1 ;
        sh:message "A cutting operation must record exactly one tool." ;
    ] ;
    sh:property [
        sh:path ex:cutAreaM2 ;
        sh:minCount 1 ;
        sh:datatype xsd:decimal ;
        sh:minExclusive 0 ;
        sh:message "The cut area (m²) must be recorded as a decimal greater than 0." ;
    ] .
"""
data = """
ex:op1 a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:cutAreaM2 "1.8"^^xsd:decimal .
ex:op2 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A ; ex:cutAreaM2 "-3"^^xsd:decimal .
ex:op3 a ex:CuttingOperation ; ex:cutAreaM2 "2.5" .
"""
run(data, shapes);

# %% [markdown]
# **Reading the result.**
# - **op2**: two tools → violates `maxCount 1`. In chapter 23, OWL inferred "saw1 = saw_A" in the same situation. SHACL behaves **as if under UNA** and counts "two values".
# - **op2**: negative area → violates `minExclusive 0`.
# - **op3**: no tool → violates `minCount 1`. OWL would say "there's one somewhere". SHACL treats it **like a closed world**: "missing, so a violation".
# - **op3**: area is a plain string ("2.5", no datatype) → violates `datatype`.
#
# Where the same message appears twice, two constraints inside one property shape (e.g. datatype and value range) were both violated and reported separately. To give each constraint its own message, split the property shape.
#
# The core of this chapter is that the same requirement behaves this differently in OWL and in SHACL.

# %% [markdown]
# ## 3. Commonly used constraints
#
# | Category | Constraint | Meaning |
# |---|---|---|
# | cardinality | `sh:minCount`, `sh:maxCount` | number of values |
# | kind of value | `sh:datatype` | literal datatype |
# | | `sh:class` | the value is an instance of this class |
# | | `sh:nodeKind` | `sh:IRI`, `sh:Literal`, `sh:BlankNode` etc. |
# | value range | `sh:minInclusive`, `sh:maxInclusive`, `sh:minExclusive`, `sh:maxExclusive` | numeric/date ranges |
# | strings | `sh:pattern`, `sh:minLength`, `sh:maxLength` | regular expression, length |
# | | `sh:languageIn`, `sh:uniqueLang` | language tags |
# | value lists | `sh:in ( ... )` | one of this list |
# | | `sh:hasValue` | must include this value |
# | qualified cardinality | `sh:qualifiedValueShape` + `sh:qualifiedMinCount` | "at least n values of this shape" |
# | property comparison | `sh:equals`, `sh:disjoint`, `sh:lessThan` | compare two properties' values |
# | meta | `sh:severity`, `sh:message`, `sh:deactivated` | severity, message, switch off |

# %% [markdown]
# ## 4. Practice: validating equipment records
#
# Let's use several constraints at once.
# - Serial number: format `DWS-4-digit-year-4-digit-number`, exactly one
# - Label: at least one, and at most one per language
# - Parts: at least one wire (qualified cardinality)
# - Location: must be a FacilityZone
# - Inspection deadline: date format

# %%
equip_shapes = """
ex:WireSawShape a sh:NodeShape ;
    sh:targetClass ex:WireSaw ;
    sh:property [
        sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ;
        sh:pattern "^DWS-[0-9]{4}-[0-9]{4}$" ;
        sh:message "There must be exactly one serial number, in the format DWS-YYYY-NNNN." ;
    ] ;
    sh:property [
        sh:path rdfs:label ; sh:minCount 1 ; sh:uniqueLang true ;
        sh:message "A label is required, and there can't be two in the same language." ;
    ] ;
    sh:property [
        sh:path ex:hasPart ;
        sh:qualifiedValueShape [ sh:class ex:Wire ] ; sh:qualifiedMinCount 1 ;
        sh:message "A wire saw must have at least one wire as a part." ;
    ] ;
    sh:property [
        sh:path ex:locatedIn ; sh:maxCount 1 ; sh:class ex:FacilityZone ; sh:nodeKind sh:IRI ;
        sh:message "The location must be a single facility zone (IRI)." ;
    ] ;
    sh:property [
        sh:path ex:inspectionValidUntil ; sh:datatype xsd:date ;
        sh:severity sh:Warning ;
        sh:message "The inspection deadline should be in xsd:date format." ;
    ] .
"""
equip_data = """
ex:roomA a ex:FacilityZone .
ex:saw1 a ex:WireSaw ; ex:serialNumber "DWS-2021-0007" ; rdfs:label "Wire saw 1"@en , "Scie à fil 1"@fr ;
    ex:hasPart ex:wire1 ; ex:locatedIn ex:roomA ; ex:inspectionValidUntil "2026-12-31"^^xsd:date .
ex:wire1 a ex:Wire .

ex:saw2 a ex:WireSaw ; ex:serialNumber "DWS20220013" ; rdfs:label "Saw 2"@en , "Unit #2"@en ;
    ex:hasPart ex:pulley2 ; ex:locatedIn "steam generator room" ; ex:inspectionValidUntil "2026/11/30" .
ex:pulley2 a ex:Pulley .
"""
run(equip_data, equip_shapes);

# %% [markdown]
# saw2's record revealed five problems at once.
# - wrong serial number format (no hyphens)
# - two English labels (uniqueLang)
# - no wire (only a pulley)
# - the location is a string, not an IRI → not linked data (chapter 19: it should point to an object, not a value)
# - inspection deadline format → a **Warning**. Splitting severities separates what must be fixed from what is recommended.

# %% [markdown]
# ## 5. Value lists and closed lists — sh:in
#
# In chapter 23, section 9, OWL's `oneOf` couldn't block a value not on the list (it might be another name). SHACL's `sh:in` does.

# %%
waste_shapes = """
ex:WasteDrumShape a sh:NodeShape ;
    sh:targetClass ex:WasteDrum ;
    sh:property [
        sh:path ex:wasteClass ; sh:minCount 1 ; sh:maxCount 1 ;
        sh:in ( ex:VLLW ex:LLW ex:ILW ex:HLW ) ;
        sh:message "The waste class must be one of VLLW / LLW / ILW / HLW." ;
    ] ;
    sh:property [
        sh:path ex:massKg ; sh:minCount 1 ; sh:datatype xsd:decimal ;
        sh:minExclusive 0 ; sh:maxInclusive 1000 ;
        sh:message "Drum mass must be a decimal above 0 and at most 1000 kg." ;
    ] .
"""
waste_data = """
ex:drum1 a ex:WasteDrum ; ex:wasteClass ex:LLW ; ex:massKg "320.5"^^xsd:decimal .
ex:drum2 a ex:WasteDrum ; ex:wasteClass ex:MediumLevel ; ex:massKg "1250.0"^^xsd:decimal .
ex:drum3 a ex:WasteDrum ; ex:massKg "88.0"^^xsd:decimal .
"""
run(waste_data, waste_shapes);

# %% [markdown]
# ## 6. Logical combinations: sh:or, sh:not, sh:and, sh:xone
#
# Conditions can be combined, as in "an operation's agent must be **a person or a robot**" and "the target must **not be equipment**".

# %%
logic_shapes = """
ex:OpLogicShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:hasAgent ; sh:minCount 1 ;
        sh:or ( [ sh:class ex:Person ] [ sh:class ex:Robot ] ) ;
        sh:message "The agent must be a person or a robot." ;
    ] ;
    sh:property [
        sh:path ex:targets ;
        sh:not [ sh:class ex:Equipment ] ;
        sh:message "Equipment can't be a cutting target (dismantling equipment is a separate kind of job)." ;
    ] .
"""
logic_data = """
ex:kim a ex:Person . ex:robot1 a ex:Robot . ex:dog1 a ex:Animal . ex:saw1 a ex:Equipment . ex:pipe7 a ex:Pipe .
ex:op1 a ex:CuttingOperation ; ex:hasAgent ex:kim ;    ex:targets ex:pipe7 .
ex:op2 a ex:CuttingOperation ; ex:hasAgent ex:robot1 ; ex:targets ex:saw1 .
ex:op3 a ex:CuttingOperation ; ex:hasAgent ex:dog1 ;   ex:targets ex:pipe7 .
"""
run(logic_data, logic_shapes);

# %% [markdown]
# ## 7. Closed shapes — sh:closed
#
# In open-world RDF you can add any property you like. But some data should have **only specified properties** (e.g. a form submitted to an external agency).
# `sh:closed true` means "no properties other than those listed here are allowed".

# %%
closed_shapes = """
ex:SubmissionShape a sh:NodeShape ;
    sh:targetClass ex:WasteSubmission ;
    sh:closed true ;
    sh:ignoredProperties ( rdf:type ) ;
    sh:property [ sh:path ex:drum ; sh:minCount 1 ] ;
    sh:property [ sh:path ex:submittedAt ; sh:minCount 1 ; sh:datatype xsd:date ] .
"""
closed_data = """
ex:sub1 a ex:WasteSubmission ; ex:drum ex:drum1 ; ex:submittedAt "2026-12-15"^^xsd:date .
ex:sub2 a ex:WasteSubmission ; ex:drum ex:drum2 ; ex:submittedAt "2026-12-15"^^xsd:date ; ex:internalNote "price still under negotiation" .
"""
run(closed_data, closed_shapes);

# %% [markdown]
# sub2 contains an internal note, so it's a violation. A practical use: keeping internal information from leaking into data submitted externally.
# `sh:closed` is the exact opposite attitude to the open-world assumption. It shows that **the same RDF data can be treated as an open world or a closed world depending on the purpose**.

# %% [markdown]
# ## 8. The structure of a validation report
#
# Validation results are an RDF graph too, so other tools can store, query and visualize them. Each result holds:
#
# | Property | Meaning |
# |---|---|
# | `sh:focusNode` | the node that violated |
# | `sh:resultPath` | the property path at issue |
# | `sh:value` | the offending value (when there is one) |
# | `sh:sourceConstraintComponent` | the kind of constraint violated (e.g. `sh:MinCountConstraintComponent`) |
# | `sh:sourceShape` | the shape violated |
# | `sh:resultSeverity` | `sh:Violation`, `sh:Warning`, `sh:Info` |
# | `sh:resultMessage` | a human-readable message |
#
# Aggregating reports with SPARQL gives data-quality indicators like "the rules broken most often" and "the equipment with the most problems".

# %%
_, rows = run(equip_data + waste_data, equip_shapes + waste_shapes, show=False)
from collections import Counter
print("violations per node:", dict(Counter(r[1] for r in rows)))
print("by severity:", dict(Counter(r[0] for r in rows)))

# %% [markdown]
# ## Key points
#
# 1. **SHACL = data validation**, OWL = reasoning about the world. SHACL counts data **as if in a closed world, as if under UNA**.
# 2. Structure: **shapes graph** (rules) + **data graph**. Node shapes + property shapes, **target declarations** (targetClass etc.).
# 3. Core constraints: minCount/maxCount, datatype, class, nodeKind, value ranges, pattern, languageIn/uniqueLang, **in**, qualifiedValueShape.
# 4. Situations that became sameAs or "there's one somewhere" in OWL show up as **violations** in SHACL.
# 5. Combine with sh:or/not/and, restrict allowed properties with **sh:closed**, separate violations from warnings with **sh:severity**.
# 6. Validation reports are RDF too → store, query, turn into quality indicators.
#
# ## Questions to think about
#
# 1. The same requirement, "every wire saw has a wire": what does it claim as an OWL axiom, and as a SHACL shape? If you include both, is that a contradiction?
# 2. How should you decide between Violation and Warning? Give examples of "must" and "recommended" on a decommissioning site.
#
# ## Exercises
#
# **Exercise 25-1.** Write a shape for people (ex:Person): a label is required, exactly one radiation worker ID (`ex:workerId`, format `RW-` + 6 digits), and membership (`ex:memberOf`) must be an ex:Team instance.
#
# **Exercise 25-2.** Use `sh:lessThan` to check that "the start time (`ex:startedAt`) must be before the end time (`ex:endedAt`)".
#
# **Exercise 25-3.** Change the target to `sh:targetSubjectsOf ex:usesTool` so that work records with no rdf:type are checked too. How do the results differ from targetClass?

# %%
# Space for exercises 25-1 to 25-3
