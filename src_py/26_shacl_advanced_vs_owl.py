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
# # 26. Advanced SHACL, and the division of labor with OWL
#
# **Learning goals**
# - Validate by following graph structure, using **property paths** (sequence, inverse, repetition) in `sh:path`.
# - Express business rules spanning several individuals with **SPARQL-based constraints**.
# - Build large validation systems by **reusing and composing** shapes (`sh:node`).
# - Catch chapter 22's "coffee break" problem with **validation after inference**.
# - Know how to create new facts with SHACL **rules** (SHACL-AF), and compare them with OWL inference.
# - Sum up the difference in meaning when the same requirement is written in OWL and in SHACL, and set **design criteria**.
#
# ---
#
# ## Introduction
#
# Chapter 25 covered SHACL's basic constraints. Real validation rules are more complex.
# - "The tool's inspection must be valid at the time the operation starts" → a rule spanning two individuals, operation and tool
# - "The same tool can't be used in two operations at the same time" → a rule across several operations
# - "The beads of the wire of a wire saw …" → a rule that follows a path
#
# And finally we settle the conclusion of all of Part III: **"when OWL, when SHACL?"**

# %%
from rdflib import Graph, Namespace, URIRef, BNode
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
    nm = report.namespace_manager
    def short(x):
        if x is None: return ""
        if isinstance(x, BNode): return "(path expression)"
        return x.n3(nm).replace("<http://example.org/decom#", "ex:").rstrip(">")
    rows = []
    for r in report.subjects(RDF.type, SH.ValidationResult):
        rows.append((short(report.value(r, SH.focusNode)), short(report.value(r, SH.resultPath)),
                     str(report.value(r, SH.resultMessage) or "").replace("http://example.org/decom#", "ex:")))
    if show:
        print("conforms:", conforms)
        for focus, path, msg in sorted(set(rows)):
            print(f"  ✗ {focus:14s} {path[:28]:28s} {msg}")
    return conforms

# %% [markdown]
# ## 1. Property paths in sh:path
#
# SHACL uses chapter 21's SPARQL property paths too, just in RDF syntax.
#
# | SPARQL | SHACL `sh:path` | Meaning |
# |---|---|---|
# | `ex:a/ex:b` | `( ex:a ex:b )` | sequence |
# | `^ex:a` | `[ sh:inversePath ex:a ]` | inverse |
# | `ex:a*` | `[ sh:zeroOrMorePath ex:a ]` | zero or more |
# | `ex:a+` | `[ sh:oneOrMorePath ex:a ]` | one or more |
# | `ex:a\|ex:b` | `[ sh:alternativePath ( ex:a ex:b ) ]` | either |

# %%
path_shapes = """
# A wire saw must have at least 10 diamond beads (at any depth)
ex:SawBeadShape a sh:NodeShape ;
    sh:targetClass ex:WireSaw ;
    sh:property [
        sh:path [ sh:oneOrMorePath ex:hasPart ] ;
        sh:qualifiedValueShape [ sh:class ex:DiamondBead ] ;
        sh:qualifiedMinCount 10 ;
        sh:message "A wire saw must have 10 or more diamond beads (including sub-parts)." ;
    ] .

# Every wire must be part of some wire saw (inverse path)
ex:WireOwnerShape a sh:NodeShape ;
    sh:targetClass ex:Wire ;
    sh:property [
        sh:path [ sh:inversePath ex:hasPart ] ;
        sh:minCount 1 ;
        sh:message "A wire must be registered as a part of some device (no orphan parts)." ;
    ] .
"""
beads1 = " , ".join(f"ex:b{i}" for i in range(12))
beads2 = " , ".join(f"ex:c{i}" for i in range(4))
path_data = f"""
ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .
ex:wire1 a ex:Wire ; ex:hasPart {beads1} .
ex:saw2 a ex:WireSaw ; ex:hasPart ex:wire2 .
ex:wire2 a ex:Wire ; ex:hasPart {beads2} .
ex:wire9 a ex:Wire .
""" + "\n".join(f"ex:b{i} a ex:DiamondBead ." for i in range(12)) + "\n" + "\n".join(f"ex:c{i} a ex:DiamondBead ." for i in range(4))
run(path_data, path_shapes);

# %% [markdown]
# - saw2 has only 4 beads, so it violates → the `hasPart+` path counted beads through the wire.
# - wire9 is an "orphan part" belonging to no device, so it violates → the inverse path looked for "whatever has me as a part".
#
# The second rule connects to chapter 09's mereology. In OWL, "every wire is part of something (Wire ⊑ ∃partOf.⊤)" gives "there's a whole somewhere", but SHACL catches that the record **has no** whole.

# %% [markdown]
# ## 2. SPARQL-based constraints
#
# Rules the basic constraints can't express are written directly as a SPARQL SELECT with `sh:sparql`.
# - `$this`: the focus node being checked
# - **If the SELECT returns rows, that's a violation.** (Think of it as writing a query that finds violations.)
# - Put `{?variable}` in the message and it gets filled in.

# %%
sparql_shapes = """
ex: sh:declare [ sh:prefix "ex" ; sh:namespace "http://example.org/decom#"^^xsd:anyURI ] .

# Rule 1: the tool's inspection must be valid when the operation starts (chapter 20's Q2 as a rule)
ex:InspectionRuleShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "Tool {?tool}'s inspection deadline ({?until}) had passed when the operation started." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?tool ?until WHERE {
                $this ex:usesTool ?tool ; ex:startedAt ?t .
                ?tool ex:inspectionValidUntil ?until .
                FILTER (SUBSTR(STR(?t), 1, 10) > STR(?until))
            }\"\"\" ;
    ] .

# Rule 2: the same tool can't be used in two operations at the same time
ex:DoubleBookingShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "Tool {?tool} is also assigned to operation {?other} at the same time." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?tool ?other WHERE {
                $this ex:usesTool ?tool ; ex:startedAt ?t .
                ?other ex:usesTool ?tool ; ex:startedAt ?t .
                FILTER ($this != ?other)
            }\"\"\" ;
    ] .

# Rule 3: targets above 1 mSv/h require remote work (a robot agent) (the threshold is a teaching assumption)
ex:RemoteRuleShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "Target {?c} has a dose rate of {?d} mSv/h, but the agent is not a robot." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?c ?d WHERE {
                $this ex:targets ?c . ?c ex:doseRate ?d .
                FILTER (?d > 1.0)
                FILTER NOT EXISTS { $this ex:hasAgent ?a . ?a a ex:Robot }
            }\"\"\" ;
    ] .
"""
sparql_data = """
ex:saw1 ex:inspectionValidUntil "2026-12-31"^^xsd:date .
ex:saw2 ex:inspectionValidUntil "2026-11-30"^^xsd:date .
ex:robot1 a ex:Robot . ex:kim a ex:Person .
ex:wall3 ex:doseRate "3.5"^^xsd:decimal . ex:pipe7 ex:doseRate "0.8"^^xsd:decimal .

ex:opA a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ;
       ex:targets ex:wall3 ; ex:hasAgent ex:robot1 .
ex:opB a ex:CuttingOperation ; ex:usesTool ex:saw2 ; ex:startedAt "2026-12-10T13:00:00"^^xsd:dateTime ;
       ex:targets ex:pipe7 ; ex:hasAgent ex:kim .
ex:opC a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ;
       ex:targets ex:wall3 ; ex:hasAgent ex:kim .
"""
run(sparql_data, sparql_shapes);

# %% [markdown]
# Three business rules were checked at once.
# - **opB**: worked with saw2 after its inspection deadline (Nov 30) had passed
# - **opA / opC**: saw1 assigned to two operations at the same time (double booking)
# - **opC**: a high-dose target, worked on directly by a person
#
# These rules say the same as chapter 21's BIND/FILTER queries, but **registered as shapes** they are checked automatically against the same standard every time the data changes.

# %% [markdown]
# ## 3. Reusing and composing shapes: sh:node
#
# As shapes multiply, define common parts separately and reuse them. `sh:node` means "the value must satisfy this shape".

# %%
compose_shapes = """
# Common shape: 'identifiable equipment' — must have a serial number and a label
ex:IdentifiableEquipment a sh:NodeShape ;
    sh:property [ sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ] ;
    sh:property [ sh:path rdfs:label ; sh:minCount 1 ] .

# Operation shape: the tool used must satisfy the 'identifiable equipment' shape
ex:OpShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:usesTool ; sh:minCount 1 ;
        sh:node ex:IdentifiableEquipment ;
        sh:message "The tool used in an operation must be equipment registered with a serial number and a label." ;
    ] .
"""
compose_data = """
ex:saw1 ex:serialNumber "DWS-2021-0007" ; rdfs:label "Saw 1"@en .
ex:mysterySaw rdfs:label "Saw of unknown origin"@en .
ex:op1 a ex:CuttingOperation ; ex:usesTool ex:saw1 .
ex:op2 a ex:CuttingOperation ; ex:usesTool ex:mysterySaw .
"""
run(compose_data, compose_shapes);

# %% [markdown]
# The report shows operation op2's violation together with the detailed violation that caused it (mysterySaw has no serial number). That lets you trace where an `sh:node` check failed.
#
# It turns chapter 10's lesson ("no entity without identity") into a validation rule: equipment without a serial number (its identity criterion) can't be used in work records.

# %% [markdown]
# ## 4. Validation after inference: the coffee break problem
#
# In chapter 22, section 5, `usesTool rdfs:domain Operation` made the coffee break an operation. OWL/RDFS can't prevent this.
# But if we **infer first and then validate**, the coffee break, forced into being an operation, lacks the information an operation must have and shows up as a violation.
# pySHACL runs inference before validation with the `inference="rdfs"` (or `"owlrl"`) option.

# %%
ontology = """
ex:usesTool rdfs:domain ex:CuttingOperation .
ex:WireSaw rdfs:subClassOf ex:CuttingTool .
"""
op_shapes = """
ex:OpShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [ sh:path ex:usesTool ; sh:minCount 1 ; sh:maxCount 1 ; sh:class ex:CuttingTool ;
                  sh:message "A cutting operation must use exactly one cutting tool." ] ;
    sh:property [ sh:path ex:cutAreaM2 ; sh:minCount 1 ;
                  sh:message "A cut area record is required." ] .
"""
coffee_data = """
ex:saw1 a ex:WireSaw .
ex:op1 ex:usesTool ex:saw1 ; ex:cutAreaM2 "1.0"^^xsd:decimal .   # an operation with no recorded type
ex:coffeeBreak ex:usesTool ex:mug .
"""
print("[validation without inference]")
run(coffee_data, op_shapes)
print("\n[validation after RDFS inference]")
run(coffee_data, op_shapes, inference="rdfs", ont_ttl=ontology);

# %% [markdown]
# - **Without inference**: neither op1 nor coffeeBreak is recorded as a `CuttingOperation`, so neither is checked. Both slip through.
# - **After inference**: both are inferred to be `CuttingOperation`s and get checked. op1 passes because saw1 is inferred to be a cutting tool; coffeeBreak violates — no area, and a mug is not a cutting tool.
#
# **Inference widens what gets checked; validation holds the standard.** They're not competitors but partners.

# %% [markdown]
# ## 5. SHACL rules: making facts with a validation language
#
# SHACL's advanced features (SHACL-AF) include **rules (sh:rule)**. A shape selects targets and a rule creates new triples.
# It's the same job as chapter 21's CONSTRUCT, managed inside the shapes system. The capstone's "rule layer" (chapter 28) could be implemented this way.

# %%
from pyshacl import shacl_rules

rule_shapes = Graph().parse(data=PREFIXES + """
ex:RemoteRequiredRule a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:rule [
        a sh:SPARQLRule ;
        sh:construct \"\"\"
            PREFIX ex: <http://example.org/decom#>
            CONSTRUCT { $this a ex:RemoteCuttingRequired }
            WHERE { $this ex:targets ?c . ?c ex:doseRate ?d . FILTER (?d > 1.0) }
        \"\"\" ;
    ] .
""", format="turtle")
rule_data = Graph().parse(data=PREFIXES + sparql_data, format="turtle")
expanded = shacl_rules(rule_data, shacl_graph=rule_shapes, advanced=True)
remote = sorted({str(q[0]).split("#")[-1] for q in expanded
                 if q[1] == RDF.type and q[2] == EX.RemoteCuttingRequired})
print("operations requiring remote work (inferred by the SHACL rule):", remote)

# %% [markdown]
# In OWL it's hard to use **numeric comparisons** like "dose rate > 1" in class definitions (partly possible with OWL 2 datatype restrictions, but reasoner support is limited).
# So in practice the work is often divided like this:
# - **OWL**: the meaning of categories, hierarchies and relations (classification, identity, contradiction)
# - **SHACL rules / SPARQL CONSTRUCT**: facts derived from numeric thresholds and business rules
# - **SHACL constraints**: data quality validation

# %% [markdown]
# ## 6. The same requirement, two meanings
#
# Now the conclusion of Part III. The same sentence **claims different things** when written in OWL and in SHACL.
#
# | Requirement | Written in OWL | Written in SHACL |
# |---|---|---|
# | every wire saw has a wire | a claim about the world: if it's a wire saw, a wire **exists** (no record → "there's one somewhere") | a recording norm: a wire saw record **must list** a wire (missing → violation) |
# | an operation uses exactly one tool | two tools recorded → inferred to be **the same tool** | two recorded → **violation** |
# | the class is one of the list | a name off the list may be **another name for one on the list** | off the list → **violation** |
# | the subject of usesTool is an operation | whatever the subject is, it's **inferred to be an operation** | a subject that isn't an operation → **violation** |
# | wire saws and plasma torches are disjoint | an individual that's both → **contradiction** (detected by the reasoner) | reported as a **violation** with `sh:not` |
#
# Only the last row behaves similarly on both sides, **because negative knowledge can raise errors in OWL too**.

# %% [markdown]
# ### Design criteria
#
# Answer these questions to decide which side something goes on.
#
# 1. **Is this sentence a truth about the world, or a norm for our records?**
#    - "A steel pipe is a physical object", "a part of a part is a part" → world → **OWL**
#    - "A work record must have a permit number" → norm → **SHACL**
# 2. **What do you want when the information is missing?**
#    - "Leave it as unknown" → **OWL**
#    - "Report it as missing" → **SHACL**
# 3. **Do you want to derive new facts from this knowledge?**
#    - classification, hierarchy, inheritance of relations, merging identities → **OWL**
#    - derivations from numeric thresholds → **SHACL rules / SPARQL**
# 4. **Are you combining knowledge from several sources?**
#    - yes → align the meaning with OWL, validate each source with SHACL
#
# Many requirements are worth writing **both ways**. "Every wire saw has a wire" can be world knowledge in OWL and a record-completeness check in SHACL at the same time, and the two don't contradict each other. **They answer different questions.**

# %% [markdown]
# ## Wrapping up Part III
#
# | Ch. | Tool | What it does |
# |---|---|---|
# | 19 | RDF | writes the world as triples (names, values, existence) |
# | 20–21 | SPARQL | asks graphs with patterns, aggregates, builds new graphs (closed-world-style querying) |
# | 22 | RDFS | puts hierarchies and domains/ranges into the vocabulary (the start of inference) |
# | 23–24 | OWL | reasons with definitions, disjointness, property characteristics and identity (open world) |
# | 25–26 | SHACL | validates that data follows recording norms (closed-world-style checking) |
#
# Part IV uses all these tools to model one real domain from scratch.

# %% [markdown]
# ## Key points
#
# 1. Use paths (sequence, inverse, repetition) in `sh:path` to validate by following graph structure (orphan parts, counting sub-parts).
# 2. **SPARQL constraints**: write a SELECT that finds violations. Good for business rules spanning several individuals.
# 3. Reuse and compose shapes with **sh:node**.
# 4. **Validation after inference**: inference widens the targets, validation holds the standard.
# 5. Create facts derived from numeric thresholds with **SHACL rules**. Division of labor: OWL (meaning) + SHACL rules (business rules) + SHACL constraints (quality).
# 6. For the same requirement, OWL makes **claims about the world** and SHACL sets **norms for records**. They answer different questions.
#
# ## Questions to think about
#
# 1. When verifying claims generated by an LLM in chapter 32, what kinds of errors can OWL reasoning and SHACL validation each catch?
# 2. If a regulatory threshold (a dose-rate limit) changes, which do you fix — OWL axioms, SHACL rules or SPARQL queries? Where is it best to keep the threshold?
#
# ## Exercises
#
# **Exercise 26-1.** Write a SPARQL constraint for "a worker can't be assigned to high-dose operations (target dose rate > 1) twice or more in one day", and build violating data to check it.
#
# **Exercise 26-2.** Check the first row of the table in section 6 for real: for the same data (a saw with no wire information), print side by side the result of reasoning with the OWL axiom `WireSaw ⊑ ∃hasPart.Wire` and of validating with a SHACL shape.
#
# **Exercise 26-3.** In section 5's SHACL rule, move the threshold 1.0 into the data graph as `ex:policy ex:remoteThreshold 1.0`, and change the rule to read that value. Then the rule needn't change when the threshold does.

# %%
# Space for exercises 26-1 to 26-3
