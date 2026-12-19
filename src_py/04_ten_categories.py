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
# # 04. The ten categories — ten ways of saying what is
#
# **Learning goals**
# - Explain the meaning of each of Aristotle's ten categories, with examples.
# - Understand the two faces of a category: a kind of predicate and a kind of being.
# - Check in code the two conditions of a good category system, **mutual exclusivity** and **exhaustiveness**.
# - Break a sentence down into the ten-category frame, and decide whether each category is modeled in a modern ontology as a **class / object property / datatype property / event**.
#
# ---
#
# ## Introduction
#
# Chapter 03 separated substance from attribute. But "attribute" is too broad.
# "Is 3 meters long", "is white", "is bigger", "is in the containment building", "yesterday", "is cutting" are all said of something, yet they are very different in character.
# Aristotle divided them further into **ten categories (kategoriai)**.
#
# The Greek *kategoria* originally meant "to accuse" in a law court; in philosophy it came to mean "to say something of something (to predicate)".
# So the theory of categories is, from the start, an answer to **"how many fundamentally different ways are there of saying something about something?"**

# %% [markdown]
# ## 1. The ten categories
#
# Aristotle lets us think of each category as the kind of answer to **one question**. Let's go through them as questions we could ask about one person (say, Technician Kim).
#
# **① Substance (ousia) — "What is it?"**
# "A human", "an animal". Chapter 03's secondary substances belong here. The other nine categories are all said of substances or present in them.
#
# **② Quantity (poson) — "How much?"**
# "175 cm tall", "weighs 70 kg". Aristotle split quantity into **continuous** (length, area, time) and **discrete** (number, the syllables of speech).
# Quantities have no contraries (what is the opposite of 3 meters?) and do not admit of more and less.
#
# **③ Quality (poion) — "What is it like?"**
# "White", "skilled", "healthy". Aristotle divided quality again into four:
# states and dispositions (skill, knowledge), capacities (being able to run), sensible qualities (white, hot), shape (being triangular).
# Qualities have contraries (white–black) and admit of more and less (whiter).
#
# **④ Relation (pros ti) — "In relation to what?"**
# "Double", "the father of someone", "bigger". A relation can only be stated **by mentioning something else as well**.
# "He is a father" invites "of whom?"
#
# **⑤ Place (pou) — "Where?"**
# "In the containment building", "in the market".
#
# **⑥ Time (pote) — "When?"**
# "Yesterday", "last year".
#
# **⑦ Position (keisthai) — "How is it lying?"**
# "Sitting", "lying down". How the parts of a body are arranged. For a machine: "standing upright", "tilted".
#
# **⑧ Having / state (echein) — "What does it have on?"**
# "Has shoes on", "is armed". What is worn or fitted. For equipment: "is fitted with a diamond wire".
#
# **⑨ Acting (poiein) — "What is it doing?"**
# "Cuts", "burns".
#
# **⑩ Being affected (paschein) — "What is being done to it?"**
# "Is cut", "is burned".
#
# ### The two faces of a category
#
# Scholars argued for a long time over whether the categories classify **words (predicates)** or **beings (what there is)**.
# Aristotle himself does not seem to have separated the two, since he thought the right ways of speaking follow the ways things are.
# The same two faces are there in engineering ontology. An ontology is both a **vocabulary (words)** and **a claim about what exists in a domain**.

# %% [markdown]
# ## 2. Practice 1: a predicate classifier
#
# We build a classifier that decides the category of a predicate from cue words. Because one predicate can hit several cues, it checks patterns **in priority order**.

# %%
import re

CATEGORIES = ["substance", "quantity", "quality", "relation", "place", "time",
              "position", "having", "acting", "affected"]

# (priority, category, regex) — higher-priority patterns are checked first
PATTERNS = [
    (10, "relation", r"\b\w+er than\b|\b(father|mother|part|twice) of\b|\btwice\b"),
    (9,  "affected", r"\b(is|was|are|were|gets|got) \w+(ed|en)\b|\bby\b"),
    (8,  "acting",   r"^(cuts|burns|pushes|cut|burned|is cutting)\b"),
    (7,  "time",     r"\b(yesterday|today|last (year|week)|\d{4}|a\.m\.|p\.m\.|o'clock)\b"),
    (6,  "place",    r"\b(in|at|inside|on top of) the\b|\b(building|lab|warehouse)\b"),
    (5,  "position", r"\b(sitting|lying|standing|upright|tilted)\b"),
    (4,  "having",   r"\b(wearing|fitted with|armed|equipped with)\b"),
    (3,  "quantity", r"\d+(\.\d+)?\s*(meters?|m|kg|tons?|units?|mm|mSv|years?)\b"),
    (2,  "quality",  r"\b(white|red|hard|hot|skilled|radioactive|sharp|healthy)\b"),
    (1,  "substance", r"\bis an? (human|animal|device|saw|robot|reactor|pipe)\b"),
]

def classify(pred):
    for prio, cat, pat in sorted(PATTERNS, reverse=True):
        if re.search(pat, pred):
            return cat
    return "(unclassified)"

tests = ["is a human", "is 3 meters long", "is white", "in the containment building", "yesterday",
         "is standing upright", "fitted with a diamond wire", "cuts concrete", "is cut by the wire",
         "is heavier than radioactive waste", "has a half-life of 5.27 years", "is skilled"]
for t in tests:
    print(f"{t:34s} → {classify(t)}")

# %% [markdown]
# **Reading the result.**
# "Is heavier than radioactive waste" hits both "radioactive" (quality) and "heavier than" (relation), but the relation pattern has higher priority, so it is classified as a relation.
# That is the right call. The predicate says nothing about a quality of the subject; it states **a relation between the subject and radioactive waste**. "Radioactive" only modifies the thing being compared to.
#
# On the other hand, "is skilled" is wrongly classified as **affected** because of the "is …ed" shape. Skill is a quality (a state).
# Surface form alone cannot settle the category — category judgments need **semantic analysis**. This is also why chapter 31 uses an LLM for triple extraction.

# %% [markdown]
# ## 3. Two conditions for a good category system
#
# Aristotle's categories were an attempt to satisfy two conditions.
#
# - **Mutual exclusivity**: each being (or predicate) belongs to only one category.
# - **Exhaustiveness**: every being (or predicate) belongs to some category.
#
# These are the basic checks for any classification scheme today: shop categories, equipment codes, waste classification all have to meet them.
# Below is a function that checks both conditions for an arbitrary classification.

# %%
def check_partition(items, classes):
    """classes: {class name: test function}. Counts how many classes each item falls into."""
    overlaps, gaps = [], []
    for it in items:
        hits = [c for c, test in classes.items() if test(it)]
        if len(hits) > 1: overlaps.append((it["name"], hits))
        if len(hits) == 0: gaps.append(it["name"])
    print("exclusivity:", "✔" if not overlaps else f"✘ overlaps {overlaps}")
    print("exhaustiveness:", "✔" if not gaps else f"✘ missing {gaps}")

# Classify decommissioning waste by material
wastes = [
    {"name": "steel pipe piece",       "metal": True,  "concrete": False, "organic": False},
    {"name": "concrete block",         "metal": False, "concrete": True,  "organic": False},
    {"name": "reinforced concrete",    "metal": True,  "concrete": True,  "organic": False},
    {"name": "work clothes",           "metal": False, "concrete": False, "organic": True},
    {"name": "ion-exchange resin",     "metal": False, "concrete": False, "organic": False},
]
first_try = {
    "metal waste":       lambda w: w["metal"],
    "concrete waste":    lambda w: w["concrete"],
    "combustible waste": lambda w: w["organic"],
}
check_partition(wastes, first_try)

# %% [markdown]
# The first try breaks both conditions. Reinforced concrete falls into two categories, and ion-exchange resin falls into none.
# There are two fixes.
# 1. Add a **residual category (other)** and **composite categories**.
# 2. Use a single classification criterion. The scheme above went wrong by **mixing different criteria**: material (metal, concrete) and treatment method (combustible).
#
# The second is the more fundamental fix. It was also the point on which Aristotle's categories were criticized: do the ten categories come from **one principle**?

# %%
second_try = {
    "metal only":               lambda w: w["metal"] and not w["concrete"],
    "concrete only":            lambda w: w["concrete"] and not w["metal"],
    "metal–concrete composite": lambda w: w["metal"] and w["concrete"],
    "other material":           lambda w: not w["metal"] and not w["concrete"],
}
check_partition(wastes, second_try)
print("\n※ 'combustibility' is a different criterion from material, so it goes on a separate axis (facet).")

# %% [markdown]
# The idea on the last line — **classifications by different criteria go on different axes (facets)** — was systematized in library science as faceted classification (Ranganathan), and is implemented in ontologies with **multiple inheritance** and **defined classes** (chapters 05, 23).

# %% [markdown]
# ## 4. Kant's criticism and the fate of the categories
#
# Kant criticized Aristotle's table as "picked up without a principle".
# Instead he derived twelve categories from the logical forms of judgment (quantity, quality, relation, modality, three each).
# And he saw the categories not as **the structure of the world itself** but as **the frame in which our cognition organizes experience**.
#
# This is the prototype of a debate that continues in ontology engineering.
# - **Realist stance (BFO etc.)**: an ontology's categories should reflect divisions between kinds that really exist in the world.
# - **Cognitive/constructivist stance (DOLCE etc.)**: an ontology's categories reflect the way humans conceptualize the world (language, perception).
#
# We meet this debate again when comparing the two upper ontologies in chapter 17.

# %% [markdown]
# ## 5. Practice 2: breaking a sentence into the category frame
#
# Aristotle's categories also work as **a checklist for describing a situation completely**.
# Let's break one sentence from a work log into category slots. (Chapter 31 has an LLM do this; here a human splits the sentence in advance.)

# %%
sentence = ("Yesterday afternoon on the 2nd floor of the containment building, skilled Technician Kim "
            "cut a 1.2-meter-thick concrete wall with a saw fitted with a diamond wire.")

frame = {
    "substance": ["Technician Kim (person)", "saw (device)", "concrete wall (structure)"],
    "quantity":  ["1.2 m thick"],
    "quality":   ["skilled (of Kim)"],
    "relation":  [],
    "place":     ["2nd floor of the containment building"],
    "time":      ["yesterday afternoon"],
    "position":  [],
    "having":    ["fitted with a diamond wire (of the saw)"],
    "acting":    ["cut (Kim)"],
    "affected":  ["was cut (the concrete wall)"],
}
print(sentence, "\n")
for cat in CATEGORIES:
    print(f"  {cat:9s}: {frame[cat] if frame[cat] else '-'}")

# %% [markdown]
# Notice that acting and being affected are **two sides of the same event**. "Kim cut" and "the wall was cut" are one cutting event seen from the agent's side and from the patient's side.
# Aristotle split them into two categories, but modern ontologies usually **make the event itself an object** and link an agent and a patient to it (chapter 11, Davidson's event semantics).
#
# ## 6. From categories to modeling decisions
#
# Here is how each category is typically expressed in a modern ontology (OWL). This table is a guide for the later chapters.

# %%
modeling = {
    "substance": ("class + individual", "Person, WireSaw / kim, saw1"),
    "quantity":  ("DatatypeProperty, or a quality individual", "thicknessM 1.2"),
    "quality":   ("quality/disposition individual, or DatatypeProperty", "kim hasQuality skill_kim"),
    "relation":  ("ObjectProperty", "wall heavierThan drum"),
    "place":     ("ObjectProperty → place individual", "op1 occursIn floor2"),
    "time":      ("DatatypeProperty (xsd:dateTime) or a time-interval individual", "op1 startedAt 2026-12-18T14:00"),
    "position":  ("quality individual (configuration state)", "saw1 hasQuality upright_state"),
    "having":    ("parthood or fitted-with relation", "saw1 hasPart wire1"),
    "acting":    ("event (process) individual + agent relation", "op1 a Cutting; hasAgent kim"),
    "affected":  ("same event + patient relation", "op1 hasPatient wall3"),
}
for cat, (how, ex) in modeling.items():
    print(f"{cat:9s} → {how:58s} e.g. {ex}")

# %% [markdown]
# ## Key points
#
# 1. The ten categories list "fundamentally different ways of saying something about something": substance, quantity, quality, relation, place, time, position, having, acting, being affected.
# 2. A category has two faces: a **classification of predicates** and a **classification of beings**. An ontology, too, is both a vocabulary and an existence claim.
# 3. A good classification is **exclusive** and **exhaustive**. Don't mix criteria; put different criteria on **separate axes**.
# 4. Surface form cannot settle the category exactly. Semantic analysis is needed.
# 5. Acting and being affected are two sides of one **event**. Modern ontologies make events into objects.
# 6. Each category has a natural OWL expression (class, object property, datatype property, quality, event).
#
# ## Questions to think about
#
# 1. Aristotle's ten categories have nothing like "information" or "rule". If you redid the table today, what would you add?
# 2. When a quantity (3 meters) is a datatype value versus a quality individual, which questions become easier to answer in each case? (See chapter 03, section 4.)
#
# ## Exercises
#
# **Exercise 4-1.** Fix `PATTERNS` so that "is skilled" is not classified as affected. Then check that no other test sentence changes category.
#
# **Exercise 4-2.** Break the following sentence into the `frame` format and, using the table in section 6, write how you would model each slot:
# "Last week in the auxiliary building warehouse, the inspection team found that the tension of wire saw #2 was lower than the standard."
#
# **Exercise 4-3.** Build a faceted classification of decommissioning waste with a "radioactivity level" axis and a "material" axis, and check that each axis passes `check_partition`.

# %%
# Space for exercises 4-1 to 4-3
