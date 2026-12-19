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
# # 17. The upper ontology BFO — categories common to every domain
#
# **Learning goals**
# - Explain why upper (top-level) ontologies are needed and how they relate to domain ontologies.
# - Explain BFO's (Basic Formal Ontology) category hierarchy (continuant/occurrent; independent/specifically dependent/generically dependent) in terms of Part I's philosophy.
# - Understand the **domain and range constraints** of BFO's core relations (participation, bearing, realization, parthood), and build a checker that finds triples violating them.
# - Implement and apply a **decision procedure** for aligning domain terms to BFO categories.
# - Know the philosophical differences from DOLCE.
#
# ---
#
# ## Introduction
#
# Chapter 02 said an engineering ontology is "a specification of a shared conceptualization". But if every department and company builds its own ontology, we're back to the original problem.
# Is company A's `Equipment` the same as company B's `Asset`? A's `Event` and B's `Activity`?
#
# The way to prevent this is to first agree on **the most general categories, common to every domain**, and have each domain ontology hang beneath them.
# This is Husserl's distinction between **formal ontology** and **regional ontology** from chapter 02 — redoing in modern logic what Aristotle's ten categories set out to do.
#
# This chapter covers the most widely used upper ontology, **BFO**. BFO has been developed since the early 2000s by Barry Smith and others, and became an international standard in 2021 as **ISO/IEC 21838-2**.
# Hundreds of ontologies in the OBO Foundry (biomedical ontologies), the US Department of Defense and industrial ontologies (IOF, the Industrial Ontologies Foundry) are built on BFO.

# %% [markdown]
# ## 1. BFO's philosophical stance
#
# BFO rests on a few clear philosophical choices.
#
# 1. **Realism (chapter 06)**: an ontology's classes should reflect **universals** that really exist in the world (the kinds science studies), not our concepts or data structures.
# 2. **3D and 4D side by side (chapter 10)**: things endure through time (continuants), processes unfold in time (occurrents). Both are real.
# 3. **Kinds of dependence (chapters 03, 11)**: it separates what exists on its own, what depends on a particular bearer, and what depends on some bearer or other.
# 4. **Minimalism**: no domain-specific categories (person, equipment, chemical). Those are the job of domain ontologies.
#
# BFO itself has only about 35 classes. Small, but it imposes strong discipline on what goes beneath it.

# %% [markdown]
# ## 2. BFO's category hierarchy
#
# The tree below shows the main classes of BFO 2020. The parentheses give BFO's official identifiers (the end of the IRI); the capstone in chapter 28 actually uses these IRIs.

# %%
BFO = {
    "entity (BFO_0000001)": ["continuant (BFO_0000002)", "occurrent (BFO_0000003)"],
    "continuant (BFO_0000002)": ["independent continuant (BFO_0000004)",
                                 "specifically dependent continuant (BFO_0000020)",
                                 "generically dependent continuant (BFO_0000031)"],
    "independent continuant (BFO_0000004)": ["material entity (BFO_0000040)", "immaterial entity (BFO_0000141)"],
    "material entity (BFO_0000040)": ["object (BFO_0000030)", "object aggregate (BFO_0000027)", "fiat object part (BFO_0000024)"],
    "immaterial entity (BFO_0000141)": ["site (BFO_0000029)", "spatial region (BFO_0000006)", "continuant fiat boundary (BFO_0000140)"],
    "specifically dependent continuant (BFO_0000020)": ["quality (BFO_0000019)", "realizable entity (BFO_0000017)"],
    "realizable entity (BFO_0000017)": ["role (BFO_0000023)", "disposition (BFO_0000016)"],
    "disposition (BFO_0000016)": ["function (BFO_0000034)"],
    "occurrent (BFO_0000003)": ["process (BFO_0000015)", "process boundary (BFO_0000035)",
                                "temporal region (BFO_0000008)", "spatiotemporal region (BFO_0000011)"],
}

def print_tree(node, depth=0):
    print("    " * depth + ("└─ " if depth else "") + node)
    for child in BFO.get(node, []):
        print_tree(child, depth + 1)

print_tree("entity (BFO_0000001)")

# %% [markdown]
# ### Reading each category through Part I
#
# **Continuant** — endures through time, wholly present at every moment it exists. Has no temporal parts. (Chapter 10's 3D.)
#
# - **Independent continuant**: exists without depending on anything else (chapter 03's primary substance)
#   - **Material entity**: has matter as a part
#     - **object**: one causally unified, complete thing. A wire saw, a person, a pressure vessel
#     - **object aggregate**: a collection of objects. A pile of waste drums, a crew (a collection of people)
#     - **fiat object part**: a part "drawn" without a physical boundary. The top third of a pressure vessel, a cutting section of a wall
#   - **Immaterial entity**: has no matter as a part
#     - **site**: a space enclosed by material entities. The interior of the containment building, the cavity inside a pipe
#     - spatial regions and boundaries: space itself and its boundaries
# - **Specifically dependent continuant (SDC)**: exists by depending on that very bearer (chapter 03's particular attributes, chapter 11's specific dependence)
#   - **quality**: weight, temperature, thickness, activation level
#   - **realizable entity**: something realized in a process
#     - **role**: comes from external context. A supervisor role, waste status
#     - **disposition**: a tendency coming from physical makeup. Fragility, tendency to become activated
#       - **function**: a disposition with a designed or evolved purpose. A bead's cutting function
# - **Generically dependent continuant (GDC)**: exists by depending on some bearer or other; can be copied (chapter 11's generic dependence)
#   - typically **information content entities** (from the IAO ontology): the content of a procedure, a drawing, a dataset
#
# **Occurrent** — unfolds in time and has temporal parts. (Chapter 10's 4D, chapter 11's events.)
# - **process**: a cutting operation, an inspection, the life of a piece of equipment
# - **process boundary**: an instantaneous boundary of a process. The moment a cut starts
# - temporal region / spatiotemporal region: time intervals and spatiotemporal regions themselves

# %% [markdown]
# ## 3. BFO's core relations
#
# As important as the categories are the **relations** between them. BFO (and the OBO Relation Ontology, RO) fixes which categories each relation holds between.
#
# | Relation | Subject (domain) | Object (range) | Example | Part I |
# |---|---|---|---|---|
# | **participates in** | continuant | process | saw1 participates in op1 | ch. 11 participation |
# | **has participant** | process | continuant | (inverse of the above) | |
# | **bearer of** | independent continuant | specifically dependent continuant | saw1 is the bearer of weight q1 | ch. 03 "present in" |
# | **inheres in** | specifically dependent continuant | independent continuant | (inverse of the above) | |
# | **realizes** | process | realizable entity | a cutting process realizes a bead's cutting function | ch. 11 |
# | **is concretized as** | generically dependent continuant | specifically dependent continuant | a procedure's content is concretized as the pattern on this printout | ch. 11 generic dependence |
# | **continuant part of** | continuant | continuant | the wire is part of the saw | ch. 09 |
# | **occurrent part of** | occurrent | occurrent | the cutting phase is part of the dismantling job | ch. 09 |
# | **located in** | independent continuant | independent continuant | the saw is located in the containment building | |
#
# The key point of the table is that **relations between continuants and occurrents are kept strictly apart**. Things don't "part of" processes; they "participate in" them. Processes aren't "located in" things; they occupy spatial regions.

# %% [markdown]
# ## 4. Practice 1: a checker for the category constraints of relations
#
# Let's check whether knowledge graph triples respect the domain/range constraints above. It is one of the most common checks in real ontology reviews.

# %%
PARENT = {}
for parent, children in BFO.items():
    for c in children:
        PARENT[c.split(" (")[0]] = parent.split(" (")[0]

def is_a(cat, target):
    while cat:
        if cat == target: return True
        cat = PARENT.get(cat)
    return False

RELATIONS = {
    "participates_in":   ("continuant", "process"),
    "bearer_of":         ("independent continuant", "specifically dependent continuant"),
    "realizes":          ("process", "realizable entity"),
    "continuant_part_of": ("continuant", "continuant"),
    "occurrent_part_of": ("occurrent", "occurrent"),
    "located_in":        ("independent continuant", "independent continuant"),
    "is_concretized_as": ("generically dependent continuant", "specifically dependent continuant"),
}

category_of = {
    "saw1": "object", "kim": "object", "pipe7": "object", "containment": "site",
    "op1": "process", "decommissioning_project": "process",
    "saw1_mass": "quality", "bead_cutting_function": "function", "kim_supervisor_role": "role",
    "procedure_PRO-CUT-012": "generically dependent continuant",
    "printout_pattern_1": "quality",
}

triples = [
    ("saw1", "participates_in", "op1"),
    ("op1", "occurrent_part_of", "decommissioning_project"),
    ("saw1", "bearer_of", "saw1_mass"),
    ("op1", "realizes", "bead_cutting_function"),
    ("procedure_PRO-CUT-012", "is_concretized_as", "printout_pattern_1"),
    ("saw1", "located_in", "containment"),
    # common modeling errors
    ("saw1", "occurrent_part_of", "op1"),          # a thing as 'part' of a process?
    ("op1", "located_in", "containment"),           # a process 'located' in a place?
    ("kim_supervisor_role", "participates_in", "op1"),  # passes formally but misses the intent
    ("saw1_mass", "bearer_of", "saw1"),             # direction reversed
]

for s, p, o in triples:
    dom, rng = RELATIONS[p]
    ok_s, ok_o = is_a(category_of[s], dom), is_a(category_of[o], rng)
    if ok_s and ok_o:
        print(f"✔ {s} {p} {o}")
    else:
        why = []
        if not ok_s: why.append(f"subject {s} ({category_of[s]}) is not a {dom}")
        if not ok_o: why.append(f"object {o} ({category_of[o]}) is not a {rng}")
        print(f"✘ {s} {p} {o}   ← {'; '.join(why)}")

# %% [markdown]
# **Interpreting the result.**
# - `saw1 occurrent_part_of op1`: the saw is not a part of the operation; it **participates** in it. This error comes from translating everyday talk ("the saw goes into the job") literally.
# - `op1 located_in containment`: in BFO a process is linked to a place with `occurs_in`. located_in is a relation between independent continuants.
# - `kim_supervisor_role participates_in op1`: the checker **let it through**, because BFO 2020 allows specifically dependent continuants to participate in processes.
#   But if the intended meaning is "Kim took part in the operation as supervisor", a more precise representation is `kim participates_in op1` + `op1 realizes kim_supervisor_role`.
#   **Category constraint checks catch only obvious errors; a human has to judge whether a representation matches the intent.**
# - `saw1_mass bearer_of saw1`: the direction is reversed. The bearer is the saw.

# %% [markdown]
# ## 5. Practice 2: a decision procedure for aligning domain terms to BFO
#
# We turn the questions for deciding where a new term goes in BFO into a decision tree, following the advice of the BFO textbook (Arp, Smith & Spear, 2015).
# The order of questions matters: ask about the biggest fork (continuant/occurrent) first.

# %%
def align_to_bfo(a: dict) -> str:
    """
    Questions (yes=True):
      unfolds_in_time    : does it unfold in time and have temporal parts? (a beginning, middle and end?)
      is_instantaneous   : (if an occurrent) is it an instantaneous boundary with no duration?
      depends_on_bearer  : does it exist only by depending on something else?
      copyable           : (if dependent) can the same thing be copied onto several bearers?
      realized_in_process: (if specifically dependent) is it 'realized' in some process?
      from_context       : (if realizable) is it due to external context rather than the bearer's physical makeup?
      designed_purpose   : (if a disposition) does it have a designed or evolved purpose?
      has_matter         : (if independent) does it have matter as a part?
      single_unity       : (if material) is it one causally unified, complete thing?
      fiat_boundary      : (if material) is it a part drawn without a physical boundary?
    """
    if a.get("unfolds_in_time"):
        return "process boundary" if a.get("is_instantaneous") else "process"
    if a.get("depends_on_bearer"):
        if a.get("copyable"):
            return "generically dependent continuant (information content etc.)"
        if a.get("realized_in_process"):
            if a.get("from_context"):
                return "role"
            return "function" if a.get("designed_purpose") else "disposition"
        return "quality"
    if a.get("has_matter"):
        if a.get("fiat_boundary"):
            return "fiat object part"
        return "object" if a.get("single_unity") else "object aggregate"
    return "immaterial entity (site etc.)"

terms = {
    "diamond wire saw #1":                   dict(has_matter=True, single_unity=True),
    "cutting operation on a concrete block": dict(unfolds_in_time=True),
    "the moment a cut starts":               dict(unfolds_in_time=True, is_instantaneous=True),
    "tension of the wire":                   dict(depends_on_bearer=True),
    "cutting function of a bead":            dict(depends_on_bearer=True, realized_in_process=True, designed_purpose=True),
    "steel's tendency to become activated":  dict(depends_on_bearer=True, realized_in_process=True),
    "a worker's supervisor role":            dict(depends_on_bearer=True, realized_in_process=True, from_context=True),
    "a steel pipe's radioactive-waste status": dict(depends_on_bearer=True, realized_in_process=True, from_context=True),
    "content of the cutting procedure":      dict(depends_on_bearer=True, copyable=True),
    "a pile of decommissioning waste drums": dict(has_matter=True, single_unity=False),
    "top cutting section of the vessel":     dict(has_matter=True, fiat_boundary=True),
    "interior space of the containment":     dict(),
    "crew A":                                dict(has_matter=True, single_unity=False),
}
for t, ans in terms.items():
    print(f"{t:40s} → {align_to_bfo(ans)}")

# %% [markdown]
# A few judgments worth noting.
# - **"Cutting procedure"**: one paper copy is an object, but its **content** is a generically dependent continuant. The same content in a PDF, on paper and on a server is one content. This is the ground for separating "document" from "document copy" in a data model.
# - **"Crew A"**: a collection of people, so an object aggregate. But a crew stays the same crew when its members change. If that identity matters, crews are sometimes handled separately as social entities (organizations). BFO itself doesn't deal with social entities directly — a point where upper ontologies differ.
# - **"Waste status"**: classified as a role. As we saw in chapter 11, making waste a role instead of a kind (class) means the object's kind stays put when the regulatory determination changes. OntoClean (chapter 18) backs this judgment formally.

# %% [markdown]
# ## 6. Practice 3: checking the alignment with description logic
#
# Add BFO's axioms saying categories don't overlap (e.g. continuants and occurrents are disjoint) and a reasoner can catch incorrect multiple classifications.
# We reuse the gist of chapter 16's tableau briefly. Here we only need concept-level satisfiability, so we carry over just the core.

# %%
def sat(concepts, tbox):
    """Check whether a set of atomic concepts is satisfiable together with a simple TBox (only disjointness and inclusion)."""
    label = set(concepts)
    changed = True
    while changed:
        changed = False
        for (kind, a, b) in tbox:
            if kind == "sub" and a in label and b not in label:
                label.add(b); changed = True
    for (kind, a, b) in tbox:
        if kind == "disjoint" and a in label and b in label:
            return False, (a, b), label
    return True, None, label

BFO_TBOX = [
    ("sub", "object", "material entity"), ("sub", "material entity", "independent continuant"),
    ("sub", "independent continuant", "continuant"), ("sub", "role", "realizable entity"),
    ("sub", "realizable entity", "specifically dependent continuant"),
    ("sub", "specifically dependent continuant", "continuant"),
    ("sub", "process", "occurrent"),
    ("disjoint", "continuant", "occurrent"),
    ("disjoint", "independent continuant", "specifically dependent continuant"),
]
# alignment of domain classes
DOMAIN = [("sub", "WireSaw", "object"), ("sub", "CuttingOperation", "process"),
          ("sub", "WasteStatus", "role"), ("sub", "SteelPipe", "object")]

for combo in [{"WireSaw"}, {"WireSaw", "CuttingOperation"}, {"SteelPipe", "WasteStatus"}]:
    ok, clash, _ = sat(combo, BFO_TBOX + DOMAIN)
    print(f"{str(sorted(combo)):35s} → {'possible' if ok else f'impossible: {clash[0]} and {clash[1]} are disjoint'}")

# %% [markdown]
# "Something that is both a steel pipe and a waste status" is unsatisfiable, because objects (independent continuants) and roles (specifically dependent continuants) are disjoint.
# So with an alignment to BFO, if data arrives saying "pipe7 is a SteelPipe and a WasteStatus", **the reasoner reports a contradiction.** The correct representation is "pipe7 is a SteelPipe, and the bearer of some WasteStatus" (checked with real OWL in chapters 24 and 28).

# %% [markdown]
# ## 7. BFO and DOLCE
#
# Comparing BFO with the other main upper ontology, DOLCE (Descriptive Ontology for Linguistic and Cognitive Engineering; Guarino, Masolo and others), makes BFO's character clearer.
#
# | | BFO | DOLCE |
# |---|---|---|
# | philosophical stance | realism: real kinds discovered by science | descriptive: categories revealed by language and cognition |
# | top-level split | continuant / occurrent | endurant / perdurant / quality / abstract |
# | qualities | qualities depending on bearers | quality + a separate **quality space (quale)** where its value lies |
# | social entities | not handled directly | social objects, roles etc. in extension modules |
# | abstract objects | not handled (no numbers, no sets) | has an abstract category |
# | main uses | biomedicine (OBO), defense, industry (IOF) | language resources, knowledge engineering, some industry |
#
# Chapter 04's debate with Kant (are categories the structure of the world or a frame of cognition?) carried over into the difference between these two ontologies.
# Whichever you use, it matters to **use one consistently within a project**.

# %% [markdown]
# ## Key points
#
# 1. An upper ontology connects domain ontologies by agreeing in advance on **categories common to every domain** (Husserl's formal ontology).
# 2. BFO: realism, **continuants and occurrents** side by side, the **independent / specifically dependent / generically dependent** distinction, minimalism. International standard ISO/IEC 21838-2.
# 3. Independent continuants (object, aggregate, fiat part, site), specific dependents (quality, role, disposition, function), generic dependents (information content), occurrents (process, boundary).
# 4. Relations have category constraints. **Things participate in processes**, **processes realize realizables**, **bearers bear qualities.**
# 5. Alignment decision procedure: temporal parts? → dependent? → copyable? → realized? → external context? → purpose? → matter? → unity?
# 6. Thanks to BFO's disjointness axioms, a reasoner catches incorrect multiple classifications (an object that is also a role).
#
# ## Questions to think about
#
# 1. What is "a nuclear power plant" in BFO? A collection of buildings (object aggregate)? One object? Or an organization (a social entity)? Does the answer depend on the purpose?
# 2. BFO has no numbers or sets. How should the "500" in the measurement "500 kg" be handled in BFO? (Hint: measurement data are information content entities — IAO's measurement datum.)
#
# ## Exercises
#
# **Exercise 17-1.** Pick 10 terms from the decommissioning domain (e.g. decontamination operation, radiation work permit, shielding function, worker dose, cutting path plan, remote operation console), align them with `align_to_bfo`, and write down why any result went against your intuition.
#
# **Exercise 17-2.** Add `occurs_in` (process → site/independent continuant) to `RELATIONS`, and fix the faulty triple from section 4, `op1 located_in containment`, so that it passes the check.
#
# **Exercise 17-3.** Add `("disjoint", "object", "object aggregate")` to `BFO_TBOX` and check whether data aligning "crew A" both as an object and as an aggregate is caught as a contradiction.

# %%
# Space for exercises 17-1 to 17-3
