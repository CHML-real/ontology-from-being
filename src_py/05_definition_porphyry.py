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
# # 05. The theory of definition — Porphyry's tree and the five predicables
#
# **Learning goals**
# - Distinguish the **five predicables (genus, species, differentia, property, accident)** as laid out by Porphyry.
# - Understand definition by "genus + differentia", and check in code the rules of good definition (neither too broad nor too narrow, not circular, essential).
# - Implement Porphyry's tree, and see why the tree has to become a graph (a DAG) once multiple inheritance appears.
# - Preview how this way of defining connects to OWL `equivalentClass` definitions.
#
# ---
#
# ## Introduction
#
# Every class in an ontology needs a **definition**. But what is a good definition?
# "Wire saw: wire saw equipment" is useless (circular). "Wire saw: a device that cuts something" is too broad (it includes plasma torches).
# "Wire saw: a diamond-bead wire saw made by company X" is too narrow.
#
# For nearly 2,000 years Western logic taught one principle: "define by **proximate genus + differentia**".
# Its direct source is the *Isagoge* (Introduction) of the 3rd-century Neoplatonist Porphyry.
# It was written as an introduction to Aristotle's *Categories*, and throughout the Middle Ages it was the first volume of the logic curriculum.

# %% [markdown]
# ## 1. The five predicables
#
# Porphyry sorted the **ways in which** one thing can be said of another into five.
# If the categories of chapters 03–04 were about "what we say of something", the predicables are about "**in what relation** we say it".
#
# **① Species (eidos).** The closest universal that says what an individual is.
# Socrates → "is a human".
#
# **② Genus (genos).** A wider universal that says what things of different species are.
# Human, horse, ox → "is an animal". A genus contains several species.
#
# **③ Differentia (diaphora).** The essential feature that distinguishes one species from others in the same genus.
# "Rational", which distinguishes humans among animals.
#
# **④ Property (proprium, idion).** A feature that is not the essence but belongs **necessarily and only** to the species.
# Only humans, and all humans, "can laugh" (Porphyry's example). A property has the same extension as the species but does not say **what** the species is; it follows from the essence (rationality).
#
# **⑤ Accident (symbebekos).** A feature that may or may not be present. Socrates "is sitting", "is pale".
#
# Why does this matter?
# **A definition should contain only genus and differentia.** Define by a property and you get the extension right but miss the essence; define by an accident and even the extension is wrong.
#
# | Predicable | Same extension as the species? | Says the essence? | Used in definitions? |
# |---|---|---|---|
# | genus | no (wider) | yes (in part) | yes |
# | differentia | mostly yes | yes | yes |
# | property | yes | no | no |
# | accident | no | no | no |

# %% [markdown]
# ### Practice 1: telling the five predicables apart
#
# To decide which predicable a feature is, ask three things:
# (a) Does it belong to **every** member of the species? (b) Does it belong **only** to members of the species? (c) Does it say **what** the species is (is it essential)?
# The third question needs human judgment, so it is an input.

# %%
def predicable(feature, species, world, essential):
    members = {x for x, kinds in world["kinds"].items() if species in kinds}
    has = {x for x, feats in world["features"].items() if feature in feats}
    all_members = members <= has          # (a)
    only_members = has <= members         # (b)
    if feature in world["genera"].get(species, []):
        return "genus"
    if all_members and only_members:
        return "differentia" if essential else "property (proprium)"
    if all_members and essential:
        return "essential feature of the genus (wider scope)"
    return "accident"

world = {
    "kinds": {"saw1": {"WireSaw"}, "saw2": {"WireSaw"}, "torch1": {"PlasmaTorch"}, "grinder1": {"Grinder"}},
    "genera": {"WireSaw": ["CuttingDevice"]},
    "features": {
        "saw1":   {"CuttingDevice", "cuts_with_moving_wire", "can_cut_concrete", "painted_yellow", "makes_noise"},
        "saw2":   {"CuttingDevice", "cuts_with_moving_wire", "can_cut_concrete", "makes_noise"},
        "torch1": {"CuttingDevice", "makes_noise"},
        "grinder1": {"CuttingDevice", "makes_noise"},
    },
}

for feat, ess in [("CuttingDevice", True), ("cuts_with_moving_wire", True),
                  ("can_cut_concrete", False), ("painted_yellow", False), ("makes_noise", False)]:
    print(f"{feat:22s} → {predicable(feat, 'WireSaw', world, ess)}")

# %% [markdown]
# **Reading the result.**
# - `cuts_with_moving_wire` belongs to every wire saw, only to wire saws, and says **what** a wire saw is → differentia.
# - `can_cut_concrete` has the same extension as wire saw in this small world but does not say what a wire saw is. It is a capacity that **follows from** cutting with a wire → property.
#   (In the real world water jets also cut concrete, so it is not even a property. Judgments of property depend on the scope of the world.)
# - `painted_yellow` is an accident. Define by it and saw2 stops being a wire saw.
# - `makes_noise` belongs to every wire saw but also to other devices → accident (by this table). Strictly, it is closer to a feature shared at the level of the genus *cutting device*.

# %% [markdown]
# ## 2. Rules of good definition
#
# The rules traditional logic taught are roughly these.
#
# 1. **The extension must match**: the definiens must apply to exactly the same objects as the definiendum. Neither too broad nor too narrow.
# 2. **No circularity**: do not use the word being defined inside its definition (directly or indirectly).
# 3. **Not negative**: avoid defining by "what is not …" where possible. ("A plant is a living thing that is not an animal" — what about fungi?)
# 4. **Say the essence**: by genus and differentia, not by properties or accidents.
# 5. **Use better-known words**: the definiens should not be harder than the definiendum.
#
# Rules 1 and 2 can be checked by machine.

# %% [markdown]
# ### Practice 2: checking extension — too broad, too narrow

# %%
devices = {
    "saw1":    {"type": "WireSaw",     "cuts": True,  "wire": True,  "diamond": True,  "maker": "A"},
    "saw2":    {"type": "WireSaw",     "cuts": True,  "wire": True,  "diamond": False, "maker": "B"},
    "torch1":  {"type": "PlasmaTorch", "cuts": True,  "wire": False, "diamond": False, "maker": "C"},
    "winch1":  {"type": "Winch",       "cuts": False, "wire": True,  "diamond": False, "maker": "A"},
}
true_extension = {n for n, d in devices.items() if d["type"] == "WireSaw"}

candidate_definitions = {
    "device that cuts":                      lambda d: d["cuts"],
    "device that has a wire":                lambda d: d["wire"],
    "diamond wire device made by A":         lambda d: d["wire"] and d["diamond"] and d["maker"] == "A",
    "device that cuts with a wire (g + d)":  lambda d: d["cuts"] and d["wire"],
}

def check_extension(defn):
    ext = {n for n, d in devices.items() if defn(d)}
    too_broad = ext - true_extension
    too_narrow = true_extension - ext
    verdict = "✔ extension matches" if not too_broad and not too_narrow else \
              (f"too broad {sorted(too_broad)}" if too_broad else "") + \
              (f" too narrow {sorted(too_narrow)}" if too_narrow else "")
    return verdict

for name, defn in candidate_definitions.items():
    print(f"{name:38s} → {check_extension(defn)}")

# %% [markdown]
# "Device that cuts" has a genus but no differentia, so it is too broad. "Device that has a wire" has only a differentia candidate and no genus, so it pulls in the winch.
# This shows why the structure **"the genus sets the range, the differentia narrows it"** is needed.
#
# But an extension check is only valid **within the data we have**. If some other "device that cuts with a wire" shows up (say, a wire EDM machine), even "device that cuts with a wire" can become too broad.
# Remember that a definition is a claim about **the whole domain**, not about your data.

# %% [markdown]
# ### Practice 3: finding circular definitions
#
# Build a graph of which terms each glossary definition refers to, and look for **cycles**.
# You can use this to check a real company glossary.

# %%
import re
import networkx as nx

glossary = {
    "cutting device": "a device that separates an object into two or more pieces",
    "wire saw":       "a cutting device that cuts with a wire",
    "wire":           "the steel strand used in a wire saw",              # ← refers to wire saw
    "diamond bead":   "a diamond cutting bead threaded on a wire",
    "device":         "a machine or tool used for work",
    "machine":        "a powered device",                                   # ← refers to device
}

def mentions(definition, term):
    """Does the definition mention `term` as a whole phrase (not inside a longer glossary term)?"""
    longer = [t for t in glossary if t != term and term in t]
    text = definition
    for t in longer:
        text = text.replace(t, "")        # 'device' inside 'cutting device' does not count as 'device'
    return re.search(rf"\b{re.escape(term)}\b", text) is not None

G = nx.DiGraph()
for term, definition in glossary.items():
    for other in glossary:
        if other != term and mentions(definition, other):
            G.add_edge(term, other)

cycles = list(nx.simple_cycles(G))
print("definition references:", sorted(G.edges()))
print("circular definitions:", cycles if cycles else "none")

# %% [markdown]
# Two cycles come out.
# - **wire ↔ wire saw**: a wire saw is defined by the wire, and the wire by the wire saw. Define the wire independently of the saw, e.g. "a high-strength steel strand".
# - **device ↔ machine**: cycles like this are very common in real dictionaries. Eventually you need **primitive terms** that are accepted without definition.
#
# The existence of primitive terms shows up in ontologies as the distinction between **primitive classes (necessary conditions only)** and **defined classes (necessary and sufficient conditions)** (chapters 13–15).
# Not everything can be defined. What to leave primitive is the designer's choice.

# %% [markdown]
# ## 3. Porphyry's tree
#
# Porphyry presented the category of substance as repeatedly divided in two by differentiae; in the Middle Ages this was drawn as a tree.
#
# ```
# Substance ─corporeal─▶ Body ─animate─▶ Living ─sentient─▶ Animal ─rational─▶ Human ─▶ Socrates, Plato
#    └incorporeal          └inanimate       └insentient        └irrational
# ```
#
# Some terms:
# - **Highest genus (summum genus)**: has no genus above it. Here, "substance". It cannot be defined (there is no genus above). → the categories themselves are the highest genera.
# - **Lowest species (infima species)**: has no species below it. Here, "human". Below it there are only individuals.
# - **Intermediate genus/species**: a species relative to what is above, a genus relative to what is below. "Animal" is a species of living thing and the genus of human.
#
# Definitions fall out of this tree **automatically**: the definition of a node = its parent (the proximate genus) + the differentia used to come down to it.

# %%
class TreeNode:
    def __init__(self, name, differentia=None, parent=None):
        self.name, self.differentia, self.parent = name, differentia, parent
        self.children = []
        if parent:
            parent.children.append(self)

    def ancestors(self):
        node, out = self.parent, []
        while node:
            out.append(node); node = node.parent
        return out

    def definition(self):
        if not self.parent:
            return f"{self.name}: highest genus — no genus above it, so it cannot be defined"
        return f"{self.name} = {self.differentia} {self.parent.name}"

    def full_definition(self):
        chain = [self] + self.ancestors()
        diffs = [n.differentia for n in chain if n.differentia]
        return f"{self.name} = " + ", ".join(reversed(diffs)) + f" {chain[-1].name}"

    def role(self):
        if not self.parent: return "highest genus"
        if not self.children: return "lowest species"
        return "intermediate"

substance = TreeNode("Substance")
body      = TreeNode("Body", "corporeal", substance)
spirit    = TreeNode("Incorporeal", "incorporeal", substance)
living    = TreeNode("Living", "animate", body)
mineral   = TreeNode("Inanimate", "inanimate", body)
animal    = TreeNode("Animal", "sentient", living)
plant     = TreeNode("Plant", "insentient", living)
human     = TreeNode("Human", "rational", animal)
beast     = TreeNode("Beast", "irrational", animal)

for n in [substance, body, living, animal, human, plant]:
    print(f"[{n.role():14s}] {n.definition()}")
print()
print("spelled-out definition:", human.full_definition())

# %% [markdown]
# ### Drawing the tree

# %%
import matplotlib.pyplot as plt

individuals = {"Socrates": "Human", "Plato": "Human", "Bucephalus": "Beast"}

T = nx.DiGraph()
def add_edges(node):
    for c in node.children:
        T.add_edge(node.name, c.name); add_edges(c)
add_edges(substance)
for ind, cls in individuals.items():
    T.add_edge(cls, ind)

def tree_layout(G, root):
    pos, next_x = {}, [0]
    def place(n, depth):
        kids = list(G.successors(n))
        if not kids:
            pos[n] = (next_x[0], -depth); next_x[0] += 1
        else:
            for k in kids: place(k, depth + 1)
            pos[n] = (sum(pos[k][0] for k in kids) / len(kids), -depth)
    place(root, 0)
    return pos

plt.figure(figsize=(10, 6))
nx.draw(T, tree_layout(T, "Substance"), with_labels=True, node_size=1800, font_size=8,
        node_color=["#f4c7a1" if n in individuals else "#a7d3e8" for n in T.nodes])
plt.title("Tree of Porphyry (blue: genera/species, orange: individuals)")
plt.show()

# %% [markdown]
# ## 4. The limits of the tree: multiple inheritance
#
# Porphyry's tree is beautiful, but apply it to a real domain and problems show up at once.
#
# 1. **Multiple inheritance**: a bat is a mammal and also "something that can fly". In a tree each node has one parent, so you can't say both.
# 2. **Arbitrary choice of differentiae**: you could divide humans not as "rational animals" but as "featherless bipeds" (the definition attributed to Plato). Who decides which is essential?
# 3. **Forced dichotomy**: must every genus be split in two?
#
# In engineering ontologies, problem 1 is decisive. A device is "a metal device by material" and "a cutting device by function" (the facets of chapter 04).
# So modern ontologies use not trees but **directed acyclic graphs (DAGs)**.

# %%
taxonomy = nx.DiGraph()   # edge direction: child → parent
taxonomy.add_edges_from([
    ("Mammal", "Animal"), ("Animal", "PhysicalObject"), ("FlyingThing", "PhysicalObject"),
    ("Bat", "Mammal"), ("Bat", "FlyingThing"), ("Sparrow", "FlyingThing"), ("Human", "Mammal"),
    # multiple inheritance in the equipment domain
    ("DiamondWireSaw", "CuttingDevice"), ("DiamondWireSaw", "RemoteOperableDevice"),
    ("CuttingDevice", "PhysicalObject"), ("RemoteOperableDevice", "PhysicalObject"),
])
print("all superclasses of Bat:", sorted(nx.descendants(taxonomy, "Bat")))
print("all superclasses of DiamondWireSaw:", sorted(nx.descendants(taxonomy, "DiamondWireSaw")))
print("is it a tree?", nx.is_tree(taxonomy.to_undirected()), "/ is it acyclic?", nx.is_directed_acyclic_graph(taxonomy))

# %% [markdown]
# **Why are cycles forbidden?** If A ⊑ B and B ⊑ A, then A and B are the same class (antisymmetry, chapter 09).
# A cycle in a taxonomy means you either made the same concept twice under two names by mistake, or wrote a non-is-a relation as is-a.
# You can add a cycle check to taxonomy reviews like this.

# %%
broken = taxonomy.copy()
broken.add_edge("PhysicalObject", "DiamondWireSaw")   # written backwards by mistake
try:
    cycle = nx.find_cycle(broken)
    print("cycle found in the taxonomy:", cycle)
except nx.NetworkXNoCycle:
    print("no cycle")

# %% [markdown]
# ## 5. Preview: genus + differentia in OWL
#
# Porphyry's definition "human = rational animal" is written in OWL (chapter 23) like this:
#
# ```turtle
# ex:Human owl:equivalentClass [
#     owl:intersectionOf ( ex:Animal                                   # genus
#                          [ a owl:Restriction ;                        # differentia
#                            owl:onProperty ex:hasCapacity ;
#                            owl:someValuesFrom ex:Reason ] ) ] .
# ```
#
# `equivalentClass` states **necessary and sufficient conditions**. It says both "every human is a rational animal" (necessary) and "every rational animal is a human" (sufficient).
# So when a reasoner finds an animal with a capacity for reason, it classifies it as human **on its own**. The definition becomes a classifier (implemented in chapter 15).

# %% [markdown]
# ## Key points
#
# 1. The five predicables: **genus, species, differentia, property, accident**. Definitions use only genus and differentia.
# 2. A property can have the same extension and still not be the essence. An accident doesn't even match the extension.
# 3. A good definition: matching extension (neither too broad nor too narrow), non-circular, essential, positive, in better-known words.
# 4. Extension checks and circularity checks can be automated. But extension checks are valid only within the scope of your data.
# 5. Not everything can be defined. You need **primitive terms** → primitive classes vs. defined classes.
# 6. Porphyry's tree cannot express multiple inheritance. Modern ontologies use **DAGs**, and a cycle signals an error.
#
# ## Questions to think about
#
# 1. Suppose "human = rational animal" and "human = animal that can laugh" have the same extension. Is there any difference between them for a machine (a reasoner)? If not, what use is the notion of "essence" in ontology engineering?
# 2. If you built a Porphyrian tree of grammar terms (parts of speech, sentence constituents), where would you need multiple inheritance?
#
# ## Exercises
#
# **Exercise 5-1.** Add a wire EDM machine (`type: "WireEDM"`, cuts metal with a wire) to `devices`, confirm that "device that cuts with a wire" becomes too broad, then fix the differentia until the extension matches again.
#
# **Exercise 5-2.** Fix the definitions of "wire" and "machine" in the circularity glossary so the cycles disappear, and mark which terms you left as primitives.
#
# **Exercise 5-3.** Build a Porphyrian tree of at least three levels for a domain you care about and print `full_definition()` for every node. Find one concept that needs multiple inheritance and move it into the `taxonomy` graph.

# %%
# Space for exercises 5-1 to 5-3
