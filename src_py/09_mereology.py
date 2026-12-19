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
# # 09. Mereology — the logic of parts and wholes
#
# **Learning goals**
# - Explain how mereology differs from set theory.
# - Understand the basic axioms (reflexivity, antisymmetry, transitivity) and the defined relations (proper part, overlap, disjointness), and check them in code.
# - See supplementation principles (weak and strong) **find modeling omissions**.
# - Understand fusions, atoms and the composition problem (when do things come together to make one thing?).
# - See that everyday "part" splits into several relations, and that mixing them breaks transitivity.
#
# ---
#
# ## Introduction
#
# Describe decommissioning equipment and parthood comes up endlessly.
# A diamond bead is part of a wire, the wire is part of a wire saw, the wire saw is part of a cutting system.
# A room is part of a floor, a floor is part of a building. A cutting phase is part of a dismantling job.
#
# Use the relation carelessly and odd conclusions follow: "The worker's hand is part of the worker, the worker is part of the crew, so the hand is part of the crew."
# Parthood needs a **logic** too. That logic is **mereology** (Greek *meros* = part).
#
# It started with the system the Polish logician Leśniewski (1916) built to avoid the paradoxes of set theory, and it is now a core tool of formal ontology.
# The `part_of` of upper ontologies such as BFO and DOLCE and of the OBO Relation Ontology are all based on mereology.

# %% [markdown]
# ## 1. How it differs from set theory
#
# | | Set theory | Mereology |
# |---|---|---|
# | basic relation | membership ∈ | parthood ≤ (part-of) |
# | transitivity | ∈ is not transitive (a ∈ {a} ∈ {{a}} but a ∉ {{a}}) | ≤ is transitive |
# | empty thing | the empty set exists | usually no "empty part" |
# | same members, different objects? | {a} and {{a}} differ | things made of the same parts are the same (extensionality, in strong systems) |
# | abstractness | sets are abstract objects | a sum can be a concrete object |
#
# A wire saw is not **the set** of its parts. The set of parts is an abstract object; it has no weight and cuts nothing.
# A wire saw is **a concrete whole made up of** its parts. Mereology deals with this "making up".

# %% [markdown]
# ## 2. Ground mereology (M)
#
# Start with one basic relation **P(x, y): x is part of y** and three axioms.
#
# | Axiom | Formula | Meaning |
# |---|---|---|
# | reflexivity | P(x, x) | everything is an (improper) part of itself |
# | antisymmetry | P(x, y) ∧ P(y, x) → x = y | things that are parts of each other are the same |
# | transitivity | P(x, y) ∧ P(y, z) → P(x, z) | a part of a part is a part |
#
# These three axioms say P is a **partial order**. That's exactly what cut 512 interpretations down to 19 in chapter 02.
#
# Other relations are **defined** from P.
#
# - **Proper part PP(x, y)** := P(x, y) ∧ x ≠ y — a part other than the thing itself
# - **Overlap O(x, y)** := ∃z (P(z, x) ∧ P(z, y)) — they share a part
# - **Disjoint D(x, y)** := ¬O(x, y) — no shared part
# - **Underlap U(x, y)** := ∃z (P(x, z) ∧ P(y, z)) — something has both as parts

# %% [markdown]
# ## 3. Practice 1: a mereology checker

# %%
from itertools import product

class Mereology:
    def __init__(self, things, direct_parts):
        """direct_parts: {(part, whole), ...}. Write only the direct relations; reflexive/transitive closure is computed."""
        self.things = set(things)
        self.P = {(x, x) for x in self.things} | set(direct_parts)
        self._closure()

    def _closure(self):
        changed = True
        while changed:
            changed = False
            for (a, b), (c, d) in product(list(self.P), repeat=2):
                if b == c and (a, d) not in self.P:
                    self.P.add((a, d)); changed = True

    def part(self, x, y):        return (x, y) in self.P
    def proper_part(self, x, y): return self.part(x, y) and x != y
    def overlap(self, x, y):     return any(self.part(z, x) and self.part(z, y) for z in self.things)
    def disjoint(self, x, y):    return not self.overlap(x, y)
    def parts_of(self, y):       return {x for x in self.things if self.part(x, y)}
    def atoms(self):             return {x for x in self.things if not any(self.proper_part(z, x) for z in self.things)}

    def check(self):
        T = self.things
        res = {
            "reflexivity": all(self.part(x, x) for x in T),
            "antisymmetry": all(not (self.part(x, y) and self.part(y, x)) or x == y for x in T for y in T),
            "transitivity": all(not (self.part(x, y) and self.part(y, z)) or self.part(x, z) for x in T for y in T for z in T),
        }
        weak = [(x, y) for x in T for y in T if self.proper_part(x, y)
                and not any(self.part(z, y) and self.disjoint(z, x) for z in T)]
        res["weak supplementation"] = not weak
        return res, weak

# a cutting robot system (generic configuration, for teaching)
things = ["CuttingSystem", "RobotArm", "WireSawUnit", "Wire", "DiamondBead", "Pulley",
          "Joint1", "Joint2", "Controller"]
direct = {
    ("RobotArm", "CuttingSystem"), ("WireSawUnit", "CuttingSystem"), ("Controller", "CuttingSystem"),
    ("Joint1", "RobotArm"), ("Joint2", "RobotArm"),
    ("Wire", "WireSawUnit"), ("Pulley", "WireSawUnit"), ("DiamondBead", "Wire"),
}
M = Mereology(things, direct)
report, weak_violations = M.check()
print("axiom check:", report)
print()
print("Is DiamondBead part of CuttingSystem? (derived by transitivity)", M.part("DiamondBead", "CuttingSystem"))
print("Do Wire and WireSawUnit overlap?", M.overlap("Wire", "WireSawUnit"))
print("Are Wire and RobotArm disjoint?", M.disjoint("Wire", "RobotArm"))
print("atoms (things with no proper parts):", sorted(M.atoms()))

# %% [markdown]
# We wrote only 8 direct relations, and transitivity automatically produced facts like "the bead is part of the cutting system".
# But **weak supplementation** failed. Let's see what that means.

# %% [markdown]
# ## 4. Supplementation — no whole has only one part
#
# Consider this: x is a proper part of y, but y has **no other part at all** besides x.
# Then in what sense is y "bigger" than x? Take x away from y and nothing is left. That's strange.
# Supplementation principles turn this intuition into axioms.
#
# - **Weak supplementation**: PP(x, y) → ∃z (P(z, y) ∧ D(z, x))
#   "If y has a proper part x, then y also has another part that does not overlap x."
# - **Strong supplementation**: ¬P(y, x) → ∃z (P(z, y) ∧ D(z, x))
#   "If y is not part of x, then y has a part that does not overlap x." (Implies extensionality: two things with the same parts are the same.)
#
# Ground mereology M plus weak supplementation is called **minimal mereology (MM)**; with strong supplementation it is **extensional mereology (EM)**.

# %%
print("weak supplementation violations:", weak_violations)

# %% [markdown]
# **Violation: (DiamondBead, Wire).** We wrote down **only one** diamond bead as a part of the wire.
# Then wire = bead + (nothing), and there is no account of how the wire differs from the bead.
# In reality the wire has a **steel core** that the beads are threaded on. We **left it out**.

# %%
M2 = Mereology(things + ["SteelCore"], direct | {("SteelCore", "Wire")})
print("after adding the steel core:", M2.check()[0])

# %% [markdown]
# The axiom check found a **modeling omission**. This is where formal axioms earn their keep in practice.
# An axiom is a claim that "the world must be like this", and data that breaks an axiom signals that the data is incomplete or wrong.
# (Checks like this are hard to do directly in OWL; we do them with SHACL in chapters 25–26.)

# %% [markdown]
# ## 5. Fusions and the composition problem
#
# **Sum (fusion)**: the sum of objects a, b, … is "the thing that has all of them as parts and has no part that overlaps none of them".
# Roughly, "exactly those things put together".
#
# Now a hard question comes up: **if you put any things together, does their sum exist?**
#
# - **Unrestricted composition**: yes. The sum of my left shoe and the moon is one object too. (Classical extensional mereology, Lewis)
# - **Nihilism**: no. Only partless atoms really exist; a "wire saw" is just "atoms arranged wire-saw-wise".
# - **In between**: van Inwagen's **special composition question**: "When do several things come together to make one?" His answer: "when their activity constitutes a life" (only organisms are genuine composites).
#
# Engineering ontologies usually take a pragmatic middle position: **functionally integrated things** (assembled equipment, buildings) count as one object; arbitrary collections (shoe + moon) do not.
# The criterion for this judgment is OntoClean's **unity** meta-property (chapter 18).

# %%
def fusion_candidates(M, members):
    """Find the smallest things having all members as parts (least upper bounds) — the sum within this finite model."""
    uppers = [y for y in M.things if all(M.part(m, y) for m in members)]
    minimal = [y for y in uppers if not any(M.proper_part(z, y) for z in uppers)]
    return minimal

print("sum of Wire and Pulley:", fusion_candidates(M2, ["Wire", "Pulley"]))
print("sum of Joint1 and Wire:", fusion_candidates(M2, ["Joint1", "Wire"]))
print("sum of Joint1 and Joint2:", fusion_candidates(M2, ["Joint1", "Joint2"]))

# %% [markdown]
# **Reading the result.**
# - The sum of Wire + Pulley is WireSawUnit, because the wire saw unit is made of exactly those two.
# - The smallest thing containing both Joint1 and Wire is the whole CuttingSystem. Strictly, though, CuttingSystem is **not their sum** (it has parts, like Controller, that overlap neither). There is no "Joint1 + Wire" object in this model.
# - If you accept unrestricted composition, you have to add a nameless "Joint1 + Wire" object to the domain. Do you really need it? That is the composition problem.

# %% [markdown]
# ## 6. "Part" is not one relation
#
# The linguists/psychologists Winston, Chaffin and Herrmann (1987) classified the everyday "part" into several relations.
#
# | Kind | Example | Feature |
# |---|---|---|
# | component / integral object | wheel – car, bead – wire | a structural, functional role |
# | member / collection | tree – forest, worker – crew | members are of the same kind, no division of roles |
# | portion / mass | slice – pie, sample – concrete | the portion and the whole are the same stuff |
# | stuff / object | steel – wire, concrete – shield wall | "is made of" |
# | feature / activity | cutting – dismantling job | a temporal part |
# | place / area | room – building, oasis – desert | spatial inclusion |
#
# Transitivity mostly holds within one kind, but **mixing kinds seems to break it**.

# %%
typed_parts = {
    ("hand_of_kim", "kim"): "component",
    ("kim", "team_A"): "member",
    ("steel", "wire1"): "stuff",
    ("wire1", "saw1"): "component",
    ("room_RV", "containment"): "place",
}

def naive_chain(rel):
    out = []
    for (a, b), t1 in rel.items():
        for (c, d), t2 in rel.items():
            if b == c:
                out.append(((a, d), t1, t2))
    return out

for (pair, t1, t2) in naive_chain(typed_parts):
    ok = "✔ plausible" if t1 == t2 else "✘ odd"
    print(f"{pair[0]:12s} part-of {pair[1]:8s}  (from: {t1} + {t2})  {ok}")

# %% [markdown]
# - "Kim's hand is part of team A" — odd. It chains a component relation with a member relation.
# - "Steel is part of the saw" — subtle. It chains stuff with component. "The saw is (partly) made of steel" is true, but we don't say "steel is a part of the saw".
#
# So well-designed ontologies **split the relations**.
# - OBO Relation Ontology: `part_of` (transitive), `member_of` (not transitive), `has_component`
# - This repo's capstone (chapter 28): `partOf` (component, transitive), `madeOf` (stuff), `locatedIn` (place)
#
# And they state **only the chains that are allowed** between different relations. For example "locatedIn ∘ partOf → locatedIn" (if you're in a room, you're also in the building the room belongs to) is allowed (OWL property chains, chapter 24).

# %% [markdown]
# ## 7. Direct parts and transitive parts
#
# Transitivity is powerful but causes problems in practice too. Ask "show me the parts list of the wire saw" and a transitive partOf returns hundreds of beads and every single screw.
# So many ontologies keep both **directPartOf (not transitive)** and **partOf (transitive)**, declaring directPartOf a subproperty of partOf.

# %%
direct_part_of = {("DiamondBead", "Wire"), ("SteelCore", "Wire"), ("Wire", "WireSawUnit"),
                  ("Pulley", "WireSawUnit"), ("WireSawUnit", "CuttingSystem")}
M3 = Mereology({x for p in direct_part_of for x in p}, direct_part_of)

whole = "CuttingSystem"
print("direct parts (single-level BOM):", sorted(a for (a, b) in direct_part_of if b == whole))
print("all proper parts (indented BOM):", sorted(x for x in M3.parts_of(whole) if x != whole))

# %% [markdown]
# This is exactly the distinction in manufacturing bills of materials (BOMs) between a "single-level BOM" and an "indented (exploded) BOM".
# In an ontology it is expressed as `directPartOf rdfs:subPropertyOf partOf` and `partOf a owl:TransitiveProperty` (chapters 22, 24).

# %% [markdown]
# ## Key points
#
# 1. Mereology is a formal system with **parthood (≤)** as its basic relation. Unlike membership (∈) it is transitive, and a sum can be a concrete object.
# 2. Basic axioms: **reflexivity, antisymmetry, transitivity** → a partial order. Proper part, overlap and disjointness are defined.
# 3. **Supplementation**: no whole has only one part. Checking this axiom finds modeling omissions.
# 4. **The composition problem**: when do things make up one object? Engineering uses functional integration (unity) as the criterion.
# 5. Everyday "part" is several relations (component, member, stuff, place, phase). **Mixing them breaks transitivity** → split the relations.
# 6. In practice, keep both **direct parts** and **transitive parts**.
#
# ## Questions to think about
#
# 1. When an activated reactor component is cut into several pieces, what is each piece in relation to the original component? (A part? A portion? A product?) Does the original component still exist after cutting?
# 2. Accepting unrestricted composition gives you an object "all the steel in the containment building + auxiliary building". Could such an object be useful in radioactive waste inventory management?
#
# ## Exercises
#
# **Exercise 9-1.** Add a **strong supplementation** check method to `Mereology`, and build a small example that satisfies weak supplementation but violates strong supplementation. (Hint: two different objects with exactly the same parts.)
#
# **Exercise 9-2.** Write an inference function for `typed_parts` that chains transitively only within the same kind, plus only explicitly allowed chains such as "locatedIn ∘ place → locatedIn".

# %%
# Space for exercises 9-1 and 9-2
