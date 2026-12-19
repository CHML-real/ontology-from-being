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
# # 15. Implementing an EL classifier — definitions make classifications
#
# **Learning goals**
# - Explain why the description logic EL (⊓, ∃, ⊤) is used for large ontologies.
# - Understand, step by step, the two stages of the classification algorithm: **normalization** and **applying completion rules**.
# - Implement a classifier that tracks the **justification (why a conclusion was reached)** of each inference.
# - See how the difference between defined classes (≡) and primitive classes (⊑) changes classification results.
# - Handle ABox reasoning (realization) with the same algorithm, by turning individuals into "nominal concepts".
#
# ---
#
# ## Introduction
#
# The medical terminology SNOMED CT has more than 350,000 concepts. No human could write down all their parent–child relations by hand.
# Instead, each concept is **defined** (e.g. "viral pneumonia ≡ pneumonia ⊓ ∃causedBy.Virus") and a reasoner **computes** the hierarchy from the definitions.
# Reasoners that do this in seconds (ELK and others) use the **EL completion algorithm** we build in this chapter.
#
# Chapter 05 said "a definition becomes a classifier". This chapter proves it in code.

# %% [markdown]
# ## 1. Why EL?
#
# EL is ALC **without negation (¬), union (⊔) and value restrictions (∀)**. What remains is ⊤, ⊓ and ∃r.C.
#
# That looks like a big loss of expressiveness, but much real domain knowledge needs nothing more.
# - "A wire saw is a cutting device": WireSaw ⊑ CuttingDevice
# - "Diamond wire saw ≡ wire saw ⊓ has a wire carrying diamond beads": ⊓ and ∃ suffice
# - "A bead is part of a wire": Bead ⊑ ∃partOf.Wire
#
# What you get in return is **polynomial-time reasoning**. In ALC, ⊔ forces you to search case by case, "is it this or that?" (chapter 16); EL has no case splits.
# You just keep **adding** facts, and stop when there is nothing left to add. This is called **saturation**.
#
# We reuse chapter 13's notation, with only the constructors EL needs.

# %%
from dataclasses import dataclass
import itertools

class Concept:
    def __and__(self, o): return And(self, o)

@dataclass(frozen=True)
class Atomic(Concept):
    name: str
    def __repr__(self): return self.name

@dataclass(frozen=True)
class TopC(Concept):
    def __repr__(self): return "⊤"

@dataclass(frozen=True)
class And(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊓ {self.b})"

@dataclass(frozen=True)
class Exists(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∃{self.r}.{self.c}"

Top = TopC()
A_ = Atomic

# %% [markdown]
# ## 2. Stage 1: normalization
#
# The completion rules apply only when axioms are in one of the **four normal forms** below, so we first break every axiom into these forms.
#
# | Normal form | Example |
# |---|---|
# | (NF1) A ⊑ B | WireSaw ⊑ CuttingDevice |
# | (NF2) A₁ ⊓ … ⊓ Aₙ ⊑ B | WireSaw ⊓ X₁ ⊑ DiamondWireSaw |
# | (NF3) A ⊑ ∃r.B | Bead ⊑ ∃partOf.Wire |
# | (NF4) ∃r.A ⊑ B | ∃hasCapacity.Reason ⊑ X₂ |
#
# Here A and B are atomic concepts or ⊤. If a complex concept is in the way, we introduce **fresh names (X₀, X₁, …)** to split it.
#
# Normalization rules:
# - C ≡ D → C ⊑ D and D ⊑ C
# - C ⊑ D₁ ⊓ D₂ → C ⊑ D₁, C ⊑ D₂
# - (complex) ⊑ (complex) → complex₁ ⊑ X, X ⊑ complex₂
# - C ⊑ ∃r.(complex D) → C ⊑ ∃r.X, X ⊑ D
# - ∃r.(complex C) ⊑ D → C ⊑ X, ∃r.X ⊑ D
# - (… ⊓ complex ⊓ …) ⊑ D → substitute complex ⊑ X — **careful**: on the left-hand side you need complex ⊑ X, not X ⊑ complex
#
# Introducing fresh names preserves the original meaning (nothing is claimed about the fresh names, so subsumptions among the original names don't change).

# %% [markdown]
# ## 3. Stage 2: completion rules
#
# For each atomic concept A we maintain two things.
# - **S(A)**: the set of concepts known to subsume A. Initially {A, ⊤}
# - **R(r)**: the set of pairs (A, B) known to satisfy "every instance of A has an r-successor that is a B"
#
# Then we apply the rules repeatedly until nothing changes.
#
# | Rule | Condition | Conclusion | Intuition |
# |---|---|---|---|
# | **CR1** | A' ∈ S(A), A' ⊑ B | add B to S(A) | a superclass of a superclass is a superclass |
# | **CR2** | A₁,…,Aₙ ∈ S(A), A₁⊓…⊓Aₙ ⊑ B | add B to S(A) | all conditions of a definition met |
# | **CR3** | A' ∈ S(A), A' ⊑ ∃r.B | add (A, B) to R(r) | a successor required by a superclass |
# | **CR4** | (A, B) ∈ R(r), B' ∈ S(B), ∃r.B' ⊑ C | add C to S(A) | classify by a successor's properties |
# | **CR5** | (A, B) ∈ R(r), (B, C) ∈ R(s), r∘s ⊑ t | add (A, C) to R(t) | role chains, transitivity |
# | **CR6** | (A, B) ∈ R(r), r ⊑ s | add (A, B) to R(s) | role inclusion |
#
# When it finishes, **A ⊑ B is entailed ⟺ B ∈ S(A)** (correctness proved by Baader, Brandt and Lutz, 2005).

# %% [markdown]
# ## 4. Practice 1: an EL classifier that tracks justifications
#
# The classifier records, every time it adds something to S(A), which rule added it and because of what.
# That lets us answer "why was the philosopher classified as human?" It is a simple version of the "justification" feature of real reasoners.

# %%
class ELReasoner:
    def __init__(self):
        self.axioms = []                 # (lhs, rhs)
        self.role_chains = []            # ((r, s), t) chain / ((r,), t) inclusion
        self._fresh = itertools.count()
        self.individuals = set()

    # ---------- adding axioms ----------
    def sub(self, C, D):      self.axioms.append((C, D))
    def equiv(self, C, D):    self.sub(C, D); self.sub(D, C)
    def transitive(self, r):  self.role_chains.append(((r, r), r))
    def subrole(self, r, s):  self.role_chains.append(((r,), s))
    def chain(self, r, s, t): self.role_chains.append(((r, s), t))
    def assert_type(self, a, C):
        self.individuals.add(a); self.sub(A_("{" + a + "}"), C)
    def assert_role(self, a, r, b):
        self.individuals |= {a, b}; self.sub(A_("{" + a + "}"), Exists(r, A_("{" + b + "}")))

    # ---------- normalization ----------
    def _new(self): return A_(f"X{next(self._fresh)}")
    @staticmethod
    def _basic(C): return isinstance(C, (Atomic, TopC))
    @staticmethod
    def _flatten(C): return ELReasoner._flatten(C.a) + ELReasoner._flatten(C.b) if isinstance(C, And) else [C]

    def normalize(self):
        todo, nf = list(self.axioms), []
        while todo:
            C, D = todo.pop(0)
            if isinstance(D, And):
                todo += [(C, D.a), (C, D.b)]; continue
            if not self._basic(C) and not self._basic(D):
                X = self._new(); todo += [(C, X), (X, D)]; continue
            if isinstance(D, Exists) and not self._basic(D.c):
                X = self._new(); todo += [(C, Exists(D.r, X)), (X, D.c)]; continue
            if isinstance(C, Exists) and not self._basic(C.c):
                X = self._new(); todo += [(C.c, X), (Exists(C.r, X), D)]; continue
            if isinstance(C, And):
                conj = self._flatten(C)
                if all(self._basic(x) for x in conj):
                    nf.append(("NF2", tuple(conj), D)); continue
                new = []
                for x in conj:
                    if self._basic(x): new.append(x)
                    else:
                        X = self._new(); todo.append((x, X)); new.append(X)
                out = new[0]
                for c in new[1:]: out = And(out, c)
                todo.append((out, D)); continue
            if isinstance(D, Exists): nf.append(("NF3", C, (D.r, D.c))); continue
            if isinstance(C, Exists): nf.append(("NF4", (C.r, C.c), D)); continue
            nf.append(("NF1", C, D))
        self.nf = nf
        return nf

    # ---------- completion ----------
    def classify(self):
        nf = self.normalize()
        names = {Top}
        for kind, l, r in nf:
            for side in (l, r):
                items = side if isinstance(side, tuple) else (side,)
                for x in items:
                    if isinstance(x, (Atomic, TopC)): names.add(x)
            if kind == "NF3": names.add(r[1])
            if kind == "NF4": names.add(l[1])
        S = {A: {A, Top} for A in names}
        R = {}
        why = {}                                       # (A, B) -> justification

        def add_S(A, B, reason, premises):
            if B not in S[A]:
                S[A].add(B); why[(A, B)] = (reason, premises); return True
            return False

        def add_R(role, A, B, reason, premises):
            if (A, B) not in R.setdefault(role, set()):
                R[role].add((A, B)); S.setdefault(B, {B, Top}); why[(role, A, B)] = (reason, premises); return True
            return False

        changed = True
        while changed:
            changed = False
            for A in list(S):
                for kind, l, r in nf:
                    if kind == "NF1" and l in S[A]:
                        changed |= add_S(A, r, f"CR1 + axiom {l} ⊑ {r}", [(A, l)])
                    elif kind == "NF2" and all(x in S[A] for x in l):
                        changed |= add_S(A, r, f"CR2 + axiom {' ⊓ '.join(map(str, l))} ⊑ {r}", [(A, x) for x in l])
                    elif kind == "NF3" and l in S[A]:
                        changed |= add_R(r[0], A, r[1], f"CR3 + axiom {l} ⊑ ∃{r[0]}.{r[1]}", [(A, l)])
            for kind, l, r in nf:
                if kind != "NF4": continue
                role, Bp = l
                for (A, B) in list(R.get(role, ())):
                    if Bp in S[B]:
                        changed |= add_S(A, r, f"CR4 + axiom ∃{role}.{Bp} ⊑ {r}", [(role, A, B), (B, Bp)])
            for (lhs, t) in self.role_chains:
                if len(lhs) == 1:
                    for (A, B) in list(R.get(lhs[0], ())):
                        changed |= add_R(t, A, B, f"CR6 + role inclusion {lhs[0]} ⊑ {t}", [(lhs[0], A, B)])
                else:
                    r1, r2 = lhs
                    for (A, B) in list(R.get(r1, ())):
                        for (B2, C) in list(R.get(r2, ())):
                            if B == B2:
                                changed |= add_R(t, A, C, f"CR5 + chain {r1}∘{r2} ⊑ {t}", [(r1, A, B), (r2, B, C)])
        self.S, self.R, self.why = S, R, why
        return self

    # ---------- queries ----------
    @staticmethod
    def _visible(x): return isinstance(x, Atomic) and not x.name.startswith(("X", "{")) or x == Top
    def subsumers(self, A):
        A = A_(A) if isinstance(A, str) else A
        return sorted(str(x) for x in self.S.get(A, set()) if isinstance(x, Atomic)
                      and not x.name.startswith("{") and not (x.name.startswith("X") and x.name[1:].isdigit()) and x != A)
    def is_subsumed(self, A, B): return A_(B) in self.S.get(A_(A), set())
    def types_of(self, a): return self.subsumers(A_("{" + a + "}"))

    def explain(self, A, B):
        """Print the justification (proof tree) for A ⊑ B."""
        A, B = (A_(A) if isinstance(A, str) else A), (A_(B) if isinstance(B, str) else B)
        self._explain((A, B), 0, set())

    def _explain(self, key, depth, seen):
        if len(key) == 2:
            label = f"{key[0]} ⊑ {key[1]}"
        else:
            label = f"{key[1]} ⊑ ∃{key[0]}.{key[2]}"
        entry = self.why.get(key)
        if entry is None:
            print("   " * depth + label + "   (trivial: itself or ⊤)")
            return
        reason, premises = entry
        print("   " * depth + label + f"   ← {reason}")
        if key in seen: return
        seen.add(key)
        for pkey in premises:
            if len(pkey) == 2 and pkey[0] == pkey[1]:
                continue                       # skip A ⊑ A
            self._explain(pkey, depth + 1, seen)

# %% [markdown]
# ## 5. Practice 2: classifying with Porphyry's definitions
#
# Let's put chapter 05's definitions in as axioms and check whether the classifier works out "a philosopher is a human" without anyone writing it down.

# %%
kb = ELReasoner()
# genus + differentia definitions (≡)
kb.equiv(A_("Animal"), A_("LivingThing") & Exists("hasCapacity", A_("Sensation")))
kb.equiv(A_("Human"),  A_("Animal") & Exists("hasCapacity", A_("Reason")))
kb.sub(A_("LivingThing"), A_("Body"))
kb.sub(A_("Body"), A_("Substance"))
# the philosopher is not 'defined'; only necessary conditions are written (⊑)
kb.sub(A_("Philosopher"), A_("LivingThing") & Exists("hasCapacity", A_("Reason")) & Exists("hasCapacity", A_("Sensation")))
# robot: has reason but is not a living thing
kb.sub(A_("ReasoningRobot"), A_("Body") & Exists("hasCapacity", A_("Reason")))

kb.classify()
print("normalized axioms (some):")
for f in kb.nf[:8]:
    print("  ", f)
print("  ...", len(kb.nf), "in total")
print()
for c in ["Philosopher", "Human", "ReasoningRobot"]:
    print(f"subsumers of {c:15s}: {kb.subsumers(c)}")

# %% [markdown]
# **Reading the result.**
# - **Philosopher ⊑ Human**: a philosopher is a living thing with the capacities for sensation and reason, so it meets Animal's definition (≡) → Animal; then it meets Human's definition → Human.
# - **ReasoningRobot** is **not** Human. It has the capacity for reason but isn't a living thing (LivingThing), so it doesn't meet Animal's definition. The genus setting the range worked exactly as intended.
#
# Now let's follow the justification backwards.

# %%
kb.explain("Philosopher", "Human")

# %% [markdown]
# The output is a "proof tree". Under the conclusion at the top (Philosopher ⊑ Human), its justifications follow, indented. You can see that the conditions of Human's definition (Animal, and the fresh name X… standing for ∃hasCapacity.Reason) were all confirmed as subsumers of Philosopher, and that each of them in turn came from axioms and rules CR3/CR4.
# When showing inference results to users, justifications like these make trust much easier to earn (connected to chapter 30's "explaining with paths" and chapter 32's LLM verification).

# %% [markdown]
# ## 6. Practice 3: definitions (≡) vs. necessary conditions (⊑)
#
# Compare directly how classification differs when the same content is written with ≡ and with ⊑.

# %%
def build(human_axiom):
    k = ELReasoner()
    k.sub(A_("LivingThing"), A_("Body"))
    k.equiv(A_("Animal"), A_("LivingThing") & Exists("hasCapacity", A_("Sensation")))
    human_axiom(k)
    k.sub(A_("Philosopher"), A_("Animal") & Exists("hasCapacity", A_("Reason")))
    return k.classify()

defined   = build(lambda k: k.equiv(A_("Human"), A_("Animal") & Exists("hasCapacity", A_("Reason"))))
primitive = build(lambda k: k.sub(A_("Human"),   A_("Animal") & Exists("hasCapacity", A_("Reason"))))
print("Human defined with ≡:     Philosopher ⊑ Human ?", defined.is_subsumed("Philosopher", "Human"))
print("Human described with ⊑:   Philosopher ⊑ Human ?", primitive.is_subsumed("Philosopher", "Human"))
print("in both cases:            Human ⊑ Animal ?      ", defined.is_subsumed("Human", "Animal"), primitive.is_subsumed("Human", "Animal"))

# %% [markdown]
# - **≡ (defined class)**: anything meeting the conditions is classified as Human, because "if it's a rational animal, it's a human" (the sufficient condition) is included.
# - **⊑ (primitive class)**: it only says "every human is a rational animal" (the necessary condition), so finding a rational animal doesn't lead to the conclusion that it's human.
#
# Chapter 05's "primitive terms" are primitive classes; "defined terms" are defined classes.
# Design principle: **define with ≡ the classes you want the classifier to find automatically**, and leave primitive kinds (things like Substance and Body that can't be broken down further) with ⊑.

# %% [markdown]
# ## 7. Practice 4: mereology and role chains
#
# Let's add chapter 09's parthood. partOf is transitive, and we add the chain locatedIn ∘ partOf ⊑ locatedIn too.

# %%
kb2 = ELReasoner()
kb2.transitive("partOf")
kb2.chain("locatedIn", "partOf", "locatedIn")
kb2.equiv(A_("SawComponent"), Exists("partOf", A_("WireSaw")))
kb2.equiv(A_("ContainmentItem"), Exists("locatedIn", A_("Containment")))
kb2.sub(A_("Bead"), Exists("partOf", A_("Wire")))
kb2.sub(A_("Wire"), Exists("partOf", A_("WireSaw")))
kb2.sub(A_("ReactorRoom"), Exists("partOf", A_("Containment")))
kb2.sub(A_("RVInsulation"), Exists("locatedIn", A_("ReactorRoom")))
kb2.classify()

for c in ["Bead", "Wire", "RVInsulation"]:
    print(f"subsumers of {c:13s}: {kb2.subsumers(c)}")
print()
kb2.explain("Bead", "SawComponent")

# %% [markdown]
# "A bead is a saw component" was never written directly; it came from the transitivity of partOf (CR5). "Reactor-room insulation is an item in the containment building" came from the property chain.

# %% [markdown]
# ## 8. Practice 5: on to the ABox — individuals as nominal concepts
#
# The EL classifier handles only concepts. To handle an individual a, we use the trick of making a **nominal concept {a}** ("the concept consisting of a alone").
# - C(a) → {a} ⊑ C
# - r(a, b) → {a} ⊑ ∃r.{b}
#
# Then "the types of a" become "the subsumers of {a}". (Rigorous handling of nominals is more involved, but this is enough for queries like these.)

# %%
kb3 = ELReasoner()
kb3.transitive("partOf")
kb3.equiv(A_("SawComponent"), Exists("partOf", A_("WireSaw")))
kb3.equiv(A_("ActivatedMaterial"), A_("Material") & Exists("exposedTo", A_("NeutronFlux")))
kb3.equiv(A_("ActivatedCuttingWaste"),
          A_("Material") & Exists("producedBy", A_("CuttingActivity")) & Exists("exposedTo", A_("NeutronFlux")))

kb3.assert_type("saw1", A_("WireSaw"))
kb3.assert_role("wire1", "partOf", "saw1")
kb3.assert_role("bead7", "partOf", "wire1")
kb3.assert_type("chip42", A_("Material"))
kb3.assert_role("chip42", "exposedTo", "core_flux")
kb3.assert_type("core_flux", A_("NeutronFlux"))
kb3.assert_role("chip42", "producedBy", "cut_op_3")
kb3.assert_type("cut_op_3", A_("CuttingActivity"))
kb3.classify()

for ind in ["bead7", "wire1", "chip42"]:
    print(f"inferred types of {ind:7s}: {kb3.types_of(ind)}")

# %% [markdown]
# For chip42 we only wrote "it is Material, was exposed to neutron flux, and came from a cutting operation", yet by the definitions it was classified as **activated material** and **activated cutting waste**.
# This is **realization**. The capstone (chapters 28–29) does the same thing with standard OWL tools.

# %% [markdown]
# ## 9. Drawing the classification as a hierarchy
#
# S(A) contains **all** subsumers. To draw it we keep only "direct" superclasses (transitive reduction).

# %%
import networkx as nx
import matplotlib.pyplot as plt

def hierarchy(kb, names):
    G = nx.DiGraph()
    for a in names:
        for b in kb.subsumers(a):
            if b in names and b != a:
                G.add_edge(a, b)
    return nx.transitive_reduction(G) if G.number_of_edges() else G

names = ["Philosopher", "Human", "Animal", "LivingThing", "Body", "Substance", "ReasoningRobot"]
H = hierarchy(kb, names)
H.add_nodes_from(names)
plt.figure(figsize=(7, 5))
pos = nx.spring_layout(H, seed=3)
nx.draw(H, pos, with_labels=True, node_color="#a7d3e8", node_size=2200, font_size=8, arrows=True)
plt.title("Inferred hierarchy (arrow: subclass → superclass)")
plt.show()
print("direct subsumptions:", sorted(H.edges()))

# %% [markdown]
# ## Key points
#
# 1. **EL** = only ⊤, ⊓, ∃. No case splits, so classification runs in **polynomial time** → the basis of large ontologies (SNOMED CT).
# 2. The classification algorithm = **normalization** (split into four normal forms, introduce fresh names) + saturation with **completion rules CR1–CR6**.
# 3. At the end, A ⊑ B ⟺ B ∈ S(A). Recording a **justification** for each addition lets you explain inferences.
# 4. Only **≡ (defined classes)** produce automatic classification. ⊑ (primitive classes) give only necessary conditions.
# 5. Role chains and transitivity (CR5) handle mereology and inheritance of location.
# 6. Turning individuals into **nominal concepts {a}** lets the same algorithm do ABox realization.
#
# ## Questions to think about
#
# 1. EL has no negation, so you can't write "wire saws and plasma torches are disjoint". (OWL 2 EL allows ⊥ and expresses disjointness as A ⊓ B ⊑ ⊥.) What rule would you need to add this axiom to the classifier?
# 2. Writing a definition with ≡ is a strong claim: "if these conditions hold, it must be this". How should you handle cases (exceptions) where the claim fails in the real domain?
#
# ## Exercises
#
# **Exercise 15-1.** Add `kb.equiv(A_("RationalBeing"), Exists("hasCapacity", A_("Reason")))` to `kb`, predict which new subsumptions appear, then check. Print the justification for ReasoningRobot ⊑ RationalBeing with `explain`.
#
# **Exercise 15-2.** Add support for ⊥ to the classifier: add `Bottom`, and when the axiom `A ⊓ B ⊑ ⊥` is present and ⊥ enters S(C), report "C is unsatisfiable". Also explain why the rule "if (A, B) ∈ R(r) and ⊥ ∈ S(B), then ⊥ ∈ S(A)" is needed.
#
# **Exercise 15-3.** Add "cut_op_3 used saw1" (`usesDevice`) to practice 5 and define "an operation that used a diamond wire saw" so that cut_op_3 gets classified. (Think about what part information you need to add for saw1.)

# %%
# Space for exercises 15-1 to 15-3
