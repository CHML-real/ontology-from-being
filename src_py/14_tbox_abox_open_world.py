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
# # 14. TBox, ABox and the open world — knowledge bases and reasoning tasks
#
# **Learning goals**
# - Understand the structure of a knowledge base 𝒦 = (TBox, ABox) and explain what each part corresponds to in philosophy.
# - Distinguish the reasoning tasks (consistency, satisfiability, subsumption, instance checking, retrieval, classification, realization) and know how they reduce to one another.
# - **Enumerate all models of a knowledge base** over a small domain and compute whether each question's answer is "yes / no / unknown".
# - Get a feel for the differences between the **open-world assumption (OWA)**, the **closed-world assumption (CWA)** and the **unique name assumption (UNA)** by comparing with databases.
#
# ---
#
# ## Introduction
#
# The same data can give different answers in a database and in an ontology.
# "Is everything saw1 can cut made of steel?" The database says "yes"; the reasoner says "unknown".
# This is what most confuses people new to ontologies, and if you don't understand the difference you'll end up using OWL and SHACL the wrong way round.
#
# This chapter combines chapter 12's **model semantics** with chapter 13's **description logic** to pin down what a knowledge base is and what a reasoner computes.

# %% [markdown]
# ## 1. The two parts of a knowledge base
#
# A description logic knowledge base has two parts.
#
# **TBox (Terminological Box)** — general statements about concepts
# - inclusion axioms (GCIs): `C ⊑ D` — "every C is a D"
# - equivalence axioms (definitions): `C ≡ D` — "C is exactly what is D"
# - e.g. `WireSaw ⊑ CuttingDevice`, `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`
#
# **ABox (Assertional Box)** — facts about particular individuals
# - concept assertions: `C(a)` — "a is a C"
# - role assertions: `r(a, b)` — "a stands in relation r to b"
# - e.g. `WireSaw(saw1)`, `hasPart(saw1, wire1)`
#
# Chapter 01 already announced the correspondence with philosophy.
#
# | | TBox | ABox |
# |---|---|---|
# | medieval philosophy | essence (what it is) | existence (that it is) |
# | Aristotle | statements about secondary substances | statements about primary substances |
# | chapter 07 | the subclass-of level | the instance-of level |
# | databases | schema + constraints | rows (records) |
# | character | general laws, rarely change | particular facts, change often |
#
# The decisive difference from databases: a database schema is a frame for **what can be stored**, but TBox axioms are **claims about the world**. That's why a TBox is used to **infer** new facts.

# %% [markdown]
# ## 2. Models and reasoning tasks
#
# For an interpretation 𝓘 to be a **model** of a knowledge base 𝒦 = (𝒯, 𝒜):
# - it satisfies every axiom in 𝒯: if C ⊑ D then Cᴵ ⊆ Dᴵ; if C ≡ D then Cᴵ = Dᴵ
# - it satisfies every assertion in 𝒜: if C(a) then aᴵ ∈ Cᴵ; if r(a, b) then (aᴵ, bᴵ) ∈ rᴵ
#
# Now the reasoning tasks can be defined in terms of models.
#
# | Task | Question | Definition via models |
# |---|---|---|
# | **consistency** | is 𝒦 free of contradiction? | 𝒦 has at least one model |
# | **concept satisfiability** | can C be non-empty? | some model of 𝒦 has Cᴵ ≠ ∅ |
# | **subsumption** | does C ⊑ D follow? | Cᴵ ⊆ Dᴵ in every model of 𝒦 |
# | **instance checking** | does C(a) follow? | aᴵ ∈ Cᴵ in every model of 𝒦 |
# | **retrieval** | who are the instances of C? | instance checking for every a |
# | **classification** | what is the subsumption hierarchy of all names in the TBox? | subsumption check for every pair of names |
# | **realization** | what is the most specific concept of each individual? | instance checking for every individual + the hierarchy |
#
# These tasks **reduce** to one another. The key is that they all turn into satisfiability/consistency (chapter 12: Γ ⊨ φ ⟺ Γ ∪ {¬φ} inconsistent).
# - C ⊑ D ⟺ C ⊓ ¬D is unsatisfiable
# - 𝒦 ⊨ C(a) ⟺ 𝒦 ∪ {¬C(a)} is inconsistent
#
# So a reasoner that checks consistency well can do all the rest. The tableau in chapter 16 is such a reasoner.

# %% [markdown]
# ## 3. Practice 1: a "brute-force reasoner" that enumerates every model of a knowledge base
#
# Limit the domain to 3 individuals (assume UNA, so each individual denotes a different element), generate every interpretation of 2 concepts and 1 role, and keep only the models of the knowledge base.
# Then for each question we can decide **true in every model (yes) / false in every model (no) / varies across models (unknown)**.
# Real reasoners don't work this way (it's exponentially slow), but because it computes the definition literally, it is the best way to understand the concepts.

# %%
from itertools import product

# a simple redefinition of chapter 13's concept representation (tuple form)
def ext(C, I):
    D = I["domain"]; k = C[0]
    if k == "top":  return set(D)
    if k == "atom": return set(I["concepts"].get(C[1], set()))
    if k == "not":  return set(D) - ext(C[1], I)
    if k == "and":  return ext(C[1], I) & ext(C[2], I)
    if k == "or":   return ext(C[1], I) | ext(C[2], I)
    R = I["roles"].get(C[1], set()); F = ext(C[2], I)
    if k == "some": return {x for x in D if any((x, y) in R and y in F for y in D)}
    if k == "only": return {x for x in D if all((x, y) not in R or y in F for y in D)}

A = lambda n: ("atom", n)
TOP = ("top",)
some = lambda r, c: ("some", r, c)
only = lambda r, c: ("only", r, c)
neg = lambda c: ("not", c)
conj = lambda a, b: ("and", a, b)

def models(tbox, abox, individuals, concept_names, role_names):
    D = list(individuals)                       # UNA + domain = the individuals (a teaching simplification)
    pairs = [(a, b) for a in D for b in D]
    for cbits in product(*[list(product([0, 1], repeat=len(D))) for _ in concept_names]):
        concepts = {c: {d for d, b in zip(D, bits) if b} for c, bits in zip(concept_names, cbits)}
        for rbits in product(*[list(product([0, 1], repeat=len(pairs))) for _ in role_names]):
            roles = {r: {p for p, b in zip(pairs, bits) if b} for r, bits in zip(role_names, rbits)}
            I = {"domain": set(D), "concepts": concepts, "roles": roles}
            if all(ext(c, I) <= ext(d, I) for (c, d) in tbox) and \
               all((a in ext(c, I)) if kind == "type" else ((a, c) in I["roles"][r])
                   for (kind, a, r, c) in abox):
                yield I

def answer(query_concept, individual, model_list):
    vals = {individual in ext(query_concept, I) for I in model_list}
    return "yes" if vals == {True} else ("no" if vals == {False} else "unknown")

# %% [markdown]
# Now a small knowledge base.
# - TBox: "anything that can cut something is a device" (∃canCut.⊤ ⊑ Device)
# - ABox: saw1 can cut pipe1. pipe1 is steel.
# - wall1 is in the domain, but we know nothing about it.

# %%
individuals = ["saw1", "pipe1", "wall1"]
tbox = [(some("canCut", TOP), A("Device"))]
abox = [("role", "saw1", "canCut", "pipe1"),
        ("type", "pipe1", None, A("Steel"))]

M = list(models(tbox, abox, individuals, ["Device", "Steel"], ["canCut"]))
print(f"number of models of this knowledge base: {len(M)}")

questions = [
    ("Is saw1 a device?", A("Device"), "saw1"),
    ("Is pipe1 steel?", A("Steel"), "pipe1"),
    ("Is wall1 steel?", A("Steel"), "wall1"),
    ("Is wall1 not steel?", neg(A("Steel")), "wall1"),
    ("Is everything saw1 cuts steel? (∀canCut.Steel)", only("canCut", A("Steel")), "saw1"),
    ("Can saw1 cut some steel? (∃canCut.Steel)", some("canCut", A("Steel")), "saw1"),
]
for q, C, a in questions:
    print(f"  {q:50s} → {answer(C, a, M)}")

# %% [markdown]
# **Reading the result.**
# - "Is saw1 a device?" → **yes.** In every model saw1 cuts something, so by the TBox it is a device. Nobody wrote it down, but it was **inferred**.
# - "Is wall1 steel?" → **unknown.** "Is wall1 not steel?" → also **unknown.** Models where wall1 is steel and models where it isn't are both consistent with the knowledge base.
# - "Is everything saw1 cuts steel?" → **unknown.** A model where saw1 also cuts wall1 and wall1 is not steel is possible.
#
# This is the **open-world assumption**. What isn't written in the knowledge base is not false but **unknown**.

# %% [markdown]
# ## 4. Practice 2: the same data, the database's answers
#
# Now treat the same ABox like a database. Databases use the **closed-world assumption (CWA)**: only what is stored is true; everything else is false.
# Mathematically, this is evaluating questions in **one interpretation** (the minimal one where only what's in the ABox is true).

# %%
db = {"domain": set(individuals),
      "concepts": {"Steel": {"pipe1"}, "Device": set()},      # Device is not stored
      "roles": {"canCut": {("saw1", "pipe1")}}}

def db_answer(C, a): return "yes" if a in ext(C, db) else "no"

print(f"  {'question':50s} {'OWA (reasoner)':>14s} {'CWA (DB)':>9s}")
for q, C, a in questions:
    print(f"  {q:50s} {answer(C, a, M):>14s} {db_answer(C, a):>9s}")

# %% [markdown]
# Side by side, the difference is sharp.
#
# 1. **"Is saw1 a device?"** — the DB says "no" (not stored), the reasoner says "yes" (inferred via the TBox). A database **doesn't use** schema constraints for inference.
# 2. **"Is wall1 not steel?"** — the DB says "yes" (not stored, so not steel), the reasoner says "unknown".
# 3. **"Is everything saw1 cuts steel?"** — the DB says "yes", the reasoner says "unknown".
#
# Which is right? **Both. They are answering different questions.**
# - DB: "Is it so **according to what we recorded**?" → right when the records can be taken as complete, as in inventory or accounting
# - Reasoner: "Does it **necessarily** follow **from what we know**?" → right when combining incomplete knowledge from many sources (the web, research, knowledge integration)

# %% [markdown]
# ### Which assumption when?
#
# | Situation | Assumption | Why |
# |---|---|---|
# | company asset register: "how many saws are registered?" | CWA | the register being complete is a business premise |
# | material properties collected from the literature: "does this alloy not get activated?" | OWA | no record doesn't mean no property |
# | integrating equipment data from several contractors | OWA | each source is partial |
# | checking required fields on a work permit: "is there a permit number?" | CWA (validation) | missing from the record = a problem |
#
# As the last row shows, **the same system often needs both.** Inference under OWA (OWL) plus data validation the CWA way (SHACL, chapters 25–26) is the standard division of labor in today's Semantic Web.

# %% [markdown]
# ## 5. Practice 3: stating negative knowledge
#
# To get a "no" under OWA you must state **negative knowledge** (the same principle as chapter 12, practice 3).
# Let's add a disjointness axiom like "wire saws are not concrete", or assert a negation directly about an individual.

# %%
abox2 = abox + [("type", "wall1", None, neg(A("Steel")))]          # wall1 is not steel
M2 = list(models(tbox, abox2, individuals, ["Device", "Steel"], ["canCut"]))
print("after asserting that wall1 is not steel")
for q, C, a in questions[2:5]:
    print(f"  {q:50s} → {answer(C, a, M2)}")

# %% [markdown]
# The questions about wall1 now get definite answers. But "is everything saw1 cuts steel?" is **still unknown**.
# Why? Because a model where saw1 cuts wall1 is still possible. Nowhere does it say that saw1 cuts **only** pipe1.
#
# To express the closed-world assumption "saw1 cuts only what is stored" under OWA, you'd need an axiom like "saw1 cuts exactly one thing" (a number restriction, ≤1 canCut).
# **Knowledge of the form "this is all there is" is the hardest kind to state under OWA.**

# %% [markdown]
# ## 6. The unique name assumption (UNA)
#
# In a database, different primary keys mean different rows. That's the **unique name assumption**: different names = different objects.
# OWL **does not** use UNA, because, like the morning star and the evening star in chapter 10, different names can denote the same object.
#
# To see the difference, let's now allow interpretations where individual names **may denote the same element** of the domain.

# %%
def models_no_una(abox_types, names, concept_names, domain_size=3):
    D = [f"d{i}" for i in range(domain_size)]
    for mapping in product(D, repeat=len(names)):
        name_of = dict(zip(names, mapping))
        for cbits in product(*[list(product([0, 1], repeat=len(D))) for _ in concept_names]):
            concepts = {c: {d for d, b in zip(D, bits) if b} for c, bits in zip(concept_names, cbits)}
            I = {"domain": set(D), "concepts": concepts, "roles": {}, "names": name_of}
            if all(name_of[a] in ext(C, I) for (a, C) in abox_types):
                yield I

names = ["asset_0042", "field_saw1"]
kb_types = [("asset_0042", A("WireSaw")), ("field_saw1", A("WireSaw"))]
M3 = list(models_no_una(kb_types, names, ["WireSaw"]))
same = {I["names"]["asset_0042"] == I["names"]["field_saw1"] for I in M3}
print("Are asset_0042 and field_saw1 the same object?",
      "yes" if same == {True} else ("no" if same == {False} else "unknown"))

# %% [markdown]
# Without UNA, whether the two records are the same saw is **unknown**. Models where they denote the same saw and models where they denote different saws are both possible.
# - To know they are the same, you need grounds for identity (the same serial number + an axiom "serial number is an identity criterion" → `sameAs` inference, chapter 24).
# - To know they are different, you must state `differentFrom`.
#
# This property becomes important for LLM verification in chapter 32. To decide whether the claim "op2 used saw_B" contradicts the record "op2 used torch1", you must state that saw_B and torch1 are **different**. Otherwise the reasoner concludes "ah, saw_B and torch1 are the same device".

# %% [markdown]
# ## 7. Summary: databases vs. ontologies
#
# | | Database | Description logic / OWL |
# |---|---|---|
# | world assumption | closed world (CWA) | open world (OWA) |
# | names | unique name assumption (UNA) | no UNA |
# | role of schema/TBox | storage constraints (reject violations) | inference rules (derive new facts) |
# | meaning of a question | is it true in this one dataset? | is it true in every model? |
# | answers | yes / no | yes / no / **unknown** |
# | contradictions | reject the input | knowledge base inconsistent → everything follows |
# | strength | complete records, fast aggregation | integrating incomplete knowledge, meaning-based inference |

# %% [markdown]
# ## Key points
#
# 1. Knowledge base = **TBox** (concept axioms, essence) + **ABox** (individual assertions, existence).
# 2. The reasoning tasks (consistency, subsumption, instance checking, classification, realization) are all defined via **models**, and all **reduce to consistency checking**.
# 3. **OWA**: what isn't written is "unknown". **CWA**: what isn't written is "false". They answer different questions.
# 4. To get "no" under OWA, state **negative knowledge** (disjointness, negative assertions, number restrictions). "This is all there is" is the hardest to express.
# 5. OWL **does not use UNA.** Both sameness and difference need grounds or explicit statements.
# 6. The modern division of labor: **inference under OWA (OWL), validation under CWA (SHACL).**
#
# ## Questions to think about
#
# 1. Should a system recording entry into radiation-controlled areas assume CWA or OWA? Does "no entry record" mean "did not enter"?
# 2. Telling an LLM "answer as if no equipment exists other than what this document mentions" — what assumption does that impose?
#
# ## Exercises
#
# **Exercise 14-1.** Add `Steel ⊑ ¬Device` (steel is not a device) to the TBox (inclusion axiom `(A("Steel"), neg(A("Device")))`) and see how the number of models and each answer change. In particular, predict the answer to "is saw1 steel?".
#
# **Exercise 14-2.** See what inferences result from putting an odd assertion like `("role", "saw1", "canCut", "saw1")` into the ABox. To block data like this, is a TBox axiom or SHACL more appropriate?
#
# **Exercise 14-3.** In section 6's `kb_types`, change field_saw1's assertion to `("field_saw1", neg(A("WireSaw")))` (not a wire saw). How does the answer to whether the two names denote the same object change? Explain it with Leibniz's law (chapter 10).

# %%
# Space for exercises 14-1 to 14-3
