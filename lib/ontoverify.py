"""
ontoverify — an ontology-based claim verifier (ontology-from-being, chapters 31–33)

Judges (subject, predicate, object) claims produced by an LLM (or anything else)
against a knowledge base.

Verdicts (epistemic status)
  Entailed       ENTAILED       the knowledge base entails the claim (K ⊨ c)
  Contradicted   CONTRADICTED   the claim is unsatisfiable together with the KB (K ∪ {c} inconsistent)
  Violation      VIOLATION      not a logical contradiction, but breaks an explicitly stated
                                closed-world assumption (a business constraint)
  Unknown        UNKNOWN        none of the above — "don't know" under the open world
  Unknown vocab  UNKNOWN_VOCAB  class or property not in the ontology
  Invalid        INVALID        the claim itself is malformed

Design principles
  1. "Contradicted" is issued only for logical inconsistency (or a functional property
     with a value outside tolerance).
  2. Verdicts that rely on a closed-world assumption are reported separately as
     "Violation", and the assumption is stated in words.
  3. Every claim can be consistent on its own while the set is inconsistent.
     We search for minimal conflicting subsets at the set level.
     ∀i Consistent(K ∪ {c_i})  ⇏  Consistent(K ∪ {c_1, …, c_n})
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import combinations
from pathlib import Path

import owlrl
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

EX = Namespace("http://example.org/decom#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")

ENTAILED, CONTRADICTED, VIOLATION = "Entailed", "Contradicted", "Violation"
UNKNOWN, UNKNOWN_VOCAB, INVALID = "Unknown", "Unknown vocab", "Invalid"
ICON = {ENTAILED: "✅", CONTRADICTED: "❌", VIOLATION: "🟧", UNKNOWN: "❔", UNKNOWN_VOCAB: "⚠️", INVALID: "⛔"}
ACTION = {ENTAILED: "accept", CONTRADICTED: "reject", VIOLATION: "review (business constraint)",
          UNKNOWN: "hold", UNKNOWN_VOCAB: "review vocabulary", INVALID: "reject (format)"}


def local(x) -> str:
    return str(x).split("#")[-1].split("/")[-1]


# ---------------------------------------------------------------------------
# 1. Knowledge base
# ---------------------------------------------------------------------------
@dataclass
class KB:
    tbox: Graph
    abox: Graph
    kg: Graph                      # full graph with reasoning + rules applied
    classes: set = field(default_factory=set)
    obj_props: set = field(default_factory=set)
    data_props: set = field(default_factory=set)
    functional: set = field(default_factory=set)
    individuals: set = field(default_factory=set)
    zones: set = field(default_factory=set)
    validation_axioms: str = ""


def load_kb(data_dir: Path) -> KB:
    data_dir = Path(data_dir)
    tbox = Graph().parse(data_dir / "28_decom_tbox.ttl")
    abox = Graph().parse(data_dir / "29_decom_abox.ttl")
    kg = Graph().parse(data_dir / "29_decom_full_inferred.ttl")
    kb = KB(tbox, abox, kg)
    kb.classes = {local(c) for c in tbox.subjects(RDF.type, OWL.Class) if str(c).startswith(str(EX))}
    kb.obj_props = {local(p) for p in tbox.subjects(RDF.type, OWL.ObjectProperty)}
    kb.data_props = {local(p) for p in tbox.subjects(RDF.type, OWL.DatatypeProperty)}
    kb.functional = {local(p) for p in tbox.subjects(RDF.type, OWL.FunctionalProperty)}
    kb.individuals = {local(s) for s in kg.subjects(RDF.type, None)
                      if isinstance(s, URIRef) and str(s).startswith(str(EX))
                      and (s, RDF.type, OWL.Class) not in kg}
    kb.zones = {local(z) for z in kg.subjects(RDF.type, EX.FacilityZone)}
    # Validation-only knowledge: zones with different names are different zones (UNA, stated for zones only)
    kb.validation_axioms = (
        "@prefix ex: <http://example.org/decom#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        + "\n".join(f"ex:{a} owl:differentFrom ex:{b} ." for a, b in combinations(sorted(kb.zones), 2)))
    return kb


# ---------------------------------------------------------------------------
# 2. Input validation (malformed input never reaches later stages)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Claim:
    s: str
    p: str
    o: object          # individual ID (str) or value (str/int/float)

    def __str__(self):
        return f"({self.s}, {self.p}, {self.o})"


def parse_claims(raw) -> tuple[list[Claim], list[tuple[object, str]]]:
    """Split arbitrary LLM output (list/dict) into (valid claims, rejected items with reasons)."""
    items = raw.get("triples", raw) if isinstance(raw, dict) else raw
    valid, rejected = [], []
    if not isinstance(items, (list, tuple)):
        return [], [(raw, "not a list of triples")]
    for t in items:
        if not isinstance(t, (list, tuple)):
            rejected.append((t, "triple is not a list")); continue
        if len(t) != 3:
            rejected.append((t, f"expected 3 slots, got {len(t)}")); continue
        s, p, o = t
        if not isinstance(s, str) or not s.strip():
            rejected.append((t, "subject is empty or not a string")); continue
        if not isinstance(p, str) or not p.strip():
            rejected.append((t, "predicate is empty or not a string")); continue
        if not isinstance(o, (str, int, float)) or (isinstance(o, str) and not o.strip()):
            rejected.append((t, "object is empty or of an unsupported type")); continue
        valid.append(Claim(s.strip(), p.strip(), o.strip() if isinstance(o, str) else o))
    return valid, rejected


# ---------------------------------------------------------------------------
# 3. Numbers: units and tolerance
# ---------------------------------------------------------------------------
UNITS = {   # conversion factor to each property's base unit
    "doseRate": {"msv/h": 1.0, "μsv/h": 1e-3, "usv/h": 1e-3, "sv/h": 1e3, "": 1.0},
    "massKg":   {"kg": 1.0, "t": 1e3, "ton": 1e3, "tonne": 1e3, "g": 1e-3, "": 1.0},
}
TOLERANCE = {"doseRate": 0.10, "massKg": 0.05}   # relative tolerance (a business decision covering measurement/rounding error)


def parse_quantity(prop: str, value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    m = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*([^\d\s]*)\s*", str(value))
    if not m:
        raise ValueError(f"cannot read as a number: {value!r}")
    num, unit = float(m.group(1)), m.group(2).lower()
    table = UNITS.get(prop, {"": 1.0})
    if unit not in table:
        raise ValueError(f"unit not allowed for '{prop}': {unit!r} (allowed: {[u for u in table if u]})")
    return num * table[unit]


def _judge_data(c: Claim, kb: KB):
    recorded = list(kb.kg.objects(EX[c.s], EX[c.p]))
    rng = kb.tbox.value(EX[c.p], RDFS.range)
    numeric = rng in (XSD.decimal, XSD.integer, XSD.double, XSD.float)
    if numeric:
        try:
            val = parse_quantity(c.p, c.o)
        except ValueError as e:
            return INVALID, str(e)
        if val < 0:
            return INVALID, f"negative value {val}"
        if not recorded:
            return UNKNOWN, f"no {c.p} recorded for {c.s} (open world: not 'no value', just unknown)"
        tol = TOLERANCE.get(c.p, 0.0)
        for r in recorded:
            rv = float(r)
            if abs(val - rv) <= tol * max(abs(rv), 1e-9):
                return ENTAILED, f"matches recorded value {rv} within {tol:.0%} tolerance (claimed {val:g})"
        rv = float(recorded[0])
        if c.p in kb.functional:
            return CONTRADICTED, (f"recorded {rv}, claimed {val:g} — outside {tol:.0%} tolerance. "
                                  f"{c.p} is functional, so both values cannot be true")
        return UNKNOWN, f"differs from recorded {rv}, but {c.p} may have several values"
    # string values
    if not recorded:
        return UNKNOWN, f"no {c.p} recorded for {c.s}"
    if any(str(r) == str(c.o) for r in recorded):
        return ENTAILED, "matches recorded value"
    if c.p in kb.functional:
        return CONTRADICTED, f"differs from recorded {str(recorded[0])!r} — {c.p} is functional"
    return UNKNOWN, "differs from recorded value, but there may be several values"


# ---------------------------------------------------------------------------
# 4. Logical checks
# ---------------------------------------------------------------------------
def to_rdf(c: Claim):
    return (EX[c.s], RDF.type, EX[str(c.o)]) if c.p == "type" else (EX[c.s], EX[c.p], EX[str(c.o)])


def logical_errors(kb: KB, claims) -> list[str]:
    """Is K ∪ claims inconsistent under the OWL-RL rules? Returns the error messages if so."""
    g = Graph() + kb.tbox + kb.abox
    g.parse(data=kb.validation_axioms, format="turtle")
    for c in claims:
        g.add(to_rdf(c))
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return [str(e).replace(str(EX), "ex:").replace("http://purl.obolibrary.org/obo/", "bfo:")
            for e in g.objects(None, ERR)]


# Business constraints that rely on a closed-world assumption — the assumption is stated in words
CWA_ASSUMPTIONS = {
    "zone_hierarchy": "assumes the zone hierarchy (partOf) is completely recorded and each component "
                      "has one direct location (closed world)",
}


def _constraint_check(c: Claim, kb: KB):
    if c.p == "locatedIn" and (EX[c.s], RDF.type, EX.Component) in kb.kg:
        target = str(c.o)
        if target not in kb.zones:
            return UNKNOWN, (f"'{target}' is an unrecorded zone — it could be a larger zone containing "
                             f"{c.s}'s zone, so no judgment is possible (open world)")
        direct = {local(z) for z in kb.abox.objects(EX[c.s], EX.locatedIn)}
        reachable = {local(z) for z in kb.kg.objects(EX[c.s], EX.locatedIn)}
        if direct and target not in reachable:
            return VIOLATION, (f"{c.s}'s recorded location {sorted(direct)} is not recorded as part of {target}. "
                               f"Assumption: {CWA_ASSUMPTIONS['zone_hierarchy']}")
    return None


def judge(c: Claim, kb: KB):
    """Judge a single claim. Returns (verdict, reason)."""
    if not isinstance(c, Claim):
        ok, bad = parse_claims([c])
        if bad:
            return INVALID, bad[0][1]
        c = ok[0]
    # (1) vocabulary
    if c.p == "type":
        if str(c.o) not in kb.classes:
            return UNKNOWN_VOCAB, f"'{c.o}' is not a class in the ontology"
    elif c.p not in kb.obj_props and c.p not in kb.data_props:
        return UNKNOWN_VOCAB, f"'{c.p}' is not a property in the ontology"
    # (2) data properties (numbers, strings)
    if c.p in kb.data_props:
        return _judge_data(c, kb)
    if not isinstance(c.o, str):
        return INVALID, f"the object of object property '{c.p}' must be an individual ID (got {c.o!r})"
    # (3) entailment
    t = to_rdf(c)
    if t in kb.kg:
        return ENTAILED, "stated fact" if t in kb.abox else "inferred fact"
    # (4) logical contradiction
    errs = logical_errors(kb, [c])
    if errs:
        return CONTRADICTED, errs[0][:160]
    # (5) business constraints (closed-world assumptions)
    r = _constraint_check(c, kb)
    if r:
        return r
    # (6) everything else
    return UNKNOWN, "neither contradicted nor entailed — 'unknown' under the open world"


# ---------------------------------------------------------------------------
# 5. Consistency at the level of claim sets
# ---------------------------------------------------------------------------
def _minimal_conflict(kb: KB, claims: list[Claim]) -> list[Claim]:
    """Find one minimal unsatisfiable subset (MUS) of an inconsistent claim set by deletion."""
    core = list(claims)
    for c in list(core):
        trial = [x for x in core if x != c]
        if trial and logical_errors(kb, trial):
            core = trial
    return core


def judge_set(claims, kb: KB):
    """
    Judge a whole set of claims.
    Returns: (per-claim results, conflict sets)
      per-claim result: dict(claim, verdict, reason, conflicts_with=[...], action)
      conflict set:     dict(kind, claims, reason)
    """
    valid, rejected = parse_claims([[c.s, c.p, c.o] if isinstance(c, Claim) else c for c in claims])
    results = [dict(claim=r, verdict=INVALID, reason=why, conflicts_with=[], action=ACTION[INVALID])
               for r, why in rejected]
    for c in valid:
        v, why = judge(c, kb)
        results.append(dict(claim=c, verdict=v, reason=why, conflicts_with=[], action=ACTION[v]))

    conflicts = []
    # (a) logical conflicts: put the object claims that are not individually contradicted in together
    pool = [r["claim"] for r in results
            if isinstance(r["claim"], Claim) and r["verdict"] in (ENTAILED, UNKNOWN, VIOLATION)
            and r["claim"].p not in kb.data_props]
    remaining = list(pool)
    while remaining and logical_errors(kb, remaining):
        core = _minimal_conflict(kb, remaining)
        conflicts.append(dict(kind="logical", claims=core, reason=logical_errors(kb, core)[0][:160]))
        # drop the weakest-supported claim (Unknown → Violation → Entailed) and keep looking
        order = {UNKNOWN: 0, VIOLATION: 1, ENTAILED: 2}
        verdict_of = {r["claim"]: r["verdict"] for r in results if isinstance(r["claim"], Claim)}
        drop = min(core, key=lambda c: order[verdict_of[c]])
        remaining = [c for c in remaining if c != drop]
    # (b) value conflicts: same subject, same functional property, different values outside tolerance
    by_key = {}
    for r in results:
        c = r["claim"]
        if isinstance(c, Claim) and c.p in kb.data_props and c.p in kb.functional and r["verdict"] != INVALID:
            by_key.setdefault((c.s, c.p), []).append(c)
    for (s, p), cs in by_key.items():
        for a, b in combinations(cs, 2):
            try:
                va, vb = parse_quantity(p, a.o), parse_quantity(p, b.o)
            except ValueError:
                if str(a.o) != str(b.o):
                    conflicts.append(dict(kind="value", claims=[a, b], reason=f"{p} is functional but the values differ"))
                continue
            tol = TOLERANCE.get(p, 0.0)
            if abs(va - vb) > tol * max(abs(va), abs(vb), 1e-9):
                conflicts.append(dict(kind="value", claims=[a, b],
                                      reason=f"{p} of {s}: {va:g} vs {vb:g} — functional, outside {tol:.0%} tolerance"))
    # Mark claims caught in conflicts. Inside a conflict, claims that are not Entailed are not accepted.
    for conf in conflicts:
        for r in results:
            if r["claim"] in conf["claims"]:
                r["conflicts_with"] += [str(x) for x in conf["claims"] if x != r["claim"]]
                if r["verdict"] == ENTAILED:
                    r["action"] = "accept (the conflicting claim is more likely wrong)"
                elif r["verdict"] in (UNKNOWN, VIOLATION):
                    r["action"] = "hold (cannot be true together with another claim)"
    return results, conflicts


def print_results(results, conflicts=None):
    for r in results:
        v = r["verdict"]
        flag = f"  ⇄ conflicts with: {', '.join(r['conflicts_with'])}" if r["conflicts_with"] else ""
        print(f"{ICON[v]} {v:13s} {str(r['claim']):44s} → {r['action']}")
        print(f"      reason: {r['reason']}{flag}")
    if conflicts:
        print("\n[Conflicts at the claim-set level]")
        for conf in conflicts:
            print(f"  ({conf['kind']}) {{{', '.join(map(str, conf['claims']))}}} — {conf['reason']}")


# ---------------------------------------------------------------------------
# 6. GraphRAG context (chapter 33)
# ---------------------------------------------------------------------------
VERBALIZE = {
    "locatedIn": "{s} is located in {o}", "madeOf": "{s} is made of {o}",
    "usesDevice": "{s} used the device {o}", "targets": "the cutting target of {s} is {o}",
    "canCut": "{s} can cut {o}", "hasAgent": "the agent of {s} is {o}",
    "produced": "{s} produced {o}", "partOf": "{s} is part of {o}",
    "doseRate": "the surface dose rate of {s} is {o} mSv/h",
    "type:RemoteCuttingRequired": "{s} is an operation that requires remote cutting",
}


def graph_context(kb: KB, entity: str, hops: int = 1):
    """Return the facts around `entity` as a list of (unnumbered sentence, claim, inferred?)."""
    kg = kb.kg
    lab = lambda n: f"{local(n)} ({kg.value(n, RDFS.label)})" if kg.value(n, RDFS.label) else local(n)
    seeds, facts = {EX[entity]}, set()
    for _ in range(hops):
        nxt = set()
        for n in seeds:
            for p, o in kg.predicate_objects(n):
                if local(p) in VERBALIZE or (p == RDF.type and f"type:{local(o)}" in VERBALIZE):
                    facts.add((n, p, o)); nxt.add(o)
            for s, p in kg.subject_predicates(n):
                if local(p) in VERBALIZE:
                    facts.add((s, p, n)); nxt.add(s)
        seeds = {x for x in nxt if isinstance(x, URIRef)}
        # also include the 'remote cutting required' classification of operations in the context
        for s, p, o in list(facts):
            for node in (s, o):
                if (node, RDF.type, EX.RemoteCuttingRequired) in kg:
                    facts.add((node, RDF.type, EX.RemoteCuttingRequired))
    out = []
    for s, p, o in sorted(facts):
        key = f"type:{local(o)}" if p == RDF.type else local(p)
        val = str(o) if isinstance(o, Literal) else lab(o)
        text = VERBALIZE[key].format(s=lab(s), o=val)
        claim = Claim(local(s), "type" if p == RDF.type else local(p),
                      float(o) if isinstance(o, Literal) else local(o))
        out.append((text, claim, (s, p, o) not in kb.abox))
    return out
