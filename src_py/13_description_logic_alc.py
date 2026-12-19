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
# # 13. The description logic ALC — computing with concepts as sets
#
# **Learning goals**
# - Understand the basic building blocks of description logic (DL): **concepts**, **roles** and **individuals**.
# - Know the **set semantics** of ALC's concept constructors (⊤, ⊥, ¬, ⊓, ⊔, ∃r.C, ∀r.C) exactly, and implement an evaluator.
# - See the **vacuous truth** of `∀r.C` for yourself and understand why it is the point OWL beginners most often get wrong.
# - Check concept equivalences such as De Morgan's laws and ∃/∀ duality on random interpretations, and implement conversion to **negation normal form (NNF)**.
# - Read **the names of description logics** like ALC, SHOIN and SROIQ (OWL 2 = SROIQ(D)).
#
# ---
#
# ## Introduction
#
# As we saw at the end of chapter 12, description logic restricts first-order logic to make it **decidable**.
# It started with the KL-ONE knowledge representation system in the 1980s, got its logical foundations worked out in the 1990s, and became the basis of W3C's OWL in 2004 and OWL 2 in 2009.
#
# The core idea of description logic: instead of writing variables explicitly, **assemble concepts (classes)**.
# - First-order logic: `∃y (hasPart(x, y) ∧ Wire(y))`
# - Description logic: `∃hasPart.Wire` — the **concept** "things that have a wire as a part"
#
# This turns chapter 05's "genus + differentia" definitions directly into formulas:
# `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`

# %% [markdown]
# ## 1. Three basic building blocks
#
# | DL term | First-order logic | Philosophy (Part I) | OWL |
# |---|---|---|---|
# | concept | unary predicate | universal, kind, property | Class |
# | role | binary predicate | relation | ObjectProperty |
# | individual | constant | particular | Individual |
#
# Concepts are either **atomic** (just a name: `Wire`, `Person`) or **complex** (assembled with constructors: `Wire ⊓ ∃hasPart.Bead`).

# %% [markdown]
# ## 2. Syntax and semantics of ALC
#
# ALC stands for "Attributive Language with Complements", the most basic description logic with full Boolean operators.
#
# In an interpretation 𝓘 = (Δᴵ, ·ᴵ), each concept is interpreted as a **subset** of Δᴵ, and each role as a **subset** of Δᴵ × Δᴵ.
#
# | Constructor | Read as | Meaning (sets) |
# |---|---|---|
# | ⊤ | everything (Thing) | Δᴵ |
# | ⊥ | nothing (Nothing) | ∅ |
# | A | atomic concept | Aᴵ ⊆ Δᴵ |
# | ¬C | not C | Δᴵ \ Cᴵ |
# | C ⊓ D | both C and D | Cᴵ ∩ Dᴵ |
# | C ⊔ D | C or D | Cᴵ ∪ Dᴵ |
# | ∃r.C | has **at least one** r-successor that is C | { x \| ∃y. (x,y)∈rᴵ ∧ y∈Cᴵ } |
# | ∀r.C | **all** r-successors are C | { x \| ∀y. (x,y)∈rᴵ → y∈Cᴵ } |
#
# ∃r.C is called an **existential restriction** and ∀r.C a **value restriction**. In OWL they are `someValuesFrom` and `allValuesFrom`.

# %% [markdown]
# ## 3. Practice 1: implementing an ALC evaluator
#
# We represent concepts as Python objects and write a function `ext(C, I)` that computes their extension in an interpretation.
# Python's `&`, `|`, `~` operators stand in for ⊓, ⊔, ¬ so formulas can be written naturally.

# %%
from dataclasses import dataclass

class Concept:
    def __and__(self, o): return And(self, o)
    def __or__(self, o):  return Or(self, o)
    def __invert__(self): return Not(self)

@dataclass(frozen=True)
class Atomic(Concept):
    name: str
    def __repr__(self): return self.name

@dataclass(frozen=True)
class TopC(Concept):
    def __repr__(self): return "⊤"

@dataclass(frozen=True)
class BottomC(Concept):
    def __repr__(self): return "⊥"

@dataclass(frozen=True)
class Not(Concept):
    c: Concept
    def __repr__(self): return f"¬{self.c}"

@dataclass(frozen=True)
class And(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊓ {self.b})"

@dataclass(frozen=True)
class Or(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊔ {self.b})"

@dataclass(frozen=True)
class Exists(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∃{self.r}.{self.c}"

@dataclass(frozen=True)
class Forall(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∀{self.r}.{self.c}"

Top, Bottom = TopC(), BottomC()

def ext(C, I):
    """The extension Cᴵ of concept C (the set of objects in interpretation I that belong to C)."""
    D = I["domain"]
    if isinstance(C, TopC):    return set(D)
    if isinstance(C, BottomC): return set()
    if isinstance(C, Atomic):  return set(I["concepts"].get(C.name, set()))
    if isinstance(C, Not):     return set(D) - ext(C.c, I)
    if isinstance(C, And):     return ext(C.a, I) & ext(C.b, I)
    if isinstance(C, Or):      return ext(C.a, I) | ext(C.b, I)
    R = I["roles"].get(C.r, set())
    filler = ext(C.c, I)
    if isinstance(C, Exists):  return {x for x in D if any((x, y) in R and y in filler for y in D)}
    if isinstance(C, Forall):  return {x for x in D if all((x, y) not in R or y in filler for y in D)}
    raise TypeError(C)

# %% [markdown]
# Let's build a small world and compute the extensions of several concepts.

# %%
Tool, Wire, Diamond, Concrete, Steel = map(Atomic, ["Tool", "Wire", "Diamond", "Concrete", "Steel"])

I = {
    "domain": {"saw1", "saw2", "wire1", "wire2", "bead1", "wall1", "pipe1"},
    "concepts": {
        "Tool": {"saw1", "saw2"},
        "Wire": {"wire1", "wire2"},
        "Diamond": {"bead1"},
        "Concrete": {"wall1"},
        "Steel": {"pipe1", "wire2"},
    },
    "roles": {
        "hasPart": {("saw1", "wire1"), ("wire1", "bead1"), ("saw2", "wire2")},
        "canCut":  {("saw1", "wall1"), ("saw1", "pipe1"), ("saw2", "pipe1")},
    },
}

queries = {
    "Tool ⊓ ∃hasPart.Wire":            Tool & Exists("hasPart", Wire),
    "∃hasPart.∃hasPart.Diamond":       Exists("hasPart", Exists("hasPart", Diamond)),
    "Tool ⊓ ∃canCut.Concrete":         Tool & Exists("canCut", Concrete),
    "Tool ⊓ ∀canCut.Steel":            Tool & Forall("canCut", Steel),
    "¬Tool":                           ~Tool,
    "Wire ⊔ Diamond":                  Wire | Diamond,
}
for label, C in queries.items():
    print(f"{label:28s} → {sorted(ext(C, I))}")

# %% [markdown]
# Let's check them one by one.
# - `Tool ⊓ ∃hasPart.Wire`: tools that have a wire as a part → saw1, saw2
# - `∃hasPart.∃hasPart.Diamond`: things having a part that has a diamond part → saw1 (saw1 → wire1 → bead1). Note how nesting follows a "path".
# - `Tool ⊓ ∃canCut.Concrete`: tools that can cut concrete → saw1
# - `Tool ⊓ ∀canCut.Steel`: tools **everything** they can cut is steel → saw2 (saw1 also cuts the wall, so it's out)

# %% [markdown]
# ## 4. The trap: vacuous truth of ∀r.C
#
# Now compute `∀canCut.Steel` without `Tool ⊓`.

# %%
print("∀canCut.Steel             →", sorted(ext(Forall("canCut", Steel), I)))
print("∃canCut.⊤ ⊓ ∀canCut.Steel →", sorted(ext(Exists("canCut", Top) & Forall("canCut", Steel), I)))

# %% [markdown]
# `∀canCut.Steel` includes **things that cut nothing at all**, like wall1, bead1 and wire1.
# "Everything it cuts is steel" is **true even when it cuts nothing** (vacuous truth). Same principle as chapter 12's `∀x (A(x) → B(x))`.
#
# This is the point OWL beginners get wrong most often. Define "VegetarianPizza ≡ ∀hasTopping.VegetableTopping" and **everything with no toppings** (including things that aren't pizzas!) becomes a vegetarian pizza.
# So you usually write **∃ and ∀ together**, as in the second line: "cuts at least one thing (∃canCut.⊤), and everything it cuts is steel (∀canCut.Steel)".
# From Quine's point of view (chapter 08), the cause of the trap is that ∀ alone requires nothing to exist.

# %% [markdown]
# ## 5. Concept equivalence: checking with random interpretations
#
# Two concepts C, D are **equivalent (C ≡ D)** if Cᴵ = Dᴵ in **every interpretation**.
# We can't check every interpretation, but checking **many random interpretations** gives a feel for whether they are equivalent, and finds a counterexample if they aren't.
#
# Important equivalences in ALC:
# - De Morgan: ¬(C ⊓ D) ≡ ¬C ⊔ ¬D, ¬(C ⊔ D) ≡ ¬C ⊓ ¬D
# - **∃/∀ duality**: ¬∃r.C ≡ ∀r.¬C, ¬∀r.C ≡ ∃r.¬C
# - distribution: ∃r.(C ⊔ D) ≡ ∃r.C ⊔ ∃r.D, ∀r.(C ⊓ D) ≡ ∀r.C ⊓ ∀r.D

# %%
import random

def random_interpretation(n=4, concept_names=("A", "B"), role_names=("r",), p=0.4, seed=None):
    rng = random.Random(seed)
    D = [f"d{i}" for i in range(n)]
    return {
        "domain": set(D),
        "concepts": {c: {d for d in D if rng.random() < p} for c in concept_names},
        "roles": {r: {(a, b) for a in D for b in D if rng.random() < p} for r in role_names},
    }

def equivalent_on_samples(C, D, trials=2000, **kw):
    for i in range(trials):
        I_ = random_interpretation(seed=i, **kw)
        if ext(C, I_) != ext(D, I_):
            return False, I_
    return True, None

A, B = Atomic("A"), Atomic("B")
laws = {
    "¬(A ⊓ B) ≡ ¬A ⊔ ¬B":         (~(A & B), ~A | ~B),
    "¬∃r.A ≡ ∀r.¬A":             (~Exists("r", A), Forall("r", ~A)),
    "¬∀r.A ≡ ∃r.¬A":             (~Forall("r", A), Exists("r", ~A)),
    "∃r.(A ⊔ B) ≡ ∃r.A ⊔ ∃r.B":  (Exists("r", A | B), Exists("r", A) | Exists("r", B)),
    "∀r.(A ⊓ B) ≡ ∀r.A ⊓ ∀r.B":  (Forall("r", A & B), Forall("r", A) & Forall("r", B)),
    "∃r.(A ⊓ B) ≡ ∃r.A ⊓ ∃r.B ?": (Exists("r", A & B), Exists("r", A) & Exists("r", B)),
    "∀r.(A ⊔ B) ≡ ∀r.A ⊔ ∀r.B ?": (Forall("r", A | B), Forall("r", A) | Forall("r", B)),
}
for name, (C, D) in laws.items():
    ok, counter = equivalent_on_samples(C, D)
    print(f"{name:30s} {'✔ (no counterexample)' if ok else '✘ counterexample found'}")

# %% [markdown]
# The last two lines are **not equivalences**. A counterexample makes it clear why.

# %%
ok, counter = equivalent_on_samples(Exists("r", A & B), Exists("r", A) & Exists("r", B))
x_in_right_not_left = ext(Exists("r", A) & Exists("r", B), counter) - ext(Exists("r", A & B), counter)
x = sorted(x_in_right_not_left)[0]
succ = sorted(y for (a, y) in counter["roles"]["r"] if a == x)
print(f"counterexample: {x} has r-successors {succ}")
for y in succ:
    print(f"   {y}: A={y in counter['concepts']['A']}, B={y in counter['concepts']['B']}")
print(f"→ {x} has an A successor and a B successor separately, but no successor that is both A and B.")

# %% [markdown]
# "∃hasPart.(Wire ⊓ Diamond)" (has a part that is a diamond wire) and "∃hasPart.Wire ⊓ ∃hasPart.Diamond" (has a wire part and also a diamond part) are different.
# That's why the position of a single parenthesis changes the meaning of an ontology definition.

# %% [markdown]
# ## 6. Negation normal form (NNF)
#
# Using the duality laws to **push negation all the way down in front of atomic concepts** gives negation normal form.
# The tableau reasoner in chapter 16 works on concepts converted to NNF, so we write the conversion here.

# %%
def nnf(C):
    if isinstance(C, (Atomic, TopC, BottomC)): return C
    if isinstance(C, And):    return And(nnf(C.a), nnf(C.b))
    if isinstance(C, Or):     return Or(nnf(C.a), nnf(C.b))
    if isinstance(C, Exists): return Exists(C.r, nnf(C.c))
    if isinstance(C, Forall): return Forall(C.r, nnf(C.c))
    # C is a Not
    inner = C.c
    if isinstance(inner, Atomic):  return C
    if isinstance(inner, TopC):    return Bottom
    if isinstance(inner, BottomC): return Top
    if isinstance(inner, Not):     return nnf(inner.c)                       # ¬¬C ≡ C
    if isinstance(inner, And):     return Or(nnf(Not(inner.a)), nnf(Not(inner.b)))
    if isinstance(inner, Or):      return And(nnf(Not(inner.a)), nnf(Not(inner.b)))
    if isinstance(inner, Exists):  return Forall(inner.r, nnf(Not(inner.c)))  # ¬∃r.C ≡ ∀r.¬C
    if isinstance(inner, Forall):  return Exists(inner.r, nnf(Not(inner.c)))  # ¬∀r.C ≡ ∃r.¬C

C_complex = ~(Exists("hasPart", Wire & ~Diamond) | Forall("canCut", Steel))
C_nnf = nnf(C_complex)
print("original:", C_complex)
print("NNF:     ", C_nnf)
print("equivalent (random interpretations):", equivalent_on_samples(C_complex, C_nnf,
      concept_names=("Wire", "Diamond", "Steel"), role_names=("hasPart", "canCut"))[0])

# %% [markdown]
# ## 7. Reading the names of the description logic family
#
# Add features to ALC one at a time and expressiveness grows, with letters added to the name. Let's lay them out so you can read the logical basis of OWL 2, **SROIQ(D)**.
#
# | Letter | What it adds | Example | Link to Part I |
# |---|---|---|---|
# | **AL** | basics (atomic negation, ⊓, ∀, limited ∃) | | |
# | **C** | full negation (Complement) → ⊔ and ∃ available | ¬(A ⊓ B) | |
# | **S** | ALC + **transitive roles** | partOf transitive | ch. 09 mereology |
# | **H** | role inclusion (role Hierarchy) | directPartOf ⊑ partOf | ch. 09 direct parts |
# | **R** | role chains, reflexive/irreflexive roles, etc. | locatedIn ∘ partOf ⊑ locatedIn | ch. 09 relation chains |
# | **O** | nominals: concepts made of specific individuals | {containment} | particulars |
# | **I** | inverse roles | hasPart ≡ partOf⁻ | |
# | **N** | number restrictions | ≤1 usesDevice | ch. 08 uniqueness |
# | **Q** | qualified number restrictions | ≥2 hasPart.Wire | |
# | **(D)** | datatypes | massKg some xsd:decimal | ch. 03 quantity |
#
# - **SHOIN(D)** = OWL 1 DL
# - **SROIQ(D)** = OWL 2 DL
# - **EL** = only ⊓, ∃, ⊤ (no negation, union or ∀) → the OWL 2 EL profile. Chapter 15 implements its reasoner.
#
# More expressiveness means higher computational complexity of reasoning. Concept satisfiability in ALC is PSPACE-complete and in SROIQ N2EXPTIME-complete, but in EL it is **polynomial time**.
# That's why medical ontologies with hundreds of thousands of concepts (SNOMED CT) are designed in EL.

# %% [markdown]
# ## Key points
#
# 1. Description logic = a decidable logic assembling **concepts** (unary), **roles** (binary) and **individuals**. No visible variables.
# 2. ALC's constructors: ⊤, ⊥, ¬, ⊓, ⊔, **∃r.C** (at least one), **∀r.C** (all). Their meanings are all set operations.
# 3. **∀r.C can be vacuously true.** Usually write ∃r.⊤ ⊓ ∀r.C together.
# 4. Equivalence C ≡ D means the same extension in every interpretation. ∃ distributes over ⊔ and ∀ over ⊓, but not the other way round.
# 5. **NNF**: negation pushed down to atoms using duality. The input format for reasoning algorithms.
# 6. Letters in the name stand for features. **OWL 2 DL = SROIQ(D)**; OWL 2 EL is the polynomial-time profile using only ⊓ and ∃.
#
# ## Questions to think about
#
# 1. If you define "equipment whose parts are all domestically made ≡ ∀hasPart.DomesticPart", how will equipment whose parts haven't been entered yet be classified? Is that desirable?
# 2. Chapter 05's differentiae are often expressed with ∃r.C. Can you find an example where a differentia is naturally expressed with ∀r.C?
#
# ## Exercises
#
# **Exercise 13-1.** Write the concept "tools that can cut steel but cannot cut concrete" and compute its extension in `I`.
#
# **Exercise 13-2.** Use `equivalent_on_samples` to check whether the following are equivalent, and interpret the counterexample if not: (a) ∀r.∀r.A and ∀r.A, (b) ∃r.⊤ ⊓ ∀r.⊥ and ⊥.
#
# **Exercise 13-3.** Write a check that "in an NNF result, ¬ appears only directly in front of atomic concepts" for `nnf`, and apply it to 100 randomly generated complex concepts.

# %%
# Space for exercises 13-1 to 13-3
