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
# # 00. Orientation — how to follow this repo
#
# This repo follows the word "ontology" without a break, from **philosophical ontology** all the way to **Semantic Web standards and LLM verification**.
# Many introductions to ontology start straight away with OWL syntax.
# You then end up **memorizing** why `subClassOf` and `type` differ, why "equipment" shouldn't be a class, and why a reasoner reaches strange conclusions.
# This repo first looks at the "why" from the philosophical side, then checks how the same distinctions show up in code.
#
# > **The stance of this repo: reinterpretation, not history.** It lines philosophy up with OWL, but it does not claim that this was the necessary path of historical development.
# > Ontology in computer science came out of the knowledge-sharing problems of 1990s AI, and it borrowed mainly **a word and a handful of distinctions** from philosophy.
# > This repo tries to **reread old philosophical distinctions in today's knowledge representation languages**, paying attention to what is kept and what is cut away along the way.
#
# ## 1. The map
#
# **Part I. Philosophical ontology (chapters 01–11)**
# The question "what is there?" and ways of dividing up what there is.
# Substance and attribute, categories, definition, universals and particulars, ontological commitment, parts and wholes, identity, dependence and events.
# Code is used as **a tool for handling these concepts with your hands**. Everything is written in plain Python, without libraries.
#
# **Part II. Logic and formal ontology (chapters 12–18)**
# Moves the philosophical distinctions into **logic that a machine can compute with**.
# Model theory for first-order logic, description logic, and two reasoners (an EL classifier and a tableau) implemented from scratch.
# Finally, the upper ontology BFO and the design check OntoClean.
#
# **Part III. Semantic Web standards (chapters 19–26)**
# Hands-on with the W3C standards RDF, SPARQL, RDFS, OWL and SHACL using `rdflib`, `owlrl` and `pyshacl`.
# You will see that the standard tools do the same things you built by hand in Part II.
#
# **Part IV. Design and applications (chapters 27–33)**
# After a design methodology, we build an ontology from scratch for a nuclear decommissioning process (the capstone).
# The result is then analyzed as a knowledge graph and used to verify LLM output.
#
# ## 2. How each chapter is organized
#
# Every chapter follows the same flow.
#
# 1. **Learning goals**: what you should be able to do after the chapter
# 2. **Introduction**: why the chapter's question comes up
# 3. **Concepts**: definitions, examples, common misunderstandings
# 4. **Practice**: before each code cell, "what we do and why"; after it, "how to read the result"
# 5. **Key points**: what to take into the next chapter
# 6. **Questions to think about / exercises**
#
# ## 3. Suggested paths
#
# - **Start to finish (recommended)**: 00 → 33. About 30–60 minutes per chapter.
# - **Philosophy first**: all of Part I + chapters 17, 18 + 27
# - **Practitioner**: chapters 02, 07, 09, 14 for the foundations → all of Part III → Part IV
# - **LLM research**: chapters 02, 08, 14 → 19–24 → 28–33
#
# Note: **chapter 29 reads files written by 28, and chapters 30–33 read files written by 29.** Run these in order.

# %% [markdown]
# ## 4. Notation used in this repo
#
# Symbols from different traditions get mixed, so here they are up front.
#
# **Philosophy and logic**
#
# | Symbol | Read as | Meaning |
# |---|---|---|
# | ∀x | for every x | universal quantifier |
# | ∃x | there is an x | existential quantifier |
# | ¬, ∧, ∨, → | not, and, or, if…then | connectives |
# | a ∈ C | a is a member of C | an individual belongs to a class |
# | C ⊆ D | C is included in D | set inclusion |
#
# **Description logic (DL)** — from chapter 13
#
# | Symbol | Meaning | Example |
# |---|---|---|
# | C ⊑ D | C is subsumed by D (every C is a D) | Human ⊑ Animal |
# | C ≡ D | C and D are equivalent (a definition) | Mother ≡ Woman ⊓ ∃hasChild.⊤ |
# | C ⊓ D, C ⊔ D | intersection, union | |
# | ∃r.C | has at least one r-successor that is a C | ∃hasPart.Wire |
# | ∀r.C | everything reached by r is a C | ∀hasChild.Doctor |
# | ⊤, ⊥ | everything, nothing | |
#
# **RDF/Turtle prefixes** — from chapter 19
#
# | Prefix | Namespace |
# |---|---|
# | `rdf:` | core RDF vocabulary (`rdf:type`) |
# | `rdfs:` | RDF Schema (`rdfs:subClassOf`, `rdfs:label`) |
# | `owl:` | Web Ontology Language |
# | `xsd:` | datatypes (`xsd:decimal`, `xsd:dateTime`) |
# | `sh:` | SHACL |
# | `ex:` | this repo's example vocabulary `http://example.org/decom#` |

# %% [markdown]
# ## 5. Check your environment
#
# Run the cell below to check that the required packages are installed.
# Parts I–II use only the standard library plus `networkx` and `matplotlib`; Parts III–IV use `rdflib`, `owlrl` and `pyshacl`.

# %%
import importlib, sys

print("Python", sys.version.split()[0])
for pkg in ["networkx", "matplotlib", "rdflib", "owlrl", "pyshacl", "owlready2"]:
    try:
        m = importlib.import_module(pkg)
        print(f"  ✔ {pkg:10s} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"  ✘ {pkg:10s} missing → pip install -r requirements.txt")

# %% [markdown]
# If everything shows ✔, you're ready. `owlready2` is only used by the optional HermiT cells in chapters 24 and 29.
#
# Now on to chapter 01, starting with a 2,500-year-old question.
