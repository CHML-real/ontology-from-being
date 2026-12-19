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
# # 03. Substance and attribute — Aristotle's ontological square
#
# **Learning goals**
# - Explain precisely the two criteria of *Categories* ch. 2: **"said of a subject"** and **"present in a subject"**.
# - Tell apart, with examples, the four cells: primary substance, secondary substance, particular attribute, universal attribute.
# - Understand how the idea "present in = ontological dependence" shows up in data models (entity vs. attribute value).
# - Implement **E. J. Lowe's four-category ontology**, a modern version of the square, and reason with its relations.
#
# ---
#
# ## Introduction
#
# One of the first decisions in data design is "should this be an **entity** or an **attribute (column)** of an entity?"
# A pump is an entity. Its rated flow looks like an attribute. But what if the rated flow is measured differently in each test and you need to keep the measurement history?
# Then you might have to make "flow measurement" an independent entity (a measurement record).
#
# The prototype of this problem is Aristotle's distinction between **substance** and **attribute (accident)**.
# Aristotle organized the distinction with just two criteria, and the four-cell table that results is still used, 2,300 years later, as the basic frame of formal ontology.

# %% [markdown]
# ## 1. Two criteria
#
# ### Criterion 1: "said of a subject"
#
# Can the thing **attach to something else as a predicate and say what it is**?
# In "Socrates is a human", "human" is said of Socrates. It is also said of Plato and of Aristotle.
# So what is "said of" something is **what can attach to many things in common = something universal**.
# Conversely, "Socrates" is not said of anything. There is nothing besides Socrates himself of which we could say "it is Socrates". It is **something particular**.
#
# ### Criterion 2: "present in a subject"
#
# Aristotle's definition runs:
#
# > By "present in a subject" I mean what is in something, **not as a part**, and **cannot exist separately** from what it is in.
#
# Split the two conditions.
# - **Not as a part**: a hand is "in" a body but is a part of it, so it is not "present in" in this sense.
# - **Cannot exist separately**: the whiteness of this sheet of paper cannot exist apart from this paper. Burn the paper and that whiteness is gone.
#
# So what is "present in" something is **what exists only by depending on something else = something dependent**.
# Today we call this **ontological dependence** (covered in detail in chapter 11).

# %% [markdown]
# ## 2. The four cells
#
# Crossing the two criteria gives four cells.
#
# |  | not present in (independent) | present in (dependent) |
# |---|---|---|
# | **not said of (particular)** | **primary substance** — this person, this horse, this pump | **particular attribute** — this whiteness of this paper, this knowledge of Socrates |
# | **said of (universal)** | **secondary substance** — human, animal, pump | **universal attribute** — whiteness, knowledge, weight |
#
# A bit more on each cell.
#
# **Primary substance.** What Aristotle took to exist most fundamentally.
# Everything else is either said of primary substances or present in them. "If primary substances did not exist, nothing else could exist."
# This is the concrete content of chapter 01's "being is said with reference to substance".
#
# **Secondary substance.** The species and genera that say **what** a primary substance is.
# "Human" is said of Socrates (universal) but is not "in" Socrates. Socrates being human is not a property he has; it is **what he is**.
#
# **Particular attribute.** This one property bound to a particular substance.
# Contemporary philosophy calls it a **trope** or **mode**; BFO (chapter 17) calls it a **quality**.
# "This weight of this pump" is a **different particular** from the weight of another pump, even if their values (500 kg) are the same.
#
# **Universal attribute.** A kind of property that can be present in many substances: "white", "weighing 500 kg".

# %% [markdown]
# ### Practice 1: a square classifier
#
# Answer two questions for each candidate (is it predicated of many things? does it exist only by depending on something else?) and the cell is fixed.

# %%
from dataclasses import dataclass

@dataclass
class Candidate:
    name: str
    said_of: bool      # can it be said of many objects as a predicate? (universality)
    present_in: bool   # does it exist only by being in something else? (dependence)

def square(c: Candidate) -> str:
    return {
        (False, False): "primary substance",
        (True,  False): "secondary substance",
        (False, True):  "particular attribute (trope)",
        (True,  True):  "universal attribute",
    }[(c.said_of, c.present_in)]

items = [
    Candidate("Socrates", False, False),
    Candidate("human", True, False),
    Candidate("this pale skin color of Socrates", False, True),
    Candidate("whiteness", True, True),
    Candidate("reactor pressure vessel RV-1", False, False),
    Candidate("reactor pressure vessel (kind)", True, False),
    Candidate("RV-1's current activation level", False, True),
    Candidate("being activated", True, True),
]
for c in items:
    print(f"{c.name:36s} → {square(c)}")

# %% [markdown]
# **A common misunderstanding.** "Universal = abstract, particular = concrete" is wrong.
# "This whiteness of Socrates" is particular but not a substance (it is dependent). "Human" is universal but not an attribute (it is a kind of substance).
# The two criteria are **independent axes**, which is why all four cells get filled. Miss that independence and you end up treating "kinds" and "properties" as the same thing (a typical error that OntoClean catches in chapter 18).

# %% [markdown]
# ## 3. A dependence experiment: what disappears when a substance is removed?
#
# The core of "present in" is **cannot exist separately**. Let's check it with a simulation:
# build a small world, remove a substance, and compare what disappears with it and what remains.

# %%
world = {
    "substances": {"saw1", "saw2", "pipe7"},
    # particular attributes (tropes): name → (bearer, universal attribute)
    "tropes": {
        "saw1_mass":  ("saw1", "Mass500kg"),
        "saw2_mass":  ("saw2", "Mass500kg"),
        "pipe7_mass": ("pipe7", "Mass80kg"),
        "pipe7_activation": ("pipe7", "Activated"),
    },
    # secondary substances (kinds): substance → kind
    "kinds": {"saw1": "WireSaw", "saw2": "WireSaw", "pipe7": "Pipe"},
}

def remove_substance(w, s):
    w2 = {
        "substances": w["substances"] - {s},
        "tropes": {t: v for t, v in w["tropes"].items() if v[0] != s},   # when the bearer goes, its tropes go
        "kinds": {k: v for k, v in w["kinds"].items() if k != s},
    }
    return w2

def report(w, title):
    universals_exemplified = sorted({u for (_, u) in w["tropes"].values()})
    kinds_exemplified = sorted(set(w["kinds"].values()))
    print(f"== {title} ==")
    print("  substances:", sorted(w["substances"]))
    print("  particular attributes:", sorted(w["tropes"]))
    print("  universal attributes exemplified:", universals_exemplified)
    print("  kinds exemplified:", kinds_exemplified)

report(world, "initial world")
w1 = remove_substance(world, "saw1")
report(w1, "after scrapping saw1")
w2 = remove_substance(w1, "pipe7")
report(w2, "after scrapping pipe7 too")

# %% [markdown]
# **Reading the result.**
# - When saw1 is removed, **the particular attribute saw1_mass disappears with it.** That is "present in" (dependence).
# - But **the universal Mass500kg is still exemplified**, because saw2 has the same weight.
# - When pipe7 is removed, Activated, Mass80kg and Pipe are no longer **exemplified by anything**.
#
# So: "in a world where nothing is activated, does the universal *being activated* still exist?"
# That is the problem of universals in chapter 06. Aristotle would say "no, universals exist only in particulars"; Plato would say "yes, universals exist independently".

# %% [markdown]
# ## 4. The square inside data models
#
# When we design relational databases or object models, we use the four cells without noticing.
#
# | Cell of the square | Common data representation |
# |---|---|
# | primary substance | a **row** in a table, an entity with a unique ID (saw1) |
# | secondary substance | **the table itself** or a type code (the WireSaw table) |
# | particular attribute | a **column value** in a row, or a measurement record (saw1's mass = 500) |
# | universal attribute | a **column definition** or a category of values (mass, "500 kg") |
#
# There is a trap in this mapping. Put a particular attribute in a column and it is **completely bound to that row**: it cannot carry information of its own (when was it measured, by whom, with what instrument, with what uncertainty?).
# Make the particular attribute **an independent entity (a trope)** and you can attach that information. Let's see the difference in code.

# %%
# Approach 1: particular attribute as a column value — simple, but no room for measurement context
saw_table = {"saw1": {"kind": "WireSaw", "mass_kg": 500}}

# Approach 2: particular attributes as independent entities — each trope carries its own information
quality_records = [
    {"id": "q1", "bearer": "saw1", "universal": "Mass", "value": 500, "unit": "kg",
     "measured_at": "2026-03-02", "method": "crane load cell", "uncertainty": 5},
    {"id": "q2", "bearer": "saw1", "universal": "Mass", "value": 512, "unit": "kg",
     "measured_at": "2026-11-20", "method": "crane load cell", "uncertainty": 5},
]

print("Approach 1: saw1 mass =", saw_table["saw1"]["mass_kg"], "kg (when? how? unknown)")
print("Approach 2: saw1 mass history")
for q in quality_records:
    print(f"   {q['measured_at']}  {q['value']} ± {q['uncertainty']} {q['unit']}  ({q['method']})")

# %% [markdown]
# What does the change in mass mean in approach 2? If replacing the wire really increased the weight, **the same substance saw1 had different particular attributes at different times**.
# A substance persists while its attributes change — which is why Aristotle characterized substance as "what can receive contrary attributes in turn" (continued in chapter 10, identity and persistence).

# %% [markdown]
# ## 5. A modern square: Lowe's four-category ontology
#
# The British philosopher E. J. Lowe (2006) refined Aristotle's square into the **four-category ontology**.
#
# |  | substantial | non-substantial |
# |---|---|---|
# | **particular** | Object | Mode (= trope) |
# | **universal** | Kind | Attribute |
#
# Lowe's contribution was to make the **relations** among the four categories clear.
#
# - **Instantiation**: object → kind (saw1 instantiates WireSaw), mode → attribute (saw1_mass instantiates Mass500kg)
# - **Characterization**: mode → object (saw1_mass characterizes saw1), attribute → kind (Mass characterizes WireSaw: the kind *wire saw* has mass)
# - **Exemplification**: object → attribute. Not a basic relation; it is **derived from the relations above**.
#
# Lowe's interesting claim is that exemplification is derived along **two routes**.
# 1. **Occurrent exemplification**: the object is characterized by a mode, and that mode instantiates an attribute → "this saw **actually weighs** 500 kg right now"
# 2. **Dispositional exemplification**: the object instantiates a kind, and that kind is characterized by an attribute → "this saw has a mass **because it is** a wire saw (it is the kind of thing that has one)"
#
# This is the distinction between "law-like, essential properties" and "contingent, current properties". In ontologies it appears as the distinction between **class-level axioms** (every WireSaw has a mass) and **individual-level facts** (saw1's mass is 500 kg).

# %% [markdown]
# ### Practice 2: reasoning with the four-category ontology

# %%
class FourCategoryOntology:
    def __init__(self):
        self.objects, self.kinds, self.modes, self.attributes = set(), set(), set(), set()
        self.inst = set()   # instantiation: (particular, universal)
        self.char = set()   # characterization: (non-substantial, substantial)

    def add(self, cat, name):
        getattr(self, cat).add(name)

    def instantiates(self, particular, universal):
        # category rule: objects instantiate only kinds, modes only attributes
        if particular in self.objects and universal not in self.kinds:
            raise ValueError(f"object {particular} can only instantiate kinds ({universal} is not a kind)")
        if particular in self.modes and universal not in self.attributes:
            raise ValueError(f"mode {particular} can only instantiate attributes ({universal} is not an attribute)")
        self.inst.add((particular, universal))

    def characterizes(self, nonsubstantial, substantial):
        ok = (nonsubstantial in self.modes and substantial in self.objects) or \
             (nonsubstantial in self.attributes and substantial in self.kinds)
        if not ok:
            raise ValueError(f"characterization category error: {nonsubstantial} → {substantial}")
        self.char.add((nonsubstantial, substantial))

    def exemplifies(self, obj):
        """Derive the attributes an object exemplifies, along both routes."""
        occurrent = {a for (m, o) in self.char if o == obj and m in self.modes
                       for (m2, a) in self.inst if m2 == m}
        dispositional = {a for (o, k) in self.inst if o == obj and k in self.kinds
                           for (a, k2) in self.char if k2 == k and a in self.attributes}
        return occurrent, dispositional

O = FourCategoryOntology()
for k in ["WireSaw", "Pipe"]: O.add("kinds", k)
for a in ["HasMass", "Mass500kg", "Activated", "Cuts"]: O.add("attributes", a)
for o in ["saw1", "pipe7"]: O.add("objects", o)
for m in ["saw1_mass", "pipe7_activation"]: O.add("modes", m)

O.instantiates("saw1", "WireSaw");  O.instantiates("pipe7", "Pipe")
O.instantiates("saw1_mass", "Mass500kg"); O.instantiates("pipe7_activation", "Activated")
O.characterizes("saw1_mass", "saw1"); O.characterizes("pipe7_activation", "pipe7")
O.characterizes("HasMass", "WireSaw"); O.characterizes("Cuts", "WireSaw"); O.characterizes("HasMass", "Pipe")

for obj in ["saw1", "pipe7"]:
    occ, disp = O.exemplifies(obj)
    print(f"{obj}: occurrent (actually, now) = {sorted(occ)}, dispositional (because of its kind) = {sorted(disp)}")

# %% [markdown]
# **Reading the result.**
# - saw1 **actually weighs** 500 kg (occurrent), and because it is a wire saw it **has a mass and is the kind of thing that cuts** (dispositional).
#   Even when it sits in storage cutting nothing, the dispositional exemplification of "cuts" remains.
# - pipe7 is activated right now (occurrent), but not **because it is** a pipe. So Activated does not appear among its dispositional exemplifications.
#
# We meet this difference again as **rigidity** in OntoClean (chapter 18) and as **class axioms vs. individual assertions** in OWL (chapter 23).
#
# Finally, let's see how violations of the category rules are caught.

# %%
try:
    O.instantiates("saw1", "Activated")     # an object tries to instantiate an 'attribute' directly
except ValueError as e:
    print("category error caught:", e)

try:
    O.characterizes("WireSaw", "saw1")      # a kind tries to characterize an object
except ValueError as e:
    print("category error caught:", e)

# %% [markdown]
# The first error is a very common modeling mistake in practice.
# Writing "pipe7 is an instance of Activated" (`pipe7 rdf:type ActivatedThing`) treats the **contingent state** of being activated as if it were the pipe's **kind**.
# Then, after decontamination removes the activation, pipe7 strangely becomes "a different kind of thing".
# How to handle this comes back in chapter 18 (OntoClean) and chapter 28 (designing "waste status" in the capstone).

# %% [markdown]
# ## Key points
#
# 1. Aristotle's two criteria: **said of = universality**, **present in = dependence**. The two axes are independent.
# 2. Four cells: primary substance (this saw), secondary substance (the kind *saw*), particular attribute (this weight of this saw), universal attribute (weight, being 500 kg).
# 3. A particular attribute disappears with its bearer. A universal attribute can go on being exemplified by other bearers.
# 4. Whether a particular attribute is a column value or an independent entity (trope/quality) is decided by **what you need to record about that attribute**.
# 5. Lowe's four categories: from instantiation and characterization, exemplification is derived along two routes, **occurrent** (actually, now) and **dispositional** (because of the kind).
# 6. Modeling a contingent state as a kind is a category error.
#
# ## Questions to think about
#
# 1. Which cell does "the customer's tier (VIP)" belong to? If the customer stops being VIP, is it the same customer?
# 2. Where would relations (e.g. saw1 cut pipe7) go in Lowe's system? Can relations also be split into particular relations (this cutting event) and universal relations (cutting)?
#
# ## Exercises
#
# **Exercise 3-1.** Add `saw3` (WireSaw, Mass500kg) to `world`, then remove saw2 and check whether Mass500kg is still exemplified. Write a function that removes every 500 kg saw, and write down how Aristotle and Plato would each answer "does Mass500kg exist?" at that point.
#
# **Exercise 3-2.** Add a hierarchy between `Kind`s (`WireSaw ⊑ CuttingDevice`) to `FourCategoryOntology`, and change `exemplifies` so that attributes characterizing a parent kind are also dispositionally exemplified by objects of the child kind.

# %%
# Space for exercises 3-1 and 3-2
