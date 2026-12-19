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
# # 02. From philosophy to engineering — conceptualization and specification
#
# **Learning goals**
# - Explain how the word "ontology" traveled from philosophy into computer science.
# - Explain Gruber's definition, "an explicit specification of a conceptualization", by breaking it into conceptualization / explicit / formal / shared.
# - Understand the **ontology spectrum** (term list → glossary → thesaurus → taxonomy → formal ontology), and check in code what each step makes newly possible.
# - Use Guarino's notion of "intended models" to get a feel for why axioms are needed (they narrow down interpretations).
#
# ---
#
# ## Introduction
#
# As we saw in chapter 01, philosophical ontology asks "what is there in the world?"
# Yet if you search for "ontology" today you find more OWL files, knowledge graphs and medical terminologies than philosophy papers.
# How did the same word end up in such different places? And are the two really different?
#
# Here is the chapter's conclusion up front:
# **An engineering ontology is an artifact that writes down, in machine-readable form, how a particular community conceptualizes a particular domain.**
# Philosophical ontology supplies principles for designing that artifact — for deciding "what to divide into which kinds".

# %% [markdown]
# ## 1. The journey of a word
#
# **17th century: the word is born.**
# Aristotle never used the word "ontology". His terms were "first philosophy" or "the science of being qua being".
# The Latin *ontologia* first appears in a 1606 book by Lorhard and in Goclenius's 1613 philosophical lexicon.
# It became the name of a discipline in the 18th century, when Wolff divided metaphysics into "general metaphysics (= ontology)" and "special metaphysics (theology, cosmology, psychology)".
#
# **Early 20th century: formal ontology.**
# Husserl distinguished **formal ontology** from **material (regional) ontology**.
# - Formal ontology: structure common to every domain. Object, property, relation, part and whole, number, dependence.
# - Regional ontology: the essential structure of a particular domain. Physical nature, life, mind, society.
#
# This distinction maps neatly onto today's distinction between **upper ontologies** and **domain ontologies** (chapter 17).
#
# **1980s–90s: into AI.**
# While building expert systems and knowledge-based systems, AI researchers ran into the problem of **reusing and sharing** knowledge.
# DARPA's Knowledge Sharing Effort (1991) decided that if systems were to use the same vocabulary with the same meaning, they needed a document stating that meaning explicitly — and borrowed the philosophers' word "ontology" for it.
#
# **1993: Gruber's definition.**
#
# > An ontology is an explicit specification of a conceptualization.
#
# Later, Borst (1997) added "shared" and Studer et al. (1998) added "formal", giving the version most often quoted today:
#
# > An ontology is a **formal, explicit specification** of a **shared conceptualization**.
#
# English distinguishes the two uses: capitalized, singular **Ontology** is the philosophical discipline; **an ontology / ontologies** are countable artifacts.

# %% [markdown]
# ## 2. Taking the definition apart word by word
#
# ### (1) Conceptualization
#
# The abstract frame you use to look at a domain: **what you treat as objects, and which properties and relations you pay attention to**.
# A conceptualization lives in someone's head (or in a community's practice) and may not be written down yet.
#
# The important point is that **the same world allows many conceptualizations**.
# A cook sees a kitchen as "ingredients and utensils", a hygiene inspector as "contamination sources and clean surfaces", a physicist as "organic matter and metal".
# None of them is wrong. They just have different purposes.
#
# ### (2) Explicit
#
# The concepts and their constraints are **written down**.
# An expert's tacit knowledge ("at this dose rate, it's a remote job") is a conceptualization, but not yet explicit.
#
# ### (3) Formal
#
# Written in **a form a machine can process**.
# A natural-language glossary is explicit but not formal. OWL axioms are explicit and formal.
# Formality is what makes **inference** (deriving what was not written from what was) and **validation** (finding contradictions) possible.
#
# ### (4) Shared
#
# Agreed on by **a community**, not by one person.
# A classification scheme only I use is a personal note, hardly an ontology,
# because the whole point of an ontology is sharing meaning between different systems and people.

# %% [markdown]
# ### Practice 1: two conceptualizations and the specification that links them
#
# Two people conceptualize the same scene — a red apple and a knife on a kitchen table — differently.

# %%
# Observable facts — we can't access the world itself directly, so we fake it with a list of observations
world_observations = [
    "obj1 is round", "obj1 is red", "obj1 is edible",
    "obj2 is long", "obj2 is metal", "obj2 is sharp",
    "obj1 is on table1", "obj2 is on table1",
]

conceptualization_cook = {          # the cook
    "categories": {"Ingredient": ["obj1"], "Utensil": ["obj2"], "Furniture": ["table1"]},
    "relations":  {"to_be_cut_by": [("obj1", "obj2")]},
}
conceptualization_physicist = {     # the physicist
    "categories": {"OrganicBody": ["obj1"], "MetalBody": ["obj2"], "RigidSupport": ["table1"]},
    "relations":  {"supported_by": [("obj1", "table1"), ("obj2", "table1")]},
}

for name, c in [("cook", conceptualization_cook), ("physicist", conceptualization_physicist)]:
    print(f"== the {name}'s conceptualization ==")
    for cat, members in c["categories"].items():
        print(f"   {cat:13s} ← {members}")
    for rel, pairs in c["relations"].items():
        print(f"   relation {rel}: {pairs}")

# %% [markdown]
# The two conceptualizations call the same obj1 `Ingredient` and `OrganicBody`.
# When the cook's system sends "obj1 is an ingredient", the physicist's system cannot tell what that corresponds to on its side.
# So let's write a **specification**: a definition and a parent concept for each term, plus an **alignment axiom** linking the two conceptualizations.

# %%
spec = {
    "PhysicalObject": {"subclass_of": None,             "definition": "an object that occupies space"},
    "Ingredient":     {"subclass_of": "PhysicalObject", "definition": "an edible object used in cooking"},
    "Utensil":        {"subclass_of": "PhysicalObject", "definition": "a tool used in cooking"},
    "OrganicBody":    {"subclass_of": "PhysicalObject", "definition": "an object made of organic matter"},
    "MetalBody":      {"subclass_of": "PhysicalObject", "definition": "an object made of metal"},
}
alignments = [("Ingredient", "subclass_of", "OrganicBody")]   # in this domain, every ingredient is organic

def superclasses(term):
    """Collect parent concepts by following definitions and alignment axioms — the simplest kind of inference."""
    found, frontier = set(), [term]
    while frontier:
        t = frontier.pop()
        parents = [spec[t]["subclass_of"]] if spec.get(t, {}).get("subclass_of") else []
        parents += [o for (s, p, o) in alignments if s == t and p == "subclass_of"]
        for p in parents:
            if p not in found:
                found.add(p); frontier.append(p)
    return found

print("superclasses of Ingredient:", superclasses("Ingredient"))

# %% [markdown]
# Thanks to one line of alignment, when the cook's system says "obj1 is an Ingredient", the physicist's system can **work out on its own** that "obj1 is an OrganicBody".
# Explicitness (writing it down) plus formality (writing it so a machine can follow) produced **inference**.
#
# But this alignment axiom collapses in front of salt. Salt is an ingredient but not organic.
# An alignment is always true **only within a certain scope**. Ontology designers must keep asking "how far does this axiom hold?"

# %% [markdown]
# ## 3. The ontology spectrum: from light to heavy
#
# In practice "ontology" is used very broadly. Lassila & McGuinness (2001) laid this out as a spectrum.
#
# | Step | What is added | Example |
# |---|---|---|
# | Controlled vocabulary | a list of allowed words | an equipment code list |
# | Glossary | a natural-language definition of each word | a company glossary |
# | Thesaurus | broader/narrower/related terms, synonyms | library subject headings, SKOS |
# | Informal is-a | rough parent–child relations | shop categories |
# | Formal is-a | strict inclusion: every instance of the child is an instance of the parent | biological taxonomy |
# | Property and value constraints | the properties a class has and the kinds of their values | "every pump has a rated flow" |
# | General logical constraints | disjointness, definitions, cardinality, property characteristics | OWL ontologies |
#
# The further down you go, the harder it is to build, but the more **a machine can do**.
# In the practice below we grow one domain step by step and see what becomes possible at each step.

# %% [markdown]
# ### Practice 2: growing a decommissioning-equipment vocabulary step by step

# %%
# (1) Controlled vocabulary: only spelling can be standardized
vocabulary = {"wire saw", "diamond wire saw", "plasma torch", "cutting device", "wire", "diamond bead"}

def is_valid_term(t): return t in vocabulary
print("[vocabulary] is 'wiresaw' an allowed term?", is_valid_term("wiresaw"))

# (2) Glossary: definitions for humans to read
glossary = {
    "wire saw": "a device that cuts an object by running a wire at high speed",
    "diamond wire saw": "a wire saw whose wire carries diamond beads",
    "plasma torch": "a device that cuts metal by melting it with a plasma arc",
}
print("[glossary]", "diamond wire saw =", glossary["diamond wire saw"])

# %% [markdown]
# Up to the glossary, it is only useful to **humans**. A machine cannot read "a diamond wire saw is a kind of wire saw" out of the definition sentence.
# From the thesaurus onward there is **structure** a machine can use.

# %%
# (3) Thesaurus: broader / related / synonyms (altLabel)
thesaurus = {
    "diamond wire saw": {"broader": ["wire saw"], "related": ["diamond bead"], "alt": ["DWS", "diamond wiresaw"]},
    "wire saw":         {"broader": ["cutting device"], "related": ["wire"], "alt": ["wiresaw"]},
    "plasma torch":     {"broader": ["cutting device"], "related": [], "alt": ["plasma cutter"]},
}

def search_expand(query):
    """Normalize a search term via synonyms and widen the search to narrower terms (a typical use of a thesaurus)."""
    canonical = next((k for k, v in thesaurus.items() if query == k or query in v["alt"]), query)
    narrower = [k for k, v in thesaurus.items() if canonical in v["broader"]]
    return canonical, narrower

print("[thesaurus] search 'DWS' →", search_expand("DWS"))
print("[thesaurus] search 'cutting device' →", search_expand("cutting device"))

# %% [markdown]
# With a thesaurus, synonym search and "search wider" become possible.
# But `broader` is loose. "The broader term of wire saw is cutting device" may be is-a, while "the broader term of diamond bead is wire" would be part–whole.
# So a thesaurus cannot give you "every diamond wire saw is a cutting device" as a **guaranteed inference**.
#
# Adding a formal taxonomy and constraints gives you that guarantee.

# %%
# (4)–(6) Formal ontology: strict is-a + property constraints + definitions
taxonomy = {"DiamondWireSaw": "WireSaw", "WireSaw": "CuttingDevice", "PlasmaTorch": "CuttingDevice"}
part_of = {"DiamondBead": "Wire", "Wire": "WireSaw"}          # parthood kept separate from is-a
definitions = {
    # DiamondWireSaw ≡ a wire saw that has a wire carrying diamond beads
    "DiamondWireSaw": lambda thing: thing["type"] == "WireSaw" and any(
        p["type"] == "Wire" and any(b["type"] == "DiamondBead" for b in p.get("parts", []))
        for p in thing.get("parts", [])),
}

def all_types(t):
    out = [t]
    while t in taxonomy:
        t = taxonomy[t]; out.append(t)
    return out

# A real device recorded only as a 'wire saw'
saw7 = {"name": "saw7", "type": "WireSaw",
        "parts": [{"type": "Wire", "parts": [{"type": "DiamondBead"}, {"type": "DiamondBead"}]}]}

inferred = [c for c, test in definitions.items() if test(saw7)]
print("[formal ontology] recorded type of saw7:", saw7["type"])
print("[formal ontology] types inferred from definitions:", inferred)
print("[formal ontology] all supertypes:", sorted(set(sum((all_types(t) for t in [saw7['type']] + inferred), []))))

# %% [markdown]
# The record only said "wire saw", but thanks to the **definition (necessary and sufficient conditions)** the machine worked out that saw7 is a diamond wire saw.
# And because is-a (`taxonomy`) and parthood (`part_of`) are kept apart, we don't get the wrong conclusion "a diamond bead is a kind of cutting device".
# The thesaurus's loose `broader` couldn't make this distinction.
#
# Handling such "defined classes" with real logic is what description logic does (chapters 13–15).

# %% [markdown]
# ## 4. Guarino: an ontology approximates the "intended models"
#
# Guarino (1998) explains the relation between a conceptualization and an ontology like this.
#
# - If you only fix a vocabulary (say `Saw`, `Wire`, `hasPart`), there are a huge number of possible **interpretations (models)** mapping that vocabulary onto the world.
#   `hasPart` could be read as "is a part of", as "owns", or as a relation linking arbitrary pairs.
# - The interpretations we **intend** (the intended models) correspond to the conceptualization.
# - An ontology's axioms are a device for **filtering out** interpretations so that what remains is as close as possible to the intended models.
#
# With few axioms, many unintended interpretations survive, and nothing stops another system from understanding your vocabulary in a strange way.
# Let's count this directly in a very small domain.

# %% [markdown]
# ### Practice 3: the number of interpretations shrinks as axioms are added
#
# In a world with 3 objects (a, b, c), interpreting a relation `partOf` means including or excluding each of the 3×3 = 9 pairs, so there are 2⁹ = 512 interpretations.
# We add the axioms of parthood (chapters 03 and 09) one at a time and count how many interpretations survive.

# %%
from itertools import product

D = ["a", "b", "c"]
pairs = [(x, y) for x in D for y in D]
all_relations = [frozenset(p for p, keep in zip(pairs, bits) if keep)
                 for bits in product([0, 1], repeat=len(pairs))]

axioms = {
    "reflexivity (everything is part of itself)":
        lambda R: all((x, x) in R for x in D),
    "antisymmetry (parts of each other → the same)":
        lambda R: all(not ((x, y) in R and (y, x) in R) or x == y for x in D for y in D),
    "transitivity (a part of a part is a part)":
        lambda R: all(not ((x, y) in R and (y, z) in R) or (x, z) in R for x in D for y in D for z in D),
}

surviving = all_relations
print(f"no axioms: {len(surviving)} interpretations")
for name, ax in axioms.items():
    surviving = [R for R in surviving if ax(R)]
    print(f"+ {name}: {len(surviving)}")

# %% [markdown]
# **Reading the result.** Three axioms cut 512 interpretations down to 19.
# The 19 that remain are all **partial orders** on a, b, c — the same shape as the structure we mean by "part".
# Readings such as "owns" or "is next to" mostly fail reflexivity or transitivity and are removed.
#
# That is what axioms do. **Axioms don't add new facts; they narrow down the possible meanings of the vocabulary.**
# A name (`partOf`) alone does not carry meaning. To a machine a name is just a string.

# %%
# Look at a few surviving interpretations (reflexive pairs omitted; only proper-part pairs shown)
for R in surviving[:6]:
    proper = sorted((x, y) for (x, y) in R if x != y)
    print("proper parthood:", proper if proper else "(none — all non-overlapping atoms)")

# %% [markdown]
# ## Key points
#
# 1. "Ontology" was born as a 17th-century philosophical term and moved into engineering to solve the knowledge-sharing problems of 1990s AI.
# 2. Gruber (1993): an ontology is **an explicit specification of a conceptualization**. Borst and Studer later added **shared** and **formal**. Each word makes a different demand.
# 3. The same world allows many conceptualizations. They are linked by **alignment axioms**, and alignments have a scope.
# 4. There is a **spectrum** from term lists to formal ontologies; moving right increases what a machine can do (search expansion → guaranteed inference → classification by definition).
# 5. Axioms narrow the interpretations of a vocabulary toward the **intended models**. Names don't carry meaning.
#
# ## Questions to think about
#
# 1. Where on the spectrum is the "code list" in your business system? What could be automated by moving it one step to the right?
# 2. Could you add axioms until **only one** intended model remains? Can having several remaining models actually be an advantage?
#
# ## Exercises
#
# **Exercise 2-1.** Add "weak supplementation: if x is a proper part of y, y has another part that does not overlap x" (chapter 09) as an axiom in Practice 3 and see how the count changes.
#
# **Exercise 2-2.** Pick a domain you care about (e.g. grammar terms, types of chemical reactions) and build a term list → thesaurus → formal taxonomy + one definition, as in Practice 2. Mark the relations lumped together under `broader` in the thesaurus that are not is-a.

# %%
# Space for exercises 2-1 and 2-2
