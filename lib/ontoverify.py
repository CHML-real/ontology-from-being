"""
ontoverify — 온톨로지 기반 주장 검증기 (ontology-from-being 32~33장)

LLM 등이 만든 (주어, 술어, 목적어) 주장을 지식 베이스에 비추어 판정한다.

판정 (인식론적 지위)
  지지됨      ENTAILED       지식 베이스가 함축한다 (K ⊨ c)
  모순        CONTRADICTED   지식 베이스와 함께 만족 불가능하다 (K ∪ {c} 비일관)
  제약 위반   VIOLATION      논리적 모순은 아니지만, 명시한 닫힌 세계 가정(업무 제약)을 어긴다
  근거 없음   UNKNOWN        위 어느 것도 아니다 — 열린 세계에서 '모름'
  미지의 어휘 UNKNOWN_VOCAB  온톨로지에 없는 클래스·속성
  형식 오류   INVALID        주장 자체가 잘못된 형식

설계 원칙
  1. '모순'은 오직 논리적 비일관(또는 함수적 속성 + 허용 오차 밖의 값)일 때만 낸다.
  2. 닫힌 세계 가정에 기대는 판정은 '제약 위반'으로 따로 표시하고, 그 가정을 문장으로 밝힌다.
  3. 개별 주장이 모두 일관적이어도 주장 집합은 비일관일 수 있다. 집합 수준에서 최소 충돌 집합을 찾는다.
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

ENTAILED, CONTRADICTED, VIOLATION = "지지됨", "모순", "제약 위반"
UNKNOWN, UNKNOWN_VOCAB, INVALID = "근거 없음", "미지의 어휘", "형식 오류"
ICON = {ENTAILED: "✅", CONTRADICTED: "❌", VIOLATION: "🟧", UNKNOWN: "❔", UNKNOWN_VOCAB: "⚠️", INVALID: "⛔"}
ACTION = {ENTAILED: "채택", CONTRADICTED: "거부", VIOLATION: "검토(업무 제약)", UNKNOWN: "보류",
          UNKNOWN_VOCAB: "어휘 검토", INVALID: "거부(형식)"}


def local(x) -> str:
    return str(x).split("#")[-1].split("/")[-1]


# ---------------------------------------------------------------------------
# 1. 지식 베이스
# ---------------------------------------------------------------------------
@dataclass
class KB:
    tbox: Graph
    abox: Graph
    kg: Graph                      # 추론 + 규칙이 적용된 전체 그래프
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
    # 검증 전용 지식: 이름이 다른 구역은 서로 다른 구역이다 (UNA를 구역에 한해 명시)
    kb.validation_axioms = (
        "@prefix ex: <http://example.org/decom#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        + "\n".join(f"ex:{a} owl:differentFrom ex:{b} ." for a, b in combinations(sorted(kb.zones), 2)))
    return kb


# ---------------------------------------------------------------------------
# 2. 입력 검증 (형식 오류를 후속 단계로 넘기지 않는다)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Claim:
    s: str
    p: str
    o: object          # 개체 ID(str) 또는 값(str/int/float)

    def __str__(self):
        return f"({self.s}, {self.p}, {self.o})"


def parse_claims(raw) -> tuple[list[Claim], list[tuple[object, str]]]:
    """임의의 LLM 출력(리스트/딕셔너리)을 받아 (유효한 주장, 거부된 항목과 이유)로 나눈다."""
    items = raw.get("triples", raw) if isinstance(raw, dict) else raw
    valid, rejected = [], []
    if not isinstance(items, (list, tuple)):
        return [], [(raw, "트리플 목록이 아님")]
    for t in items:
        if not isinstance(t, (list, tuple)):
            rejected.append((t, "트리플이 리스트가 아님")); continue
        if len(t) != 3:
            rejected.append((t, f"칸 수가 3이 아님 ({len(t)}칸)")); continue
        s, p, o = t
        if not isinstance(s, str) or not s.strip():
            rejected.append((t, "주어가 비어 있거나 문자열이 아님")); continue
        if not isinstance(p, str) or not p.strip():
            rejected.append((t, "술어가 비어 있거나 문자열이 아님")); continue
        if not isinstance(o, (str, int, float)) or (isinstance(o, str) and not o.strip()):
            rejected.append((t, "목적어가 비어 있거나 지원하지 않는 형식")); continue
        valid.append(Claim(s.strip(), p.strip(), o.strip() if isinstance(o, str) else o))
    return valid, rejected


# ---------------------------------------------------------------------------
# 3. 수치: 단위와 허용 오차
# ---------------------------------------------------------------------------
UNITS = {   # 속성별 기준 단위로의 환산 계수
    "doseRate": {"msv/h": 1.0, "μsv/h": 1e-3, "usv/h": 1e-3, "sv/h": 1e3, "": 1.0},
    "massKg":   {"kg": 1.0, "t": 1e3, "톤": 1e3, "g": 1e-3, "": 1.0},
}
TOLERANCE = {"doseRate": 0.10, "massKg": 0.05}   # 상대 허용 오차 (측정·반올림 오차를 고려한 업무 결정)


def parse_quantity(prop: str, value) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    m = re.fullmatch(r"\s*([-+]?\d+(?:\.\d+)?)\s*([^\d\s]*)\s*", str(value))
    if not m:
        raise ValueError(f"수치로 읽을 수 없음: {value!r}")
    num, unit = float(m.group(1)), m.group(2).lower()
    table = UNITS.get(prop, {"": 1.0})
    if unit not in table:
        raise ValueError(f"'{prop}'에 쓸 수 없는 단위: {unit!r} (허용: {[u for u in table if u]})")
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
            return INVALID, f"음수 값 {val}"
        if not recorded:
            return UNKNOWN, f"{c.s}의 {c.p} 기록이 없음 (열린 세계: 값이 없는 게 아니라 모름)"
        tol = TOLERANCE.get(c.p, 0.0)
        for r in recorded:
            rv = float(r)
            if abs(val - rv) <= tol * max(abs(rv), 1e-9):
                return ENTAILED, f"기록값 {rv}와 허용 오차 {tol:.0%} 안에서 일치 (주장 {val:g})"
        rv = float(recorded[0])
        if c.p in kb.functional:
            return CONTRADICTED, (f"기록값 {rv}, 주장 {val:g} — 허용 오차 {tol:.0%} 밖. "
                                  f"{c.p}는 함수적 속성이라 두 값이 함께 참일 수 없음")
        return UNKNOWN, f"기록값 {rv}와 다르지만 {c.p}는 값이 여럿일 수 있음"
    # 문자열 값
    if not recorded:
        return UNKNOWN, f"{c.s}의 {c.p} 기록이 없음"
    if any(str(r) == str(c.o) for r in recorded):
        return ENTAILED, "기록값과 일치"
    if c.p in kb.functional:
        return CONTRADICTED, f"기록값 {str(recorded[0])!r}와 다름 — {c.p}는 함수적 속성"
    return UNKNOWN, "기록값과 다르지만 값이 여럿일 수 있음"


# ---------------------------------------------------------------------------
# 4. 논리 검사
# ---------------------------------------------------------------------------
def to_rdf(c: Claim):
    return (EX[c.s], RDF.type, EX[str(c.o)]) if c.p == "type" else (EX[c.s], EX[c.p], EX[str(c.o)])


def logical_errors(kb: KB, claims) -> list[str]:
    """K ∪ claims 가 OWL-RL 규칙으로 비일관인지. 비일관이면 오류 메시지 목록."""
    g = Graph() + kb.tbox + kb.abox
    g.parse(data=kb.validation_axioms, format="turtle")
    for c in claims:
        g.add(to_rdf(c))
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return [str(e).replace(str(EX), "ex:").replace("http://purl.obolibrary.org/obo/", "bfo:")
            for e in g.objects(None, ERR)]


# 닫힌 세계 가정에 기대는 업무 제약 — 가정을 문장으로 밝힌다
CWA_ASSUMPTIONS = {
    "zone_hierarchy": "구역 계층(partOf)이 완전히 기록되어 있고, 구성품의 직접 위치는 하나라고 가정함 (닫힌 세계)",
}


def _constraint_check(c: Claim, kb: KB):
    if c.p == "locatedIn" and (EX[c.s], RDF.type, EX.Component) in kb.kg:
        target = str(c.o)
        if target not in kb.zones:
            return UNKNOWN, (f"'{target}'는 기록되지 않은 구역 — {c.s}가 있는 구역을 포함하는 상위 구역일 수 있으므로 "
                             f"판단 불가 (열린 세계)")
        direct = {local(z) for z in kb.abox.objects(EX[c.s], EX.locatedIn)}
        reachable = {local(z) for z in kb.kg.objects(EX[c.s], EX.locatedIn)}
        if direct and target not in reachable:
            return VIOLATION, (f"{c.s}의 기록된 위치 {sorted(direct)}는 {target}의 부분으로 기록되어 있지 않음. "
                               f"가정: {CWA_ASSUMPTIONS['zone_hierarchy']}")
    return None


def judge(c: Claim, kb: KB):
    """주장 하나를 판정한다. (판정, 근거) 를 돌려준다."""
    if not isinstance(c, Claim):
        ok, bad = parse_claims([c])
        if bad:
            return INVALID, bad[0][1]
        c = ok[0]
    # (1) 어휘
    if c.p == "type":
        if str(c.o) not in kb.classes:
            return UNKNOWN_VOCAB, f"'{c.o}'는 온톨로지에 없는 클래스"
    elif c.p not in kb.obj_props and c.p not in kb.data_props:
        return UNKNOWN_VOCAB, f"'{c.p}'는 온톨로지에 없는 속성"
    # (2) 데이터 속성 (수치·문자열)
    if c.p in kb.data_props:
        return _judge_data(c, kb)
    if not isinstance(c.o, str):
        return INVALID, f"객체 속성 '{c.p}'의 목적어는 개체 ID여야 함 (받은 값: {c.o!r})"
    # (3) 함축
    t = to_rdf(c)
    if t in kb.kg:
        return ENTAILED, "명시된 사실" if t in kb.abox else "추론으로 도출된 사실"
    # (4) 논리적 모순
    errs = logical_errors(kb, [c])
    if errs:
        return CONTRADICTED, errs[0][:160]
    # (5) 업무 제약 (닫힌 세계 가정)
    r = _constraint_check(c, kb)
    if r:
        return r
    # (6) 나머지
    return UNKNOWN, "모순도 함축도 아님 — 열린 세계에서 '모름'"


# ---------------------------------------------------------------------------
# 5. 주장 집합 수준의 일관성
# ---------------------------------------------------------------------------
def _minimal_conflict(kb: KB, claims: list[Claim]) -> list[Claim]:
    """비일관인 주장 집합에서 최소 비일관 부분집합(MUS) 하나를 삭제법으로 찾는다."""
    core = list(claims)
    for c in list(core):
        trial = [x for x in core if x != c]
        if trial and logical_errors(kb, trial):
            core = trial
    return core


def judge_set(claims, kb: KB):
    """
    주장 집합 전체를 판정한다.
    반환: (개별 결과 목록, 충돌 집합 목록)
      개별 결과: dict(claim, verdict, reason, conflicts_with=[...], action)
      충돌 집합: dict(kind, claims, reason)
    """
    valid, rejected = parse_claims([[c.s, c.p, c.o] if isinstance(c, Claim) else c for c in claims])
    results = [dict(claim=r, verdict=INVALID, reason=why, conflicts_with=[], action=ACTION[INVALID])
               for r, why in rejected]
    for c in valid:
        v, why = judge(c, kb)
        results.append(dict(claim=c, verdict=v, reason=why, conflicts_with=[], action=ACTION[v]))

    conflicts = []
    # (a) 논리적 충돌: 개별로는 모순이 아닌 객체 주장들을 함께 넣어 본다
    pool = [r["claim"] for r in results
            if isinstance(r["claim"], Claim) and r["verdict"] in (ENTAILED, UNKNOWN, VIOLATION)
            and r["claim"].p not in kb.data_props]
    remaining = list(pool)
    while remaining and logical_errors(kb, remaining):
        core = _minimal_conflict(kb, remaining)
        conflicts.append(dict(kind="논리", claims=core, reason=logical_errors(kb, core)[0][:160]))
        # 근거가 가장 약한 주장(근거 없음 → 제약 위반 → 지지됨 순)을 빼고 남은 충돌을 계속 찾는다
        order = {UNKNOWN: 0, VIOLATION: 1, ENTAILED: 2}
        verdict_of = {r["claim"]: r["verdict"] for r in results if isinstance(r["claim"], Claim)}
        drop = min(core, key=lambda c: order[verdict_of[c]])
        remaining = [c for c in remaining if c != drop]
    # (b) 수치 충돌: 같은 대상·같은 함수적 속성에 허용 오차 밖의 서로 다른 값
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
                    conflicts.append(dict(kind="값", claims=[a, b], reason=f"{p}는 함수적인데 값이 다름"))
                continue
            tol = TOLERANCE.get(p, 0.0)
            if abs(va - vb) > tol * max(abs(va), abs(vb), 1e-9):
                conflicts.append(dict(kind="값", claims=[a, b],
                                      reason=f"{s}의 {p}: {va:g} vs {vb:g} — 함수적 속성, 허용 오차 {tol:.0%} 밖"))
    # 충돌에 걸린 주장 표시. 충돌 안에서 '지지됨'이 아닌 주장은 채택하지 않는다.
    for conf in conflicts:
        for r in results:
            if r["claim"] in conf["claims"]:
                r["conflicts_with"] += [str(x) for x in conf["claims"] if x != r["claim"]]
                if r["verdict"] == ENTAILED:
                    r["action"] = "채택 (충돌 상대가 틀렸을 가능성 높음)"
                elif r["verdict"] in (UNKNOWN, VIOLATION):
                    r["action"] = "보류 (다른 주장과 함께 참일 수 없음)"
    return results, conflicts


def print_results(results, conflicts=None):
    for r in results:
        v = r["verdict"]
        flag = f"  ⇄ 충돌: {', '.join(r['conflicts_with'])}" if r["conflicts_with"] else ""
        print(f"{ICON[v]} {v:6s} {str(r['claim']):44s} → {r['action']}")
        print(f"      근거: {r['reason']}{flag}")
    if conflicts:
        print("\n[주장 집합 수준의 충돌]")
        for conf in conflicts:
            print(f"  ({conf['kind']}) {{{', '.join(map(str, conf['claims']))}}} — {conf['reason']}")


# ---------------------------------------------------------------------------
# 6. GraphRAG 맥락 (33장)
# ---------------------------------------------------------------------------
VERBALIZE = {
    "locatedIn": "{s}은(는) {o}에 있다", "madeOf": "{s}은(는) {o}(으)로 만들어졌다",
    "usesDevice": "{s}은(는) 장치로 {o}을(를) 썼다", "targets": "{s}의 절단 대상은 {o}이다",
    "canCut": "{s}은(는) {o}을(를) 자를 수 있다", "hasAgent": "{s}의 행위자는 {o}이다",
    "produced": "{s}은(는) {o}을(를) 산출했다", "partOf": "{s}은(는) {o}의 부분이다",
    "doseRate": "{s}의 표면 선량률은 {o} mSv/h이다", "type:RemoteCuttingRequired": "{s}은(는) 원격 절단이 필요한 작업이다",
}


def graph_context(kb: KB, entity: str, hops: int = 1):
    """entity 주변 사실을 (번호 없는 문장, 트리플, 추론 여부) 목록으로 돌려준다."""
    kg = kb.kg
    lab = lambda n: f"{local(n)}({kg.value(n, RDFS.label)})" if kg.value(n, RDFS.label) else local(n)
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
        # 맥락에 들어간 작업의 '원격 필요' 분류도 함께 싣는다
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
