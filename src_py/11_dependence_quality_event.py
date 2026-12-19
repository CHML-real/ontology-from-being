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
# # 11. Dependence, qualities, events — the ontology of things that aren't things
#
# **Learning goals**
# - Distinguish the kinds of **ontological dependence** (specific / generic), and use a dependence graph to find "orphan" data.
# - Understand the criteria for dividing properties into qualities, dispositions, functions and roles.
# - See for yourself, with modifier-dropping inferences, why Davidson's **event semantics** is so powerful.
# - Model **participation**, the relation between things (continuants) and events (occurrents).
#
# ---
#
# ## Introduction
#
# So far we have mostly dealt with "things" (saws, pipes, people). But most real data is about things that aren't things.
# - the **weight** of a saw, the **activation level** of a pipe — qualities
# - the **cutting function** of a bead, steel's **tendency to become activated** — dispositions and functions
# - Technician Kim's **role as work supervisor** — roles
# - the **cutting operation** on Dec 1, a routine **inspection** — events
#
# All of these exist **by depending on something else**. There's no weight without the saw, no cutting operation without a cutting device and something being cut.
# We first saw this dependence in chapter 03 as Aristotle's "present in". This chapter divides dependence precisely and deals with a special kind of entity: events.
# It is the last chapter of Part I, and most of BFO's categories (chapter 17) make an early appearance here.

# %% [markdown]
# ## 1. Ontological dependence
#
# **x ontologically depends on y** = x cannot exist without y.
#
# Splitting the definition a little further gives two kinds.
#
# - **Specific (rigid) dependence**: x exists only if **that very y** exists.
#   This weight of this saw exists only if **this saw** exists. It cannot move to another saw.
#   → BFO's **specifically dependent continuants** (chapter 17): quality, disposition, function, role
#
# - **Generic dependence**: x exists as long as **some thing or other of kind Y** exists.
#   The **content** of cutting procedure PRO-CUT-012 exists as long as it is carried by some medium (paper, PDF, server). Burn one copy and the content is unchanged if another copy remains.
#   → BFO's **generically dependent continuants**: information content, designs, procedures
#
# In the *Logical Investigations* Husserl called this kind of dependence "foundation" (*Fundierung*) and treated it as a core concept of formal ontology.

# %% [markdown]
# ### Practice 1: a dependence graph and cascading deletion
#
# A database's foreign-key "cascade delete" is really an implementation of specific dependence.
# Generic dependence can't be expressed with cascade deletion, because it should disappear only when the last copy disappears.

# %%
entities = {
    "saw1": "object", "pipe7": "object", "kim": "object",
    "paper_copy_1": "object", "pdf_copy_2": "object",
    "saw1_mass": "quality", "pipe7_activation": "quality",
    "kim_supervisor_role": "role",
    "PRO-CUT-012_content": "information",
}
specific_dep = {             # dependent → that very bearer
    "saw1_mass": "saw1",
    "pipe7_activation": "pipe7",
    "kim_supervisor_role": "kim",
}
generic_dep = {              # dependent → candidate bearers (any one is enough)
    "PRO-CUT-012_content": {"paper_copy_1", "pdf_copy_2"},
}

def remove(entities, gone):
    alive = {e for e in entities if e not in gone}
    changed = True
    while changed:
        changed = False
        for dep, bearer in specific_dep.items():
            if dep in alive and bearer not in alive:
                alive.discard(dep); changed = True
        for dep, bearers in generic_dep.items():
            if dep in alive and not (bearers & alive):
                alive.discard(dep); changed = True
    return alive

for gone in [{"saw1"}, {"paper_copy_1"}, {"paper_copy_1", "pdf_copy_2"}, {"kim"}]:
    alive = remove(entities, gone)
    lost = sorted(set(entities) - alive - gone)
    print(f"remove {str(sorted(gone)):33s} → also gone: {lost if lost else 'nothing'}")

# %% [markdown]
# **Reading the result.**
# - Scrap saw1 and saw1's weight (a quality) goes too — specific dependence.
# - Remove one paper copy and the procedure's content remains. Only removing both copies makes the content disappear — generic dependence.
# - When Technician Kim retires, his supervisor role disappears too. But **the supervisor position** (the slot in the org chart) remains and someone else can take it. That's why you must distinguish an individual role from an organizational position.

# %% [markdown]
# ## 2. Four kinds of property: quality · disposition · function · role
#
# Specifically dependent continuants divide further. This division is central to chapter 17 (BFO) and chapter 18 (OntoClean), so let's get comfortable with it here.
#
# **Quality** — a feature that is always "on display". It doesn't need to be realized.
# Examples: the weight of a saw, the temperature of a pipe, the thickness of a wall.
#
# **Realizable** — a feature that is "realized" in some **process**. You have it even when it isn't being realized.
#
# - **Disposition**: a tendency the bearer has because of its **physical makeup**. It goes away only if the makeup changes.
#   Examples: the fragility of glass (realized in breaking), steel's tendency to become activated (realized under neutron irradiation).
# - **Function**: a disposition with a **designed or evolved purpose**.
#   Examples: the cutting function of a diamond bead, the heart's function of circulating blood. Even if the bead is cutting nothing right now, or is broken and can't cut (malfunction), the function remains as "what the bead was made to do".
# - **Role**: something the bearer has not because of its makeup but because of **external circumstances (social or institutional context)**. It can be gained or lost without the bearer changing physically at all.
#   Examples: Kim's supervisor role (an assignment), a steel pipe's "radioactive waste" status (a regulatory determination), a robot's "standby equipment" role.
#
# Put as an ordered series of questions:

# %%
def classify_dependent(q):
    """q: a dict of yes/no answers to the deciding questions."""
    if not q.get("realized_in_process"):
        return "quality"
    if q.get("from_external_context"):
        return "role"
    if q.get("has_design_purpose"):
        return "function"
    return "disposition"

cases = {
    "weight of the saw":                       {},
    "surface contamination level of a pipe":   {},
    "steel's tendency to become activated":    {"realized_in_process": True},
    "concrete's susceptibility to cracking":   {"realized_in_process": True},
    "cutting function of a diamond bead":      {"realized_in_process": True, "has_design_purpose": True},
    "dust-capture function of a collector":    {"realized_in_process": True, "has_design_purpose": True},
    "Kim's role as work supervisor":           {"realized_in_process": True, "from_external_context": True},
    "a steel pipe's radioactive-waste status": {"realized_in_process": True, "from_external_context": True},
}
for name, q in cases.items():
    print(f"{name:40s} → {classify_dependent(q)}")

# %% [markdown]
# **Why divide this finely?** Because the **patterns of change** in the data differ.
#
# | Kind | When does it change? | What it means for data |
# |---|---|---|
# | quality | every time it's measured (the value varies) | needs a measurement history (chapter 03) |
# | disposition | when the physical makeup changes | can be inferred from material information |
# | function | hardly ever (fixed by design) | part of the definition of the equipment kind |
# | role | at any time, by administrative decision | needs start/end times and a document recording the decision |
#
# In particular, if you make "radioactive waste" the **kind** (class) of a steel pipe, then when the regulatory threshold changes and it is released from waste status, the pipe strangely becomes "a different kind of thing".
# Make it a **role** and the pipe stays the same; only the role ends. The key design decision of the capstone (chapter 28) comes from here.

# %% [markdown]
# ## 3. Events: Davidson's event semantics
#
# Look at these sentences.
#
# 1. Kim cut the wall.
# 2. Kim cut the wall with a saw.
# 3. Kim cut the wall with a saw in the containment building.
# 4. Kim cut the wall with a saw in the containment building yesterday.
#
# If 4 is true, then 3, 2 and 1 are all true (drop a modifier and it stays true). But how does logic guarantee this inference?
#
# **Approach A: predicates with more and more places.** Write each sentence with a predicate taking a different number of arguments.
# Cut₂(kim, wall), Cut₃(kim, wall, saw), Cut₄(kim, wall, saw, containment), Cut₅(kim, wall, saw, containment, yesterday)
# → These are **different predicates**, so logic has no way of knowing that Cut₂ follows from Cut₅. You have to add rules one by one.
#
# **Approach B: Davidson (1967).** Treat the sentence as asserting **the existence of an event e**.
# 4 = ∃e (Cutting(e) ∧ agent(e, kim) ∧ patient(e, wall) ∧ instrument(e, saw) ∧ location(e, containment) ∧ time(e, yesterday))
# → 1–3 are this conjunction **with conjuncts removed**, so they follow automatically by conjunction elimination alone.
#
# By Quine's criterion (chapter 08), approach B buys this inferential power at the price of **commitment to the existence of events**.

# %% [markdown]
# ### Practice 2: comparing inference under the two approaches

# %%
# Approach A: n-place predicates — facts stored as tuples
facts_A = {("Cut5", "kim", "wall3", "saw1", "containment", "2026-12-18")}

def ask_A(query):
    return query in facts_A

print("[A] query Cut5(...):", ask_A(("Cut5", "kim", "wall3", "saw1", "containment", "2026-12-18")))
print("[A] 'Kim cut the wall' Cut2(kim, wall3):", ask_A(("Cut2", "kim", "wall3")), "← unknown without extra rules")

# %%
# Approach B: events as individuals — facts are a set of (event, role, value)
facts_B = {
    ("e1", "type", "Cutting"), ("e1", "agent", "kim"), ("e1", "patient", "wall3"),
    ("e1", "instrument", "saw1"), ("e1", "location", "containment"), ("e1", "time", "2026-12-18"),
}

def ask_B(event_type, **roles):
    """'Is there an event satisfying these conditions?' — the conditions are a conjunction, so you can ask for just some."""
    events = {e for (e, p, v) in facts_B if p == "type" and v == event_type}
    for e in events:
        if all((e, r, v) in facts_B for r, v in roles.items()):
            return True, e
    return False, None

print("[B] Kim cut the wall:", ask_B("Cutting", agent="kim", patient="wall3"))
print("[B] ... with a saw:", ask_B("Cutting", agent="kim", patient="wall3", instrument="saw1"))
print("[B] ... in the containment building:", ask_B("Cutting", location="containment"))
print("[B] ... with the plasma torch:", ask_B("Cutting", instrument="torch1"))

# %% [markdown]
# With approach B, **any combination of modifiers** gets an answer without extra rules.
# And if you later add information like "cut area 2.5 m²" or "work permit WP-331", existing queries don't break. You just hang one more property on the event.
#
# This is why chapters 19–21 (RDF) represent n-ary relations by **making the event (or the relation itself) a node**.
# RDF allows only binary relations (triples), so a 5-place relation Cut₅ can't be expressed directly, but an event node plus six triples can.

# %% [markdown]
# ## 4. Things and events: participation
#
# Events (occurrents) and things (continuants) are linked by **participation**.
# agent, patient and instrument above are all subtypes of participation. Linguists call them **thematic roles**.
#
# | Thematic role | Meaning | Example |
# |---|---|---|
# | agent | brings about the event intentionally | Kim |
# | patient | undergoes change in the event | the wall |
# | instrument | is used in the event | the saw |
# | product/result | comes into being through the event | waste pieces |
# | location | where the event takes place | the containment building |
#
# Organize data around events and you can naturally query **the history of a thing**, such as "every event saw1 took part in".

# %%
events = [
    {"id": "e1", "type": "Cutting",    "agent": "kim", "patient": "wall3", "instrument": "saw1", "product": ["wp1", "wp2"]},
    {"id": "e2", "type": "Inspection", "agent": "lee", "patient": "saw1"},
    {"id": "e3", "type": "Cutting",    "agent": "kim", "patient": "pipe7", "instrument": "saw1", "product": ["wp3"]},
    {"id": "e4", "type": "WireChange", "agent": "park", "patient": "saw1", "instrument": "wrench2"},
]

def history_of(thing):
    out = []
    for e in events:
        for role in ["agent", "patient", "instrument"]:
            if e.get(role) == thing:
                out.append((e["id"], e["type"], role))
        if thing in e.get("product", []):
            out.append((e["id"], e["type"], "product"))
    return out

for thing in ["saw1", "kim", "wp1"]:
    print(f"history of {thing}:")
    for eid, etype, role in history_of(thing):
        print(f"   {eid} {etype:10s} as {role}")

# %% [markdown]
# saw1 took part twice as an instrument and twice as a patient (inspected, wire replaced).
# wp1 (a waste piece) **came into being** as a product of e1. In waste tracking, asking "which operation, cutting which component, produced this piece?" is following these participation relations.

# %% [markdown]
# ## 5. The identity of events
#
# Apply chapter 10's lesson ("no entity without identity") to events and a hard question comes up:
# are "Brutus stabbed Caesar" and "Brutus killed Caesar" the same event?
#
# - **Davidson**: events are the same if they have **the same causes and effects** (later revised to: the same spatiotemporal region).
# - **Jaegwon Kim**: an event is a triple of (object, property, time). Different properties (stabbing ≠ killing) mean different events. Events become very numerous.
#
# In practice you have to fix **a business identity criterion**. For example: "one work permit number = one work event", "a change of cutting target = a new work event".
# Without one, the same job gets recorded twice, or different jobs get merged into one.

# %% [markdown]
# ## Wrapping up Part I
#
# Here are the philosophical distinctions of chapters 01–11 on one page. They ground every design judgment in Parts II–IV.
#
# | Ch. | Distinction | Where it shows up later |
# |---|---|---|
# | 01 | existence is quantification, not a property | whether something goes in the ABox (ch. 14) |
# | 02 | conceptualization vs. specification; axioms narrow interpretations | the very definition of an ontology |
# | 03 | substance vs. attribute, particular vs. universal | individuals/classes, qualities (ch. 17) |
# | 04 | categories; exclusivity and exhaustiveness | taxonomy checks, disjointness axioms (ch. 23) |
# | 05 | genus + differentia, primitive terms | defined classes, `equivalentClass` (ch. 15, 23) |
# | 06 | the status of universals | realist upper ontologies (ch. 17), all-models semantics (ch. 13) |
# | 07 | instance-of vs. subclass-of | `rdf:type` vs. `rdfs:subClassOf` (ch. 22) |
# | 08 | ontological commitment | existential restrictions ∃r.C (ch. 13), names = objects in the domain (ch. 19) |
# | 09 | mereology | transitive properties, property chains (ch. 24) |
# | 10 | identity criteria, 3D/4D | `owl:sameAs`, functional properties (ch. 24), continuants/occurrents (ch. 17) |
# | 11 | dependence, qualities/roles, events | BFO categories (ch. 17), OntoClean rigidity (ch. 18), event nodes (ch. 21) |
#
# ## Key points
#
# 1. Distinguish **specific dependence** (needs that very bearer: weight, role) from **generic dependence** (any one bearer will do: information content).
# 2. Realizables divide by their ground: physical makeup → **disposition**, designed purpose → **function**, external context → **role**.
# 3. Modeling a role as a kind (class) produces the error of an object changing kind when its status changes.
# 4. **Davidson's event semantics**: make events into individuals and modifier-dropping inferences come for free, and information can be added freely.
# 5. Things and events are linked by **participation** (agent, patient, instrument, product). A thing's history = the events it took part in.
#
# ## Questions to think about
#
# 1. What is a record "inspection result: no anomaly" about? A property of the inspection event, a quality of the equipment, or a separate information entity (a report)?
# 2. Is a steel pipe's "radioactive waste status" really a role? It is grounded in activation (a quality that resulted from realizing a disposition), so isn't it closer to a quality? How could you represent both aspects together?
#
# ## Exercises
#
# **Exercise 11-1.** Add "the empty space inside the containment building (void_1)" to `entities`. What does an empty space depend on? Specifically or generically? Add dependence relations so that `remove` behaves correctly.
#
# **Exercise 11-2.** Add event e2 ("Lee inspected saw1 in the containment building yesterday") to `facts_B`, and write a function that finds "every event that happened in the containment building yesterday".
#
# **Exercise 11-3.** Extend `history_of` into a function `origin_of(waste_piece)` that traces waste piece wp3 back to **which component was cut to produce it**.

# %%
# Space for exercises 11-1 to 11-3
