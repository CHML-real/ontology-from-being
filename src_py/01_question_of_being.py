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
# # 01. The question of being — "What is there?"
#
# **Learning goals**
# - Distinguish the two questions ontology asks (what is there? / how is what there is divided up?).
# - Describe the broad line of the question of being from Parmenides, Plato and Aristotle through the medievals to Kant.
# - Check Aristotle's insight that "is" is said in many ways, using English sentences.
# - Experience in code how the **ontological inventory** of the same world changes with your philosophical stance.
#
# ---
#
# ## Introduction
#
# Whether you design a database or build a knowledge graph, the first question is always the same:
# **"What will this system count as an 'object'?"**
# Is a customer an object? An order? The event of an order being cancelled? The customer's credit rating, which is a property?
#
# This is a small version of the question philosophers have asked for 2,500 years.
# Philosophical ontology asks it about **the whole world**; engineering ontology asks it about **a particular domain**.
# Knowing how philosophers handled it shows you that many of the problems you hit while designing already have names and arguments.
#
# The question of ontology has two branches.
#
# 1. **The existence question**: what is there? Are there numbers? Properties? Events? Possible worlds? Fictional characters?
# 2. **The category question**: into what fundamental kinds do the things there are divide, and how are they related?
#
# This chapter surveys the history of the first branch; chapters 03–05 look at the second in detail.

# %% [markdown]
# ## 1. Parmenides: "What is, is; what is not, is not"
#
# In the 5th century BCE, Parmenides is counted as the first philosopher to attempt an **argument** about being.
# His starting point is simple.
#
# > What is, is, and what is not, is not. What is not can be neither thought nor said.
#
# A startling conclusion follows.
# For something to **come into being** is for what was not to come to be; for something to **change** is for what was to stop being.
# But "what is not" cannot even be thought, so coming into being, passing away, change and motion are all impossible.
#
# The conclusion is hard to accept, but the problem Parmenides raised is real:
# **"When we talk about what does not exist, what are we talking about?"**
# It comes back in chapter 08 as Quine's "Pegasus problem", and in data design as "how do I record planned equipment that doesn't exist yet?"

# %% [markdown]
# ## 2. Plato: two worlds and degrees of being
#
# Plato divided the changing world of the senses from the unchanging world of **Forms (Ideas)**.
# A beautiful flower wilts, but "beauty itself" does not.
# For Plato, Forms **are more truly**, and sensible things are only by **participating** in Forms.
#
# Two things from this survive in later ontology.
#
# - The problem of **universals**: how do "beauty", "red" and "human", which many things share, exist? → chapter 06
# - The **participation relation**: a particular "taking part in" a universal is a distant ancestor of today's **instance-of** relation between an individual and a class. → chapter 07

# %% [markdown]
# ## 3. Aristotle: "Being is said in many ways"
#
# In the *Metaphysics*, Aristotle founds a science of **being qua being**.
# Just as medicine studies what is healthy and mathematics studies what has quantity, this science studies what is, **insofar as it is**.
# This is the discipline that later got the name ontology.
#
# His key insight is this:
#
# > Being (to on) is said in many ways, but always with reference to one central thing.
#
# Take "healthy". A person is healthy, food is healthy, a complexion is healthy.
# The three "healthy"s mean different things, but not arbitrarily different things.
# Food is called healthy because it **produces** health, a complexion because it **shows** health.
# All of them point to one center, the health of a person (focal meaning, *pros hen*).
#
# Likewise, the way a substance is (this person is), the way a quality is (white is), and the way a relation is (being double is) all differ.
# But qualities and relations all exist **by depending on substances**. So substance is the center of being.
# This idea is the starting point of chapter 03 (the ontological square) and chapter 04 (the ten categories).

# %% [markdown]
# ### Practice 1: the senses of "is" in English sentences
#
# English *be* and Greek *einai* do many jobs with one word. Philosophers usually distinguish four senses.
#
# | Sense | Example | Logical form |
# |---|---|---|
# | **Existential** | There is a god / There are no unicorns | ∃x God(x) |
# | **Predicative** (copula) | Socrates is wise / is a human | Wise(s), Human(s) |
# | **Identity** | The morning star is the evening star | a = b |
# | **Veridical** | That's how it is (it is true) | the sentence is true |
#
# Some languages use different words for these. Korean, for example, uses *itda* for existence and *ida* for predication and identity, so part of Aristotle's distinction sits in its grammar.
# English hides all four behind "is", so we have to look at the surrounding words.
# The code below is a very simple rule-based classifier that guesses which sense of "is" a sentence uses.

# %%
import re

def sense_of_being(sentence: str) -> str:
    s = sentence.strip().rstrip(".").lower()
    # identity first: "A is identical to B", "A is the same as B", "A is none other than B"
    if re.search(r"\bis (identical to|the same (thing )?as|none other than)\b|=", s):
        return "identity (a = b)"
    # veridical: "it is true that ...", "... is the case"
    if re.search(r"^it is (true|a fact) that\b|\bis the case$", s):
        return "veridical (the sentence is true)"
    # existential: "there is/are", "exists", "do(es) not exist"
    if re.search(r"^there (is|are)\b|\bexists?$|\bdo(es)? not exist$", s):
        return "existential (∃x ...)"
    # predicative: "X is (a) Y"
    if re.search(r"\b(is|are)\b", s):
        return "predicative (P(a))"
    return "can't tell"

examples = [
    "There is a wire saw inside the containment building.",
    "Unicorns do not exist.",
    "Socrates is a human.",
    "This pipe is activated.",
    "The morning star is none other than the evening star.",
    "It is true that the inspection record is accurate.",
    "There are infinitely many primes.",
]
for e in examples:
    print(f"{e:58s} → {sense_of_being(e)}")

# %% [markdown]
# **Reading the result.** Most sentences are classified correctly, but the classifier only looks at surface words.
# "There are infinitely many primes" came out existential — but whether it really asserts the **existence of objects** called numbers is a philosophical dispute (the Quine–Putnam argument in chapter 08).
# Surface form and logical form can differ, so to handle existence claims precisely you have to **translate them into logical form**. That is the core lesson of 20th-century analytic philosophy, and the reason ontology languages such as OWL are built on logic.

# %% [markdown]
# ## 4. The medievals: essence and existence
#
# The Islamic philosopher Ibn Sina (Avicenna) and Thomas Aquinas distinguished **essence (what a thing is)** from **existence (that it is)**.
#
# - Essence: **what** it is. "A triangle is a plane figure bounded by three sides."
# - Existence: whether it **actually is**.
#
# We can know exactly what a phoenix is (its essence) without that telling us whether there is a phoenix (its existence).
#
# This distinction appears almost unchanged in ontology engineering,
# as the split between the **TBox** (definitions of classes = essence) and the **ABox** (records of actual individuals = existence) (chapter 14).
# You can define `Phoenix ≡ Bird ⊓ ∃rebornFrom.Ashes` and still have no such individual in the ABox.
# A class being defined and that class having instances are two different things.

# %% [markdown]
# ## 5. Kant: "Being is not a real predicate"
#
# Anselm's ontological proof of God goes roughly like this:
# "God is that than which nothing greater can be thought. What really exists is greater than what exists only in thought. Therefore God really exists."
#
# Kant attacked the argument's hidden assumption: **that "exists" is a predicate (a property) like "omnipotent" or "good"**.
#
# > A hundred real thalers contain not a penny more than a hundred possible thalers.
#
# Adding "exists" to the concept of a hundred thalers does not change the content of the concept.
# "Exists" does not add one more item to a thing's list of properties; it **posits that something falling under the concept is in the world**.
#
# Frege and Russell put this into logic. Existence is expressed **not by a first-order predicate but by a quantifier (∃)**.
# "There are horses" is not *Exists(horse)* but **∃x Horse(x)** — "something is a horse".
#
# ### Practice 2: what happens when you model existence as a predicate
#
# Compare a data model that treats existence as an attribute `exists=True/False` with one that treats existence as **being in the list** (being in the domain of quantification).

# %%
# Model A: treat 'existence' as one more attribute like any other
model_A = [
    {"name": "saw1",    "kind": "WireSaw", "exists": True},
    {"name": "saw_new", "kind": "WireSaw", "exists": False},   # a saw we plan to buy
    {"name": "unicorn", "kind": "Animal",  "exists": False},
]
wire_saws_A = [r["name"] for r in model_A if r["kind"] == "WireSaw"]
print("[Model A] wire saws:", wire_saws_A)
print("[Model A] 'How many wire saws?' →", len(wire_saws_A), " (it counted a saw that doesn't exist!)")

# %% [markdown]
# In model A, every time you ask "how many wire saws?" you must remember to add `exists == True`.
# Forget it once and non-existent objects slip into your statistics.
# More fundamentally, **what is `saw_new` a record of?** If it is a record of a saw that doesn't exist, that "non-existent saw" is being treated as if it were, in some sense, in the domain.
# The confusion Kant pointed out, and Meinong's problem (below), have walked straight into the data model.

# %%
# Model B: put only what actually exists into the domain.
#          'planned purchase' is not a saw but a different kind of object: a plan about saws.
domain_B = {
    "saw1": {"kind": "WireSaw"},
    "plan_2027_01": {"kind": "PurchasePlan", "about_kind": "WireSaw", "quantity": 1},
}
wire_saws_B = [n for n, r in domain_B.items() if r["kind"] == "WireSaw"]
plans_B = [n for n, r in domain_B.items() if r["kind"] == "PurchasePlan"]
print("[Model B] wire saws:", wire_saws_B, "→", len(wire_saws_B))
print("[Model B] plans:", plans_B, "(the plan really exists; the saw it is about does not yet)")

# %% [markdown]
# Model B expresses **existence as membership in the domain** (the Frege–Russell–Quine way).
# The non-existent saw is not in the domain; instead, **a plan document that really exists** is.
# BFO, which we meet in chapter 17, puts plans and blueprints like this in a separate category, the "information content entity".
#
# **Lesson**: when you want to record "something that isn't", usually **something about it (a plan, a story, a claim, a requirement)** really exists. Make that the object.

# %% [markdown]
# ## 6. The 20th century: how is the existence question answered?
#
# In 20th-century analytic philosophy, **how one can answer** existence questions itself becomes the issue.
#
# - **Meinong**: non-existent objects like "the golden mountain" or "the round square" are still "objects" in some sense. Without existing, they can subsist, or simply be objects.
# - **Russell**: eliminates Meinong's objects with his theory of descriptions. "The present king of France is bald" = "there is exactly one present king of France, and he is bald" → false. No need to posit non-existent objects. → chapter 08
# - **Quine**: "To be is to be the value of a variable." What a theory is **committed** to can be read off from what its quantifiers need as values. → chapter 08
# - **Carnap**: "Are there numbers?" is two questions. An internal question asked **inside** the number language (are there primes? → yes, trivially), and an external question about whether to **adopt** that linguistic framework at all (not a factual question but a practical choice).
#
# Carnap's distinction fits engineering ontology particularly well.
# When you design an ontology, "should events be objects?" is usually less a metaphysical question of fact than **a choice weighing expressiveness against maintenance cost**.
# By contrast, a **realist** upper ontology like BFO (chapter 17) says "we include only the kinds that really exist".
# This tension runs through the whole repo.

# %% [markdown]
# ### Practice 3: inventories that change with your stance
#
# Take one list of "candidate objects" and compute which ones each philosophical stance accepts as existing.
# This is a scaled-down version of what actually happens in ontology design meetings.

# %%
candidates = {
    "wire saw saw1":                      {"concrete": True,  "abstract": False, "event": False, "fictional": False, "property": False},
    "the number 7":                       {"concrete": False, "abstract": True,  "event": False, "fictional": False, "property": False},
    "redness (universal)":                {"concrete": False, "abstract": True,  "event": False, "fictional": False, "property": True},
    "saw1's weight (this very property)": {"concrete": True,  "abstract": False, "event": False, "fictional": False, "property": True},
    "the cutting job on Dec 1":           {"concrete": True,  "abstract": False, "event": True,  "fictional": False, "property": False},
    "Sherlock Holmes":                    {"concrete": False, "abstract": False, "event": False, "fictional": True,  "property": False},
}

stances = {
    # stance: condition for accepting a candidate
    "strict nominalist":  lambda c: c["concrete"] and not c["event"] and not c["property"],
    "trope theorist":     lambda c: c["concrete"],                          # accepts particular properties and events if concrete
    "Platonic realist":   lambda c: c["concrete"] or c["abstract"],
    "Davidsonian":        lambda c: (c["concrete"] and not c["property"]) or c["event"],
    "Meinongian":         lambda c: True,                                    # every object is an 'object'
}

for stance, accept in stances.items():
    inventory = [name for name, c in candidates.items() if accept(c)]
    print(f"{stance:18s} ({len(inventory)}): {inventory}")

# %% [markdown]
# **Reading the result.**
# - The strict nominalist accepts only concrete "things". Design data from this stance and you cannot have "cutting job" or "weight value" as independent objects; everything gets pushed into attribute columns of things.
# - The Davidsonian accepts events as objects. Then you can hang lots of information on an event: "job op1 used saw1, targeted pipe7, and started on Dec 1" (chapters 11 and 21 show how powerful this is).
# - The Meinongian keeps Sherlock Holmes as an object too. For a database of novels, that might be the right choice!
#
# Which stance is "right" is a philosophical question. But **if you don't state which stance you took**, two systems in the same company end up assuming different inventories, and things break when you merge their data.
# That is the starting point of engineering ontology and the topic of the next chapter: **"an explicit specification of a conceptualization"**.

# %% [markdown]
# ## Key points
#
# 1. Ontology asks **what there is** (the existence question) and **into what kinds it divides** (the category question).
# 2. Parmenides left us the problem of "talking about what is not". In data it shows up as "how do I record planned or fictional things?"
# 3. Aristotle: being is said in many ways, but centered on **substance**.
# 4. The essence/existence distinction leads to the distinction between the **TBox (definitions) and the ABox (actual individuals)**.
# 5. Kant and Frege: existence is not a property but **quantification (∃)**. Instead of an `exists` column, decide whether a thing goes into the domain.
# 6. Different stances give different inventories. An engineering ontology must **state which inventory it chose**.
#
# ## Questions to think about
#
# 1. Does the business system you use treat events as independent objects, or as attributes of things? Are there tasks where one is more natural?
# 2. What is a "deleted customer record" a record of? Is the customer still in the domain?
# 3. If you accept Carnap's internal/external distinction, do all ontology design debates become "practical choices"? How would a realist ontology such as BFO respond?
#
# ## Exercises
#
# **Exercise 1-1.** Find three English sentences that `sense_of_being` gets wrong and fix the rules. (For example: is "He is at home" existential, or a predicative sentence about location?)
#
# **Exercise 1-2.** Add "the spec sheet of the saw we plan to buy", "the species *wire saw*" and "the void (empty space)" to `candidates`, set attribute values so that each stance accepts or rejects them, and compare the results. Write down what judgments you had to make while setting the values.

# %%
# Space for exercises 1-1 and 1-2
