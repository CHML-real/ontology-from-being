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
# # 18. OntoClean — checking taxonomies with metaphysics
#
# **Learning goals**
# - Explain OntoClean's four meta-properties (**rigidity R, identity I, unity U, dependence D**) with definitions and examples.
# - Understand the **subsumption constraints** among meta-properties, and implement a checker that finds faulty is-a relations automatically.
# - Decide the **kind** of a property (type, role, phase, mixin…) from its combination of meta-properties, and extract a taxonomy's **backbone**.
# - Apply the standard repair strategies (split out a role, reverse the direction, resolve multiple inheritance).
#
# ---
#
# ## Introduction
#
# Look at this taxonomy. What's wrong with it?
#
# ```
# Equipment ─┬─ WireSaw
#            └─ SpareEquipment ── model of wire saw #2
# Person ── Worker ── Supervisor
# RadioactiveWaste ─┬─ SteelPipe
#                   └─ ConcreteDebris
# ```
#
# Intuitively it looks plausible. But if "a steel pipe is a kind of radioactive waste", does a steel pipe that is decontaminated and released from waste status **stop being a steel pipe**?
# If "a wire saw is a kind of equipment", what about a wire saw sitting in storage?
#
# In the early 2000s Nicola Guarino and Chris Welty proposed **OntoClean**, a methodology for finding errors like these systematically.
# The core idea: attach **metaphysical properties (meta-properties)** to each class (property), and check whether is-a relations respect **constraints** among them.
# Chapter 03's essence/accident, chapter 10's identity, chapter 09's unity and chapter 11's dependence all become design tools here.

# %% [markdown]
# ## 1. Rigidity (R)
#
# **Question: must everything that has this property have it for as long as it exists?**
#
# - **+R (rigid)**: everything with this property has it **essentially**. Lose it and it ceases to exist.
#   Examples: person, wire saw, steel pipe. If Socrates stopped being a person, he would no longer exist as Socrates.
# - **~R (anti-rigid)**: everything with this property **can lose it**.
#   Examples: student, worker, supervisor, radioactive waste (as a status). Every student can stop being a student.
# - **-R (non-rigid)**: essential for some things and not for others.
#   Example: hardness (essential for a diamond, accidental for a sponge cake).
#
# In modal logic (□ = necessarily, ◇ = possibly):
# - +R: □∀x (φ(x) → □φ(x))
# - ~R: □∀x (φ(x) → ◇¬φ(x))
#
# In Aristotle's terms from chapter 03, +R corresponds to **secondary substances (kinds)** and ~R to **accidents (statuses, roles)**.

# %% [markdown]
# ## 2. Identity (I)
#
# **Question: does this property give a criterion for telling whether its instances are the same or different?** (chapter 10)
#
# - **+I**: **carries** an identity criterion, whether inherited from a superclass or supplied itself.
#   Examples: person (we can judge "is this the same person?"), wire saw (serial number, continuity)
# - **+O**: **supplies** an identity criterion itself, introducing a new criterion not present in superclasses.
#   Examples: person is +O (biological continuity). Student is +I but -O (it just inherits person's criterion)
# - **-I**: no identity criterion.
#   Examples: red thing (there's no criterion for counting a red apple and a red car as "red things"), amounts of matter
#
# Classes carrying an identity criterion are called **sortals**. You can count "how many apples?", but for "how many red things?" you first have to decide what counts as one.

# %% [markdown]
# ## 3. Unity (U)
#
# **Question: is each instance of this property one complete whole?** (chapter 09's composition problem)
#
# - **+U**: every instance is a complete whole held together by a common unity criterion. Examples: wire saw (functional unity), person (biological unity)
# - **~U (anti-unity)**: instances are not complete wholes. Examples: amounts of matter (100 liters of water), concrete debris (could be lumps or powder)
# - **-U**: some instances are wholes and some aren't.

# %% [markdown]
# ## 4. Dependence (D)
#
# **Question: for an instance of this property to exist, must something else exist that is neither a part nor a constituent of it?** (chapter 11's external dependence)
#
# - **+D**: yes. Examples: student (needs a school), worker (needs an employer), radioactive waste (needs a regulatory determination and a process that produced it)
# - **-D**: no. Examples: person, steel pipe

# %% [markdown]
# ## 5. Subsumption constraints
#
# When superclass q subsumes subclass p (p ⊑ q, "every p is a q"), the following must hold.
#
# 1. **If q is ~R, p must be ~R.** → no rigid class under an anti-rigid one.
#    (Every p is essentially p, p ⊑ q, and q can be lost… then something could lose q without losing p, contradicting p ⊑ q.)
# 2. **If q is +I, p must be +I.** → identity criteria are inherited downward.
# 3. **If q is +U, p must be +U; if q is ~U, p must be ~U.**
# 4. **If q is +D, p must be +D.** → external dependence is inherited downward.
# 5. Two classes with different identity criteria can have no common subclass (**identity criteria clash**).
#
# Constraint 1 is the one that is violated most often and matters most.

# %% [markdown]
# ## 6. Practice 1: an OntoClean checker

# %%
META = {
    # class: dict(R, I, O, U, D)   (O: does it supply its own identity criterion?)
    "Entity":            dict(R="+R", I="-I", O="-O", U="-U", D="-D"),
    "PhysicalObject":    dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "Person":            dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "Worker":            dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "Supervisor":        dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "Equipment":         dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "SpareEquipment":    dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "WireSaw":           dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "SteelPipe":         dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "RadioactiveWaste":  dict(R="~R", I="-I", O="-O", U="~U", D="+D"),
    "ConcreteDebris":    dict(R="+R", I="-I", O="-O", U="~U", D="-D"),
    "AmountOfMatter":    dict(R="+R", I="-I", O="-O", U="~U", D="-D"),
    "RedThing":          dict(R="-R", I="-I", O="-O", U="-U", D="-D"),
}

def ontoclean_check(subclass_of, meta=META):
    problems = []
    for p, q in subclass_of:
        mp, mq = meta[p], meta[q]
        if mq["R"] == "~R" and mp["R"] != "~R":
            problems.append(("rigidity", p, q, f"{p}({mp['R']}) ⊑ {q}({mq['R']}): rigid/non-rigid class under an anti-rigid class"))
        if mq["I"] == "+I" and mp["I"] != "+I":
            problems.append(("identity", p, q, f"{p}({mp['I']}) ⊑ {q}({mq['I']}): the subclass lacks the superclass's identity criterion"))
        if (mq["U"] == "+U" and mp["U"] != "+U") or (mq["U"] == "~U" and mp["U"] != "~U"):
            problems.append(("unity", p, q, f"{p}({mp['U']}) ⊑ {q}({mq['U']}): unity mismatch"))
        if mq["D"] == "+D" and mp["D"] != "+D":
            problems.append(("dependence", p, q, f"{p}({mp['D']}) ⊑ {q}({mq['D']}): the subclass lacks the superclass's external dependence"))
    return problems

naive_hierarchy = [
    ("WireSaw", "Equipment"),
    ("SpareEquipment", "Equipment"),
    ("Supervisor", "Worker"),
    ("Person", "Worker"),                   # 'every person is a worker'?
    ("SteelPipe", "RadioactiveWaste"),
    ("ConcreteDebris", "RadioactiveWaste"),
    ("Equipment", "PhysicalObject"),
]
for kind, p, q, msg in ontoclean_check(naive_hierarchy):
    print(f"[{kind}] {msg}")

# %% [markdown]
# ### Interpreting the violations
#
# - **WireSaw ⊑ Equipment** (rigidity, dependence): a wire saw is a wire saw even in storage, even when nobody uses it (+R). "Equipment" is **a role based on use** (~R). Put a kind under a role and the wire saw would stop being a wire saw the moment it loses the equipment role.
# - **Person ⊑ Worker** (rigidity, dependence): the direction is reversed. "Every worker is a person" (Worker ⊑ Person) is right.
# - **SteelPipe ⊑ RadioactiveWaste** (rigidity, unity, dependence): exactly the question from the introduction. Waste is a **status the pipe has**.
# - **ConcreteDebris ⊑ RadioactiveWaste** (rigidity, dependence): some concrete debris isn't activated. Unity (~U) matches, but rigidity fails.
#
# Note what passed as well. **Supervisor ⊑ Worker** (anti-rigid under anti-rigid) and **Equipment ⊑ PhysicalObject** (anti-rigid under rigid) are allowed. All equipment is a physical object, but not all physical objects are equipment.

# %% [markdown]
# ## 7. Deciding the kind of a property from its meta-properties
#
# Guarino and Welty divided properties into kinds by their combination of meta-properties. This tells you **where to put** each class in a design.
#
# | Kind | Meta-properties | Examples | Place in the taxonomy |
# |---|---|---|---|
# | **type** | +O +I +R | person, wire saw, steel pipe | the core of the **backbone** |
# | **quasi-type** | -O +I +R | invertebrate, herbivore | supports the backbone |
# | **material role** | -O +I ~R +D | student, worker, equipment, supervisor | under a type, or split out as a role |
# | **phased sortal** | -O +I ~R -D | caterpillar/butterfly, child, building under construction | under a type (life stages) |
# | **mixin** | -I ~R or -R | customer (could be a person or a company) | linked with multiple inheritance |
# | **category** | -I +R | material entity, abstract object | top level (BFO etc.) |
# | **attribution** | -I -R -D | red thing, big thing | not a class — a quality |

# %%
def property_kind(m):
    R, I, O, D = m["R"], m["I"], m["O"], m["D"]
    if I == "+I" and R == "+R":
        return "type" if O == "+O" else "quasi-type"
    if I == "+I" and R == "~R":
        return "material role" if D == "+D" else "phased sortal"
    if I == "-I" and R == "+R":
        return "category"
    if I == "-I" and R in ("~R", "-R") and D == "-D":
        return "attribution"
    return "mixin / other"

for c, m in META.items():
    print(f"{c:17s} → {property_kind(m)}")

# %% [markdown]
# `Entity`, `ConcreteDebris` and `AmountOfMatter` come out as "category". Things that are rigid without an identity criterion — top-level categories or **kinds of stuff** (concrete, water) — go in this cell. Stuff is measured ("how much"), not counted ("how many").
#
# `RedThing` was judged "attribution". Instead of making **red things** a class in the taxonomy, represent redness as a **color quality** the object has (chapter 03's tropes, chapter 17's BFO quality).
# `RadioactiveWaste` came out as mixin/other: an anti-rigid property with no identity criterion — a **status** attached to things that could be steel pipes, concrete or work clothes. That's a signal to split it out as a role.

# %% [markdown]
# ## 8. The backbone taxonomy
#
# An important practical recommendation of OntoClean: first build a **backbone made only of rigid sortals (+R +I)**, then attach roles, phases and attributions to it **as side branches**.
# The backbone says what an object is (its identity); the side branches say what situation it is in.
# An object stays at one place in the backbone for life and moves between side branches.

# %%
import networkx as nx
import matplotlib.pyplot as plt

fixed_hierarchy = [
    ("Person", "PhysicalObject"), ("WireSaw", "PhysicalObject"), ("SteelPipe", "PhysicalObject"),
    ("Worker", "Person"), ("Supervisor", "Worker"),
    ("Equipment", "PhysicalObject"), ("SpareEquipment", "Equipment"),
    ("ConcreteDebris", "AmountOfMatter"),
]
print("check of the fixed hierarchy:", ontoclean_check(fixed_hierarchy) or "no violations ✔")

backbone = [c for c in META if META[c]["R"] == "+R" and META[c]["I"] == "+I"]
print("backbone classes (+R +I):", backbone)

G = nx.DiGraph(); G.add_edges_from(fixed_hierarchy)
colors = ["#a7d3e8" if n in backbone else "#f4c7a1" for n in G.nodes]
plt.figure(figsize=(8, 5))
pos = nx.spring_layout(G, seed=4, k=1.2)
nx.draw(G, pos, with_labels=True, node_color=colors, node_size=2400, font_size=8, arrows=True)
plt.title("Fixed hierarchy (blue: backbone rigid sortals, orange: roles/others)")
plt.show()

# %% [markdown]
# In the figure, blue nodes (the backbone) say what an object is; orange nodes (Worker, Equipment, etc.) say what situation it is in.
# Equipment under PhysicalObject is still allowed, but **WireSaw has moved from under Equipment to under PhysicalObject**.
# How do we say "this wire saw is currently in use as equipment"? There are two ways.
# 1. Multiple classification: saw1 ∈ WireSaw, saw1 ∈ Equipment (keeping Equipment as an anti-rigid class)
# 2. Split out a role: saw1 ∈ WireSaw, saw1 bearer_of equipment_role_1 (the BFO way, chapter 17)
#
# The second is stricter, and lets you attach start/end times and source documents to the role (chapter 11, section 2).

# %% [markdown]
# ## 9. Practice 2: suggesting fixes for violations
#
# Let's write a function that suggests the standard fix for each kind of violation.
# Rigidity violations have two typical remedies: **split out a role**, or, if it was simply **written backwards**, reverse it.
# Which is right needs someone who knows the meaning, so the function only shows candidates that pass the constraints.

# %%
def suggest_fix(kind, p, q):
    mp, mq = META[p], META[q]
    if kind == "rigidity":
        reversed_ok = not ontoclean_check([(q, p)])
        msg = (f"split out a role: move {p} out from under {q} to the backbone (e.g. PhysicalObject), and "
               f"express it as 'instance of {p} bearer_of {q}Role' or with multiple classification")
        if reversed_ok:
            msg += f"\n     (or reversing to {q} ⊑ {p} passes the constraints — check whether 'every {q} is a {p}' is true in meaning)"
        return msg
    if kind == "identity":
        return f"if {p} has no identity criterion it can't be under {q}: move {p} under a -I category such as amount of matter"
    if kind == "dependence":
        return f"if {q} is externally dependent (+D), {q} is probably a role: fix together with the rigidity violation"
    if kind == "unity":
        return f"{p} and {q} differ in unity: don't mix masses (~U) and individuals (+U) in one hierarchy"
    return "needs review"

seen = set()
for kind, p, q, msg in ontoclean_check(naive_hierarchy):
    if (p, q) in seen: continue
    seen.add((p, q))
    print(f"{p} ⊑ {q}\n   → {suggest_fix(kind, p, q)}")

# %% [markdown]
# ## 10. Limits and significance of OntoClean
#
# **Limits**
# - Assigning meta-property values is itself a **philosophical judgment**. Debates arise like "is radioactive waste really anti-rigid? Isn't high-level waste effectively waste forever?"
# - Intuitions about modality (□, ◇) can differ from person to person.
# - Assigning meta-properties to every class of a large ontology is expensive, so it's often applied only to the core hierarchy.
#
# **Significance**
# - Metaphysical distinctions more than 2,000 years old (essence/accident, identity, unity, dependence) become **tools for catching real design errors**.
# - Assigning meta-properties makes designers ask "what exactly is this class?", which by itself raises model quality.
# - BFO's role/object distinction (chapter 17) and the capstone's "waste status" design (chapter 28) both agree with OntoClean's conclusions.

# %% [markdown]
# ## Wrapping up Part II
#
# Chapters 12–18 gave us the tools for moving philosophical distinctions into computable form.
#
# - **Ch. 12, first-order logic**: models, the definition of entailment. The standard for all inference
# - **Ch. 13, ALC**: concepts as sets. The vacuous truth of ∀
# - **Ch. 14, TBox/ABox**: knowledge bases and reasoning tasks. Open world, no UNA
# - **Ch. 15, EL classifier**: definitions make classifications. Justification tracking
# - **Ch. 16, tableau**: proving by trying to build counter-models. Branching and blocking
# - **Ch. 17, BFO**: categories and relation constraints common to every domain
# - **Ch. 18, OntoClean**: checking taxonomies with meta-properties
#
# Part III does the same things with W3C standards (RDF, OWL, SHACL) and real libraries. Having built them yourself, you'll know what the standard tools are doing inside.

# %% [markdown]
# ## Key points
#
# 1. **Rigidity (R)**: does losing it end existence (+R kinds) or can it be lost (~R roles, statuses)?
# 2. **Identity (I/O)**: does it carry/supply a criterion of sameness? The condition for being a sortal.
# 3. **Unity (U)**: is each instance a complete whole? **Dependence (D)**: must something external exist?
# 4. Core constraint: **no rigid class under an anti-rigid class.** Identity, unity and dependence are inherited downward.
# 5. Combinations decide kinds: type, quasi-type, material role, phase, mixin, category, attribution.
# 6. **Backbone = rigid sortals (+R +I).** Attach roles, phases and attributions as side branches, or split them out as role individuals.
#
# ## Questions to think about
#
# 1. "Student" is anti-rigid but "child" is a phased sortal. Both can be lost — what's the difference? (Hint: dependence D.)
# 2. If you created a class "plant equipment slated for decommissioning", what would its meta-properties be? Where should it go in the taxonomy?
#
# ## Exercises
#
# **Exercise 18-1.** Assign meta-properties to the following classes and classify them with `property_kind`: Customer, DecontaminatedPipe, RemotelyOperable, ControlledArea. Do any results go against your intuition?
#
# **Exercise 18-2.** Add four classes to `META`, build a hierarchy with deliberate OntoClean violations, find them with the checker, and fix them as `suggest_fix` suggests.
#
# **Exercise 18-3.** Add a check for constraint 5 (no common subclass of two classes with different identity criteria). E.g. warn if `Customer` is a common subclass of `Organization` (+O, identity by company registration number) and `Person` (+O, biological continuity).

# %%
# Space for exercises 18-1 to 18-3
