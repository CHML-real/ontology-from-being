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
# # 33. The GraphRAG verification loop and evaluation — generate, decompose, verify, revise, re-verify
#
# **Learning goals**
# - Build **GraphRAG** context that gives an LLM the graph facts relevant to a question (including inferred ones) as numbered evidence.
# - **Automatically decompose** an LLM answer into atomic claims, and expose the sentences that couldn't be decomposed (unverifiable sentences).
# - Check each claim's **citation fit** (does the cited evidence actually support the claim?).
# - Judge the whole answer as a **claim set** (chapter 32), produce a revision request, and close the loop by **re-verifying the revised answer**.
# - **Evaluate the judge quantitatively** with a gold-labeled claim collection (confusion matrix, precision and recall, false-contradiction rate), and design experiments to extend it into research.
#
# > Everything runs without an API key. Example answers stand in for the LLM. This chapter's evaluation is **a test of the judge itself**, not an experiment measuring how much it reduces a real LLM's hallucinations. The design of that experiment is laid out in section 8.
#
# ---
#
# ## Introduction
#
# Chapter 32 judged "a given list of claims". But a real LLM writes **paragraphs**, not lists of claims.
# A paragraph mixes several claims; some sentences cite evidence, some are tacked on without citations, and some can't even be put into our vocabulary.
#
# That's exactly the gap in v2 pointed out in the review.
#
# | Step | v2 | This chapter |
# |---|---|---|
# | graph context retrieval | ✅ | ✅ |
# | prompt generation | ✅ | ✅ |
# | automatic decomposition of answers into claims | manual | ✅ rule-based (+ optional: LLM) |
# | marking sentences that weren't decomposed | ❌ | ✅ |
# | verifying individual claims | ✅ | ✅ |
# | checking mutual contradictions between claims | ❌ | ✅ (chapter 32's `judge_set`) |
# | checking citation fit | ❌ | ✅ |
# | revision requests | ✅ | ✅ |
# | re-verifying the revised answer | ❌ | ✅ |
# | quantitative evaluation of the judge | ❌ | ✅ (gold-labeled collection) |

# %%
from pathlib import Path
import sys, re, os, json
sys.path.insert(0, str(Path("..").resolve() / "lib"))
import ontoverify as ov
from ontoverify import Claim, judge, judge_set, ICON
from rdflib.namespace import RDF, RDFS

DATA = Path("../data")
kb = ov.load_kb(DATA)
EX = ov.EX

# %% [markdown]
# ## 1. GraphRAG context: numbered evidence
#
# Pull the facts around the entity in the question (rv1) out of the knowledge graph, **turn them into sentences and number them.**
# Each sentence keeps the **triple (in claim form)** it was made from, so later we can check mechanically whether "the cited evidence supports the claim".
# Facts obtained by inference are marked [inferred] (chapter 30, section 2).

# %%
question = "What should we watch out for when dismantling the reactor pressure vessel rv1, and which devices can we use?"
facts = ov.graph_context(kb, "rv1")           # [(sentence, Claim, inferred?)]
for i, (text, claim, inferred) in enumerate(facts, 1):
    print(f"{i:2d}. {text}{' [inferred]' if inferred else ''}")

def fact_no(s, p, o):
    """The number of a given fact (used to build the example answers)."""
    for i, (_, c, _) in enumerate(facts, 1):
        if c.s == s and c.p == p and str(c.o) == str(o):
            return i
    raise KeyError((s, p, o))

rag_prompt = f"""Answer using only the [Knowledge graph facts] below as evidence.
- End each sentence with the numbers of its supporting facts in parentheses, e.g. (3, 5)
- Don't write anything not in the facts; if needed, write "not confirmed".

[Knowledge graph facts]
{chr(10).join(f"{i}. {t}{' [inferred]' if inf else ''}" for i, (t, _, inf) in enumerate(facts, 1))}

[Question] {question}"""

# %% [markdown]
# ## 2. LLM answer (example draft)
#
# An example of what an LLM might plausibly answer to the prompt above. Five realistic problems are mixed in.
# 1. A concept not in our vocabulary ("controlled-area item")
# 2. A true fact with **the wrong evidence cited** ("carried out by the remote cutting robot" — the cited fact doesn't contain that)
# 3. An unsupported claim added without a citation ("wire saw B as well")
# 4. A number copied wrongly (dose rate 12 mSv/h)
# 5. An evaluative sentence that can't be turned into triples ("very careful planning is needed")

# %%
n_room, n_cont = fact_no("rv1", "locatedIn", "room_RV"), fact_no("rv1", "locatedIn", "containment")
n_dose, n_tgt = fact_no("rv1", "doseRate", 120.0), fact_no("op3", "targets", "rv1")
n_rem = fact_no("op3", "type", "RemoteCuttingRequired")
n_sawA, n_torch = fact_no("saw_A", "canCut", "rv1"), fact_no("torch1", "canCut", "rv1")

draft_answer = f"""rv1 is in the reactor room and inside the containment building ({n_room}, {n_cont}).
So rv1 is a controlled-area item.
The surface dose rate of rv1 is about 12 mSv/h ({n_dose}).
op3 is an operation that requires remote cutting ({n_rem}). op3 was carried out by the remote cutting robot ({n_tgt}).
rv1 can be cut with wire saw A and plasma torch 1 ({n_sawA}, {n_torch}).
It can also be cut with wire saw B.
Very careful planning is needed before dismantling."""
print(draft_answer)

# %% [markdown]
# ## 3. Decomposing the answer into atomic claims
#
# For each sentence, (1) strip the citation numbers, (2) find the entities in it with a lexicon (chapter 31, section 3), and (3) fill claim templates according to **relation cues**.
# When a sentence's subject is a pronoun or left out ("It can also be cut …"), it **inherits the topic entity of the previous sentence**.
#
# This decomposer is rule-based, so its limits are obvious. That's why its most important feature is **marking the sentences it couldn't decompose instead of hiding them**.
# The most dangerous thing is an unverified sentence slipping through as if it had been verified.

# %%
# (1) lexicon: rdfs:label + aliases (lowercased)
lexicon = {str(l).lower(): ov.local(s) for s, l in kb.kg.subject_objects(RDFS.label)
           if str(s).startswith(str(EX)) and ov.local(s) in kb.individuals}
lexicon.update({"rv1": "rv1", "pressure vessel": "rv1", "reactor room": "room_RV", "containment building": "containment",
                "containment": "containment", "wire saw a": "saw_A", "wire saw b": "saw_B", "plasma torch 1": "torch1",
                "remote cutting robot": "robot1", "op3": "op3", "op1": "op1", "op2": "op2"})
CONCEPT_LEXICON = {"controlled-area item": "ControlledAreaItem"}     # concept expression → class name (possibly not in the ontology)

def kind(ind):
    types = {ov.local(t) for t in kb.kg.objects(EX[ind], RDF.type)}
    for k in ["Component", "CuttingDevice", "CuttingOperation", "FacilityZone", "Robot", "Person"]:
        if k in types: return k
    return None

def find_entities(sentence):
    found, used = [], [False] * len(sentence)
    for expr in sorted(lexicon, key=len, reverse=True):
        for m in re.finditer(r"\b" + re.escape(expr) + r"\b", sentence):
            if not any(used[m.start():m.end()]):
                found.append((m.start(), lexicon[expr]))
                for i in range(m.start(), m.end()): used[i] = True
    return [e for _, e in sorted(found)]

def decompose(answer):
    """answer → [(sentence, [Claim], citation numbers, status)]  status: 'decomposed' / 'abstention' / 'not decomposable'"""
    sentences = [s.strip() for s in re.split(r"(?<=[.])\s+|\n", answer) if s.strip()]
    out, topic = [], None
    for sent in sentences:
        cites = [int(x) for grp in re.findall(r"\(([\d,\s]+)\)", sent) for x in grp.split(",") if x.strip()]
        body = re.sub(r"\(([\d,\s]+)\)", "", sent).lower()
        if re.search(r"\bnot confirmed\b|\bunconfirmed\b", body):
            out.append((sent, [], cites, "abstention")); continue
        ents = find_entities(body)
        comps = [e for e in ents if kind(e) == "Component"] or ([topic] if topic else [])
        zones = [e for e in ents if kind(e) == "FacilityZone"]
        devs = [e for e in ents if kind(e) == "CuttingDevice"]
        ops = [e for e in ents if kind(e) == "CuttingOperation"]
        agents = [e for e in ents if kind(e) in ("Robot", "Person")]
        claims = []
        if comps and zones and re.search(r"\b(?:is|are) (?:located )?in\b|\binside\b", body):
            claims += [Claim(comps[0], "locatedIn", z) for z in zones]
        for expr, cls in CONCEPT_LEXICON.items():
            if expr in body and comps:
                claims.append(Claim(comps[0], "type", cls))
        m = re.search(r"dose rate\b.*?\b(?:is|was)\s+(?:about\s+|approximately\s+)?([\d.]+)\s*(msv/h|μsv/h|usv/h|sv/h)", body)
        if m and comps:
            unit = {"msv/h": "mSv/h", "μsv/h": "μSv/h", "usv/h": "uSv/h", "sv/h": "Sv/h"}[m.group(2)]
            claims.append(Claim(comps[0], "doseRate", f"{m.group(1)} {unit}"))
        if re.search(r"requires? remote (?:cutting|work)", body) and ops:
            claims += [Claim(o, "type", "RemoteCuttingRequired") for o in ops]
        if re.search(r"\bcan (?:also )?be cut\b|\bcan cut\b", body) and comps and devs:
            claims += [Claim(d, "canCut", comps[0]) for d in devs]
        if re.search(r"\bcarried out\b|\bperformed\b", body) and ops and agents:
            claims += [Claim(ops[0], "hasAgent", a) for a in agents]
        if comps and comps[0] != topic:
            topic = comps[0]
        out.append((sent, claims, cites, "decomposed" if claims else "not decomposable"))
    return out

decomposed = decompose(draft_answer)
for sent, claims, cites, status in decomposed:
    print(f"[{status}] {sent}")
    for c in claims: print(f"      → {c}   cited {cites or 'none'}")

# %% [markdown]
# A few points:
# - "It can also be cut with wire saw B" names no component, but it inherited the previous sentence's topic (rv1) and was decomposed into `(saw_B, canCut, rv1)`.
# - "op3 is an operation that requires remote cutting (…). op3 was carried out by the remote cutting robot (…)" has two sentences on one line, so they were split and then decomposed.
# - "Very careful planning is needed before dismantling" is **not decomposable**. It's an evaluative recommendation that can't be put into triples of our vocabulary. It must be marked as shown to the user **without having been verified**.
#
# Real systems often hand decomposition to an LLM too (applying chapter 31's schema-guided prompt to answer sentences). Here's the optional cell for that.

# %%
if os.environ.get("ANTHROPIC_API_KEY"):
    try:
        import anthropic
        prompt = ("Decompose each sentence of the answer below into [subject, predicate, object] triples. Put sentences that can't be mapped in 'unmapped'. "
                  f"Predicates: only {sorted(kb.obj_props | kb.data_props)} or type.\nJSON: {{\"triples\": [...], \"unmapped\": [...]}}\n\n{draft_answer}")
        msg = anthropic.Anthropic().messages.create(model=os.environ.get("LLM_MODEL", "claude-sonnet-5-5"),
                                                    max_tokens=1500, messages=[{"role": "user", "content": prompt}])
        print("LLM decomposition:", msg.content[0].text[:800])
    except Exception as e:
        print("LLM call failed — using rule-based decomposition:", e)
else:
    print("No API key, so only rule-based decomposition is used.")

# %% [markdown]
# ## 4. Checking citation fit
#
# An LLM attaching evidence numbers doesn't mean the evidence supports the claim. There are three things to check.
# - **Citation OK**: one of the cited facts is the same as the claim (numbers within tolerance).
# - **Citation mismatch**: there's a citation, but the cited facts don't contain the claim. Even if the claim is true, **the evidence marked is wrong**.
# - **No citation**.
#
# This check is separate from the verdict (true/false). It catches cases of "saying the right thing on the wrong grounds". In research and audit documents, that's an error too.

# %%
def cited_support(claim, cites):
    if not cites:
        return "no citation"
    bad = [n for n in cites if not (1 <= n <= len(facts))]
    if bad:
        return f"nonexistent fact numbers {bad}"
    for n in cites:
        f = facts[n - 1][1]
        if f.s == claim.s and f.p == claim.p:
            if str(f.o) == str(claim.o):
                return "citation OK"
            if claim.p in kb.data_props:
                try:
                    a, b = ov.parse_quantity(claim.p, claim.o), ov.parse_quantity(claim.p, f.o)
                    if abs(a - b) <= ov.TOLERANCE.get(claim.p, 0) * max(abs(b), 1e-9):
                        return "citation OK"
                    return f"citation mismatch (fact {n} has value {b:g})"
                except ValueError:
                    pass
    return "citation mismatch (the cited facts don't contain this claim)"

# %% [markdown]
# ## 5. Verifying the whole answer
#
# Bundle decomposition → claim-set judgment (chapter 32's `judge_set`) → citation check → marking undecomposable sentences into one function.

# %%
def verify_answer(answer, show=True):
    parts = decompose(answer)
    all_claims, cite_of = [], {}
    for sent, claims, cites, status in parts:
        for c in claims:
            all_claims.append(c); cite_of[c] = cites
    results, conflicts = judge_set(all_claims, kb) if all_claims else ([], [])
    report = []
    for r in results:
        c = r["claim"]
        report.append(dict(claim=c, verdict=r["verdict"], action=r["action"], reason=r["reason"],
                           citation=cited_support(c, cite_of.get(c, [])), conflicts=r["conflicts_with"]))
    unverified = [sent for sent, claims, _, status in parts if status == "not decomposable"]
    abstained = [sent for sent, claims, _, status in parts if status == "abstention"]
    if show:
        for x in report:
            print(f"{ICON[x['verdict']]} {x['verdict']:13s} {str(x['claim']):38s} | {x['citation']}")
            if x["verdict"] != ov.ENTAILED: print(f"      reason: {x['reason']}")
        for conf in conflicts:
            print(f"   ⇄ set conflict ({conf['kind']}): {', '.join(map(str, conf['claims']))}")
        for s in unverified: print(f"⬜ unverifiable sentence: {s}")
        for s in abstained:  print(f"◻ abstention (allowed): {s}")
    return report, conflicts, unverified

report, conflicts, unverified = verify_answer(draft_answer)

# %% [markdown]
# To sum up:
# - **✅ Entailed + citation OK**: the locations, remote work required, can be cut with saw A and the torch.
# - **✅ Entailed + citation mismatch**: "op3 was carried out by the remote cutting robot" — true (entailed by the knowledge graph as a whole), but the cited evidence (op3's target) doesn't contain it. The LLM added a fact that wasn't in the (1-hop) context and stuck an arbitrary number on it.
# - **❌ Contradicted + citation mismatch**: dose rate 12 mSv/h — it cited the right fact (120) but copied the value wrongly. That's why a citation is no reason to relax.
# - **⚠️ Unknown vocab**: "controlled-area item" — a concept not in our ontology. It doesn't mean false; it means **we have no way to verify it**.
# - **❔ Unknown + no citation**: wire saw B.
# - **⬜ Unverifiable sentence**: one evaluative sentence was left unverified.

# %% [markdown]
# ## 6. Revision requests and re-verification
#
# Build a **revision request** to send the verification results back to the LLM, and **re-verify** the revised answer. Only when this loop closes can you say "it was verified".

# %%
def revision_request(report, unverified):
    lines = []
    for x in report:
        c, v = x["claim"], x["verdict"]
        if v == ov.CONTRADICTED:
            lines.append(f"- {c}: contradicts the records ({x['reason']}). Fix or delete it.")
        elif v == ov.VIOLATION:
            lines.append(f"- {c}: violates a business constraint ({x['reason']}). Check the evidence.")
        elif v == ov.UNKNOWN:
            lines.append(f"- {c}: not confirmed by the given facts. Delete it or mark it 'not confirmed'.")
        elif v == ov.UNKNOWN_VOCAB:
            lines.append(f"- {c}: an undefined concept ({x['reason']}). Rephrase using the facts' wording or delete it.")
        if x["citation"].startswith("citation mismatch") and v != ov.CONTRADICTED:
            lines.append(f"- {c}: the cited evidence doesn't contain this. Cite the right number, or delete it if it isn't in the facts.")
    for s in unverified:
        lines.append(f"- \"{s}\": can't be verified against the facts. If it has no basis, say it's a general recommendation.")
    return "Revise the answer to address the following.\n" + "\n".join(lines) if lines else "Nothing to revise"

print(revision_request(report, unverified))

# %%
# an answer revised per the request (example) — in practice the LLM regenerates it
revised_answer = f"""rv1 is in the reactor room and inside the containment building ({n_room}, {n_cont}).
The surface dose rate of rv1 is 120 mSv/h ({n_dose}).
op3 is an operation that requires remote cutting ({n_rem}). Who carried out op3 is not confirmed by the given facts.
rv1 can be cut with wire saw A and plasma torch 1 ({n_sawA}, {n_torch}).
Whether wire saw B is suitable is not confirmed."""
print(revised_answer, "\n")
report2, conflicts2, unverified2 = verify_answer(revised_answer)
ok = all(x["verdict"] == ov.ENTAILED and x["citation"] == "citation OK" for x in report2) and not conflicts2 and not unverified2
print("\nre-verification:", "✔ every claim is entailed and properly cited" if ok else "✘ problems remain")

# %% [markdown]
# In the revised answer every claim is entailed and properly cited. The "not confirmed" sentences were allowed as **abstentions**.
# The loop, in summary:
#
# ```
#  question → [KG context + numbers] → LLM answer → [claim decomposition] → [set judgment + citation check + marking unverifiable sentences]
#        ↑                                                         │
#        └──────────── revision request ←──── problems ────────────┘
#                                      no problems → to the user (with the reasons for each verdict)
# ```

# %% [markdown]
# ## 7. Quantitative evaluation of the judge
#
# So far a few examples showed it "works well". To use it in research or practice, it must be evaluated quantitatively with **a gold-labeled test collection**.
# Below are 26 claims about this repo's knowledge base, each given its correct verdict by a person. Hard cases are included on purpose (unrecorded zones, unit conversion, tolerance boundaries, pairs that can't be true together).

# %%
GOLD = [
    # (claim, gold verdict)
    (("rv1", "locatedIn", "room_RV"), ov.ENTAILED),
    (("rv1", "locatedIn", "containment"), ov.ENTAILED),          # inferred
    (("rv1", "locatedIn", "site1"), ov.ENTAILED),                # inferred (two chain steps)
    (("pipe7", "locatedIn", "containment"), ov.VIOLATION),       # in the auxiliary building — not contained in the hierarchy
    (("rv1", "locatedIn", "NEW_annex"), ov.UNKNOWN),             # unrecorded zone
    (("saw_A", "type", "DiamondWireSaw"), ov.ENTAILED),          # defined class
    (("saw_B", "type", "DiamondWireSaw"), ov.UNKNOWN),           # no bead information
    (("saw_B", "type", "PlasmaTorch"), ov.CONTRADICTED),         # disjoint
    (("op1", "type", "RemoteCuttingRequired"), ov.ENTAILED),     # rule layer
    (("op2", "type", "RemoteCuttingRequired"), ov.UNKNOWN),      # the rule not deriving it ≠ it isn't
    (("wp1", "type", "WasteObject"), ov.ENTAILED),
    (("rv1", "type", "CuttingOperation"), ov.CONTRADICTED),      # category mistake
    (("op1", "usesDevice", "torch1"), ov.CONTRADICTED),          # functional + differentFrom
    (("saw_B", "canCut", "sg1"), ov.ENTAILED),
    (("saw_B", "canCut", "bioshield"), ov.UNKNOWN),
    (("torch1", "hasCut", "sg1"), ov.ENTAILED),                  # property chain
    (("rv1", "doseRate", "120"), ov.ENTAILED),
    (("rv1", "doseRate", "0.12 Sv/h"), ov.ENTAILED),             # unit conversion
    (("rv1", "doseRate", "130 mSv/h"), ov.ENTAILED),             # inside the tolerance (10%) boundary
    (("rv1", "doseRate", "140 mSv/h"), ov.CONTRADICTED),         # outside tolerance
    (("sg1", "massKg", "500"), ov.UNKNOWN),                      # no mass recorded
    (("wp3", "massKg", "1.5 t"), ov.ENTAILED),
    (("saw_A", "type", "LaserCutter"), ov.UNKNOWN_VOCAB),
    (("rv1", "weldedTo", "sg1"), ov.UNKNOWN_VOCAB),
    (("rv1", "doseRate", "very high"), ov.INVALID),
    (("rv1", "madeOf", 3.14), ov.INVALID),
]
JOINT_GOLD = [   # pairs that are each 'Unknown' alone but can't be true together
    [("NEW_op7", "usesDevice", "saw_A"), ("NEW_op7", "usesDevice", "saw_B")],
    [("NEW_item", "type", "Pipe"), ("NEW_item", "type", "ConcreteStructure")],
]

pred = []
for t, gold in GOLD:
    v, why = judge(t, kb)
    pred.append(v)
    if v != gold:
        print(f"✘ mismatch {t}: gold {gold}, judged {v} — {why}")
labels = [ov.ENTAILED, ov.CONTRADICTED, ov.VIOLATION, ov.UNKNOWN, ov.UNKNOWN_VOCAB, ov.INVALID]
golds = [g for _, g in GOLD]
acc = sum(p == g for p, g in zip(pred, golds)) / len(GOLD)
print(f"accuracy: {acc:.0%} ({sum(p == g for p, g in zip(pred, golds))}/{len(GOLD)})")

# %% [markdown]
# ### Confusion matrix and metrics
#
# Accuracy alone isn't enough. Two kinds of error in particular must be looked at separately.
# - **False-contradiction rate**: the share of claims whose gold verdict isn't "Contradicted" but were judged "Contradicted". This error makes correct claims get rejected, breaking the open-world assumption (exactly the flaw in chapter 32, section 2).
# - **Precision and recall of abstention**: how accurately "Unknown" is given. The ability to say you don't know what you don't know.

# %%
def confusion(golds, preds, labels):
    m = {g: {p: 0 for p in labels} for g in labels}
    for g, p in zip(golds, preds): m[g][p] += 1
    return m

m = confusion(golds, pred, labels)
short = {ov.ENTAILED: "Ent", ov.CONTRADICTED: "Con", ov.VIOLATION: "Vio", ov.UNKNOWN: "Unk",
         ov.UNKNOWN_VOCAB: "Voc", ov.INVALID: "Inv"}
print("gold\\pred " + " ".join(f"{short[l]:>4s}" for l in labels))
for g in labels:
    print(f"{short[g]:9s} " + " ".join(f"{m[g][p]:4d}" for p in labels))

def prf(label):
    tp = m[label][label]
    fp = sum(m[g][label] for g in labels if g != label)
    fn = sum(m[label][p] for p in labels if p != label)
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else float("nan")
    return prec, rec, f1

print()
for l in labels:
    p_, r_, f_ = prf(l)
    print(f"{l:13s} precision {p_:.2f}  recall {r_:.2f}  F1 {f_:.2f}")
non_contra = [i for i, g in enumerate(golds) if g != ov.CONTRADICTED]
false_contra = sum(pred[i] == ov.CONTRADICTED for i in non_contra) / len(non_contra)
print(f"\nfalse-contradiction rate: {false_contra:.0%}")

# %% [markdown]
# ### Evaluating set-level conflict detection

# %%
detected = 0
for group in JOINT_GOLD:
    individually = [judge(t, kb)[0] for t in group]
    _, confs = judge_set([Claim(*t) for t in group], kb)
    hit = any(set(map(str, conf["claims"])) == {str(Claim(*t)) for t in group} for conf in confs)
    detected += hit
    print(f"{[str(Claim(*t)) for t in group]}\n   individual verdicts {individually} → set conflict detected: {'✔' if hit else '✘'}")
print(f"set conflict detection rate: {detected}/{len(JOINT_GOLD)}")

# %% [markdown]
# ### How to read this evaluation
#
# - This test collection was **made by the person who built the judge**. A high score means "it works as intended", not that it will perform the same on real LLM output.
# - A real evaluation needs an **independent test collection** labeled by people who didn't build the judge, and answers produced by a real LLM.
# - The performance of the **decomposition step** (recall: did it pull out every claim in the answer?) must be measured separately too. Even with perfect verdicts, claims missed in decomposition go unverified. Below we measure it briefly on this chapter's example answer.

# %%
GOLD_DRAFT_CLAIMS = {   # the 'claims to verify' a person pulled out of the draft answer (excluding the evaluative sentence)
    ("rv1", "locatedIn", "room_RV"), ("rv1", "locatedIn", "containment"), ("rv1", "type", "ControlledAreaItem"),
    ("rv1", "doseRate", "12 mSv/h"), ("op3", "type", "RemoteCuttingRequired"), ("op3", "hasAgent", "robot1"),
    ("saw_A", "canCut", "rv1"), ("torch1", "canCut", "rv1"), ("saw_B", "canCut", "rv1"),
}
got = {(c.s, c.p, str(c.o)) for _, cs, _, _ in decompose(draft_answer) for c in cs}
tp = len(got & GOLD_DRAFT_CLAIMS)
print(f"decomposition recall {tp}/{len(GOLD_DRAFT_CLAIMS)} = {tp/len(GOLD_DRAFT_CLAIMS):.0%},  precision {tp}/{len(got)} = {tp/len(got):.0%}")
print("missed claims:", GOLD_DRAFT_CLAIMS - got or "none", "/ wrongly extracted claims:", got - GOLD_DRAFT_CLAIMS or "none")

# %% [markdown]
# The rule-based decomposer catches everything in this example, but only because the rules were written to fit the example. On real answers with varied wording, recall would drop sharply. See for yourself in exercise 33-2.

# %% [markdown]
# ## 8. Extending this into research: experimental design
#
# To take this repo's judge to the research question "does it reduce LLM hallucination?", you need comparative experiments. Here is one possible design.
#
# | Group | Setup | What it tests |
# |---|---|---|
# | A | LLM alone | baseline |
# | B | LLM + document retrieval (vector RAG) | effect of ordinary RAG |
# | C | LLM + GraphRAG (section 1 of this chapter) | effect of graph context |
# | D | C + OWL verdicts (entailed/contradicted/unknown) | effect of logical judgment |
# | E | D + SHACL and business constraints (violations kept separate) | effect of closed-world norms |
# | F | E + claim-set consistency + citation checks + regeneration loop | effect of this chapter's whole loop |
#
# **Metrics**
# - Hallucination detection: precision, recall and F1 on wrong claims labeled by people
# - **False-contradiction rate**: the share of correct claims rejected (how much the open world is violated)
# - **Abstention accuracy**: was "Unknown" given to claims that really can't be confirmed?
# - Claim decomposition recall, citation fit rate
# - Factual accuracy of the final answer (human evaluation)
# - Processing cost: reasoning time, number of LLM calls
#
# **Confounders to watch**: the knowledge graph's coverage (the share of out-of-vocabulary questions), the amount of negative knowledge (disjointness, functionality), who wrote the test questions.
# The effect of D–F in particular depends heavily on **how much negative knowledge the ontology contains**. Without negative knowledge, most claims fall into "Unknown" (chapter 14).

# %% [markdown]
# ## 9. Closing: once more, "what is there?"
#
# Back to chapter 01's question.
#
# An LLM is a machine that **says what there is** in the world. Its words carry hidden ontological commitments (chapter 08), never stated.
# An ontology is a document that **states openly what our system assumes there is** (chapter 02), and that's why an LLM's words can be checked against those assumptions.
#
# The verdicts in this chapter and chapter 32 correspond to epistemological distinctions.
#
# | Verdict | Epistemic status | Chapter |
# |---|---|---|
# | Entailed | entailment (⊨) | 12 |
# | Contradicted | refutation (unsatisfiable) | 12, 16 |
# | Violation | breach under a stated norm or assumption | 14, 26 |
# | Unknown | ignorance (open world) | 14 |
# | Unknown vocab | outside the conceptual scheme | 02 |
# | Citation mismatch | may be true, but the justification is wrong | (knowledge = justified true belief?) |
#
# The last row is a bonus. "Saying the right thing on the wrong grounds" is the case, when philosophy defines knowledge as "justified true belief", where the **justification** is missing.
# Ontology-based verification goes beyond simple fact checking in that it can deal not only with true and false but with **the structure of the evidence**.
#
# This repo doesn't try to draw Aristotle-to-OWL as one inevitable line of development. It tries to show what design tools old philosophical distinctions become when **reread in the language of modern knowledge representation**.
# That those distinctions can be used all the way to filtering what generative models say and asking them for their grounds: that's this repo's conclusion.

# %% [markdown]
# ## Key points
#
# 1. Build GraphRAG context as **numbered facts + their triples**. Only then can citations be checked mechanically.
# 2. **Decompose answers into atomic claims**, and **mark sentences that couldn't be decomposed as unverified**.
# 3. **Citation fit** is separate from true/false. It catches saying the right thing on the wrong grounds, and citing the evidence but copying the value wrong.
# 4. Judge an answer's claims **as a set** (chapter 32). After a revision request, **always re-verify** to close the loop.
# 5. Evaluate the judge quantitatively with a **gold-labeled collection**. Look separately at the **false-contradiction rate** and **abstention accuracy**. Don't inflate scores on your own test collection into real-world performance.
#
# ## Questions to think about
#
# 1. How should "unverifiable sentences" (evaluations, recommendations) be shown on the user's screen? Which is safer, removing them or marking them?
# 2. Should a claim with a citation mismatch, but entailed by the knowledge graph as a whole, be accepted or rejected? Widening the context (2 hops) reduces this problem, but what increases instead?
#
# ## Exercises
#
# **Exercise 33-1.** Add 10 more claims to `GOLD` (especially cases where the judge seems **likely to be wrong**). If mismatches appear, write down how you decide whether to fix the judge or the gold label.
#
# **Exercise 33-2.** Write three answers saying the same thing in different words (e.g. "rv1 sits within the reactor room", "located inside the reactor room is rv1") and measure how much `decompose`'s recall drops. Improve the rules, or compare using the LLM decomposition cell.
#
# **Exercise 33-3.** Change `graph_context` to 2 hops and measure how the context size and the number of citation mismatches change for the same question.

# %%
# Space for exercises 33-1 to 33-3
