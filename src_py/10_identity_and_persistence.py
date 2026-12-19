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
# # 10. Identity and persistence — what does "the same thing" mean?
#
# **Learning goals**
# - Distinguish **numerical identity** from **qualitative identity (similarity)**.
# - Distinguish the two directions of Leibniz's law (indiscernibility of identicals, identity of indiscernibles) and explain which one is controversial.
# - Simulate the ship of Theseus and get a feel for why **identity criteria** must be stated for each domain.
# - Compare the two theories of persistence, **three-dimensionalism (endurantism)** and **four-dimensionalism (perdurantism)**, and implement a temporal-parts model.
# - Preview how this leads to data integration (merging different records of the same object) and OWL's `owl:sameAs`.
#
# ---
#
# ## Introduction
#
# The asset management system has a saw "DWS-2021-0007", and the field work log has "wire saw #1". Are they the same machine?
# Over three years that saw had its motor replaced twice and its wire dozens of times. Is the saw today the same saw as three years ago?
# If the saw is cut up into waste, is the steel in the waste drum "that saw"?
#
# This is the problem of **identity**.
# Data integration (entity resolution), asset history management and waste tracking all stand on it.
# And philosophers have been working on it for 2,500 years.

# %% [markdown]
# ## 1. Two kinds of "same"
#
# - **Qualitative identity**: having the same properties. "The two saws are the same model", "the two people wore the same outfit."
# - **Numerical identity**: being one and the same thing. "The morning star and the evening star are the same star (Venus)."
#
# Everyday "same" mixes the two. But in ontologies and data they must be kept strictly apart,
# because whether to merge two records (same object) or not (similar but different objects) depends on it.
#
# Numerical identity has these logical properties:
# - reflexive: a = a
# - symmetric: a = b → b = a
# - transitive: a = b, b = c → a = c
#
# Qualitative similarity may **not** be transitive (chapter 06's "imperfect community"). Similar, similar, similar — and you end up somewhere completely different.

# %% [markdown]
# ## 2. The two directions of Leibniz's law
#
# **(1) Indiscernibility of identicals**: if a = b, then a and b share all properties.
# - This is almost uncontroversial. If they're the same thing, of course they have the same properties.
# - This principle is used for **inference**. Knowing a = b, you can attach a's information to b as well. It's the basis on which an OWL reasoner merges two records' properties when it finds `sameAs` (chapter 24).
# - It gets subtle with properties that change over time. The saw three years ago wasn't rusty; the saw now is. Are they then not the same thing? (The persistence problem, section 4.)
#
# **(2) Identity of indiscernibles**: if a and b share all properties, then a = b.
# - This is **controversial**. Max Black proposed a thought experiment: "a completely empty universe containing just two exactly similar iron spheres". The spheres share all properties, yet there are two.
# - It causes trouble in engineering too. Two beads from the same lot share every measurable property, yet they are different beads.
# - OWL reasoners **do not use** this direction. They don't infer sameAs because all properties agree. Identity is inferred only with explicit grounds (the same serial number, etc.).

# %% [markdown]
# ### Practice 1: seeing the two directions in data integration

# %%
records = {
    "asset_DB_0042":  {"serial": "DWS-2021-0007", "model": "DWS3000", "location": "roomA", "last_inspection": "2026-11-02"},
    "field_log_saw1": {"serial": "DWS-2021-0007", "model": "DWS3000", "location": "roomA", "operating_hours": 1240},
    "bead_A":         {"model": "BEAD-11", "lot": "L2026-05", "diameter_mm": 11.0},
    "bead_B":         {"model": "BEAD-11", "lot": "L2026-05", "diameter_mm": 11.0},
}

# (1) Grounded: same identity criterion (serial) → same object → merge information (indiscernibility of identicals)
def merge_by_key(recs, key):
    groups = {}
    for rid, r in recs.items():
        if key in r:
            groups.setdefault(r[key], []).append(rid)
    return {k: v for k, v in groups.items() if len(v) > 1}

same = merge_by_key(records, "serial")
print("[by serial number] same object:", same)
for ids in same.values():
    merged = {}
    for i in ids: merged.update(records[i])
    print("   merged information:", merged)

# (2) What if we apply identity of indiscernibles?
def merge_if_indiscernible(recs):
    ids = list(recs)
    return [(a, b) for i, a in enumerate(ids) for b in ids[i+1:] if recs[a] == recs[b]]

print("\n[same if all properties agree] pairs that would merge:", merge_if_indiscernible(records))
print("   → bead_A and bead_B are different beads, but they get merged. Identity of indiscernibles is dangerous.")

# %% [markdown]
# **Lesson**: judge identity not by "all properties agree" but by **the identity criterion appropriate to the kind**.
# Saws by serial number; beads need individual identifiers (if individual tracking is needed), and if not, beads are better handled not as individuals but as a **quantity** ("bead BEAD-11 × 40").

# %% [markdown]
# ## 3. The ship of Theseus
#
# The story is from Plutarch. The Athenians preserved the ship Theseus sailed home in, replacing rotten planks one by one with new ones.
# After every plank has been replaced, is it still Theseus's ship?
#
# Hobbes added a twist. Suppose someone collected all the removed old planks and reassembled them as before. **Which one** is Theseus's ship?

# %%
N = 10
ship_A = {"name": "ship_A", "planks": [f"old{i}" for i in range(N)]}
discarded = []
history = []
for t in range(N):
    old = ship_A["planks"][t]
    ship_A["planks"][t] = f"new{t}"
    discarded.append(old)
    history.append((t, old, f"new{t}"))

ship_B = {"name": "ship_B", "planks": discarded[:]}     # reassembled from old planks at t=10
original = {f"old{i}" for i in range(N)}

criteria = {
    "material (share of original planks)":  lambda s: f"{len(set(s['planks']) & original) / N:.0%}",
    "continuity (unbroken chain of swaps)":  lambda s: "yes" if s["name"] == "ship_A" else "no",
    "function/place (still used in port)":   lambda s: "yes" if s["name"] == "ship_A" else "no",
    "design/form (matches original design)": lambda s: "yes",
}
print(f"{'criterion':40s} {'ship_A':>8s} {'ship_B':>8s}")
for name, f in criteria.items():
    print(f"{name:40s} {f(ship_A):>8s} {f(ship_B):>8s}")

# %% [markdown]
# Each criterion gives a different answer.
# - **Material** says B is the original ship. But then you hit the boundary problem "what % of planks must change before it's a different ship?" (the sorites paradox).
# - **Continuity** says A is the original ship, because there is an unbroken chain of changes, one at a time.
# - **Design** says both are the original ship, which breaks the transitivity of identity (A = original, B = original, but A ≠ B).
#
# The point is not the "right answer" but this: **unless you decide which criterion to use, "the same ship" has no determinate meaning.**

# %%
import matplotlib.pyplot as plt

steps = list(range(N + 1))
plt.figure(figsize=(6, 3))
plt.plot(steps, [(N - t) / N for t in steps], marker="o", label="ship_A: share of original planks")
plt.plot(steps, [0] * N + [1.0], marker="s", label="ship_B: share (exists only at t=10)")
plt.axhline(0.5, ls="--", c="gray", label="arbitrary 50% threshold?")
plt.xlabel("replacement step"); plt.ylabel("share"); plt.legend(fontsize=7); plt.title("Ship of Theseus")
plt.show()

# %% [markdown]
# ### Identity criteria in practice
#
# On a decommissioning site, the same "thing" gets different identity criteria depending on the purpose.
#
# | Purpose | Identity criterion | Example |
# |---|---|---|
# | asset management | asset number (continuity) | still the same pump P-101 after a motor swap |
# | radioactive waste tracking | **origin of the material** (material) | which zone did this steel plate come from? |
# | licensing | design specification (form) | does it match the approved design? |
# | maintenance history | component serial number | which pump was this motor fitted to? |
#
# If two systems dealing with the same "pump" use different criteria, the meaning of "the same pump" drifts apart when their data is merged.
# OntoClean (chapter 18) formalizes this as the meta-property **"does this class supply an identity criterion? (+I)"**, and OWL (chapter 24) lets you declare an identity criterion with `InverseFunctionalProperty` (same value → same object).

# %% [markdown]
# ## 4. Persistence: staying the same through change
#
# Under the ship of Theseus lies a more general problem: things change their properties over time.
# Yesterday's saw wasn't rusty; today's is. By Leibniz's law (1), things with different properties aren't the same — so how can yesterday's saw and today's saw be the same?
# This is called **the problem of temporary intrinsics**. There are two classic solutions.
#
# ### Three-dimensionalism (endurantism)
# A thing exists **wholly** at every moment and endures through time.
# Properties are relative to times: the saw has "not rusty at t₁" and "rusty at t₂". Properties are really relations to times.
# - Close to common sense. "This saw" is here, all of it, right now.
#
# ### Four-dimensionalism (perdurantism)
# A thing has **temporal parts** just as it has spatial parts. The saw is not a 3D object but a **spacetime worm** stretched across time.
# What is rusty is "the saw's t₂ temporal slice"; what is not rusty is "the saw's t₁ slice". Different slices, so no contradiction.
# - Fits physics (relativity) well and solves the Theseus problem elegantly.
#
# BFO (chapter 17) accepts **both** views. Things are **continuants (3D)**; processes and events are **occurrents (4D)**.
# The saw is a continuant; "the saw's life" or "a cutting operation" is an occurrent.

# %% [markdown]
# ### Practice 2: modeling the same history in both views

# %%
# 3D model: one object + time-relative properties
saw_3d = {
    "id": "saw1",
    "properties": [  # (property, value, start, end)
        ("rusted", False, 2023, 2025),
        ("rusted", True, 2025, 2027),
        ("motor", "motorA", 2023, 2024),
        ("motor", "motorB", 2024, 2027),
    ],
}

def value_at_3d(obj, prop, year):
    for p, v, s, e in obj["properties"]:
        if p == prop and s <= year < e:
            return v

# 4D model: object = sum of temporal slices. Each slice 'just has' its properties
saw_4d = {
    "worm": "saw1",
    "temporal_parts": [
        {"id": "saw1@2023", "span": (2023, 2024), "rusted": False, "motor": "motorA"},
        {"id": "saw1@2024", "span": (2024, 2025), "rusted": False, "motor": "motorB"},
        {"id": "saw1@2025", "span": (2025, 2027), "rusted": True,  "motor": "motorB"},
    ],
}

def value_at_4d(worm, prop, year):
    for tp in worm["temporal_parts"]:
        if tp["span"][0] <= year < tp["span"][1]:
            return tp[prop], tp["id"]

for y in [2023, 2024, 2026]:
    print(f"{y}: [3D] saw1 in {y} has rusted={value_at_3d(saw_3d, 'rusted', y)}, motor={value_at_3d(saw_3d, 'motor', y)}   "
          f"[4D] slice {value_at_4d(saw_4d, 'rusted', y)[1]} has rusted={value_at_4d(saw_4d, 'rusted', y)[0]}")

# %% [markdown]
# The two models hold the same information, but differ in **who has the properties**.
# - 3D: one object, saw1, has properties "at some time". → a database **valid-time column**
# - 4D: a temporal slice of saw1 has properties outright. → **snapshot/version records** in a data warehouse
#
# 3D is more common in practice, but 4D is handy when you need to hang information on "that saw in 2024" specifically (e.g. its licensing status or owner during that period).

# %%
# Theseus revisited in 4D: two 'worms' that merely share other worms, the planks
def worm_A():
    planks, parts = [f"old{i}" for i in range(N)], []
    for t in range(N + 1):
        parts.append((t, frozenset(planks)))
        if t < N:
            planks = planks[:]; planks[t] = f"new{t}"
    return parts

def worm_B():
    return [(N, frozenset(f"old{i}" for i in range(N)))]

A4, B4 = worm_A(), worm_B()
print("temporal slices of the ship_A worm:", len(A4), "/ of the ship_B worm:", len(B4))
print("planks shared by A's t=0 slice and B's t=10 slice:", len(A4[0][1] & B4[0][1]))
print("→ A and B are different worms. They share other worms (the lives of planks old0–old9) at different times.")

# %% [markdown]
# In the 4D view the contradiction disappears. It was only ambiguous whether "the ship of Theseus" refers to worm A or to "the ship-shaped arrangement of the original planks".
# Many identity problems turn out like this, as **ambiguity about what a word refers to**. That's why ontologies demand that identity criteria be stated.

# %% [markdown]
# ## 5. Things without identity criteria
#
# Quine said "no entity without identity".
# To put a kind of object into the domain, you must be able to say **when two objects of that kind are the same and when they are different**.
#
# This is why Quine rejected Wyman's "possible fat man" in chapter 08. Are the possible fat man and the possible bald man in the doorway the same possible? There's no way to answer.
#
# In practice, too, making individuals of things without identity criteria causes trouble.
# - Make "contamination" an individual and you can't tell whether two contamination records are the same contamination. → Better to make contamination **a quality of a surface**.
# - Make "100 liters of water" an individual and pour off 50 liters: is the remaining 50 liters the original individual? → Treat masses as **quantities**, or as the contents of a particular container.

# %% [markdown]
# ## Key points
#
# 1. Distinguish **numerical identity** (one and the same thing) from **qualitative identity** (same properties).
# 2. Leibniz's law: the indiscernibility of identicals is a safe inference principle; the identity of indiscernibles is dangerous. OWL uses only the former.
# 3. Ship of Theseus: material, continuity and design criteria give different answers. **Unless the identity criterion is stated, "same" has no determinate meaning.**
# 4. Persistence: **3D** (things endure through time, properties relative to times) and **4D** (a thing = the sum of its temporal parts). BFO accepts both, as continuants and occurrents.
# 5. "No entity without identity." Don't make individuals of things without identity criteria; treat them as qualities or quantities.
#
# ## Questions to think about
#
# 1. A reactor pressure vessel is cut into 30 pieces. Has the pressure vessel ceased to exist, or does it go on existing, scattered in 30 pieces? Which answer should a waste management system presuppose?
# 2. Is a software version (v1.0 → v2.0) the same program? A revised edition of a document? How do the identity criteria of information entities differ from those of physical objects?
#
# ## Exercises
#
# **Exercise 10-1.** Practice 1 uses `serial` as the identity criterion. Suppose there's a record that during a repair the nameplate (serial plate) was moved to a different saw. Add this record to the data, see what wrong result `merge_by_key` gives, and propose how to strengthen the identity criterion.
#
# **Exercise 10-2.** Add an "owner" property to `saw_3d`, with the company changing in 2025. Write a function for each of the 3D and 4D models that answers "who was the owner in 2024?".

# %%
# Space for exercises 10-1 and 10-2
