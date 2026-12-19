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
# # 31. Extracting triples with an LLM — from text to a knowledge graph
#
# **Learning goals**
# - Understand the stages of building a knowledge graph from text (entity recognition → **entity linking** → relation extraction → **schema mapping**).
# - Write a **schema-guided extraction** prompt that puts ontology vocabulary into the prompt to restrict the output space.
# - Compare a rule-based extractor with LLM extraction, and know the typical errors of each.
# - **Normalize** extraction results (names → IRIs, expressions → properties), pass them through format checks, and hand them to chapter 32's semantic verification.
#
# > This notebook runs entirely without an API key. Example data stands in for LLM output, and an optional cell hooks up a real LLM.
#
# ---
#
# ## Introduction
#
# The most expensive part of building a knowledge graph is **data entry**. Field reports, work logs and inspection records mostly survive as natural-language documents.
# Turning them into triples by hand is slow, and the old rule-based automation failed as soon as a sentence was worded a little differently.
#
# LLMs do this work far more flexibly. But an LLM **doesn't know what the ontology assumes.**
# It invents classes that don't exist, calls a component an operation, and writes plausible facts that clash with the records.
# This chapter covers **extracting** with an LLM; chapter 32 covers **verifying** the results with the ontology.

# %%
from pathlib import Path
import json, os, re, difflib
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
tbox = Graph().parse(DATA / "28_decom_tbox.ttl")
kg = Graph().parse(DATA / "29_decom_full_inferred.ttl")
local = lambda x: str(x).split("#")[-1]

# %% [markdown]
# ## 1. Text → triples in four stages
#
# | Stage | What it does | Example | Difficulty |
# |---|---|---|---|
# | ① Entity recognition (NER) | find expressions in a sentence that refer to things | "reactor pressure vessel", "wire saw A" | abbreviations, pronouns ("it") |
# | ② **Entity linking** | link an expression to an IRI in the knowledge graph | "pressure vessel" → `ex:rv1` | same name for different things, different names for the same thing (ch. 10) |
# | ③ Relation extraction | find relations between expressions | "cut … with …" → device, target | n-ary relations (ch. 11), negation and speculation |
# | ④ **Schema mapping** | map relations to ontology properties | "cut with" → `usesDevice` + `targets` | concepts outside the vocabulary |
#
# ② and ④ are where the ontology comes in. Mistakes here pollute the graph.

# %% [markdown]
# ## 2. The input text
#
# A made-up work report. Some sentences are deliberately vague or wrong.

# %%
report_text = """\
[Work report 2026-12-11]
The reactor pressure vessel is in the reactor room and is made of stainless steel.
In operation op3, the remote cutting robot cut the pressure vessel with wire saw A.
Dismantling the biological shield was the hardest cutting operation this week.
In operation op2, wire saw B was used.
Plasma torch 1 appears to be able to cut the biological shield as well.
Wire saw A is classified as a laser cutter.
Steam generator 1 is stored in the auxiliary building.
The pressure vessel's surface dose rate was measured at about 95 mSv/h.
Waste piece wp4 from op3 weighed 3 t.
"""
print(report_text)

# %% [markdown]
# ## 3. Baseline: a rule-based extractor
#
# The pre-LLM approach. Find entities with a **lexicon** (built from rdfs:label) and relations with **regular-expression patterns**.

# %%
# (1) lexicon: build an 'expression → IRI' dictionary from the knowledge graph's rdfs:labels and aliases (lowercased)
lexicon = {}
for s, lab in kg.subject_objects(RDFS.label):
    if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg:
        lexicon[str(lab).lower()] = local(s)
ALIASES = {"pressure vessel": "rv1", "reactor pressure vessel": "rv1", "shield": "bioshield", "biological shield": "bioshield",
           "wire saw a": "saw_A", "wire saw b": "saw_B", "plasma torch 1": "torch1",
           "steam generator 1": "sg1", "remote cutting robot": "robot1", "stainless steel": "ss_mat",
           "reactor room": "room_RV", "auxiliary building": "aux_bldg"}
lexicon.update(ALIASES)

def find_entities(sentence):
    """Match longer expressions first to avoid overlaps."""
    found, used = [], [False] * len(sentence)
    for expr in sorted(lexicon, key=len, reverse=True):
        for m in re.finditer(r"\b" + re.escape(expr) + r"\b", sentence):
            if not any(used[m.start():m.end()]):
                found.append((m.start(), expr, lexicon[expr]))
                for i in range(m.start(), m.end()): used[i] = True
    return [(e, iri) for _, e, iri in sorted(found)]

# (2) relation patterns (applied to the lowercased sentence)
PATTERNS = [
    (r"^(?P<a>.+?) is (?:in|stored in) (?P<b>.+?)(?: and |\.|$)", "locatedIn"),
    (r"^(?P<a>.+?) is .*?made of (?P<b>stainless steel|carbon steel|concrete)", "madeOf"),
    (r"in operation (?P<op>op\d+),.*?(?P<dev>wire saw [ab]|plasma torch 1)", "usesDevice"),
]

def rule_extract(text):
    triples = []
    for sent in [s.strip().lower() for s in text.splitlines() if s.strip() and not s.startswith("[")]:
        ents = dict(find_entities(sent))
        for pat, prop in PATTERNS:
            m = re.search(pat, sent)
            if not m: continue
            if prop == "usesDevice":
                triples.append((m["op"], prop, ents.get(m["dev"], m["dev"])))
            else:
                a = next((iri for e, iri in ents.items() if e in m["a"]), None)
                b = next((iri for e, iri in ents.items() if e in m["b"]), None)
                if a and b: triples.append((a, prop, b))
    return triples

rule_triples = rule_extract(report_text)
for t in rule_triples: print("  ", t)

# %% [markdown]
# **Traits of the rule-based approach.**
# - What it extracts is accurate **to what the text says**, because it extracts only when a pattern matches exactly. (Whether the text itself clashes with existing records is a separate problem, covered in chapter 32. The sentences about op2 and sg1 are examples.)
# - But it **misses a lot.** From "the remote cutting robot cut the pressure vessel with wire saw A" it missed the agent and the target (no pattern for them). A slightly different wording and it fails.
# - The typical picture: high precision, low recall.

# %% [markdown]
# ## 4. A schema-guided prompt
#
# The most important principle when handing extraction to an LLM: **"give it the vocabulary, and make it use only that vocabulary."**
# Pull the lists of classes, properties and individuals from the ontology (TBox) into the prompt. Giving definitions (skos:definition) and domains/ranges too helps the LLM match meanings.

# %%
def ontology_vocabulary(tbox, kg):
    classes = []
    for c in sorted(tbox.subjects(RDF.type, OWL.Class), key=str):
        if isinstance(c, URIRef) and str(c).startswith(str(EX)):
            classes.append(f"- {local(c)}: {tbox.value(c, RDFS.label)} — {tbox.value(c, SKOS.definition) or ''}")
    props = []
    for p in sorted(tbox.subjects(RDF.type, OWL.ObjectProperty), key=str):
        if (p, RDFS.label, None) in tbox:
            dom = tbox.value(p, RDFS.domain); rng = tbox.value(p, RDFS.range)
            sig = ", ".join(x for x in [f"subject: {local(dom)}" if dom else "", f"object: {local(rng)}" if rng else ""] if x)
            props.append(f"- {local(p)} ({tbox.value(p, RDFS.label)})" + (f" [{sig}]" if sig else ""))
    for p in sorted(tbox.subjects(RDF.type, OWL.DatatypeProperty), key=str):
        props.append(f"- {local(p)} ({tbox.value(p, RDFS.label)}) [value property: the object is a number or string; a unit may be included]")
    inds = sorted({f"{local(s)}={kg.value(s, RDFS.label)}" for s in kg.subjects(RDFS.label, None)
                   if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg and kg.value(s, RDFS.label)})
    return classes, props, inds

def build_prompt(text):
    classes, props, inds = ontology_vocabulary(tbox, kg)
    return f"""You help extract facts from nuclear decommissioning work reports.
Using only the ontology vocabulary below, extract the report's facts as [subject, predicate, object] triples.

Rules:
1. For individuals, use IDs from the 'Known individuals' list. For individuals not on the list, make a new ID prefixed with "NEW_".
2. Use only names from the 'Properties' list, or "type", as predicates. The object of "type" must be a name from the 'Classes' list.
3. Don't extract speculative statements ("appears to", "may be able to"); put them in the "uncertain" list.
4. Output a single JSON object: {{"triples": [[s, p, o], ...], "uncertain": [sentence, ...]}}

[Classes]
{chr(10).join(classes)}

[Properties]
{chr(10).join(props)}

[Known individuals]
{", ".join(inds)}

[Report]
{text}"""

prompt = build_prompt(report_text)
print(prompt[:2500], "\n...\n(", len(prompt), "characters in total)")

# %% [markdown]
# Design points of the prompt:
# - **Restricted vocabulary**: give the lists of classes, properties and individuals. It shares chapter 02's "shared conceptualization" with the LLM.
# - **Definitions**: chapter 02's lesson that names alone don't carry meaning. Seeing "WasteStatus — a role by which an object is treated as radioactive waste under a regulatory judgment" makes the LLM less likely to mistake waste for a kind.
# - **Marking new individuals (NEW_)**: failures of entity linking are exposed rather than hidden.
# - **Separating speculation**: "appears to be able to cut" doesn't go in as a fact. Like chapter 08's lesson from Russell, this separates a sentence's surface form from what it actually claims.

# %% [markdown]
# ## 5. LLM output (example)
#
# Below is an example of output an LLM might plausibly give for this prompt. Errors often seen in real LLMs are mixed in on purpose.

# %%
llm_output_example = {
    "triples": [
        ["rv1", "locatedIn", "room_RV"],
        ["rv1", "madeOf", "ss_mat"],
        ["op3", "usesDevice", "saw_A"],
        ["op3", "targets", "rv1"],
        ["op3", "hasAgent", "robot1"],
        ["bioshield", "type", "CuttingOperation"],      # metonymy taken literally: "dismantling the shield" as an operation
        ["op2", "usesDevice", "saw_B"],                 # clashes with the record (torch1)
        ["saw_A", "type", "LaserCutter"],               # class outside the vocabulary
        ["sg1", "locatedIn", "aux_bldg"],               # clashes with the record (room_SG)
        ["torch1", "canCut", "bioshield"],              # breaks rule 3: speculation as fact
        ["rv1", "fabricatedFrom", "ss_mat"],            # property outside the vocabulary (another way of saying madeOf)
        ["rv1", "doseRate", "95 mSv/h"],                # numeric claim (with unit) — must be compared with the record
        ["wp4", "massKg", "3 t"],                       # numeric claim (in tonnes) — must be compared with the record
    ],
    "uncertain": [],
}

# %% [markdown]
# ### (Optional) Extracting with a real LLM
#
# Runs only when the environment variable `ANTHROPIC_API_KEY` is set and the `anthropic` package is installed in your virtual environment (`pip install anthropic`).
# The model name can be changed with the environment variable `LLM_MODEL`.

# %%
llm_output = llm_output_example
if os.environ.get("ANTHROPIC_API_KEY"):
    try:
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(model=os.environ.get("LLM_MODEL", "claude-sonnet-5-5"), max_tokens=2000,
                                     messages=[{"role": "user", "content": prompt}])
        text = msg.content[0].text
        llm_output = json.loads(text[text.find("{"): text.rfind("}") + 1])
        print("using real LLM output:", json.dumps(llm_output, ensure_ascii=False)[:500])
    except Exception as e:
        print("LLM call failed — using the example output:", e)
else:
    print("No API key, so the example output is used.")

# %% [markdown]
# ## 6. Post-processing 1: format checks and gating
#
# Real LLMs often break the promised format: triples with only two slots, raw numbers as objects, sentences instead of JSON, empty output.
# Pass such output straight on and the normalization function stops with a `ValueError` or `AttributeError`.
#
# So format checks must **block, not just report.** The principles:
# 1. Items that fail the **structure check** (three slots? subject and predicate strings? object an individual ID or a value?) go to a **rejected list** and are not passed on.
# 2. Items caught by the **vocabulary check** (are the predicate and class in the ontology?) are fixed by normalization if possible; if not, they're **only flagged** and passed to chapter 32's judgment (so they're judged "unknown vocabulary").
# 3. The predicate list includes not only object properties but also **datatype properties** (doseRate, massKg, serialNumber). Numbers are at the heart of engineering data.
#
# The structure check uses `parse_claims` from the shared verification module `lib/ontoverify.py`, so chapters 32–33 apply the same standard.

# %%
import sys
sys.path.insert(0, str(Path("..").resolve() / "lib"))
from ontoverify import parse_claims, Claim

known_classes = {local(c) for c in tbox.subjects(RDF.type, OWL.Class) if str(c).startswith(str(EX))}
obj_props = {local(p) for p in tbox.subjects(RDF.type, OWL.ObjectProperty)}
data_props = {local(p) for p in tbox.subjects(RDF.type, OWL.DatatypeProperty)}
known_inds = {local(s) for s in kg.subjects(RDF.type, None)
              if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg}

def format_gate(raw):
    """(passed claims, rejected items) — rejected items go no further. Passed claims carry vocabulary warnings."""
    valid, rejected = parse_claims(raw)
    checked = []
    for c in valid:
        warn = []
        if c.p == "type":
            if c.o not in known_classes: warn.append(f"class outside vocabulary '{c.o}'")
        elif c.p not in obj_props and c.p not in data_props:
            warn.append(f"property outside vocabulary '{c.p}'")
        if c.s not in known_inds and not c.s.startswith("NEW_"): warn.append(f"unknown individual '{c.s}'")
        if c.p in obj_props and isinstance(c.o, str) and c.o not in known_inds and not c.o.startswith("NEW_"):
            warn.append(f"unknown individual '{c.o}'")
        checked.append((c, warn))
    return checked, rejected

checked, rejected = format_gate(llm_output)
for c, warn in checked:
    print(f"{'✔' if not warn else '⚠'} {str(c):42s} {'; '.join(warn) if warn else 'format OK'}")
print("rejected:", rejected or "none")

# %% [markdown]
# ### Testing with broken output
#
# Feed in broken outputs an LLM really could produce, and check the gate filters them into the rejected list **without crashing**.

# %%
broken_outputs = [
    {"triples": [["rv1", "madeOf"]]},                      # too few slots
    {"triples": [["rv1", "doseRate", 120]]},               # numeric object (fine for a datatype property)
    {"triples": [["rv1", "madeOf", 3.14]]},                # numeric object on an object property → format error in ch. 32
    {"triples": "rv1 is in the reactor room"},             # not a list
    {"triples": [[None, "locatedIn", "room_RV"], ["", "type", "Pipe"]]},   # empty subject
    {"triples": [["rv1", "locatedIn", ["room_RV", "containment"]]]},       # object is a list
    [],                                                     # empty output
]
for raw in broken_outputs:
    ok, bad = format_gate(raw)
    print(f"input {str(raw)[:55]:57s} → {len(ok)} passed, rejected {[why for _, why in bad]}")

# %% [markdown]
# Every input splits into passed/rejected without an exception. `["rv1", "madeOf", 3.14]` passes structurally (an object may be a value), but chapter 32's judge rules it a **format error**: "the object of an object property must be an individual". That's the boundary between structural and semantic checks.

# %% [markdown]
# ## 7. Post-processing 2: normalization — property mapping and entity linking
#
# Normalize **only the claims that passed** the format check. Some of the ones with vocabulary warnings **can be fixed.**
# - `fabricatedFrom` isn't in the vocabulary, but means `madeOf`. Replace it with a **property mapping table** (a synonym dictionary). This table is itself chapter 02's "alignment axioms".
# - When an individual's name is slightly off (e.g. "rv-1", "saw A"), find candidates with **fuzzy string matching**.
# - Numeric values (`"95 mSv/h"`, `"3 t"`) are left as they are here. Unit conversion and tolerance comparisons are done by chapter 32's judge, with per-property rules.
#
# What can't be fixed (LaserCutter) is left unfixed and passed to chapter 32's judgment. Forcing it onto the most similar class would pollute the graph.

# %%
PROPERTY_ALIGNMENT = {"fabricatedFrom": "madeOf", "madeFrom": "madeOf", "isIn": "locatedIn",
                      "usedTool": "usesDevice", "cut": "targets"}

def link_entity(name, cutoff=0.75):
    if name in known_inds or name.startswith("NEW_"):
        return name, "as is"
    cand = difflib.get_close_matches(name, sorted(known_inds), n=1, cutoff=cutoff)
    return (cand[0], f"fuzzy match '{name}'→'{cand[0]}'") if cand else (name, "linking failed")

def normalize(checked):
    """Takes only the (Claim, warnings) list that passed format_gate."""
    normalized, log = [], []
    for c, _warn in checked:
        s, p, o = c.s, c.p, c.o
        notes = []
        if p in PROPERTY_ALIGNMENT:
            notes.append(f"property aligned {p}→{PROPERTY_ALIGNMENT[p]}"); p = PROPERTY_ALIGNMENT[p]
        s, ns = link_entity(s)
        if ns != "as is": notes.append(ns)
        if p in obj_props and isinstance(o, str):
            o, no = link_entity(o)
            if no != "as is": notes.append(no)
        normalized.append((s, p, o))
        log.append(notes)
    return normalized, log

# mix in one slightly wrong name to test entity linking
test_checked, _ = format_gate({"triples": llm_output["triples"] + [["saw-A", "usesDevice", "torch1"]]})
normalized, log = normalize(test_checked)
for t, notes in zip(normalized, log):
    if notes: print(f"  {str(t):40s} ← {', '.join(notes)}")

# what actually gets saved: the original output only, deduplicated
extracted = sorted(set(normalize(checked)[0]), key=str)
print(f"\n{len(extracted)} triples after normalization")

# %% [markdown]
# The last example, "saw-A usesDevice torch1", was made odd on purpose. Fuzzy matching linked "saw-A" to saw_A, but the triple itself makes no sense (a device using a device).
# **Semantic errors** like this aren't caught by format checks or normalization. That's why chapter 32's ontology judgment is needed.

# %% [markdown]
# ## 8. Rule-based vs LLM

# %%
def as_set(ts): return {tuple(map(str, t)) for t in ts}
rule_set, llm_set = as_set(rule_triples), as_set(extracted)
print("found only by rules:", sorted(rule_set - llm_set))
print("found only by the LLM:", len(llm_set - rule_set), "— e.g.:", sorted(llm_set - rule_set)[:4])
print("found by both:", sorted(rule_set & llm_set))

# %% [markdown]
# | | Rule-based | LLM |
# |---|---|---|
# | Recall (finds a lot?) | low | high |
# | Precision (finds correctly?) | high | uncertain (hallucination, category mistakes) |
# | Adapting to new wording | needs new patterns | flexible |
# | Kind of error | misses | **plausible wrong facts** |
# | Explainability | clear which pattern matched | opaque |
#
# LLM errors are dangerous precisely because they're **plausible**. "The biological shield is a cutting operation" is an understandable extraction if you look at the sentence's surface.
# Filtering such errors needs something that knows "what is possible in this domain and what isn't", namely an **ontology**.

# %%
(DATA / "31_extracted.json").write_text(json.dumps({"source": "Work report 2026-12-11", "triples": [list(t) for t in extracted]},
                                                     ensure_ascii=False, indent=2), encoding="utf-8")
print("saved:", DATA / "31_extracted.json", "→ judged in chapter 32.")

# %% [markdown]
# ## 9. Aside: drafting an ontology with an LLM
#
# Besides triple extraction, LLMs can be used as **design assistants** for ontologies, e.g. given chapter 27's competency questions, "propose draft classes and properties along with their BFO categories".
# The same principles hold.
# - An LLM's proposal is a **draft**. Always check it with chapter 18's OntoClean and chapter 27's linter.
# - LLMs tend to propose roles like "equipment" and "waste" as kinds (classes), because everyday language talks that way (chapter 18).
# - Asking for definitions (genus + differentia) as well raises the quality (chapter 05).

# %% [markdown]
# ## Key points
#
# 1. Text → triples: **entity recognition → entity linking → relation extraction → schema mapping**. Linking and mapping are where the ontology comes in.
# 2. **Schema-guided prompts**: give lists of classes, properties and individuals with definitions, make the LLM use only that vocabulary, and have it separate new individuals and speculation.
# 3. Rule-based extraction is precise but misses; LLMs find a lot but make **plausible errors**.
# 4. Post-processing: **format checks and gating** → **normalization** (property alignment = alignment axioms, fuzzy entity linking). Structurally broken output doesn't go on, and vocabulary that can't be fixed isn't forced.
# 5. Include **datatype properties** in the predicate vocabulary. Judging units and tolerances of numbers is the job of chapter 32's judge.
# 6. Semantic errors (category mistakes, clashes with records) aren't caught by format checks → chapter 32's ontology judgment.
#
# ## Questions to think about
#
# 1. Linking individuals by fuzzy string matching risks wrongly linking distinct individuals that differ by one character, like "wire saw A" and "wire saw B". How could you prevent that? (Hint: chapter 10's identity criteria, serial numbers.)
# 2. What should you do when the vocabulary in the prompt gets large (thousands of classes)? How could you choose only the relevant vocabulary?
#
# ## Exercises
#
# **Exercise 31-1.** Add an "X cut Z with Y" pattern to `PATTERNS` so the rule-based extractor also pulls out op3's agent and target.
#
# **Exercise 31-2.** Add "In operation op5, Technician Lee cut steam generator 1 with plasma torch 1. The resulting pieces weighed about 900 kg." to the report, write the corresponding triples into the example LLM output yourself, and run the format checks and normalization. How should the 900 kg be represented (chapter 11 events, chapter 27 measurement pattern)?
#
# **Exercise 31-3.** Experiment with lowering `link_entity`'s cutoff to 0.5 and see what wrong links appear.

# %%
# Space for exercises 31-1 to 31-3
