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
# # 07. Classes, instances, metaclasses — levels of being
#
# **Learning goals**
# - Distinguish **instance-of (∈)** from **subclass-of (⊆)** precisely, and explain that their logical properties (transitivity etc.) differ.
# - Understand the type/token distinction.
# - Experience the level of "universals of universals" with Python classes, instances and metaclasses.
# - Build a checker that finds the most common modeling errors in practice (an instance as a subclass, class-level attributes inherited by instances).
#
# ---
#
# ## Introduction
#
# "Socrates is a human."
# "A human is an animal."
#
# Both sentences have the form "A is a B", but logically they are completely different relations.
# - First sentence: the particular **Socrates** **belongs to** the universal **human** (instance-of, ∈)
# - Second sentence: the universal **human** **is included in** the universal **animal** (subclass-of, ⊆)
#
# Chapter 03's square already showed the distinction between particulars and universals. This chapter covers the **two relations** it gives rise to, and the **levels** that form when universals pile up on top of universals.
# The distinction, stressed by Frege and organized by Russell in type theory, appears in OWL as the distinction between `rdf:type` and `rdfs:subClassOf`.
# And confusing the two is **the most common error** in real-world ontologies.

# %% [markdown]
# ## 1. The logical properties of the two relations
#
# | Property | subclass-of (⊆) | instance-of (∈) |
# |---|---|---|
# | relata | class – class | individual – class (or class – metaclass) |
# | reflexive? | yes (every class is a subclass of itself) | no |
# | transitive? | **yes**: A⊆B, B⊆C → A⊆C | **no**: a∈B, B∈C does not give a∈C |
# | inheritance | the superclass's conditions pass down to the subclass | the class's conditions apply to the instance |
# | combination rule | a∈A, A⊆B → **a∈B** | |
#
# The key points are the rule in the last row (an instance also belongs to the superclasses) and the fact that instance-of is **not** transitive.
#
# A classic example of why transitivity fails:
# - Socrates ∈ Human
# - Human ∈ Species ("human is a species")
# - But Socrates ∈ Species? → **No.** Socrates is not a species but one human being.

# %% [markdown]
# ### Practice 1: a small knowledge base that keeps the two relations apart

# %%
subclass_of = {("Human", "Mammal"), ("Mammal", "Animal"), ("Animal", "PhysicalObject"),
               ("WireSaw", "CuttingDevice"), ("CuttingDevice", "PhysicalObject")}
instance_of = {("socrates", "Human"), ("saw1", "WireSaw"),
               ("Human", "Species"), ("WireSaw", "EquipmentModel")}   # classes as instances of metaclasses

def superclasses(c):
    out, frontier = set(), [c]
    while frontier:
        x = frontier.pop()
        for (a, b) in subclass_of:
            if a == x and b not in out:
                out.add(b); frontier.append(b)
    return out

def types_of(x):
    """Direct types + all superclasses of the direct types (a∈A, A⊆B → a∈B). Does not climb instance-of."""
    direct = {c for (i, c) in instance_of if i == x}
    return direct | set().union(*(superclasses(c) for c in direct)) if direct else set()

print("types of socrates:", sorted(types_of("socrates")))
print("types of Human (meta level):", sorted(types_of("Human")))
print("is socrates an instance of Species?", "Species" in types_of("socrates"))

# %% [markdown]
# `types_of` **climbs subclass-of but not instance-of.**
# So socrates is a Mammal, an Animal and a PhysicalObject, but not a Species. That is the correct result.
#
# What happens if we don't distinguish the two relations and lump them into one "is-a"?

# %%
naive_is_a = subclass_of | instance_of

def naive_types(x):
    out, frontier = set(), [x]
    while frontier:
        y = frontier.pop()
        for (a, b) in naive_is_a:
            if a == y and b not in out:
                out.add(b); frontier.append(b)
    return out

print("[lumped is-a] types of socrates:", sorted(naive_types("socrates")))
print("[lumped is-a] types of saw1:", sorted(naive_types("saw1")))

# %% [markdown]
# We get the wrong conclusions **"Socrates is a Species"** and **"saw1 is an EquipmentModel"**.
# saw1 is not an equipment model but **one unit of a model (WireSaw)**. Errors like this are common with a thesaurus's loose `broader` or in tagging systems.

# %% [markdown]
# ## 2. Type and token
#
# C. S. Peirce distinguished **types** from **tokens**.
# How many words are in "a rose is a rose is a rose"? Counting tokens, 8; counting types, 3.
#
# In engineering domains the distinction is very practical.
#
# | Type | Token |
# |---|---|
# | equipment model "DWS-3000" | the one unit with serial number DWS-2021-0007 |
# | procedure "PRO-CUT-012 rev. 3" (content) | the printed copy kept on site |
# | part number "BEAD-11mm" | this one bead threaded on the wire |
#
# The tricky one is the **equipment model**. "DWS-3000" can be seen as a class (all machines of that model) or as an individual (one product model in a catalog, with a launch date, a manufacturer and a unit price).
# This double nature is why metaclasses become necessary.

# %% [markdown]
# ## 3. Practice 2: levels in Python — classes are objects too
#
# In Python everything is an object, classes included. A class is an instance of a **metaclass** (the default metaclass is `type`).
# Let's use this to build the levels "particular → universal → kind of universal".

# %%
class Species(type):
    """Metaclass: the kind 'species' — a universal of universals."""
    registry = []
    def __new__(mcls, name, bases, ns, **kw):
        cls = super().__new__(mcls, name, bases, ns)
        Species.registry.append(cls)
        return cls

class Animal(metaclass=Species): pass
class Human(Animal): pass
class Eagle(Animal): pass

socrates = Human()

print("socrates ∈ Human ?   ", isinstance(socrates, Human))      # particular ∈ universal
print("Human ⊆ Animal ?     ", issubclass(Human, Animal))        # universal ⊆ universal
print("socrates ∈ Animal ?  ", isinstance(socrates, Animal))     # a∈A, A⊆B → a∈B
print("Human ∈ Species ?    ", isinstance(Human, Species))       # universal ∈ second-order universal
print("socrates ∈ Species ? ", isinstance(socrates, Species))    # no transitivity → False
print("registered species:", [c.__name__ for c in Species.registry])

# %% [markdown]
# Python behaves exactly as in the table of section 1. `isinstance` climbs subclasses but does not climb to the meta level.

# %% [markdown]
# ## 4. Class-level and instance-level attributes
#
# "The eagle is an endangered species."
# How should this be modeled?
#
# - **Wrong**: `Eagle ⊆ EndangeredSpecies`. Then by the rule a∈Eagle → a∈EndangeredSpecies, **every individual eagle becomes an endangered species**. One eagle is not a species.
# - **Right**: `Eagle ∈ EndangeredSpecies`. **The species itself** is one case of an endangered species.
#
# The same problem appears in "wire saw DWS-3000 is a discontinued model" and "the unit price of pump P-200 is 3 million won".
# "Discontinued" and "unit price" are attributes of the **model (type)**, not of individual machines.

# %%
class EndangeredSpecies(Species): pass       # a subclass of the metaclass: the kind 'endangered species'

class Vulture(Animal, metaclass=EndangeredSpecies):
    population_estimate = 15_000             # a species-level attribute (not an attribute of one bird)

v1 = Vulture()
print("Vulture ∈ EndangeredSpecies ?", isinstance(Vulture, EndangeredSpecies))
print("v1 ∈ Species ?               ", isinstance(v1, Species), "← one vulture is not a 'species' (correct)")
print("v1.population_estimate =", v1.population_estimate, "← but Python lets you read the class attribute from an instance!")

# %% [markdown]
# Look at the last line. Python lets you read class attributes from instances, so you get the odd statement "the population estimate of vulture v1 is 15,000".
# Inheritance in programming languages exists for **convenience**; it does not guarantee ontological distinctions.
# That is why an ontology must state, and check, **which level each attribute belongs to**.

# %% [markdown]
# ## 5. Practice 3: a level-error checker
#
# Declare for each attribute whether it attaches to individuals or to classes (types), then check whether the data breaks that.

# %%
PROPERTY_LEVEL = {
    "serialNumber":    "individual",   # the serial number of one machine
    "operatingHours":  "individual",
    "unitPrice":       "class",        # the unit price of a model
    "discontinued":    "class",        # whether a model is discontinued
    "manufacturer":    "class",
    "population":      "class",
}

entities = {
    "DWS3000": {"kind": "class"},
    "Vulture": {"kind": "class"},
    "saw1":    {"kind": "individual", "type": "DWS3000"},
    "v1":      {"kind": "individual", "type": "Vulture"},
}

statements = [
    ("saw1", "serialNumber", "DWS-2021-0007"),
    ("DWS3000", "unitPrice", 120_000_000),
    ("DWS3000", "discontinued", True),
    ("saw1", "discontinued", True),         # ✘ an individual machine is discontinued?
    ("v1", "population", 15000),            # ✘ the population of one vulture?
    ("DWS3000", "operatingHours", 1240),    # ✘ the operating hours of a model?
]

def check_levels(stmts):
    for s, p, o in stmts:
        expected = PROPERTY_LEVEL[p]
        actual = entities[s]["kind"]
        mark = "✔" if expected == actual else "✘"
        hint = "" if mark == "✔" else f"  ← '{p}' is a {expected}-level attribute but is attached to a {actual}"
        print(f"{mark} {s:8s} {p:15s} {o!s:15s}{hint}")

check_levels(statements)

# %% [markdown]
# Each of the three faulty statements needs a different fix.
# - `saw1 discontinued True` → if the intent is "saw1's **model** was discontinued", move it to `DWS3000 discontinued True`. If it means "this machine was scrapped", a different attribute (`decommissioned`) is needed.
# - `v1 population 15000` → move it to the species level.
# - `DWS3000 operatingHours 1240` → probably the operating hours of a particular machine written in the wrong place.
#
# Level errors usually reveal **an intention that was recorded ambiguously**.

# %% [markdown]
# ## 6. Levels in OWL: punning
#
# OWL 2 DL in principle keeps classes and individuals strictly apart. But sometimes, like DWS3000 above, you want to use **the same name both as a class and as an individual**.
# OWL 2 allows this as **punning**.
#
# ```turtle
# ex:DWS3000 a owl:Class .                       # as a class: all machines of that model
# ex:saw1 a ex:DWS3000 .
#
# ex:DWS3000 a ex:EquipmentModel ;               # as an individual: one model in the catalog
#            ex:unitPrice 120000000 ;
#            ex:discontinued true .
# ```
#
# Under punning the reasoner treats the two uses as **different objects** (they only share a name). So the unit price of the individual DWS3000 is not inherited by instances of the class DWS3000 (saw1).
# It blocks, at the level of logic, the Python problem from section 4 (class attributes leaking into instances).
#
# Another approach is the pattern that **splits type and token into separate classes** (`EquipmentModel` individuals linked to `Equipment` individuals by `modelOf`). We return to it in chapter 27's design patterns.

# %% [markdown]
# ## 7. Common errors
#
# | Error | Example | Fixed |
# |---|---|---|
# | an individual as a subclass | `Seoul ⊆ City` | `Seoul ∈ City` |
# | a class as an individual | `saw1 ∈ WireSaw`, `WireSaw ∈ CuttingDevice` | `WireSaw ⊆ CuttingDevice` |
# | a class-level attribute on an instance | `v1 population 15000` | `Vulture population 15000` (punning/metaclass) |
# | a role as a subclass | `Kim ∈ Supervisor`, `Supervisor ⊆ Person`, then Kim's assignment changes | split out a role individual (chapter 18, OntoClean) |
# | a part as a subclass | `Wire ⊆ WireSaw` | `Wire partOf WireSaw` (chapter 09) |
#
# The last two confuse is-a with other relations (roles, parts); chapters 18 and 09 cover them in detail.

# %% [markdown]
# ## Key points
#
# 1. **instance-of (∈)**: individual → class. Not transitive. **subclass-of (⊆)**: class → class. Transitive.
# 2. Combination rule: a∈A, A⊆B → a∈B. But a∈A, A∈M does not give a∈M.
# 3. Lumping both into one "is-a" produces errors like "Socrates is a species".
# 4. Distinguish types from tokens. Things that are **both a class and an individual**, like equipment models, are handled with metaclasses or punning.
# 5. Attributes have **levels**. Don't attach a model's unit price to an individual machine. Programming-language inheritance won't stop you.
#
# ## Questions to think about
#
# 1. In "English is an analytic language" and "this sentence is English", which level is "English" at in each?
# 2. Are there domains where you'd need a meta-metaclass above the metaclass? (E.g. what is "the endangered-species rating scheme" an instance of?)
#
# ## Exercises
#
# **Exercise 7-1.** Predict, then check, how `types_of("WireSaw")` and `types_of("saw1")` change when you add `("EquipmentModel", "CommercialProduct")` to `subclass_of` in Practice 1.
#
# **Exercise 7-2.** Add "both" to `PROPERTY_LEVEL` (usable at either level, e.g. `weightKg` — a model's nominal weight and a machine's measured weight), and add a warning when the same property is used at both levels with very different values.

# %%
# Space for exercises 7-1 and 7-2
