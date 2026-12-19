# ontology-from-being

A set of Jupyter notebooks for learning ontology, starting from philosophical ontology and working up to OWL, SHACL, knowledge graphs and checking LLM output.

Most introductions to ontology start with OWL syntax. You end up memorizing why `subClassOf` and `type` differ, or why a reasoner draws a strange conclusion, without really seeing it. Here we look at the "why" from the philosophy side first, then check how the same distinction shows up in code. That isn't a claim that OWL followed from philosophy as some historical necessity. It's just that old distinctions, reread in today's knowledge representation languages, turn out to be useful design tools.

A note on definitions: in information science, the first definition of an ontology is Gruber's (1993) "an explicit specification of a conceptualization". "Shared" (Borst, 1997) and "formal" (Studer et al., 1998) were added later.

## Contents

00 `orientation`: how to use the repo, learning paths

**Part I. Philosophical ontology** (01–11, plain Python, no libraries)

| # | Notebook | Covers |
|---|---|---|
| 01 | `question_of_being` | the senses of "is", whether existence is a property |
| 02 | `from_philosophy_to_engineering` | from ontology in philosophy to ontologies in engineering, Gruber's definition |
| 03 | `substance_and_attributes` | substance and attributes, Lowe's four categories |
| 04 | `ten_categories` | Aristotle's categories, categories and OWL modeling |
| 05 | `definition_porphyry` | definition, the five predicables, Porphyry's tree |
| 06 | `problem_of_universals` | the problem of universals, tropes |
| 07 | `class_instance_metaclass` | instance-of / subclass-of, metaclasses, punning |
| 08 | `quine_ontological_commitment` | Quine's ontological commitment, Russell's theory of descriptions |
| 09 | `mereology` | parts and wholes |
| 10 | `identity_and_persistence` | identity, the ship of Theseus, 3D/4D |
| 11 | `dependence_quality_event` | dependence; qualities, dispositions, functions, roles; events |

**Part II. Logic and formal ontology** (12–18)

| # | Notebook | Covers |
|---|---|---|
| 12 | `first_order_logic_models` | models and entailment in first-order logic |
| 13 | `description_logic_alc` | the description logic ALC |
| 14 | `tbox_abox_open_world` | TBox/ABox, the open-world assumption |
| 15 | `el_classifier` | building an EL classifier yourself |
| 16 | `tableau_reasoner` | building an ALC tableau reasoner yourself, random cross-checks |
| 17 | `upper_ontology_bfo` | the upper ontology BFO |
| 18 | `ontoclean` | OntoClean |

**Part III. Semantic web standards** (19–26)

| # | Notebook | Covers |
|---|---|---|
| 19 | `rdf_data_model` | RDF, rdflib |
| 20 | `sparql_basics` | SPARQL basics |
| 21 | `sparql_advanced` | property paths, aggregation, UPDATE |
| 22 | `rdfs` | RDFS inference |
| 23 | `owl_class_axioms` | OWL class axioms, profiles |
| 24 | `owl_properties_identity_reasoners` | OWL properties, identity, owlrl vs HermiT |
| 25 | `shacl_basics` | SHACL basics |
| 26 | `shacl_advanced_vs_owl` | advanced SHACL, dividing the work with OWL |

**Part IV. Design and applications** (27–33)

| # | Notebook | Covers |
|---|---|---|
| 27 | `design_methodology_patterns` | design methodology, patterns, a linter |
| 28 | `capstone_modeling` | capstone: an ontology for nuclear decommissioning cutting work |
| 29 | `capstone_reasoning_testing` | capstone: reasoning, tests, cross-checking with HermiT |
| 30 | `knowledge_graph_analysis` | visualizing and analyzing the knowledge graph |
| 31 | `llm_triple_extraction` | pulling triples out of text with an LLM |
| 32 | `llm_claim_verification` | checking LLM claims against the ontology (six verdicts, numbers, conflicts between claims) |
| 33 | `graphrag_loop_evaluation` | a GraphRAG verification loop, citation checks, re-verification, evaluating the judge |

The later chapters read files made by earlier ones, so run them in order (28 → 29 → 30–33, 31 → 32). Chapters 31–33 share `lib/ontoverify.py`. The notebooks are saved with their outputs, so you can also just read them.

## Running

```bash
cd ontology-from-being
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab
```

- Reasoning runs in pure Python (`owlrl`), so you don't need Java. Only the HermiT comparison cells (chapters 24, 29) use Java; they run if it's installed and are skipped if not.
- The LLM cells in chapters 31–33 run on example output without an API key. To use a real model, `pip install anthropic` and set `ANTHROPIC_API_KEY`. You can switch models with `LLM_MODEL`.
- `src_py/` holds the jupytext sources of the notebooks. They're kept alongside because they're easier to diff.

All the nuclear decommissioning data and figures in the examples and the capstone are made up for learning.

## Further reading

- Aristotle, *Categories* / Porphyry, *Isagoge*
- W. V. O. Quine, "On What There Is" (1948)
- B. Russell, "On Denoting" (1905)
- D. Davidson, "The Logical Form of Action Sentences" (1967)
- E. J. Lowe, *The Four-Category Ontology* (2006)
- T. R. Gruber, "A Translation Approach to Portable Ontology Specifications" (1993)
- N. Guarino & C. Welty, "An Overview of OntoClean" (2004)
- R. Arp, B. Smith, A. Spear, *Building Ontologies with Basic Formal Ontology* (2015)
- F. Baader et al., *An Introduction to Description Logic* (2017)
- W3C RDF 1.1 Primer, SPARQL 1.1, OWL 2 Primer / Profiles, SHACL
- N. Noy & D. McGuinness, "Ontology Development 101" (2001)

## License

[MIT](LICENSE)
