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
# # 12. First-order logic and models — philosophy in computable form
#
# **Learning goals**
# - Distinguish the syntax of first-order logic (terms, predicates, connectives, quantifiers) from its semantics (interpretations, satisfaction).
# - Define **satisfiability, validity and entailment (consequence)** in terms of models, and compute them directly over small domains.
# - Understand exactly what "follows from the axioms (⊨)" means. This is the definition of what every reasoner does.
# - Know why first-order logic is hard to use as-is for an ontology language (undecidability), and explain why description logics came about.
#
# ---
#
# ## Introduction
#
# In Part I we moved philosophical distinctions into "logical form" several times: existence as ∃ (chapters 01, 08), the axioms of parthood (chapter 09), event semantics (chapter 11).
# This chapter sets out the tool properly: **first-order logic (FOL)**.
#
# The most important notion is the **model**.
# When an engineering ontology says "the reasoner found a new fact", the precise meaning is:
# **"In every model that makes the axioms true, that fact is true as well."**
# Understand this sentence precisely and all the inference in Parts II–III (classification, consistency checking, the open-world assumption) ties together.

# %% [markdown]
# ## 1. Syntax: what can be written
#
# **Vocabulary (signature)**
# - **Constants**: names of particular objects. `saw1`, `kim`
# - **Predicates**: properties of objects or relations between them. `WireSaw(x)` (unary), `partOf(x, y)` (binary)
# - **Variables**: `x`, `y`, `z` — placeholders for objects
#
# **Formulas**
# - Atomic formulas: `WireSaw(saw1)`, `partOf(x, y)`, `x = y`
# - Connectives: ¬A, A ∧ B, A ∨ B, A → B, A ↔ B
# - Quantifiers: ∀x A (for every x, A), ∃x A (there is an x such that A)
#
# "First-order" means quantifiers range only over **objects**. Quantifying over predicates, as in "for every **property** P", gives second-order logic.
# Chapter 07's metaclass problem (properties of classes) touched the boundary of first-order logic.
#
# **Sentences**: formulas without free variables. `∀x (WireSaw(x) → CuttingDevice(x))` is a sentence; `WireSaw(x)` is not (we haven't said what x is).

# %% [markdown]
# ## 2. Semantics: interpretation and satisfaction
#
# A sentence by itself is neither true nor false. It gets a truth value only once an **interpretation (structure)** is given.
#
# Interpretation 𝓘 = (Δ, ·ᴵ)
# - **Δ (domain)**: a non-empty set of objects
# - interpretation of a **constant**: cᴵ ∈ Δ — the object the name denotes
# - interpretation of a **unary predicate**: Pᴵ ⊆ Δ — the objects with that property
# - interpretation of a **binary predicate**: Rᴵ ⊆ Δ × Δ — the pairs standing in that relation
#
# If 𝓘 makes sentence φ true we write **𝓘 ⊨ φ** ("𝓘 satisfies φ", "𝓘 is a model of φ").
#
# The evaluator from chapter 08 was exactly a function computing "does 𝓘 ⊨ φ?". Here we refine it a bit.

# %%
from itertools import product

def holds(f, I, env=None):
    """Is formula f true in interpretation I (env gives the values of variables)?"""
    env = env or {}
    op = f[0]
    val = lambda t: env.get(t, I.get("const", {}).get(t, t))
    if op == "pred":
        _, P, *args = f
        vals = tuple(val(a) for a in args)
        return (vals[0] if len(vals) == 1 else vals) in I["pred"].get(P, set())
    if op == "eq":     return val(f[1]) == val(f[2])
    if op == "not":    return not holds(f[1], I, env)
    if op == "and":    return holds(f[1], I, env) and holds(f[2], I, env)
    if op == "or":     return holds(f[1], I, env) or holds(f[2], I, env)
    if op == "implies": return (not holds(f[1], I, env)) or holds(f[2], I, env)
    if op == "iff":    return holds(f[1], I, env) == holds(f[2], I, env)
    if op == "forall": return all(holds(f[2], I, {**env, f[1]: d}) for d in I["domain"])
    if op == "exists": return any(holds(f[2], I, {**env, f[1]: d}) for d in I["domain"])
    raise ValueError(op)

# pretty-printer for formulas
def show(f):
    op = f[0]
    if op == "pred":   return f"{f[1]}({', '.join(f[2:])})"
    if op == "eq":     return f"{f[1]} = {f[2]}"
    if op == "not":    return f"¬{show(f[1])}"
    sym = {"and": "∧", "or": "∨", "implies": "→", "iff": "↔"}
    if op in sym:      return f"({show(f[1])} {sym[op]} {show(f[2])})"
    if op == "forall": return f"∀{f[1]} {show(f[2])}"
    if op == "exists": return f"∃{f[1]} {show(f[2])}"

# convenience constructors
P = lambda name, *args: ("pred", name, *args)
Not = lambda a: ("not", a)
And = lambda a, b: ("and", a, b)
Or = lambda a, b: ("or", a, b)
Imp = lambda a, b: ("implies", a, b)
All = lambda v, a: ("forall", v, a)
Ex = lambda v, a: ("exists", v, a)

I1 = {
    "domain": {"saw1", "torch1", "wall3"},
    "const": {},
    "pred": {"WireSaw": {"saw1"}, "CuttingDevice": {"saw1", "torch1"}, "Concrete": {"wall3"},
             "canCut": {("saw1", "wall3")}},
}

sentences = [
    All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
    Ex("x", And(P("CuttingDevice", "x"), Not(P("WireSaw", "x")))),
    All("x", Imp(P("CuttingDevice", "x"), Ex("y", P("canCut", "x", "y")))),
    All("x", Imp(P("Concrete", "x"), Ex("y", P("canCut", "y", "x")))),
]
for s in sentences:
    print(f"I1 ⊨ {show(s):55s} ? {holds(s, I1)}")

# %% [markdown]
# **Reading the result.**
# 1. "Every wire saw is a cutting device" — true in I1.
# 2. "There is a cutting device that is not a wire saw" — true, because of torch1.
# 3. "Every cutting device can cut something" — **false**, because torch1 cuts nothing.
# 4. "Every piece of concrete can be cut by something" — true.
#
# Note the **order** of quantifiers in 3. ∀x ∃y means "for each x there is a y (which may differ per x)"; ∃y ∀x means "there is one y common to every x" — completely different.

# %% [markdown]
# ## 3. Three core notions: satisfiability, validity, entailment
#
# Now we widen our view from "one interpretation" to "all interpretations".
#
# - **Satisfiable**: there is **at least one** interpretation making φ true. → "not a contradiction"
# - **Valid**: φ is true in **every** interpretation. → "a logical truth"
# - **Entailment**: every model of the axiom set Γ is also a model of φ. **Γ ⊨ φ**
#   → "if Γ is true, φ must be true"
#
# The three are connected:
# - Γ ⊨ φ  ⟺  Γ ∪ {¬φ} is **unsatisfiable**
#
# This last relation is the principle behind the tableau reasoner in chapter 16. To know whether φ follows, "look for an interpretation making Γ and ¬φ true at once, and show there is none".

# %% [markdown]
# ### Practice 1: enumerating every interpretation over a small domain
#
# There are infinitely many real "interpretations" (domain size is unbounded). But for learning, let's **limit domain size to 1–3** and enumerate all interpretations.
# That lets you see "true in every model" with your own eyes. (Beware: no counterexample over small domains does not mean valid in general.)

# %%
def all_interpretations(unary, binary, max_size=2):
    """Generate every interpretation of the given predicate vocabulary with domain sizes 1..max_size."""
    for n in range(1, max_size + 1):
        D = [f"d{i}" for i in range(n)]
        pairs = [(a, b) for a in D for b in D]
        unary_choices = [list(product([0, 1], repeat=n)) for _ in unary]
        binary_choices = [list(product([0, 1], repeat=len(pairs))) for _ in binary]
        for ub in product(*unary_choices):
            for bb in product(*binary_choices):
                pred = {}
                for name, bits in zip(unary, ub):
                    pred[name] = {d for d, b in zip(D, bits) if b}
                for name, bits in zip(binary, bb):
                    pred[name] = {p for p, b in zip(pairs, bits) if b}
                yield {"domain": set(D), "const": {}, "pred": pred}

def entails(gamma, phi, unary, binary, max_size=2):
    """Check Γ ⊨ φ over small domains. Returns a counter-interpretation if there is one."""
    count = 0
    for I in all_interpretations(unary, binary, max_size):
        if all(holds(g, I) for g in gamma):
            count += 1
            if not holds(phi, I):
                return False, I, count
    return True, None, count

def satisfiable(gamma, unary, binary, max_size=2):
    for I in all_interpretations(unary, binary, max_size):
        if all(holds(g, I) for g in gamma):
            return True, I
    return False, None

# %% [markdown]
# ### Practice 2: checking an entailment — the syllogism
#
# Let's check Aristotle's classic syllogism (Barbara).
# - Every wire saw is a cutting device.
# - Every cutting device is equipment.
# - ⊨ Every wire saw is equipment.

# %%
gamma = [All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
         All("x", Imp(P("CuttingDevice", "x"), P("Equipment", "x")))]
phi = All("x", Imp(P("WireSaw", "x"), P("Equipment", "x")))
ok, counter, n_models = entails(gamma, phi, ["WireSaw", "CuttingDevice", "Equipment"], [], max_size=3)
print(f"Γ ⊨ {show(phi)} ? {ok}  (checked all {n_models} interpretations satisfying Γ)")

# And the other direction?
phi2 = All("x", Imp(P("Equipment", "x"), P("WireSaw", "x")))
ok2, counter2, _ = entails(gamma, phi2, ["WireSaw", "CuttingDevice", "Equipment"], [], max_size=3)
print(f"Γ ⊨ {show(phi2)} ? {ok2}")
print("   counter-interpretation:", {k: sorted(v) for k, v in counter2["pred"].items()}, "domain:", sorted(counter2["domain"]))

# %% [markdown]
# The first is true in every interpretation satisfying Γ, so it **is entailed**.
# The second ("all equipment is a wire saw") has a counter-interpretation: one with equipment that isn't a wire saw doesn't contradict Γ. So it **is not entailed**.
#
# Being able to show a counter-interpretation matters. To "why isn't this inferred?" you can answer "because a world like this is possible".

# %% [markdown]
# ### Practice 3: not entailed ≠ false (the seed of the open world)
#
# Put "saw1 is a wire saw" into Γ and ask whether "saw1 is not a plasma torch" follows.

# %%
I_const = lambda I: {**I, "const": {"saw1": "d0"}}

gamma3 = [P("WireSaw", "saw1"), All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x")))]
query_pos = P("PlasmaTorch", "saw1")
query_neg = Not(P("PlasmaTorch", "saw1"))

def entails_c(gamma, phi, unary, binary, max_size=2):
    for I in all_interpretations(unary, binary, max_size):
        I = I_const(I)
        if all(holds(g, I) for g in gamma) and not holds(phi, I):
            return False
    return True

U = ["WireSaw", "CuttingDevice", "PlasmaTorch"]
print("Γ ⊨ PlasmaTorch(saw1) ?  ", entails_c(gamma3, query_pos, U, []))
print("Γ ⊨ ¬PlasmaTorch(saw1) ? ", entails_c(gamma3, query_neg, U, []))

gamma4 = gamma3 + [All("x", Not(And(P("WireSaw", "x"), P("PlasmaTorch", "x"))))]   # add a disjointness axiom
print("\nafter adding the disjointness axiom")
print("Γ' ⊨ ¬PlasmaTorch(saw1) ?", entails_c(gamma4, query_neg, U, []))

# %% [markdown]
# **Reading the result.** At first neither PlasmaTorch(saw1) nor ¬PlasmaTorch(saw1) is entailed. **We don't know.**
# An interpretation where saw1 is both a wire saw and a plasma torch doesn't contradict Γ (the axioms don't rule it out).
# Only after adding the **disjointness axiom** "wire saws and plasma torches don't overlap" does "saw1 is not a plasma torch" follow.
#
# This is the logical root of the **open-world assumption** covered in detail in chapter 14. First-order entailment is open-world by nature.
# Databases assume "if it isn't written, it's false" (closed world), but logic says "possible unless the axioms rule it out".
# That's why, when building ontologies, it is important to **state negative knowledge (disjointness, impossibility) explicitly**.

# %% [markdown]
# ### Practice 4: unsatisfiable = contradictory
#
# Now let's build a set of axioms that contradict each other.

# %%
gamma5 = [
    All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
    All("x", Not(And(P("CuttingDevice", "x"), P("Furniture", "x")))),
    Ex("x", And(P("WireSaw", "x"), P("Furniture", "x"))),             # "there is a wire saw that is also furniture"
]
sat, model = satisfiable(gamma5, ["WireSaw", "CuttingDevice", "Furniture"], [], max_size=3)
print("satisfiable?", sat)

# %% [markdown]
# Wire saws are cutting devices, cutting devices are not furniture, yet there is a wire saw that is furniture — **no interpretation can make all three true at once.**
# From an unsatisfiable axiom set **any sentence at all** is entailed (there are no models, so "true in every model" holds vacuously). This is the principle of explosion.
# That's why reasoners always check **consistency** before doing anything else (OWL inconsistency detection, chapter 24).

# %% [markdown]
# ## 4. Why not use first-order logic as is?
#
# First-order logic is very expressive. But it has a big weakness.
#
# - **Undecidability**: as Church and Turing proved (1936), there is no algorithm that decides whether an arbitrary first-order sentence is valid.
#   Ask a reasoner a question and **it might never answer**.
# - Our enumeration only finished because we limited domain size. In general you'd have to check infinitely many domain sizes.
#
# Ontology systems need the guarantee that "every question gets an answer". So people looked for **decidable fragments** of first-order logic, the main one being **description logic**.
#
# | Logic | Expressiveness | Reasoning |
# |---|---|---|
# | propositional logic | low (no quantifiers) | decidable (NP-complete) |
# | description logics (ALC, SROIQ…) | medium (unary and binary predicates, restricted quantification) | **decidable** |
# | first-order logic | high | undecidable |
# | second-order logic | very high | not even a complete proof system |
#
# Description logics restrict first-order logic like this:
# - predicates are only **unary (concepts)** and **binary (roles)**
# - quantification only **along relations**: ∃r.C = ∃y (r(x, y) ∧ C(y)), ∀r.C = ∀y (r(x, y) → C(y))
# - no visible variables (it behaves as if there is just one variable)
#
# Thanks to these restrictions, reasoning always terminates. Chapter 13 begins description logic.

# %% [markdown]
# ### Preview: translating description logic into first-order logic
#
# Description logic can be seen as a "shorthand" for first-order logic. A translation function makes it easy to move between the two notations in chapter 13.

# %%
def dl_to_fol(concept, var="x", depth=0):
    """Translate a simple DL concept into a first-order logic string."""
    kind = concept[0]
    nxt = "y" if var == "x" else ("z" if var == "y" else "w")
    if kind == "atom":   return f"{concept[1]}({var})"
    if kind == "not":    return f"¬{dl_to_fol(concept[1], var)}"
    if kind == "and":    return f"({dl_to_fol(concept[1], var)} ∧ {dl_to_fol(concept[2], var)})"
    if kind == "or":     return f"({dl_to_fol(concept[1], var)} ∨ {dl_to_fol(concept[2], var)})"
    if kind == "some":   return f"∃{nxt} ({concept[1]}({var}, {nxt}) ∧ {dl_to_fol(concept[2], nxt)})"
    if kind == "only":   return f"∀{nxt} ({concept[1]}({var}, {nxt}) → {dl_to_fol(concept[2], nxt)})"

examples = {
    "WireSaw ⊓ ∃hasPart.Wire": ("and", ("atom", "WireSaw"), ("some", "hasPart", ("atom", "Wire"))),
    "∀canCut.Steel": ("only", "canCut", ("atom", "Steel")),
    "∃hasPart.(Wire ⊓ ∃hasPart.Bead)": ("some", "hasPart", ("and", ("atom", "Wire"), ("some", "hasPart", ("atom", "Bead")))),
}
for dl, c in examples.items():
    print(f"{dl:35s}  ≡  {dl_to_fol(c)}")

# %% [markdown]
# ## Key points
#
# 1. First-order logic = constants, predicates, variables, connectives, quantifiers (over objects only). A sentence gets a truth value only under an interpretation.
# 2. Interpretation = domain Δ + extensions of names and predicates. 𝓘 ⊨ φ means "𝓘 is a model of φ".
# 3. **Satisfiable** (at least one model), **valid** (true in every interpretation), **entailment** Γ ⊨ φ (φ true in every model of Γ).
# 4. Γ ⊨ φ ⟺ Γ ∪ {¬φ} unsatisfiable. A counter-interpretation shows why something is not entailed.
# 5. Not entailed ≠ false. Negative knowledge follows only if **stated** (the root of the open world).
# 6. First-order logic is undecidable → we use its decidable fragments, **description logics**.
#
# ## Questions to think about
#
# 1. What errors could come from assuming "no counterexample over small domains means valid"? Can you think of a sentence whose counterexamples only appear over large domains?
# 2. A database query (SQL) computes truth in one interpretation (the current data); a reasoner computes truth in all models. When does a business need each?
#
# ## Exercises
#
# **Exercise 12-1.** For the binary predicate `partOf`, take chapter 09's reflexivity, antisymmetry and transitivity axioms as Γ and use `entails` to check that "∀x∀y (partOf(x,y) ∧ partOf(y,x) → x=y)" is entailed and "∀x∀y (partOf(x,y) → partOf(y,x))" is not. (Hint: `binary=["partOf"]`, equality is `("eq", "x", "y")`.)
#
# **Exercise 12-2.** Check which of ∀x ∃y canCut(x, y) and ∃y ∀x canCut(x, y) entails the other, and print a counter-interpretation for the direction that fails.

# %%
# Space for exercises 12-1 and 12-2
