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
# # 08. Quine and ontological commitment — "to be is to be the value of a variable"
#
# **Learning goals**
# - Explain the problem behind Quine's paper "On What There Is" (1948): Plato's beard.
# - Understand the criterion of **ontological commitment**, and apply it with a small first-order logic evaluator.
# - Use Russell's **theory of descriptions** to separate the two readings of "the present king of France is not bald" (scope ambiguity) and see that their truth values differ.
# - Learn to read off **what an ontology or data schema is committed to**.
#
# ---
#
# ## Introduction
#
# In chapter 01 we saw Kant's and Frege's idea that "existence is not a property but quantification (∃)".
# Quine pushes this one step further and offers **a method for settling existence disputes**.
#
# > Want to know what a theory says there is? Translate it into first-order logic. Then look at **what the variables of the quantifiers must take as values** for the theory to be true. Those are the entities the theory is committed to.
#
# The criterion is controversial in philosophy, but it fits engineering almost exactly.
# **An ontology = a specification of the domain of discourse a system assumes.**
# In other words, an engineering ontology is a document that spells out a system's ontological commitments.

# %% [markdown]
# ## 1. Plato's beard
#
# Quine opens the paper with a puzzle.
#
# A philosopher called McX says: "Pegasus **is**. Because when you say 'Pegasus is not', you are talking about something. If there were nothing, your statement would be about nothing and meaningless."
#
# This is a modern version of Parmenides' problem from chapter 01. Quine called the argument **"Plato's beard"**:
# a beard so tough it dulls Ockham's razor. Leave it alone and everything that does not exist (the golden mountain, the round square, tomorrow's events) somehow "is".
#
# Another philosopher, Wyman, steps back: "Pegasus does not **exist**, but it **is**, as an unactualized **possible**." (Close to Meinong's position.)
# Quine criticizes this as an "overpopulated universe", a "slum of possibles". Are the possible fat man in the doorway and the possible bald man in the doorway the same possible man or two? Possibles have **no criterion of identity** (chapter 10).
#
# Quine's solution uses Russell's theory of descriptions. First, let's look at his criterion precisely.

# %% [markdown]
# ## 2. Quine's criterion
#
# 1. Translate the theory's sentences into **first-order logic (canonical notation)**.
# 2. **Eliminate all names (proper nouns) by turning them into predicates**. ("Pegasus" → "Pegasizes")
# 3. What remains is predicates, connectives, quantifiers and variables.
# 4. For the theory to be true, **what objects must the variables of ∃x take as values?** Those objects are the theory's **ontological commitments**.
#
# Note: the criterion does not tell you what there **really** is. It tells you what a theory **says** there is.
# What there really is depends on which theory you accept, and Quine thought that should be judged by the simplicity and explanatory power of science as a whole.

# %% [markdown]
# ## 3. Practice 1: a first-order logic evaluator that tracks commitments
#
# We build a small model (a domain + the extensions of predicates) and a function that evaluates formulas in it.
# While evaluating, it collects **the values that made ∃ true (the witnesses)** and returns them as the commitments.
# (Chapter 12 covers first-order logic in earnest. Here we build only what we need.)

# %%
model = {
    "domain": {"socrates", "plato", "bucephalus", "athens"},
    "Human":  {"socrates", "plato"},
    "Horse":  {"bucephalus"},
    "City":   {"athens"},
    "Bald":   {"socrates"},
    "LivesIn": {("socrates", "athens"), ("plato", "athens")},
    "Pegasizes": set(),            # nothing pegasizes
    "KingOfFrance": set(),         # there is no present king of France
}

# formula syntax: ("pred", P, terms...), ("not", A), ("and", A, B), ("or", A, B), ("implies", A, B),
#                 ("exists", x, A), ("forall", x, A), ("eq", term1, term2)
def evaluate(f, m, env=None, witnesses=None):
    env = env or {}
    op = f[0]
    if op == "pred":
        _, P, *args = f
        vals = tuple(env.get(a, a) for a in args)
        return (vals[0] if len(vals) == 1 else vals) in m[P]
    if op == "eq":
        return env.get(f[1], f[1]) == env.get(f[2], f[2])
    if op == "not":
        return not evaluate(f[1], m, env, witnesses)
    if op == "and":
        return evaluate(f[1], m, env, witnesses) and evaluate(f[2], m, env, witnesses)
    if op == "or":
        return evaluate(f[1], m, env, witnesses) or evaluate(f[2], m, env, witnesses)
    if op == "implies":
        return (not evaluate(f[1], m, env, witnesses)) or evaluate(f[2], m, env, witnesses)
    if op == "exists":
        _, var, body = f
        for d in sorted(m["domain"]):
            if evaluate(body, m, {**env, var: d}, witnesses):
                if witnesses is not None:
                    witnesses.add(d)
                return True
        return False
    if op == "forall":
        _, var, body = f
        return all(evaluate(body, m, {**env, var: d}, witnesses) for d in m["domain"])
    raise ValueError(op)

def commitments(f, m):
    w = set()
    return evaluate(f, m, witnesses=w), w

s1 = ("exists", "x", ("and", ("pred", "Human", "x"), ("pred", "LivesIn", "x", "athens")))
s2 = ("exists", "x", ("pred", "Horse", "x"))
s3 = ("forall", "x", ("implies", ("pred", "Human", "x"), ("pred", "LivesIn", "x", "athens")))

for label, f in [("someone lives in Athens", s1), ("there is a horse", s2), ("every human lives in Athens", s3)]:
    truth, w = commitments(f, model)
    print(f"{label:28s} → true? {truth},  witnesses of ∃: {w if w else 'none'}")

# %% [markdown]
# **Reading the result.**
# - For "someone lives in Athens" to be true, the domain **must contain** a person living in Athens (here plato is the first witness). The sentence is committed to the existence of such a person.
# - "Every human lives in Athens" (∀) requires no witness. It is true even if there are no humans at all (vacuous truth). **Universal sentences carry no existential commitment.** This comes back in chapter 13 as the vacuous truth of `∀r.C`.

# %% [markdown]
# ## 4. Practice 2: Pegasus — turning a name into a predicate
#
# Let's write "Pegasus does not exist" two ways.

# %%
naive   = ("not", ("pred", "Pegasizes", "pegasus"))                # uses the name 'pegasus' directly
russell = ("not", ("exists", "x", ("pred", "Pegasizes", "x")))     # ¬∃x Pegasizes(x)

print("Russell–Quine style: true?", evaluate(russell, model), "/ commitments:", commitments(russell, model)[1] or "none")
print("Name style: is 'pegasus' in the domain?", "pegasus" in model["domain"])

# %% [markdown]
# The name-style formula `¬Pegasizes(pegasus)` uses the constant `pegasus`. In first-order logic a constant **must denote some object in the domain**.
# So the moment you write this sentence you are assuming an object called Pegasus. You've fallen into McX's trap.
#
# The Russell–Quine formula `¬∃x Pegasizes(x)` **denotes no object at all**. "Nothing pegasizes" just scans the whole domain and says there is no such thing.
# The beard is shaved.
#
# **Engineering implication**: **creating a node** called `pegasus` in a database or knowledge graph is itself a commitment to treat it as an object in the domain.
# Chapter 01's lesson ("make the plan about the saw the object, not the planned saw") gets its logical grounding here.

# %% [markdown]
# ## 5. Practice 3: Russell's theory of descriptions and scope ambiguity
#
# Russell (1905) analyzed sentences with **definite descriptions (the F)**, like "the present king of France is bald", like this:
#
# > ∃x ( KingOfFrance(x) ∧ ∀y (KingOfFrance(y) → y = x) ∧ Bald(x) )
# > "There is **at least one** present king of France, there is **at most one**, and it is bald."
#
# There is no present king of France, so the first condition is false and the whole sentence is **false**. It is neither meaningless nor does it posit a non-existent king.
#
# The negative sentence is more interesting. "The present king of France is **not** bald" has two readings.
#
# - **Narrow-scope negation**: there is a king of France, and he is not bald. → ∃x (K(x) ∧ unique ∧ ¬Bald(x)) → **false** (there is no king)
# - **Wide-scope negation**: it is not the case that the present king of France is bald. → ¬∃x (K(x) ∧ unique ∧ Bald(x)) → **true**

# %%
def the(F, G):
    """Russellian definite description: 'the F is G' = ∃x (F(x) ∧ ∀y (F(y) → y=x) ∧ G(x))"""
    return ("exists", "x", ("and", ("pred", F, "x"),
                    ("and", ("forall", "y", ("implies", ("pred", F, "y"), ("eq", "y", "x"))),
                            G("x"))))

king_is_bald         = the("KingOfFrance", lambda v: ("pred", "Bald", v))
narrow_not_bald      = the("KingOfFrance", lambda v: ("not", ("pred", "Bald", v)))
wide_not_bald        = ("not", king_is_bald)

print("the present king of France is bald              :", evaluate(king_is_bald, model))
print("[narrow] there is a king and he is not bald     :", evaluate(narrow_not_bald, model))
print("[wide] it's not the case that the king is bald  :", evaluate(wide_not_bald, model))

# compare: definite descriptions of people who exist
model["TeacherOfAristotle"] = {"plato"}
print("\nAristotle's teacher is bald :", evaluate(the("TeacherOfAristotle", lambda v: ("pred", "Bald", v)), model))
print("(uniqueness fails) the human is bald :",
      evaluate(the("Human", lambda v: ("pred", "Bald", v)), model), "← there are two humans, so 'the human' fails")

# %% [markdown]
# **Reading the result.** The same English sentence is false or true depending on scope.
# Negation in natural language has ambiguous scope; only after translating into logical form does it become clear what is being claimed.
#
# The last example matters too. "The human" fails because the domain contains **two** humans (socrates, plato), so the uniqueness condition breaks and the sentence is false.
# In data queries, too, queries that assume uniqueness — "the person in charge", "the device" — often return several results.
# OWL's `FunctionalProperty` (at most one value, chapter 24) is a device for stating this uniqueness condition explicitly.

# %% [markdown]
# ## 6. Practice 4: reading the commitments of schemas and ontologies
#
# Let's apply Quine's criterion to engineering artifacts, reading off **what a data schema or ontology axiom requires to exist**.
#
# The principle is simple.
# - **Having a table/class** = assuming objects of that kind may be in the domain.
# - **An existential constraint** (`Pump ⊑ ∃hasMotor.Motor`, "every pump has a motor") = a commitment that if there is any pump, there **must** be a motor.
# - **A universal constraint** (`Pump ⊑ ∀hasMotor.ElectricMotor`, "all of a pump's motors are electric") requires nothing to exist.

# %%
ontology_axioms = [
    # (subject class, kind, property, target class)
    ("CuttingOperation", "exists", "usesDevice", "CuttingDevice"),
    ("CuttingOperation", "exists", "hasAgent",   "Person"),
    ("CuttingOperation", "exists", "produces",   "WastePiece"),
    ("CuttingDevice",    "forall", "poweredBy",  "ElectricSource"),
    ("WastePiece",       "exists", "hasActivity", "ActivityMeasurement"),
]

def committed_kinds(axioms, seed_classes):
    """Given one instance of the seed classes, the kinds that must exist by following existential constraints."""
    required, frontier = set(seed_classes), list(seed_classes)
    trail = []
    while frontier:
        c = frontier.pop()
        for (s, kind, p, o) in axioms:
            if s == c and kind == "exists" and o not in required:
                required.add(o); frontier.append(o); trail.append(f"{s} ⊑ ∃{p}.{o}")
    return required, trail

req, trail = committed_kinds(ontology_axioms, {"CuttingOperation"})
print("kinds that must exist once one cutting operation is recorded:", sorted(req))
print("axioms responsible:"); [print("   ", t) for t in trail]
print("※ ElectricSource appears only in a ∀ constraint, so nothing is required to exist.")

# %% [markdown]
# **Reading the result.** The moment one cutting operation is recorded, this ontology assumes that a device, a person, a waste piece — and even an **activity measurement** — exist.
# You have to check whether that matches the design intent. For example, if there are operations such as test cuts that produce no waste, `∃produces.WastePiece` is an excessive commitment.
#
# Conversely, with too few commitments there is nothing to infer. **The amount of commitment is a design choice**, and Quine's criterion makes that choice visible.

# %% [markdown]
# ## 7. After Quine: the indispensability argument and beyond
#
# Accepting Quine's criterion brings awkward conclusions too.
# Physical theories cannot avoid **quantifying over numbers**, as in "∃x (x is a real number and the mass of the electron is x kg)".
# If you accept physics, you are committed to the existence of numbers. That is the **Quine–Putnam indispensability argument**, a big challenge for nominalists (Field attempted to rewrite physics without numbers).
#
# Carnap (chapter 01) sees it differently. "Are there numbers?" is trivial **inside the framework** of number language, and whether to adopt the framework is **a practical choice**.
#
# Engineering ontology designers usually end up on Carnap's side. "Should measurements be independent objects?" is not a question of truth but of **which questions we need to answer**.
# But once you have chosen, you need to **know exactly what that choice commits you to**, by Quine's criterion.

# %% [markdown]
# ## Key points
#
# 1. **Plato's beard**: the confusion "if we talk about what isn't, it must somehow be".
# 2. **Quine's criterion**: translate the theory into first-order logic; what the variables of ∃ must take as values for it to be true = its ontological commitments.
# 3. Names (constants) must denote objects in the domain. **Turn names into predicates** and you can talk about non-existence without commitment.
# 4. **Russell's theory of descriptions**: "the F is G" = at least one + at most one + G. Truth values split depending on the scope of negation.
# 5. Universal sentences (∀) carry no existential commitment. **Existential constraints (∃)** create commitments.
# 6. Reading off the commitments of schemas and ontologies lets you check for excessive and missing assumptions.
#
# ## Questions to think about
#
# 1. What is a "cancelled operation op9" node in a knowledge graph about? Is a cancelled operation an operation that "is"? How should you model it to be clean by Quine's criterion?
# 2. When an LLM hears "the present king of France is not bald", which reading will it pick? What problems could this kind of ambiguity cause for verifying LLM output (chapter 32)?
#
# ## Exercises
#
# **Exercise 8-1.** Formalize "Sherlock Holmes lives at 221B Baker Street" (a) using the name directly and (b) with the theory of descriptions, and compare them with `commitments()`. What extra machinery would you need to handle truth within a story? (Hint: the novel as an information entity, an "according to the story" operator.)
#
# **Exercise 8-2.** Suppose test cuts (`TestCut ⊑ CuttingOperation`) produce no waste. Propose how to fix the existential constraints in `ontology_axioms`, and check the result with `committed_kinds`.

# %%
# Space for exercises 8-1 and 8-2
