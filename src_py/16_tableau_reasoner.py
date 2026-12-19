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
# # 16. Implementing a tableau reasoner — proving by trying to build a model
#
# **Learning goals**
# - Understand the idea of the tableau algorithm: **"actually try to build a satisfying model; if that fails, it's impossible"**.
# - Implement ALC's expansion rules (⊓, ⊔, ∃, ∀), **clashes**, and **branching with backtracking**.
# - Know how **blocking** solves the problem of endless growth when handling TBox axioms.
# - Perform subsumption checks as unsatisfiability checks (C ⊑ D ⟺ C ⊓ ¬D unsatisfiable), and **extract a model** from a finished tableau to verify it with chapter 13's evaluator.
#
# ---
#
# ## Introduction
#
# Chapter 15's EL classifier only ever added facts. That worked because EL has no "this **or** that" (⊔) and no negation.
# In ALC, if "there is something that is A ⊔ B", it might be A or it might be B. We don't know which, so we have to **split into cases**.
#
# The tableau algorithm thinks like this:
# > I want to know whether concept C is satisfiable. So let's assume one instance x of C and **build up**, one by one, what C requires.
# > If it can be built to the end without contradiction, that is a model, and C is satisfiable.
# > If every choice of cases runs into a contradiction, C is unsatisfiable.
#
# Chapter 12 said "Γ ⊨ φ ⟺ Γ ∪ {¬φ} is unsatisfiable". The tableau checks the right-hand side by **trying to build a counter-model**. If no counter-model can be built, the entailment is proved.
# OWL DL reasoners such as HermiT, Pellet and FaCT++ are all sophisticated variants of this method (we use HermiT in chapter 24).

# %% [markdown]
# ## 1. Setup: concept representation and NNF
#
# We redefine chapter 13's concept representation compactly as tuples. The tableau works on **negation normal form (NNF)**, so we include the conversion too.

# %%
def atom(n): return ("atom", n)
def neg(c):  return ("not", c)
def conj(*cs):
    out = cs[0]
    for c in cs[1:]: out = ("and", out, c)
    return out
def disj(*cs):
    out = cs[0]
    for c in cs[1:]: out = ("or", out, c)
    return out
def some(r, c): return ("some", r, c)
def only(r, c): return ("only", r, c)
TOP, BOT = ("top",), ("bot",)

def nnf(C):
    k = C[0]
    if k in ("atom", "top", "bot"): return C
    if k in ("and", "or"): return (k, nnf(C[1]), nnf(C[2]))
    if k in ("some", "only"): return (k, C[1], nnf(C[2]))
    inner = C[1]; ik = inner[0]                    # k == "not"
    if ik == "atom": return C
    if ik == "top":  return BOT
    if ik == "bot":  return TOP
    if ik == "not":  return nnf(inner[1])
    if ik == "and":  return ("or", nnf(neg(inner[1])), nnf(neg(inner[2])))
    if ik == "or":   return ("and", nnf(neg(inner[1])), nnf(neg(inner[2])))
    if ik == "some": return ("only", inner[1], nnf(neg(inner[2])))
    if ik == "only": return ("some", inner[1], nnf(neg(inner[2])))

def show(C):
    k = C[0]
    if k == "atom": return C[1]
    if k == "top":  return "⊤"
    if k == "bot":  return "⊥"
    if k == "not":  return "¬" + show(C[1])
    if k == "and":  return f"({show(C[1])} ⊓ {show(C[2])})"
    if k == "or":   return f"({show(C[1])} ⊔ {show(C[2])})"
    if k == "some": return f"∃{C[1]}.{show(C[2])}"
    if k == "only": return f"∀{C[1]}.{show(C[2])}"

# %% [markdown]
# ## 2. The parts of a tableau
#
# **Completion graph**: nodes are the model's "objects", edges are role relations.
# Each node x has a **label L(x)** (the set of concepts x must belong to).
#
# Start from one node x₀ with L(x₀) = {C} and apply the following **expansion rules**.
#
# | Rule | Condition | Action |
# |---|---|---|
# | ⊓-rule | C₁ ⊓ C₂ ∈ L(x) | add C₁, C₂ to L(x) |
# | ⊔-rule | C₁ ⊔ C₂ ∈ L(x), neither present yet | **branch**: try a world with C₁ and a world with C₂ separately |
# | ∃-rule | ∃r.C ∈ L(x), x has no r-successor that is C | create a new node y, x →r→ y, L(y) = {C} |
# | ∀-rule | ∀r.C ∈ L(x), x →r→ y | add C to L(y) |
# | TBox rule | axiom C ⊑ D present | add ¬C ⊔ D to every node (internalization) |
#
# **Clash**: if a node contains both A and ¬A, or ⊥, that attempt fails.
#
# If every branch ends in a clash → **unsatisfiable**. If we reach a state with no clash and no applicable rule → **satisfiable** (the graph is a model).

# %% [markdown]
# ## 3. Blocking: preventing infinite loops
#
# Suppose the TBox contains "every human has a parent who is human" (Human ⊑ ∃hasParent.Human).
# If x₀ is Human, the ∃-rule creates a parent x₁; x₁ is also Human, so we create x₂ … nodes appear **forever**.
#
# Solution: if a new node y's label is **contained in the label of an ancestor z** (L(y) ⊆ L(z)), y is "in the same situation" as z, so we don't expand it further. This is called **blocking**.
# When building the model, the edges that should leave y are replaced by the edges leaving z (folding the infinite chain into a cycle).
# For ALC it has been proved that this **subset blocking** alone guarantees termination and correct results.

# %% [markdown]
# ## 4. Practice 1: implementing an ALC tableau

# %%
import copy

class Tableau:
    def __init__(self, tbox=(), trace=False):
        # turn TBox axioms C ⊑ D into ¬C ⊔ D (every node must satisfy them)
        self.tbox_concepts = [nnf(disj(neg(c), d)) for (c, d) in tbox]
        self.trace = trace
        self.steps = 0

    def log(self, depth, msg):
        if self.trace:
            print("  " * depth + msg)

    def satisfiable(self, C):
        state = {
            "labels": {0: {nnf(C)} | set(self.tbox_concepts)},
            "edges": [],          # (parent, role, child)
            "parent": {0: None},
            "next": 1,
        }
        self.log(0, f"start: x0 : {show(nnf(C))}")
        result = self._expand(state, 0)
        self.model_state = result
        return result is not None

    # -------- helpers --------
    @staticmethod
    def clash(labels):
        for x, L in labels.items():
            if BOT in L: return x, "⊥"
            for c in L:
                if c[0] == "atom" and neg(c) in L:
                    return x, f"{c[1]} and ¬{c[1]}"
        return None

    @staticmethod
    def ancestors(state, x):
        out, p = [], state["parent"][x]
        while p is not None:
            out.append(p); p = state["parent"][p]
        return out

    def blocked(self, state, x):
        if not self.tbox_concepts:
            return False          # without a TBox, the ALC tableau terminates without blocking (see section 8-1)
        for a in [x] + self.ancestors(state, x):        # blocked if x itself or an ancestor is blocked
            for z in self.ancestors(state, a):
                if state["labels"][a] <= state["labels"][z]:
                    return True
        return False

    # -------- expansion --------
    def _expand(self, state, depth):
        self.steps += 1
        c = self.clash(state["labels"])
        if c:
            self.log(depth, f"✘ clash: x{c[0]} has {c[1]}")
            return None
        L = state["labels"]

        # ⊓-rule
        for x in list(L):
            for C in list(L[x]):
                if C[0] == "and" and not (C[1] in L[x] and C[2] in L[x]):
                    L[x] |= {C[1], C[2]}
                    self.log(depth, f"⊓: add {show(C[1])}, {show(C[2])} to x{x}")
                    return self._expand(state, depth)

        # ∀-rule
        for (p, r, ch) in state["edges"]:
            for C in list(L[p]):
                if C[0] == "only" and C[1] == r and C[2] not in L[ch]:
                    L[ch].add(C[2])
                    self.log(depth, f"∀: {show(C)} of x{p} → add {show(C[2])} to x{ch}")
                    return self._expand(state, depth)

        # ⊔-rule (branching)
        for x in list(L):
            for C in list(L[x]):
                if C[0] == "or" and C[1] not in L[x] and C[2] not in L[x]:
                    for choice in (C[1], C[2]):
                        self.log(depth, f"⊔: {show(C)} of x{x} → try {show(choice)}")
                        branch = copy.deepcopy(state)
                        branch["labels"][x].add(choice)
                        res = self._expand(branch, depth + 1)
                        if res is not None:
                            return res
                    self.log(depth, f"   both choices failed → backtrack")
                    return None

        # ∃-rule (only on nodes that are not blocked)
        for x in sorted(L):
            if self.blocked(state, x):
                continue
            for C in sorted(L[x], key=show):
                if C[0] == "some":
                    r, filler = C[1], C[2]
                    if any(p == x and rr == r and filler in L[ch] for (p, rr, ch) in state["edges"]):
                        continue
                    y = state["next"]; state["next"] += 1
                    L[y] = {filler} | set(self.tbox_concepts)
                    state["parent"][y] = x
                    state["edges"].append((x, r, y))
                    self.log(depth, f"∃: {show(C)} of x{x} → new node x{y} : {show(filler)}")
                    return self._expand(state, depth)

        self.log(depth, "✔ no more applicable rules → model complete")
        return state

    # -------- subsumption: C ⊑ D ⟺ C ⊓ ¬D unsatisfiable --------
    def subsumes(self, C, D):
        return not self.satisfiable(conj(C, neg(D)))

# %% [markdown]
# ## 5. Practice 2: satisfiability — following the reasoning
#
# With `trace=True`, each rule application is printed. The first example is a satisfiable concept:
# "has a wire as a part, and all its parts are metal"

# %%
Wire, Metal, Diamond = atom("Wire"), atom("Metal"), atom("Diamond")
T = Tableau(trace=True)
C1 = conj(some("hasPart", Wire), only("hasPart", Metal))
print("satisfiable?", T.satisfiable(C1))

# %% [markdown]
# ∃hasPart.Wire at x0 created x1, and ∀hasPart.Metal added Metal to x1. It finished without a clash, so there is a model: "something with a metal wire as a part".
#
# Now an unsatisfiable concept: "has a diamond part, but none of its parts is diamond."

# %%
T = Tableau(trace=True)
C2 = conj(some("hasPart", Diamond), only("hasPart", neg(Diamond)))
print("satisfiable?", T.satisfiable(C2))

# %% [markdown]
# x1 got both Diamond and ¬Diamond and clashed; there are no other choices, so it is unsatisfiable.
#
# The third needs **branching**: "has a part that is a wire or a pulley, and none of its parts is a wire."

# %%
T = Tableau(trace=True)
Pulley = atom("Pulley")
C3 = conj(some("hasPart", disj(Wire, Pulley)), only("hasPart", neg(Wire)))
print("satisfiable?", T.satisfiable(C3))

# %% [markdown]
# At x1 the ⊔-rule tried Wire first, clashed with ¬Wire, then **backtracked** and tried Pulley, which succeeded. "Something with a pulley part" is the model.
# EL has no branching like this, which is why it runs in polynomial time; in ALC branches can multiply exponentially, which makes it hard (PSPACE-complete).

# %% [markdown]
# ## 6. Practice 3: subsumption checks
#
# To know whether C ⊑ D, check whether C ⊓ ¬D is unsatisfiable. The laws we "guessed" with random interpretations in chapter 13 can now be **proved**.

# %%
A, B = atom("A"), atom("B")
T = Tableau()
checks = {
    "∃r.(A ⊓ B) ⊑ ∃r.A ⊓ ∃r.B": (some("r", conj(A, B)), conj(some("r", A), some("r", B))),
    "∃r.A ⊓ ∃r.B ⊑ ∃r.(A ⊓ B)": (conj(some("r", A), some("r", B)), some("r", conj(A, B))),
    "∀r.A ⊓ ∃r.B ⊑ ∃r.(A ⊓ B)": (conj(only("r", A), some("r", B)), some("r", conj(A, B))),
    "∀r.A ⊔ ∀r.B ⊑ ∀r.(A ⊔ B)": (disj(only("r", A), only("r", B)), only("r", disj(A, B))),
    "∀r.(A ⊔ B) ⊑ ∀r.A ⊔ ∀r.B": (only("r", disj(A, B)), disj(only("r", A), only("r", B))),
}
for name, (C, D) in checks.items():
    print(f"{name:28s} → {'true (proved)' if T.subsumes(C, D) else 'false (counter-model exists)'}")

# %% [markdown]
# The third line is interesting. "If all parts are A and there is a B part, then there is a part that is both A and B" — true, because ∀ and ∃ meet and both A and B land on the same successor.
# Chapter 13 only confirmed "no counterexample" on 2,000 random interpretations; the tableau examines every possibility systematically and **settles** it.

# %% [markdown]
# ## 7. Practice 4: TBoxes and blocking
#
# Now we reason with TBox axioms. The first example is a cyclic axiom that needs blocking.

# %%
Human = atom("Human")
T = Tableau(tbox=[(Human, some("hasParent", Human))], trace=False)
print("TBox: Human ⊑ ∃hasParent.Human")
print("Is Human satisfiable?", T.satisfiable(Human), f"({T.steps} rule applications, {len(T.model_state['labels'])} nodes)")
print("parent–child edges:", [(f"x{p}", r, f"x{c}") for p, r, c in T.model_state["edges"]])

# %% [markdown]
# x0 is Human, so a parent x1 was created; x1's label equals x0's, so x1 was **blocked**. That's why it finished with two nodes.
# The model is built by folding the cycle: "x1's parent is again x1 (or someone in the same situation as x0)". An infinite chain of ancestors represented finitely.
#
# Next, an example of reasoning about subsumption with a TBox from the decommissioning domain.

# %%
WireSaw, CuttingDevice, Device = atom("WireSaw"), atom("CuttingDevice"), atom("Device")
Concrete, Steel, PlasmaTorch = atom("Concrete"), atom("Steel"), atom("PlasmaTorch")
tbox = [
    (WireSaw, CuttingDevice),
    (CuttingDevice, Device),
    (PlasmaTorch, CuttingDevice),
    (PlasmaTorch, only("canCut", Steel)),          # plasma torches cut only metal (steel)
    (Concrete, neg(Steel)),                        # concrete is not steel (disjoint)
]
T = Tableau(tbox=tbox)
qs = {
    "WireSaw ⊑ Device": (WireSaw, Device),
    "Is PlasmaTorch ⊓ ∃canCut.Concrete possible?": None,
    "PlasmaTorch ⊑ ¬∃canCut.Concrete": (PlasmaTorch, neg(some("canCut", Concrete))),
    "WireSaw ⊑ ¬∃canCut.Concrete": (WireSaw, neg(some("canCut", Concrete))),
}
for q, pair in qs.items():
    if pair is None:
        print(f"{q:42s} → {'yes' if T.satisfiable(conj(PlasmaTorch, some('canCut', Concrete))) else 'no (unsatisfiable)'}")
    else:
        print(f"{q:42s} → {'true' if T.subsumes(*pair) else 'false (does not follow)'}")

# %% [markdown]
# - "A plasma torch that cuts concrete" is **unsatisfiable**: plasma torches cut only steel, and concrete is not steel. The reasoner caught a design contradiction.
# - "Wire saws don't cut concrete" does **not** follow, because there is no such constraint on wire saws (open world, chapter 14).

# %% [markdown]
# ## 8. Practice 5: extracting a model from a finished tableau
#
# When the tableau succeeds, its graph is a model. Let's turn the graph into a chapter-13-style interpretation and **check with the evaluator that the original concept really holds**.
# Two reasoners (the tableau and the evaluator) checking each other.

# %%
def ext(C, I):
    D = I["domain"]; k = C[0]
    if k == "top": return set(D)
    if k == "bot": return set()
    if k == "atom": return set(I["concepts"].get(C[1], set()))
    if k == "not": return set(D) - ext(C[1], I)
    if k == "and": return ext(C[1], I) & ext(C[2], I)
    if k == "or":  return ext(C[1], I) | ext(C[2], I)
    R = I["roles"].get(C[1], set()); F = ext(C[2], I)
    if k == "some": return {x for x in D if any((x, y) in R and y in F for y in D)}
    if k == "only": return {x for x in D if all((x, y) not in R or y in F for y in D)}

def extract_model(T):
    st = T.model_state
    I = {"domain": {f"x{n}" for n in st["labels"]}, "concepts": {}, "roles": {}}
    for n, L in st["labels"].items():
        for c in L:
            if c[0] == "atom":
                I["concepts"].setdefault(c[1], set()).add(f"x{n}")
    for (p, r, ch) in st["edges"]:
        I["roles"].setdefault(r, set()).add((f"x{p}", f"x{ch}"))
    return I

T = Tableau()
C = conj(some("hasPart", disj(Wire, Pulley)), only("hasPart", neg(Wire)), some("hasPart", Metal))
print("concept:", show(C))
print("satisfiable?", T.satisfiable(C))
I = extract_model(T)
print("extracted model:", I)
print("x0 ∈ Cᴵ ? (checked by the evaluator)", "x0" in ext(nnf(C), I))

# %% [markdown]
# In the model built by the tableau, the evaluator independently confirmed that x0 satisfies concept C.
# (When blocking occurs, blocked nodes' edges also need folding back to the ancestor. This simple implementation leaves that out.)

# %% [markdown]
# ## 8-1. Is this reasoner correct? — automatic cross-checking
#
# If you build a reasoner yourself, a few examples are not enough to show it "works". Let's run **automatic checks** in two directions.
#
# 1. **Checking "satisfiable" verdicts**: without a TBox no blocking is needed (this becomes important below), so whenever the tableau says "satisfiable", **the evaluator can check the extracted model directly**. Any failure is a bug.
# 2. **Checking "unsatisfiable" verdicts**: for concepts the tableau calls unsatisfiable, look for a model among **all interpretations** over small domains (1–2 elements) and thousands of random 3-element interpretations. Finding one is a bug.
#
# The second check is not a complete proof: it can miss concepts whose models need many elements. So we can only say "no counterexample found".
# For stronger confirmation, compare results with an **independent reasoner** such as HermiT (chapters 24, 29).

# %%
import random
from itertools import product

def random_concept(rng, depth):
    atoms = [atom("A"), atom("B")]
    if depth == 0 or rng.random() < 0.3:
        a = rng.choice(atoms)
        return neg(a) if rng.random() < 0.4 else a
    k = rng.choice(["and", "or", "some", "only", "not"])
    if k == "and":  return conj(random_concept(rng, depth - 1), random_concept(rng, depth - 1))
    if k == "or":   return disj(random_concept(rng, depth - 1), random_concept(rng, depth - 1))
    if k == "some": return some("r", random_concept(rng, depth - 1))
    if k == "only": return only("r", random_concept(rng, depth - 1))
    return neg(random_concept(rng, depth - 1))

def all_interps(n):
    D = [f"d{i}" for i in range(n)]
    pairs = [(a, b) for a in D for b in D]
    for abits in product([0, 1], repeat=n):
        for bbits in product([0, 1], repeat=n):
            for rbits in product([0, 1], repeat=len(pairs)):
                yield {"domain": set(D),
                       "concepts": {"A": {d for d, b in zip(D, abits) if b}, "B": {d for d, b in zip(D, bbits) if b}},
                       "roles": {"r": {p for p, b in zip(pairs, rbits) if b}}}

def random_interp(rng, n=3):
    D = [f"d{i}" for i in range(n)]
    return {"domain": set(D),
            "concepts": {"A": {d for d in D if rng.random() < .5}, "B": {d for d in D if rng.random() < .5}},
            "roles": {"r": {(a, b) for a in D for b in D if rng.random() < .4}}}

small_interps = list(all_interps(1)) + list(all_interps(2))
rng = random.Random(0)
stats = {"sat_verified": 0, "sat_failed": 0, "unsat_no_counterexample": 0, "unsat_counterexample": 0}
for trial in range(300):
    C = random_concept(rng, 3)
    T = Tableau()
    if T.satisfiable(C):
        I = extract_model(T)
        ok = "x0" in ext(nnf(C), I)
        stats["sat_verified" if ok else "sat_failed"] += 1
        if not ok: print("✘ model check failed:", show(C))
    else:
        found = any(ext(nnf(C), I) for I in small_interps) or \
                any(ext(nnf(C), random_interp(rng)) for _ in range(500))
        stats["unsat_counterexample" if found else "unsat_no_counterexample"] += 1
        if found: print("✘ called unsatisfiable but a model exists:", show(C))
print("cross-check on 300 random concepts:", stats)

# %% [markdown]
# **What this check actually caught.** The first time this check was run while writing the chapter, **1 of 300 failed**: `∃r.∃r.A ⊓ ∃r.A`.
# The cause was blocking. The first implementation checked for blocking even without a TBox, and the new node x1's label {∃r.A} was contained in x0's label, so x1 was **blocked**.
# Blocking itself is logically fine (x1 can borrow x0's successors, so "satisfiable" was the right answer). But `extract_model` doesn't fold blocked nodes, so **the extracted model was incomplete**.
# Without a TBox, an ALC tableau always terminates without blocking (concept depth is finite), so the implementation was fixed to **not block when there is no TBox**. The output above is after the fix.
#
# Random cross-checking found a defect that a few small examples never revealed. That is the value of automatic checks.
#
# **Reading the result.**
# - Every "satisfiable" verdict was **verified with the extracted model** (0 failures).
# - For "unsatisfiable" verdicts, **no counterexample was found** among small interpretations.
#
# This is not "a proof that the implementation is correct" but **evidence that "we looked for bugs and didn't find any"**.
# In particular, cases with a TBox and blocking (section 7) are not covered by this check. Solve exercise 16-3 (model extraction for blocked nodes) and those cases can be checked the same way.
# Before using a home-made reasoner's results in practice, always run automatic checks like these and compare with an independent reasoner.

# %% [markdown]
# ## 9. What real reasoners add
#
# What we built is the textbook basic algorithm. Real reasoners such as HermiT and Pellet add:
# - **Expressiveness**: inverse roles, number restrictions, nominals, datatypes, role chains (SROIQ) — blocking conditions get much more complex (pairwise blocking etc.)
# - **Optimizations**: absorption (adding TBox axioms only where needed instead of ¬C ⊔ D on every node), semantic branching, dependency-directed backtracking, caching
# - **Classification optimizations**: follow the hierarchy instead of testing every pair of concepts
# - HermiT uses a **hypertableau** instead of a tableau to reduce non-determinism (branching).
#
# The core idea is the same: **"try to build a counter-model; if you can't, it's proved."**

# %% [markdown]
# ## Key points
#
# 1. Tableau = a proof method that **actually tries to build a model**. Success means satisfiable; if every attempt clashes, unsatisfiable.
# 2. Expansion rules: ⊓ (add), ⊔ (**branch**), ∃ (new node), ∀ (propagate to successors). Clash: A and ¬A, or ⊥.
# 3. Because of branching and backtracking, ALC reasoning is harder than EL (PSPACE-complete vs. polynomial).
# 4. TBox axioms C ⊑ D are **internalized** as ¬C ⊔ D on every node. Infinite expansion from cyclic axioms is stopped by **blocking**.
# 5. **Subsumption C ⊑ D ⟺ C ⊓ ¬D unsatisfiable.** Chapter 13's "guesses" become "proofs".
# 6. A finished tableau is a model, so it can be checked independently with the evaluator — and random cross-checking can find real bugs.
#
# ## Questions to think about
#
# 1. Which side the ⊔-rule tries first can make a big difference to speed. What heuristics would be good?
# 2. Is the model the tableau returns with "satisfiable" unique? If there are other models, how do they relate to chapter 14's "unknown"?
#
# ## Exercises
#
# **Exercise 16-1.** Run `Tableau().subsumes(conj(only("r", A), some("r", B)), some("r", conj(A, B)))` with `trace=True` and explain where and why the clash happens.
#
# **Exercise 16-2.** Check that `WireSaw ⊓ PlasmaTorch` becomes unsatisfiable when you add `(WireSaw, neg(PlasmaTorch))` to practice 4's TBox. Can it become unsatisfiable without a disjointness axiom?
#
# **Exercise 16-3.** Fix `extract_model` to handle blocked nodes: for a blocked node y, find an ancestor z whose label contains y's, and redirect edges into y to z. Verify the model for the `Human ⊑ ∃hasParent.Human` example with the evaluator.

# %%
# Space for exercises 16-1 to 16-3
