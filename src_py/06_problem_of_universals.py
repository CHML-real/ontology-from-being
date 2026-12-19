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
# # 06. The problem of universals — are classes real?
#
# **Learning goals**
# - Explain the problem of the "one over many".
# - Distinguish Platonic realism, Aristotelian realism, conceptualism and the forms of nominalism (predicate, class, resemblance, trope).
# - Build programs that classify the same objects as a realist and as a resemblance nominalist, and see the differences in **direction of explanation** and **order dependence**.
# - See the weakness of class nominalism (different properties with the same extension), and preview how description logic avoids it with the notion of **all models**.
#
# ---
#
# ## Introduction
#
# When we create the class `WireSaw` in an ontology, what are we creating?
#
# - Are we naming and pointing to **a kind, wire saw**, that already exists in the world?
# - Or are we making **a label that bundles similar objects** for our convenience?
#
# This seems irrelevant to practice, but it changes the direction of a design a lot.
# BFO (chapter 17) professes realism: "an ontology's classes should reflect real universals".
# Clustering in machine learning or tagging systems, on the other hand, is closer to the nominalist picture of "bundles of similar things".
# And OWL's own semantics interprets classes as **sets**, which is philosophically close to "class nominalism".
#
# This chapter follows the most famous debate of medieval philosophy, **the problem of universals**, and thinks about the ontological status of the thing called a class.

# %% [markdown]
# ## 1. The problem: one over many
#
# There is a red apple, a red rose and a red traffic light. Three different things **have the same thing (red)**.
# We say this very naturally: "All three are red." "The three are the same color."
#
# But what is this "same thing"?
# The apple's red is in the apple, the rose's red is in the rose. They are spatially apart.
# If it is nevertheless "the same" red, then one thing is **in many places at once**.
# This is the problem of the **one over many**: what is the one thing common to many?
#
# Porphyry famously posed it as three questions at the start of the *Isagoge*, then set it aside as "too deep to deal with here":
# 1. Do genera and species **really exist**, or only in thought?
# 2. If they exist, are they **corporeal** or incorporeal?
# 3. Do they exist **apart from** sensible things or **in** them?
#
# Medieval philosophers wrestled with these three questions for nearly a thousand years.

# %% [markdown]
# ## 2. The positions
#
# ### Platonic realism (ante rem, "before the thing")
# Universals exist **independently** of particular things. Redness itself exists even if nothing is red.
# Particular things have their properties by "participating" in universals.
# - Strength: explains truths that seem independent of particular cases, like mathematical truths and laws.
# - Weakness: hard to explain **where and how** these independent universals exist, and what "participation" means. (Plato himself raised this weakness in the *Parmenides* with the "third man argument".)
#
# ### Aristotelian realism (in re, "in the thing")
# Universals exist, but **only in particular things**. If nothing is red, there is no redness.
# Chapter 03's experiment (remove the last activated pipe and "Activated" is no longer exemplified) is a picture of this position.
# In modern times D. M. Armstrong carried it on with a theory of "sparse" universals that accepts only the **few fundamental universals** science discovers (mass, charge and so on).
#
# ### Conceptualism (post rem, "after the thing")
# Universals exist only as **concepts in the mind**. "Red" is a concept we abstract from seeing many red things.
# - Weakness: then why do we put apples and roses under the same concept but not apples and bananas? Shouldn't there be some ground outside the mind?
#
# ### Nominalism
# **Only particulars** exist. Universals are not real. Ockham, of Ockham's razor ("do not multiply entities beyond necessity"), is the classic representative.
# Nominalism has several branches, each explaining the one-over-many differently.
#
# | Branch of nominalism | What "a and b are both red" really amounts to |
# |---|---|
# | predicate nominalism | the **word** "red" applies to both |
# | concept nominalism | both fall under the **concept** red |
# | class nominalism | both are members of the **set** of red things |
# | resemblance nominalism | the two **resemble each other** (and other red things) |
# | trope theory | a's red trope and b's red trope **exactly resemble** each other (chapter 03's particular attributes) |

# %% [markdown]
# ## 3. Practice 1: realism vs. resemblance nominalism
#
# Let's classify the same particulars from the two positions. The particulars only have measured values (hue angle, sweetness, mass).

# %%
particulars = {
    "apple1":  {"hue": 2,   "sweetness": 8, "mass": 0.20},
    "rose1":   {"hue": 355, "sweetness": 0, "mass": 0.03},
    "signal1": {"hue": 0,   "sweetness": 0, "mass": 5.00},
    "lime1":   {"hue": 100, "sweetness": 2, "mass": 0.07},
    "leaf1":   {"hue": 120, "sweetness": 0, "mass": 0.01},
    "tomato1": {"hue": 12,  "sweetness": 3, "mass": 0.15},
    "orange1": {"hue": 28,  "sweetness": 6, "mass": 0.18},
}

def hue_dist(a, b):
    d = abs(a - b) % 360
    return min(d, 360 - d)

# %% [markdown]
# **(A) Realism.** There is one universal, Red, and whether a particular instantiates it is decided by **a condition on the universal's side**.

# %%
class Universal:
    def __init__(self, name, test):
        self.name, self.test = name, test
    def instances(self, domain):
        return sorted(k for k, v in domain.items() if self.test(v))

RED   = Universal("Red",   lambda v: hue_dist(v["hue"], 0) <= 15)
GREEN = Universal("Green", lambda v: hue_dist(v["hue"], 110) <= 20)

print("[realism] instances of Red:  ", RED.instances(particulars))
print("[realism] instances of Green:", GREEN.instances(particulars))

# %% [markdown]
# **(B) Resemblance nominalism.** There are no universals. There are only **resemblance relations** between particulars; a bunch of things that resemble each other closely enough just gets called "the red things".
# The simplest way to form bunches: go through the particulars one by one; put each into an existing bunch if it resembles **every** member, otherwise start a new bunch.

# %%
def resemblance_classes(names, domain, threshold=15):
    groups = []
    for n in names:
        for g in groups:
            if all(hue_dist(domain[n]["hue"], domain[m]["hue"]) <= threshold for m in g):
                g.append(n); break
        else:
            groups.append([n])
    return groups

order1 = ["apple1", "rose1", "signal1", "tomato1", "orange1", "lime1", "leaf1"]
order2 = ["tomato1", "orange1", "apple1", "rose1", "signal1", "lime1", "leaf1"]
print("[nominalism] order 1:", resemblance_classes(order1, particulars))
print("[nominalism] order 2:", resemblance_classes(order2, particulars))

# %% [markdown]
# **Reading the result.**
#
# First, the **direction of explanation** is reversed.
# - Realism: "apple1 and rose1 resemble each other **because both instantiate Red**." The universal comes first; resemblance is the result.
# - Nominalism: "The word Red is shorthand for the fact that apple1, rose1 and signal1 **resemble each other**." Resemblance comes first; the universal is a name.
#
# Second, on the nominalist side **the bunches changed with the processing order**.
# In order 1, rose1 (355°) joins apple1 and signal1, and tomato1 (12°) is left on its own.
# In order 2, tomato1 goes in first and forms a bunch with apple1 and signal1; this time rose1 is pushed out.
# rose1 and tomato1 both resemble apple1 but **do not resemble each other** (17° apart).
# Resemblance is **not transitive** (a~b and b~c does not guarantee a~c).
# Nelson Goodman pointed this out as the "imperfect community" problem of resemblance nominalism.
# The realist `Universal` always gives the same result regardless of order.
#
# The same difference shows up in practice. **Classes defined by conditions** (OWL defined classes, realist) are deterministic, while **similarity-based clustering** (k-means etc., nominalist) can wobble with initial values and order.

# %% [markdown]
# ## 4. Practice 2: trope theory
#
# Trope theory is a path between nominalism and realism.
# Particular properties (chapter 03's "this red of this apple") are real, but there are no universals. **A universal = a bunch of exactly resembling tropes.**
# This position fits well with BFO's notion of quality (a specifically dependent continuant) in chapter 17.

# %%
# make each thing's color trope an independent entity
tropes = {f"{name}_hue": {"bearer": name, "value": v["hue"]} for name, v in particulars.items()}

def exact_resemblance_classes(tropes, tolerance=0):
    """Group tropes whose values agree within tolerance (exact resemblance)."""
    classes = {}
    for t, info in tropes.items():
        key = round(info["value"] / (tolerance or 1))
        classes.setdefault(key, []).append(t)
    return classes

# approximate 'exact resemblance' by splitting the color wheel into 30° bands
by_band = exact_resemblance_classes(tropes, tolerance=30)
for band, members in sorted(by_band.items()):
    bearers = [tropes[m]["bearer"] for m in members]
    print(f"band ≈{band*30:3d}°: tropes {members} → bearers {bearers}")

# %% [markdown]
# In trope theory, "apple1 and signal1 are the same color" means **two particular tropes exactly resemble each other**.
# If the apple rots and changes color, the apple1_hue trope is **replaced** by a different trope; no relation to a universal Red is broken.
# (This simple banding also shows a boundary problem: rose1 at 355° falls into a different band from things near 0°. Dividing a continuous property into discrete kinds always creates boundary problems.)

# %% [markdown]
# ## 5. Practice 3: the weakness of class nominalism — creatures with hearts and creatures with kidneys
#
# Class nominalism says "a property = the set of things that have it". Simple and mathematically clean.
# But there is a famous counterexample from Quine.
#
# - **Creatures with a heart (cordates)** and **creatures with a kidney (renates)** are in fact exactly the same animals.
# - By class nominalism the two properties are the same set, hence **the same property**.
# - But "having a heart" and "having a kidney" are clearly different properties.
#
# A set only sees the **extension** (what actually falls under it), not the **intension** (the meaning).
# One fix is to say "two properties are the same only if their extensions agree **in every possible world**, not just the actual one".
# If an animal with a heart but no kidney is **possible**, the two properties differ.
#
# Remarkably, description logic (chapters 13–14) does exactly this.
# Even if two classes have the same extension **in one interpretation**, it does not infer equivalence unless they agree **in every interpretation that satisfies the axioms**.

# %%
from itertools import product

animals = ["a1", "a2", "a3"]

# the actual world: every animal has both a heart and a kidney
actual = {"Cordate": {"a1", "a2", "a3"}, "Renate": {"a1", "a2", "a3"}}
print("same extension in the actual world?", actual["Cordate"] == actual["Renate"])

# The axioms we know are only things like 'what has a heart is an animal', 'what has a kidney is an animal'.
# Build every 'possible world (interpretation)' that satisfies them.
def all_subsets(xs):
    return [frozenset(x for x, keep in zip(xs, bits) if keep) for bits in product([0, 1], repeat=len(xs))]

possible_worlds = [{"Cordate": c, "Renate": r} for c in all_subsets(animals) for r in all_subsets(animals)]
same_everywhere = all(w["Cordate"] == w["Renate"] for w in possible_worlds)
counter = next(w for w in possible_worlds if w["Cordate"] != w["Renate"])
print(f"of {len(possible_worlds)} possible interpretations, same extension in all of them? {same_everywhere}")
print("counter-interpretation:", {k: sorted(v) for k, v in counter.items()})

# %% [markdown]
# Having the same extension in reality does **not entail** Cordate ≡ Renate.
# If we want equivalence, we must **state it as an axiom** (`Cordate ≡ Renate`). That removes every counter-interpretation (chapter 02: "axioms narrow interpretations").
#
# This is how description logic uses set semantics while avoiding the problem of naive class nominalism.
# **The meaning of a class = not a single set, but the system of its extensions across all interpretations satisfying the axioms.**
# Philosophically it is the same idea as contemporary metaphysics handling intension with possible-world semantics (Lewis, Kripke).

# %% [markdown]
# ## 6. A summary for ontology designers
#
# | Position | What it looks like in ontology design |
# |---|---|
# | Realism (BFO, OBO) | "Classes should be real kinds discovered by science." Use/status classes like "Equipment" or "Waste" are not accepted as universals but turned into roles |
# | Conceptualism (DOLCE) | "Classes reflect our cognitive and linguistic categories." Common-sense categories allowed broadly |
# | Nominalism (tags, folksonomies, embedding clusters) | "Classes are convenient labels or similarity bunches." Flexible, but weak guarantees of meaning |
# | DL semantics | Classes interpreted as sets, but intension approximated by considering **all models** |
#
# Whatever position you take, the important thing is **not to mix positions within one ontology**.
# If realist classes (Pipe) and nominalist tags (urgent, interesting) are mixed in the same is-a hierarchy, inference becomes meaningless.

# %% [markdown]
# ## Key points
#
# 1. The problem of universals asks what "the one common to many" is: an independent reality (Plato), a reality in things (Aristotle), a concept (conceptualism), a name/set/resemblance (nominalism), resembling tropes (trope theory).
# 2. In realism, **universals explain resemblance**; in nominalism, **resemblance stands in for universals**.
# 3. Resemblance is not transitive, so similarity-based classification can **depend on order**. Condition-based classes are deterministic.
# 4. Class nominalism cannot distinguish different properties with the same extension (cordate/renate).
# 5. Description logic avoids this by looking at extensions in **all interpretations**. Equivalence must be stated as an axiom.
#
# ## Questions to think about
#
# 1. Words that cluster near "red" in an LLM's embedding space — is that closer to the realist or the nominalist picture?
# 2. Even in "a world where nothing is activated", a regulatory threshold for activation (e.g. above so many Bq/g counts as radioactive waste) still makes sense. Does that support Platonic realism?
#
# ## Exercises
#
# **Exercise 6-1.** Change `resemblance_classes` so it does not depend on order: build the resemblance graph over all pairs, then form bunches by **connected components** or **maximal cliques**. How do the results and their philosophical meaning differ?
#
# **Exercise 6-2.** In Practice 3, add only the axiom "Cordate ⊆ Renate" (everything with a heart has a kidney) and count how many interpretations remain. Does Cordate ≡ Renate follow at that point?

# %%
# Space for exercises 6-1 and 6-2
