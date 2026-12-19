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
# # 32. Verifying LLM claims with an ontology — entailment, contradiction, constraint violation, unknown
#
# **Learning goals**
# - Distinguish **six verdicts** on LLM claims (Entailed / Contradicted / Violation / Unknown / Unknown vocab / Invalid) and explain the epistemic status of each.
# - Explain, through the open-world assumption (chapter 14), why **logical contradictions** must be kept apart from **constraint violations that rely on a closed-world assumption**.
# - Judge **numeric claims** with unit conversion and tolerances.
# - See that a **set of claims** can be inconsistent even when each claim is consistent on its own, and find a **minimal conflict set**.
# - Record verdicts in the knowledge graph together with their provenance.
#
# > This chapter's judgment logic lives in the `lib/ontoverify.py` module. Chapter 33 uses the same module.
# > The notebook explains it by showing the key parts of each function.
#
# ---
#
# ## Introduction
#
# Among the claims the LLM extracted from the report in chapter 31, some were plausible but wrong. This chapter judges them.
#
# The previous version (v2) of the judge had three flaws. This chapter is the fixed version.
# 1. It judged location claims about unrecorded zones as **"contradicted"** → a violation of the open-world assumption
# 2. It checked claims **only one at a time**, missing pairs of claims that can't be true together
# 3. It judged **numeric (datatype property)** claims as "unknown vocabulary"
#
# Fixing the flaws is itself a review of chapter 14 (open world), chapter 12 (satisfiability) and chapters 10 and 24 (identity and functionality).

# %%
from pathlib import Path
import sys, json, inspect
sys.path.insert(0, str(Path("..").resolve() / "lib"))
import ontoverify as ov
from ontoverify import Claim, judge, judge_set, print_results, ICON

DATA = Path("../data")
for f in ["28_decom_tbox.ttl", "29_decom_abox.ttl", "29_decom_full_inferred.ttl", "31_extracted.json"]:
    assert (DATA / f).exists(), f"Run the chapter 28–31 notebooks first ({f} missing)."
kb = ov.load_kb(DATA)
print(f"{len(kb.classes)} classes / {len(kb.obj_props)} object properties / {len(kb.data_props)} datatype properties "
      f"(functional: {sorted(kb.functional)}) / {len(kb.individuals)} individuals")

# %% [markdown]
# ## 1. Six verdicts
#
# | Verdict | Condition | Epistemic status | Handling |
# |---|---|---|---|
# | **Entailed** | the knowledge base entails it (K ⊨ c) | entailed (ch. 12) | accept |
# | **Contradicted** | K ∪ {c} is unsatisfiable | refuted (ch. 12, 16) | reject |
# | **Violation** | not a logical contradiction, but breaks an **explicitly stated closed-world assumption** | breach of a business norm (ch. 26) | human review |
# | **Unknown** | none of the above | unknown (ch. 14 OWA) | hold |
# | **Unknown vocab** | a class or property not in the ontology | outside the conceptual scheme (ch. 02) | vocabulary review |
# | **Invalid** | the claim itself is malformed | — | reject |
#
# The most important distinction is **contradiction versus constraint violation**.
# - A **contradiction** is **proved** impossible from the knowledge base's axioms alone. No interpretation (model) can make them true together.
# - A **violation** is a problem only under the **extra assumption** that "the records are complete". If that assumption is wrong (the records are incomplete), the claim might be true.
#
# Mix them up and the judge reports what it assumed as if it had proved it. Philosophically, it's **the error of mistaking ignorance for refutation**.

# %% [markdown]
# ## 2. Fixing flaw 1: unrecorded zones
#
# The case pointed out in the review: the claim "rv1 is in NEW_zone" comes in, about a new zone not in the knowledge graph.
# The old judge said "rv1's recorded location (the reactor room) is not part of NEW_zone → contradiction".
#
# But NEW_zone might be **a larger zone containing the reactor room** (e.g. "the whole unit 1 reactor building").
# Concluding it can't be so merely because such a relation **wasn't recorded** is the closed-world assumption.
#
# The fixed judge handles location constraints like this.

# %%
print(inspect.getsource(ov._constraint_check))
print("assumption:", ov.CWA_ASSUMPTIONS["zone_hierarchy"])

# %%
for c in [Claim("rv1", "locatedIn", "NEW_zone"),        # unrecorded zone
          Claim("rv1", "locatedIn", "containment"),     # entailed by inference
          Claim("sg1", "locatedIn", "aux_bldg")]:       # recorded zone — not in the hierarchy
    v, why = judge(c, kb)
    print(f"{ICON[v]} {v:13s} {str(c):34s} {why}")

# %% [markdown]
# - **NEW_zone** → **Unknown.** It might be a containing zone, so no judgment can be made.
# - **containment** → **Entailed.** reactor room ⊂ containment is recorded, so the property chain entails it.
# - **aux_bldg** → **Violation.** The auxiliary building and the steam generator room are both recorded zones, with no containment between them in the hierarchy. But this is **not a logical contradiction** either. From OWL's point of view, there's merely no record that "the auxiliary building contains the steam generator room"; nothing says it's impossible. So the reason states **under which assumption it's a violation**.
#
# This distinction is exactly chapter 26's distinction between OWL (claims about the world) and SHACL (norms for records).

# %% [markdown]
# ## 3. Fixing flaw 3: numeric claims
#
# Numbers are the core of engineering data: dose rates, masses, cutting depths, working hours. The old judge knew only object properties as vocabulary, so it judged numeric claims as "unknown vocabulary".
#
# Judging numeric claims needs three things.
# 1. **Unit conversion**: "120000 μSv/h" and "120 mSv/h" are the same value.
# 2. **Tolerance**: should a measured 120 and a claimed 118 count as the same? That's not logic but **a measurement and business decision**.
# 3. **Functionality**: a component has one dose rate (at one time). That's why chapter 28's TBox declares `doseRate`, `massKg` and `serialNumber` as **functional properties**. If they weren't functional, a different value wouldn't be a contradiction (there could be several values).

# %%
print("units:", ov.UNITS)
print("tolerances:", ov.TOLERANCE)

# %%
numeric_tests = [
    Claim("rv1", "doseRate", "120.0"),           # matches the record
    Claim("rv1", "doseRate", "120000 μSv/h"),    # matches after unit conversion
    Claim("rv1", "doseRate", "115 mSv/h"),       # within tolerance (10%)
    Claim("rv1", "doseRate", "95 mSv/h"),        # outside tolerance + functional → contradiction
    Claim("pipe7", "massKg", "80 kg"),           # no record → unknown
    Claim("wp4", "massKg", "3 t"),               # 300 kg vs 3000 kg → contradiction
    Claim("rv1", "doseRate", "high"),            # not a number → invalid
    Claim("rv1", "doseRate", "120 kg"),          # wrong unit → invalid
    Claim("saw_A", "serialNumber", "DWS-2021-0007"),
    Claim("saw_A", "serialNumber", "DWS-2021-0070"),   # a different value of a functional string property
]
for c in numeric_tests:
    v, why = judge(c, kb)
    print(f"{ICON[v]} {v:13s} {str(c):38s} {why}")

# %% [markdown]
# **"pipe7's mass is 80 kg"** is "Unknown". pipe7's mass just wasn't recorded; that doesn't mean it has no mass (chapter 14). The old judge would have dropped this into "unknown vocabulary".
#
# The 10% and 5% tolerances are **teaching assumptions**. In reality they must be set per property, according to instrument uncertainty, rounding practice and regulatory reporting standards. And that decision must be **exposed in a table** like this, not buried deep in code, so it can be reviewed.

# %% [markdown]
# ## 4. Fixing flaw 2: consistency of claim sets
#
# The counterexample built in the review:
# - ("NEW_op", "usesDevice", "saw_A")
# - ("NEW_op", "usesDevice", "torch1")
#
# Each is fine on its own. NEW_op is a new operation not in the records, so whichever device it's said to use is "Unknown".
# But accept them **together**, and since usesDevice is functional and saw_A ≠ torch1, it's a contradiction.

# %%
pair = [Claim("NEW_op", "usesDevice", "saw_A"), Claim("NEW_op", "usesDevice", "torch1")]
print("[one at a time]")
for c in pair:
    v, why = judge(c, kb)
    print(f"  {ICON[v]} {v} {c}")
print("\n[together]")
print("  logical errors:", ov.logical_errors(kb, pair)[:1])

# %% [markdown]
# This follows directly from chapter 12's definitions.
#
# $$\forall i,\ \mathrm{Consistent}(K \cup \{c_i\}) \;\not\Rightarrow\; \mathrm{Consistent}(K \cup \{c_1, \ldots, c_n\})$$
#
# Being satisfiable one at a time only means "for each, there is a model making it true", not "there is **one** model making them all true at once".
# So the claims from one LLM answer must be checked **as a set** too.
#
# Once you've found an inconsistent set, it's only useful if you can say which claims conflict. Find a **minimal unsatisfiable subset (MUS)**.
# The method is a simple **deletion** procedure: remove claims one at a time; if the set is still inconsistent without one, that claim isn't a cause of the conflict, so drop it. What's left at the end is a minimal conflict set.

# %%
print(inspect.getsource(ov._minimal_conflict))

# %% [markdown]
# `judge_set` works in this order: individual verdicts → search for logical conflicts (find one MUS, remove the most weakly supported claim, repeat) → search for numeric conflicts (different values outside tolerance for the same target and the same functional property).
# Among claims caught in a conflict, "Entailed" ones are still accepted (the other side is more likely wrong), while "Unknown" and "Violation" ones are switched to **hold**. They can't be true together, and the knowledge base alone can't decide which is right.

# %%
results, conflicts = judge_set(pair + [Claim("op3", "targets", "rv1"),
                                       Claim("rv1", "doseRate", "120"), Claim("rv1", "doseRate", "80 mSv/h")], kb)
print_results(results, conflicts)

# %% [markdown]
# ## 5. Judging chapter 31's extraction results
#
# Now judge, as a set, all the claims the LLM pulled out of the report in chapter 31.

# %%
raw = json.loads((DATA / "31_extracted.json").read_text(encoding="utf-8"))
claims, rejected = ov.parse_claims(raw)
print(f"{len(claims)} claims, {len(rejected)} rejected for format\n")
results, conflicts = judge_set(claims, kb)
print_results(results, conflicts)

# %% [markdown]
# ### Reading the verdicts — which axiom made which verdict possible
#
# **❌ Contradicted (logically proved)**
# - `bioshield type CuttingOperation` → a component is a BFO **object**, an operation is a **process**, and the two are disjoint (chapter 17). The upper ontology caught the **category mistake** (Ryle) the LLM made by taking the **metonymy** "dismantling the shield was … an operation" literally.
# - `op2 usesDevice saw_B` → op2 already used torch1, usesDevice is **functional**, and saw_B ≠ torch1 is **stated explicitly** (chapter 24). Without differentFrom, the reasoner would have concluded "saw_B = torch1" (chapter 14's UNA).
# - `rv1 doseRate 95 mSv/h`, `wp4 massKg 3 t` → outside tolerance of the recorded values (120, 300 kg), and the properties are **functional**. "3 t" especially is an error common in engineering documents: one unit off and the value is ten times wrong.
#
# **🟧 Violation (a problem only under a closed-world assumption)**
# - `sg1 locatedIn aux_bldg` → a violation only if the zone hierarchy is assumed to be completely recorded. This corrects what the previous version judged a "contradiction".
#
# **❔ Unknown**
# - `torch1 canCut bioshield` → there's just no record that a plasma torch suits concrete; nothing says it's impossible either. The original sentence was speculation too ("appears to").
#
# **⚠️ Unknown vocab**
# - `saw_A type LaserCutter` → a category outside our conceptual scheme.

# %%
from collections import Counter
cnt = Counter(r["verdict"] for r in results)
print("verdict summary:", dict(cnt))
print("action summary:", dict(Counter(r["action"] for r in results)))

# %% [markdown]
# ## 6. Recording verdicts and provenance
#
# Depending on the verdict, put claims into **different named graphs** (chapter 19, section 6), and record every verdict with its reason.
# Rejected claims don't go into the graph, but **their verdict records stay.** You must be able to audit "which claims from this report were rejected, and why".

# %%
from rdflib import Dataset, URIRef, Literal
from rdflib.namespace import XSD
EX = ov.EX
ds = Dataset(); ds.bind("ex", EX)
g_accept  = ds.graph(URIRef("http://example.org/graph/llm_accepted"))
g_pending = ds.graph(URIRef("http://example.org/graph/llm_pending"))
g_audit   = ds.graph(URIRef("http://example.org/graph/verification_audit"))
src = EX["report_2026_12_11"]

def as_triple(c):
    if c.p in kb.data_props:
        return (EX[c.s], EX[c.p], Literal(str(c.o)))
    return ov.to_rdf(c)

for i, r in enumerate(results):
    c = r["claim"]; node = EX[f"claim_{i}"]
    g_audit.add((node, EX.extractedFrom, src))
    g_audit.add((node, EX.claimText, Literal(str(c))))
    g_audit.add((node, EX.verdict, Literal(r["verdict"], lang="en")))
    g_audit.add((node, EX.action, Literal(r["action"], lang="en")))
    g_audit.add((node, EX.reason, Literal(r["reason"], lang="en")))
    for partner in r["conflicts_with"]:
        g_audit.add((node, EX.conflictsWith, Literal(partner)))
    if not isinstance(c, Claim): continue
    if r["action"].startswith("accept"):
        g_accept.add(as_triple(c))
    elif r["action"].startswith("hold"):
        g_pending.add(as_triple(c))

for g_, name in [(g_accept, "accepted"), (g_pending, "on hold")]:
    print(f"[{name}] {len(g_)} triples")
    for s, p, o in g_: print("    ", ov.local(s), ov.local(p), ov.local(o))
print(f"[audit log] {len(results)} claims")
ds.serialize(DATA / "32_verification.trig", format="trig")
print("saved:", DATA / "32_verification.trig")

# %% [markdown]
# ## 7. Why "Unknown" must not be treated as "false"
#
# There's a temptation to make the judge simple: "true if it's in the knowledge graph, false if not."
# That smuggles in the closed-world assumption (chapter 14) and causes these problems.
#
# 1. Knowledge graphs are always incomplete. Even when an LLM finds a **new true fact** in a document, it gets thrown away as false.
# 2. If you accept only what's already in the knowledge graph, there's no reason to use an LLM.
# 3. Conversely, accepting unsupported claims as true pollutes the graph.
#
# So handling splits three ways: **contradicted → reject, entailed → accept, unknown → hold** (human check or another source). For a violation, a person decides whether the assumption fits the situation.

# %% [markdown]
# ## 8. Limits of this judge
#
# Even after the fixes, some limits remain. Here they are, honestly.
# - **Incompleteness of OWL-RL**: the contradiction check uses owlrl (RL rules). It can miss contradictions involving axioms outside RL (those needing case splits) (chapter 24, section 6). Important verdicts should be cross-checked with a DL reasoner (chapter 29, section 2).
# - **One MUS at a time**: the deletion method finds one MUS; it doesn't enumerate every possible conflict set. With many claims, more efficient algorithms (QuickXplain etc.) are needed.
# - **Tolerances are business decisions.** They're assumptions written in a table, not something the judge decided.
# - **Time**: dose rates change over time. "Two values measured at different times" may not be a contradiction. If modeled with the time-indexing pattern (chapter 27), judgments must consider the time too.
# - **Accuracy of claim extraction**: the verdicts rest on chapter 31's extraction being right. The extraction step's recall and precision are evaluated together in chapter 33.

# %% [markdown]
# ## Key points
#
# 1. Six verdicts: **Entailed (entailment) / Contradicted (refutation) / Violation (breach of a closed-world assumption) / Unknown / Unknown vocab / Invalid.**
# 2. **Don't mix contradictions with violations.** Judging what wasn't recorded as impossible mistakes ignorance for refutation. For violations, state the assumption in a sentence.
# 3. Judge numeric claims with **unit conversion + tolerance + functionality**. Tolerances are business decisions made visible.
# 4. **Individual consistency doesn't guarantee set consistency.** Check claim sets together and find a **minimal conflict set** by deletion.
# 5. Keep accepted, on-hold and audit records in named graphs **with provenance**.
#
# ## Questions to think about
#
# 1. If the judge says "Contradicted" but the knowledge graph's record is actually what's wrong, how could the system notice and fix it?
# 2. Which deserves a stronger warning to users, a violation or an unknown? Think about it from the point of view of safety on a decommissioning site.
#
# ## Exercises
#
# **Exercise 32-1.** Write how the TBox, UNITS and TOLERANCE would each need to change to add cutting depth (`cutDepthMm`, 2% tolerance), then actually add it and judge some claims.
#
# **Exercise 32-2.** Build an example of three intertwined claims where **no two conflict, but all three can't be true together**, and check whether `judge_set` finds it. (Hint: three disjoint classes and one individual.)
#
# **Exercise 32-3.** Propose a design that extends the `doseRate` judgment to consider measurement time. How should a claim without a time be judged?

# %%
# Space for exercises 32-1 to 32-3
