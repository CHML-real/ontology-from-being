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
# # 33. GraphRAG 검증 루프와 평가 — 생성, 분해, 검증, 수정, 재검증
#
# **학습 목표**
# - 질문 관련 그래프 사실(추론된 것 포함)을 번호 붙은 근거로 LLM에게 주는 **GraphRAG** 맥락을 만든다.
# - LLM 답변을 **원자적 주장으로 자동 분해**하고, 분해되지 않은 문장(검증 불가 문장)을 드러낸다.
# - 각 주장의 **인용 적합성**(인용한 근거가 그 주장을 실제로 뒷받침하는가)을 검사한다.
# - 답변 전체를 **주장 집합**으로 판정하고(32장), 수정 요청을 만들고, **수정된 답변을 다시 검증**하는 고리를 완성한다.
# - 정답 라벨이 붙은 주장 모음으로 판정기를 **정량 평가**하고(혼동 행렬, 정밀도·재현율, 잘못된 모순 판정률), 연구로 확장할 실험 설계를 세운다.
#
# > API 키 없이 전부 실행됩니다. LLM 답변은 예시로 대신합니다. 이 장의 평가는 **판정기 자체의 시험**이지, 실제 LLM의 환각 감소 효과를 측정한 실험이 아닙니다. 그 실험의 설계는 8절에 정리합니다.
#
# ---
#
# ## 들어가며
#
# 32장은 "주어진 주장 목록"을 판정했습니다. 그런데 실제 LLM은 주장 목록이 아니라 **문단**을 씁니다.
# 문단에는 여러 주장이 섞여 있고, 어떤 문장은 근거를 인용하고 어떤 문장은 인용 없이 덧붙여지며, 어떤 문장은 우리 어휘로 옮길 수조차 없습니다.
#
# 리뷰에서 지적된 v2의 빈틈이 바로 이것이었습니다.
#
# | 단계 | v2 | 이 장 |
# |---|---|---|
# | 그래프 맥락 검색 | ✅ | ✅ |
# | 프롬프트 생성 | ✅ | ✅ |
# | 답변의 주장 자동 분해 | 수동 | ✅ 규칙 기반 (+ 선택: LLM) |
# | 분해되지 않은 문장 표시 | ❌ | ✅ |
# | 개별 주장 검증 | ✅ | ✅ |
# | 주장 간 상호 모순 검증 | ❌ | ✅ (32장 `judge_set`) |
# | 인용 근거의 적합성 검사 | ❌ | ✅ |
# | 수정 요청 생성 | ✅ | ✅ |
# | 수정 답변 재검증 | ❌ | ✅ |
# | 판정기 정량 평가 | ❌ | ✅ (정답 라벨 모음) |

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
# ## 1. GraphRAG 맥락: 번호 붙은 근거
#
# 질문에 나오는 개체(rv1) 주변 사실을 지식그래프에서 꺼내 **문장으로 바꾸고 번호를 붙입니다.**
# 각 문장은 그 문장을 만든 **트리플(주장 형태)**을 함께 가지고 있어서, 나중에 "인용한 근거가 주장을 뒷받침하는가"를 기계적으로 확인할 수 있습니다.
# 추론으로 얻은 사실에는 [추론] 표시를 붙입니다(30장 2절).

# %%
question = "원자로 압력용기 rv1을 해체할 때 주의할 점과, 쓸 수 있는 장치는?"
facts = ov.graph_context(kb, "rv1")           # [(문장, Claim, 추론 여부)]
for i, (text, claim, inferred) in enumerate(facts, 1):
    print(f"{i:2d}. {text}{' [추론]' if inferred else ''}")

def fact_no(s, p, o):
    """특정 사실의 번호 (답변 예시를 만들 때 사용)."""
    for i, (_, c, _) in enumerate(facts, 1):
        if c.s == s and c.p == p and str(c.o) == str(o):
            return i
    raise KeyError((s, p, o))

rag_prompt = f"""다음 [지식그래프 사실]만 근거로 답하세요.
- 각 문장 끝에 근거 사실 번호를 괄호로 붙이세요. 예: (3, 5)
- 사실에 없는 내용은 쓰지 말고, 필요하면 "확인되지 않음"이라고 쓰세요.

[지식그래프 사실]
{chr(10).join(f"{i}. {t}{' [추론]' if inf else ''}" for i, (t, _, inf) in enumerate(facts, 1))}

[질문] {question}"""

# %% [markdown]
# ## 2. LLM 답변 (예시 초안)
#
# 위 프롬프트에 대해 LLM이 낼 법한 답변을 예시로 만듭니다. 현실적인 문제 다섯 가지를 섞었습니다.
# 1. 우리 어휘에 없는 개념("출입 통제 구역")
# 2. 맞는 사실이지만 **엉뚱한 근거를 인용**("원격 절단 로봇이 수행" — 인용한 사실은 그 내용을 담고 있지 않음)
# 3. 인용 없이 덧붙인 근거 없는 주장("와이어 톱 B로도")
# 4. 숫자를 틀리게 옮긴 주장(선량률 12 mSv/h)
# 5. 트리플로 옮길 수 없는 평가 문장("매우 신중한 계획이 필요")

# %%
n_room, n_cont = fact_no("rv1", "locatedIn", "room_RV"), fact_no("rv1", "locatedIn", "containment")
n_dose, n_tgt = fact_no("rv1", "doseRate", 120.0), fact_no("op3", "targets", "rv1")
n_rem = fact_no("op3", "type", "RemoteCuttingRequired")
n_sawA, n_torch = fact_no("saw_A", "canCut", "rv1"), fact_no("torch1", "canCut", "rv1")

draft_answer = f"""rv1은 원자로실에 있고 격납건물 안에 있습니다 ({n_room}, {n_cont}).
따라서 rv1은 출입 통제 구역 설비입니다.
rv1의 표면 선량률은 약 12 mSv/h입니다 ({n_dose}).
op3은 원격 절단이 필요한 작업입니다 ({n_rem}). op3은 원격 절단 로봇이 수행했습니다 ({n_tgt}).
rv1은 와이어 톱 A와 플라즈마 토치 1로 자를 수 있습니다 ({n_sawA}, {n_torch}).
와이어 톱 B로도 자를 수 있습니다.
해체 전 매우 신중한 계획이 필요합니다."""
print(draft_answer)

# %% [markdown]
# ## 3. 답변을 원자적 주장으로 분해하기
#
# 문장마다 (1) 인용 번호를 떼어 내고, (2) 등장하는 개체를 어휘 사전으로 찾고(31장 3절), (3) **관계 단서**에 따라 주장 틀을 채웁니다.
# 같은 문장에서 주어가 생략된 경우(한국어에 흔함)를 위해 **직전 문장의 주제 개체**를 이어받습니다.
#
# 이 분해기는 규칙 기반이라 한계가 분명합니다. 그래서 가장 중요한 기능은 **분해하지 못한 문장을 숨기지 않고 표시하는 것**입니다.
# 검증하지 못한 문장이 검증된 것처럼 통과하는 것이 가장 위험하기 때문입니다.

# %%
# (1) 어휘 사전: rdfs:label + 별칭
lexicon = {str(l): ov.local(s) for s, l in kb.kg.subject_objects(RDFS.label)
           if str(s).startswith(str(EX)) and ov.local(s) in kb.individuals}
lexicon.update({"rv1": "rv1", "압력용기": "rv1", "원자로실": "room_RV", "격납건물": "containment",
                "와이어 톱 A": "saw_A", "와이어 톱 B": "saw_B", "플라즈마 토치 1": "torch1",
                "원격 절단 로봇": "robot1", "op3": "op3", "op1": "op1", "op2": "op2"})
CONCEPT_LEXICON = {"출입 통제 구역": "ControlledAreaItem"}     # 개념 표현 → (온톨로지에 없을 수도 있는) 클래스 이름

def kind(ind):
    types = {ov.local(t) for t in kb.kg.objects(EX[ind], RDF.type)}
    for k in ["Component", "CuttingDevice", "CuttingOperation", "FacilityZone", "Robot", "Person"]:
        if k in types: return k
    return None

def find_entities(sentence):
    found, used = [], [False] * len(sentence)
    for expr in sorted(lexicon, key=len, reverse=True):
        for m in re.finditer(re.escape(expr), sentence):
            if not any(used[m.start():m.end()]):
                found.append((m.start(), lexicon[expr]))
                for i in range(m.start(), m.end()): used[i] = True
    return [e for _, e in sorted(found)]

def decompose(answer):
    """답변 → [(문장, [Claim], 인용 번호 목록, 상태)]  상태: '분해됨' / '판단 유보 문장' / '분해 불가'"""
    sentences = [s.strip() for s in re.split(r"(?<=[.。])\s+|\n", answer) if s.strip()]
    out, topic = [], None
    for sent in sentences:
        cites = [int(x) for grp in re.findall(r"\(([\d,\s]+)\)", sent) for x in grp.split(",") if x.strip()]
        body = re.sub(r"\(([\d,\s]+)\)", "", sent)
        if "확인되지 않" in body:
            out.append((sent, [], cites, "판단 유보 문장")); continue
        ents = find_entities(body)
        comps = [e for e in ents if kind(e) == "Component"] or ([topic] if topic else [])
        zones = [e for e in ents if kind(e) == "FacilityZone"]
        devs = [e for e in ents if kind(e) == "CuttingDevice"]
        ops = [e for e in ents if kind(e) == "CuttingOperation"]
        agents = [e for e in ents if kind(e) in ("Robot", "Person")]
        claims = []
        if comps and zones and "있" in body:
            claims += [Claim(comps[0], "locatedIn", z) for z in zones]
        for expr, cls in CONCEPT_LEXICON.items():
            if expr in body and comps:
                claims.append(Claim(comps[0], "type", cls))
        m = re.search(r"선량률[은는이가]?\s*(?:약\s*)?([\d.]+)\s*(mSv/h|μSv/h|uSv/h|Sv/h)", body)
        if m and comps:
            claims.append(Claim(comps[0], "doseRate", f"{m.group(1)} {m.group(2)}"))
        if re.search(r"원격 (절단|작업)이 필요", body) and ops:
            claims += [Claim(o, "type", "RemoteCuttingRequired") for o in ops]
        if "자를 수 있" in body and comps and devs:
            claims += [Claim(d, "canCut", comps[0]) for d in devs]
        if "수행" in body and ops and agents:
            claims += [Claim(ops[0], "hasAgent", a) for a in agents]
        if comps and comps[0] != topic:
            topic = comps[0]
        out.append((sent, claims, cites, "분해됨" if claims else "분해 불가"))
    return out

decomposed = decompose(draft_answer)
for sent, claims, cites, status in decomposed:
    print(f"[{status}] {sent}")
    for c in claims: print(f"      → {c}   인용 {cites or '없음'}")

# %% [markdown]
# 몇 가지를 짚어 봅시다.
# - "와이어 톱 B로도 자를 수 있습니다"에는 구성품이 나오지 않지만, 직전 문장의 주제(rv1)를 이어받아 `(saw_B, canCut, rv1)`로 분해되었습니다.
# - "op3은 원격 절단 로봇이 수행했습니다"는 한 줄에 문장이 두 개 있어 분리한 뒤 분해했습니다.
# - "해체 전 매우 신중한 계획이 필요합니다"는 **분해 불가**입니다. 평가·권고 문장이라 우리 어휘의 트리플로 옮길 수 없습니다. 이 문장은 **검증되지 않은 채로** 사용자에게 보인다는 것을 표시해야 합니다.
#
# 실제 시스템에서는 분해도 LLM에게 맡기는 경우가 많습니다(31장의 스키마 유도 프롬프트를 답변 문장에 적용). 아래는 그 선택 셀입니다.

# %%
if os.environ.get("ANTHROPIC_API_KEY"):
    try:
        import anthropic
        prompt = ("다음 답변의 각 문장을 [주어, 술어, 목적어] 트리플로 분해하세요. 옮길 수 없는 문장은 'unmapped'에 넣으세요. "
                  f"술어는 {sorted(kb.obj_props | kb.data_props)} 또는 type만.\nJSON: {{\"triples\": [...], \"unmapped\": [...]}}\n\n{draft_answer}")
        msg = anthropic.Anthropic().messages.create(model=os.environ.get("LLM_MODEL", "claude-sonnet-5-5"),
                                                    max_tokens=1500, messages=[{"role": "user", "content": prompt}])
        print("LLM 분해 결과:", msg.content[0].text[:800])
    except Exception as e:
        print("LLM 호출 실패 — 규칙 기반 분해를 씁니다:", e)
else:
    print("API 키가 없어 규칙 기반 분해만 사용합니다.")

# %% [markdown]
# ## 4. 인용 적합성 검사
#
# LLM이 근거 번호를 붙였다고 해서 그 근거가 주장을 뒷받침하는 것은 아닙니다. 확인할 것은 세 가지입니다.
# - **인용 적합**: 인용한 사실 중 하나가 그 주장과 같다(수치는 허용 오차 안).
# - **인용 부적합**: 인용은 있지만 인용한 사실들이 그 주장을 담고 있지 않다. 주장이 사실이어도 **근거 표시가 틀린 것**이다.
# - **인용 없음**.
#
# 이 검사는 판정(참/거짓)과 별개입니다. "맞는 말을 틀린 근거로" 하는 경우를 잡기 위한 것입니다. 연구·감사 문서에서는 이것도 오류입니다.

# %%
def cited_support(claim, cites):
    if not cites:
        return "인용 없음"
    bad = [n for n in cites if not (1 <= n <= len(facts))]
    if bad:
        return f"존재하지 않는 근거 번호 {bad}"
    for n in cites:
        f = facts[n - 1][1]
        if f.s == claim.s and f.p == claim.p:
            if str(f.o) == str(claim.o):
                return "인용 적합"
            if claim.p in kb.data_props:
                try:
                    a, b = ov.parse_quantity(claim.p, claim.o), ov.parse_quantity(claim.p, f.o)
                    if abs(a - b) <= ov.TOLERANCE.get(claim.p, 0) * max(abs(b), 1e-9):
                        return "인용 적합"
                    return f"인용 부적합 (근거 {n}의 값은 {b:g})"
                except ValueError:
                    pass
    return "인용 부적합 (인용한 사실에 이 주장이 없음)"

# %% [markdown]
# ## 5. 답변 전체 검증
#
# 분해 → 주장 집합 판정(32장 `judge_set`) → 인용 검사 → 분해 불가 문장 표시를 하나의 함수로 묶습니다.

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
    unverified = [sent for sent, claims, _, status in parts if status == "분해 불가"]
    abstained = [sent for sent, claims, _, status in parts if status == "판단 유보 문장"]
    if show:
        for x in report:
            print(f"{ICON[x['verdict']]} {x['verdict']:6s} {str(x['claim']):38s} | {x['citation']}")
            if x["verdict"] != ov.ENTAILED: print(f"      근거: {x['reason']}")
        for conf in conflicts:
            print(f"   ⇄ 집합 충돌({conf['kind']}): {', '.join(map(str, conf['claims']))}")
        for s in unverified: print(f"⬜ 검증 불가 문장: {s}")
        for s in abstained:  print(f"◻ 판단 유보 문장(허용): {s}")
    return report, conflicts, unverified

report, conflicts, unverified = verify_answer(draft_answer)

# %% [markdown]
# 결과를 정리하면:
# - **✅ 지지됨 + 인용 적합**: 위치, 원격 필요, 장치 A와 토치로 자를 수 있음.
# - **✅ 지지됨 + 인용 부적합**: "op3은 원격 절단 로봇이 수행했다" — 사실은 맞지만(지식그래프 전체로는 함축), 인용한 근거(op3의 대상)는 그 내용을 담고 있지 않습니다. 맥락(1-홉)에 없던 사실을 LLM이 덧붙이며 아무 번호나 붙인 것입니다.
# - **❌ 모순 + 인용 부적합**: 선량률 12 mSv/h — 근거 사실(120)을 인용했지만 값을 잘못 옮겼습니다. 인용이 있다고 안심하면 안 되는 이유입니다.
# - **⚠️ 미지의 어휘**: "출입 통제 구역" — 우리 온톨로지에 없는 개념입니다. 거짓이라는 뜻이 아니라 **검증할 수단이 없다**는 뜻입니다.
# - **❔ 근거 없음 + 인용 없음**: 와이어 톱 B.
# - **⬜ 검증 불가 문장**: 평가 문장 하나가 검증되지 않은 채 남았습니다.

# %% [markdown]
# ## 6. 수정 요청과 재검증
#
# 검증 결과를 LLM에게 돌려줄 **수정 요청**을 만들고, 수정된 답변을 **다시 검증**합니다. 이 고리가 닫혀야 "검증했다"고 말할 수 있습니다.

# %%
def revision_request(report, unverified):
    lines = []
    for x in report:
        c, v = x["claim"], x["verdict"]
        if v == ov.CONTRADICTED:
            lines.append(f"- {c}: 기록과 모순됩니다 ({x['reason']}). 고치거나 삭제하세요.")
        elif v == ov.VIOLATION:
            lines.append(f"- {c}: 업무 제약 위반입니다 ({x['reason']}). 근거를 확인하세요.")
        elif v == ov.UNKNOWN:
            lines.append(f"- {c}: 주어진 사실로 확인되지 않습니다. 삭제하거나 '확인되지 않음'으로 표시하세요.")
        elif v == ov.UNKNOWN_VOCAB:
            lines.append(f"- {c}: 정의되지 않은 개념입니다 ({x['reason']}). 사실 목록의 표현으로 바꾸거나 삭제하세요.")
        if x["citation"].startswith("인용 부적합") and v != ov.CONTRADICTED:
            lines.append(f"- {c}: 인용한 근거가 이 내용을 담고 있지 않습니다. 맞는 번호를 달거나, 사실 목록에 없으면 삭제하세요.")
    for s in unverified:
        lines.append(f"- \"{s}\": 사실 목록으로 검증할 수 없는 문장입니다. 근거가 없다면 일반적 권고임을 밝히세요.")
    return "다음 지적을 반영해 답변을 고치세요.\n" + "\n".join(lines) if lines else "수정할 내용 없음"

print(revision_request(report, unverified))

# %%
# 수정 요청을 반영한 답변 (예시) — 실제로는 LLM이 다시 생성한다
revised_answer = f"""rv1은 원자로실에 있고 격납건물 안에 있습니다 ({n_room}, {n_cont}).
rv1의 표면 선량률은 120 mSv/h입니다 ({n_dose}).
op3은 원격 절단이 필요한 작업입니다 ({n_rem}). op3의 수행 주체는 제공된 사실에서 확인되지 않습니다.
rv1은 와이어 톱 A와 플라즈마 토치 1로 자를 수 있습니다 ({n_sawA}, {n_torch}).
와이어 톱 B의 적합성은 확인되지 않습니다."""
print(revised_answer, "\n")
report2, conflicts2, unverified2 = verify_answer(revised_answer)
ok = all(x["verdict"] == ov.ENTAILED and x["citation"] == "인용 적합" for x in report2) and not conflicts2 and not unverified2
print("\n재검증 결과:", "✔ 모든 주장이 지지되고 인용이 적합함" if ok else "✘ 남은 문제 있음")

# %% [markdown]
# 수정된 답변은 모든 주장이 지지되고 인용도 적합합니다. "확인되지 않습니다"라는 문장은 **판단 유보 문장**으로 허용되었습니다.
# 고리를 정리하면 다음과 같습니다.
#
# ```
#  질문 → [KG 맥락 + 번호] → LLM 답변 → [주장 분해] → [집합 판정 + 인용 검사 + 검증 불가 문장 표시]
#        ↑                                                         │
#        └──────────── 수정 요청 ←──── 문제 있음 ──────────────────┘
#                                      문제 없음 → 사용자에게 (판정 근거와 함께)
# ```

# %% [markdown]
# ## 7. 판정기 정량 평가
#
# 지금까지는 몇 가지 예로 "잘 동작한다"를 보였습니다. 연구나 실무에 쓰려면 **정답 라벨이 붙은 시험 모음**으로 정량 평가해야 합니다.
# 아래는 이 레포의 지식 베이스에 대해 사람이 정답 판정을 붙인 주장 26개입니다. 일부러 어려운 경우(기록되지 않은 구역, 단위 환산, 허용 오차 경계, 함께 참일 수 없는 쌍)를 넣었습니다.

# %%
GOLD = [
    # (주장, 정답 판정)
    (("rv1", "locatedIn", "room_RV"), ov.ENTAILED),
    (("rv1", "locatedIn", "containment"), ov.ENTAILED),          # 추론
    (("rv1", "locatedIn", "site1"), ov.ENTAILED),                # 추론(사슬 2단)
    (("pipe7", "locatedIn", "containment"), ov.VIOLATION),       # 보조건물에 있음 — 계층상 포함 안 됨
    (("rv1", "locatedIn", "NEW_annex"), ov.UNKNOWN),             # 기록되지 않은 구역
    (("saw_A", "type", "DiamondWireSaw"), ov.ENTAILED),          # 정의된 클래스
    (("saw_B", "type", "DiamondWireSaw"), ov.UNKNOWN),           # 비드 정보 없음
    (("saw_B", "type", "PlasmaTorch"), ov.CONTRADICTED),         # 서로소
    (("op1", "type", "RemoteCuttingRequired"), ov.ENTAILED),     # 규칙 층
    (("op2", "type", "RemoteCuttingRequired"), ov.UNKNOWN),      # 규칙이 도출하지 않음 ≠ 아님
    (("wp1", "type", "WasteObject"), ov.ENTAILED),
    (("rv1", "type", "CuttingOperation"), ov.CONTRADICTED),      # 범주 착오
    (("op1", "usesDevice", "torch1"), ov.CONTRADICTED),          # 함수적 + differentFrom
    (("saw_B", "canCut", "sg1"), ov.ENTAILED),
    (("saw_B", "canCut", "bioshield"), ov.UNKNOWN),
    (("torch1", "hasCut", "sg1"), ov.ENTAILED),                  # 속성 사슬
    (("rv1", "doseRate", "120"), ov.ENTAILED),
    (("rv1", "doseRate", "0.12 Sv/h"), ov.ENTAILED),             # 단위 환산
    (("rv1", "doseRate", "130 mSv/h"), ov.ENTAILED),             # 허용 오차(10%) 경계 안
    (("rv1", "doseRate", "140 mSv/h"), ov.CONTRADICTED),         # 허용 오차 밖
    (("sg1", "massKg", "500"), ov.UNKNOWN),                      # 질량 기록 없음
    (("wp3", "massKg", "1.5 t"), ov.ENTAILED),
    (("saw_A", "type", "LaserCutter"), ov.UNKNOWN_VOCAB),
    (("rv1", "weldedTo", "sg1"), ov.UNKNOWN_VOCAB),
    (("rv1", "doseRate", "매우 높음"), ov.INVALID),
    (("rv1", "madeOf", 3.14), ov.INVALID),
]
JOINT_GOLD = [   # 개별로는 '근거 없음'이지만 함께 참일 수 없는 쌍
    [("NEW_op7", "usesDevice", "saw_A"), ("NEW_op7", "usesDevice", "saw_B")],
    [("NEW_item", "type", "Pipe"), ("NEW_item", "type", "ConcreteStructure")],
]

pred = []
for t, gold in GOLD:
    v, why = judge(t, kb)
    pred.append(v)
    if v != gold:
        print(f"✘ 불일치 {t}: 정답 {gold}, 판정 {v} — {why}")
labels = [ov.ENTAILED, ov.CONTRADICTED, ov.VIOLATION, ov.UNKNOWN, ov.UNKNOWN_VOCAB, ov.INVALID]
golds = [g for _, g in GOLD]
acc = sum(p == g for p, g in zip(pred, golds)) / len(GOLD)
print(f"정확도: {acc:.0%} ({sum(p == g for p, g in zip(pred, golds))}/{len(GOLD)})")

# %% [markdown]
# ### 혼동 행렬과 지표
#
# 정확도 하나로는 부족합니다. 특히 두 가지 오류를 따로 봐야 합니다.
# - **잘못된 모순 판정률**: 정답이 모순이 아닌데 '모순'으로 판정한 비율. 맞는 주장을 거부하게 만드는, 열린 세계 가정을 어기는 오류입니다(32장 2절의 결함이 바로 이것).
# - **판단 유보의 정밀도·재현율**: '근거 없음'을 얼마나 정확하게 내는가. 모르는 것을 모른다고 하는 능력입니다.

# %%
def confusion(golds, preds, labels):
    m = {g: {p: 0 for p in labels} for g in labels}
    for g, p in zip(golds, preds): m[g][p] += 1
    return m

m = confusion(golds, pred, labels)
short = {ov.ENTAILED: "지지", ov.CONTRADICTED: "모순", ov.VIOLATION: "위반", ov.UNKNOWN: "모름",
         ov.UNKNOWN_VOCAB: "어휘", ov.INVALID: "형식"}
print("정답\\판정 " + " ".join(f"{short[l]:>4s}" for l in labels))
for g in labels:
    print(f"{short[g]:8s} " + " ".join(f"{m[g][p]:4d}" for p in labels))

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
    print(f"{l:6s} 정밀도 {p_:.2f}  재현율 {r_:.2f}  F1 {f_:.2f}")
non_contra = [i for i, g in enumerate(golds) if g != ov.CONTRADICTED]
false_contra = sum(pred[i] == ov.CONTRADICTED for i in non_contra) / len(non_contra)
print(f"\n잘못된 모순 판정률: {false_contra:.0%}")

# %% [markdown]
# ### 집합 수준 충돌 탐지 평가

# %%
detected = 0
for group in JOINT_GOLD:
    individually = [judge(t, kb)[0] for t in group]
    _, confs = judge_set([Claim(*t) for t in group], kb)
    hit = any(set(map(str, conf["claims"])) == {str(Claim(*t)) for t in group} for conf in confs)
    detected += hit
    print(f"{[str(Claim(*t)) for t in group]}\n   개별 판정 {individually} → 집합 충돌 탐지: {'✔' if hit else '✘'}")
print(f"집합 충돌 탐지율: {detected}/{len(JOINT_GOLD)}")

# %% [markdown]
# ### 이 평가를 어떻게 읽어야 하나
#
# - 이 시험 모음은 **판정기를 만든 사람이 만든 것**입니다. 높은 점수는 "의도한 대로 동작한다"는 뜻이지, 실제 LLM 출력에서 같은 성능이 난다는 뜻이 아닙니다.
# - 실제 평가에는 판정기를 만들지 않은 사람이 라벨을 붙인 **독립 시험 모음**, 그리고 실제 LLM이 만든 답변이 필요합니다.
# - 주장 **분해 단계**의 성능(재현율: 답변의 주장을 빠짐없이 뽑았나)도 따로 재야 합니다. 판정이 완벽해도 분해에서 놓친 주장은 검증되지 않습니다. 아래에서 이 장의 예시 답변에 대해 간단히 재 봅니다.

# %%
GOLD_DRAFT_CLAIMS = {   # 초안 답변에서 사람이 뽑은 '검증해야 할 주장' (평가 문장 제외)
    ("rv1", "locatedIn", "room_RV"), ("rv1", "locatedIn", "containment"), ("rv1", "type", "ControlledAreaItem"),
    ("rv1", "doseRate", "12 mSv/h"), ("op3", "type", "RemoteCuttingRequired"), ("op3", "hasAgent", "robot1"),
    ("saw_A", "canCut", "rv1"), ("torch1", "canCut", "rv1"), ("saw_B", "canCut", "rv1"),
}
got = {(c.s, c.p, str(c.o)) for _, cs, _, _ in decompose(draft_answer) for c in cs}
tp = len(got & GOLD_DRAFT_CLAIMS)
print(f"분해 재현율 {tp}/{len(GOLD_DRAFT_CLAIMS)} = {tp/len(GOLD_DRAFT_CLAIMS):.0%},  정밀도 {tp}/{len(got)} = {tp/len(got):.0%}")
print("놓친 주장:", GOLD_DRAFT_CLAIMS - got or "없음", "/ 잘못 뽑은 주장:", got - GOLD_DRAFT_CLAIMS or "없음")

# %% [markdown]
# 규칙 기반 분해기는 이 예시에서는 모두 잡지만, 그것은 예시에 맞춰 규칙을 썼기 때문입니다. 표현이 다양한 실제 답변에서는 재현율이 크게 떨어질 것입니다. 연습문제 33-2에서 직접 확인해 보세요.

# %% [markdown]
# ## 8. 연구로 확장하려면: 실험 설계
#
# 이 레포의 판정기를 "LLM 환각을 줄이는가?"라는 연구 질문으로 가져가려면 비교 실험이 필요합니다. 다음은 한 가지 설계안입니다.
#
# | 실험군 | 구성 | 확인하려는 것 |
# |---|---|---|
# | A | LLM 단독 | 기준선 |
# | B | LLM + 문서 검색(Vector RAG) | 일반 RAG의 효과 |
# | C | LLM + GraphRAG (이 장 1절) | 그래프 맥락의 효과 |
# | D | C + OWL 판정(지지/모순/모름) | 논리 판정의 효과 |
# | E | D + SHACL·업무 제약(제약 위반 분리) | 닫힌 세계 규범의 효과 |
# | F | E + 주장 집합 일관성 + 인용 검사 + 재생성 루프 | 이 장 전체 고리의 효과 |
#
# **평가 지표**
# - 환각 탐지: 사람이 라벨링한 틀린 주장에 대한 정밀도·재현율·F1
# - **잘못된 모순 판정률**: 맞는 주장을 거부한 비율 (열린 세계 위반의 정도)
# - **판단 유보 정확도**: '근거 없음'이 실제로 확인 불가능한 주장에 내려졌는가
# - 주장 분해 재현율, 인용 적합률
# - 최종 답변의 사실 정확도 (사람 평가)
# - 처리 비용: 추론 시간, LLM 호출 횟수
#
# **주의할 교란 요인**: 지식그래프의 범위(어휘 밖 질문 비율), 부정적 지식(서로소·함수성)의 양, 시험 질문을 누가 만들었는가.
# 특히 D~F의 효과는 **온톨로지에 부정적 지식이 얼마나 들어 있는가**에 크게 좌우됩니다. 부정적 지식이 없으면 대부분이 '모름'으로 떨어지기 때문입니다(14장).

# %% [markdown]
# ## 9. 마치며: 다시, "무엇이 있는가"
#
# 01장의 질문으로 돌아갑니다.
#
# LLM은 세계에 **무엇이 있다고 말하는** 기계입니다. 그 말에는 존재론적 개입(08장)이 숨어 있지만 명시되지 않습니다.
# 온톨로지는 우리 시스템이 **무엇이 있다고 가정하는지를 드러내 적은** 문서이고(02장), 그래서 LLM의 말을 그 가정에 비추어 검사할 수 있습니다.
#
# 이 장과 32장의 판정은 인식론의 구분과 대응합니다.
#
# | 판정 | 인식론적 지위 | 레포의 장 |
# |---|---|---|
# | 지지됨 | 함축 (⊨) | 12장 |
# | 모순 | 반증 (만족 불가능) | 12, 16장 |
# | 제약 위반 | 명시한 규범·가정 아래에서의 위반 | 14, 26장 |
# | 근거 없음 | 무지 (열린 세계) | 14장 |
# | 미지의 어휘 | 개념 체계 밖 | 02장 |
# | 인용 부적합 | 참일 수 있으나 정당화가 틀림 | (지식 = 정당화된 참인 믿음?) |
#
# 마지막 줄은 덤으로 붙인 것입니다. "맞는 말을 틀린 근거로" 하는 것은, 철학에서 지식을 '정당화된 참인 믿음'으로 정의할 때 **정당화**가 빠진 경우에 해당합니다.
# 온톨로지 기반 검증은 참과 거짓만이 아니라 **근거의 구조**까지 다룰 수 있다는 점에서, 단순한 사실 확인을 넘어섭니다.
#
# 이 레포는 아리스토텔레스부터 OWL까지를 하나의 필연적 발전으로 그리려는 것이 아닙니다. 오래된 철학적 구분들을 **현대 지식 표현의 언어로 다시 읽으면** 어떤 설계 도구가 되는지를 보이려는 것입니다.
# 그 구분들이 생성 모델의 말을 걸러 내고 근거를 묻는 데까지 쓰일 수 있다는 것, 그것이 이 레포의 결론입니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. GraphRAG 맥락은 **번호 붙은 사실 + 그 사실의 트리플**로 만든다. 그래야 인용을 기계적으로 검사할 수 있다.
# 2. 답변은 **원자적 주장으로 분해**하고, 분해하지 못한 문장은 **검증되지 않았다고 표시**한다.
# 3. **인용 적합성**은 참·거짓과 별개다. 맞는 말을 틀린 근거로 하는 경우, 근거를 인용하고 값을 잘못 옮긴 경우를 잡는다.
# 4. 답변의 주장들은 **집합으로** 판정한다(32장). 수정 요청 후 **반드시 재검증**해 고리를 닫는다.
# 5. 판정기는 **정답 라벨 모음**으로 정량 평가한다. 특히 **잘못된 모순 판정률**과 **판단 유보 정확도**를 따로 본다. 자체 시험 모음의 점수를 실제 성능으로 과장하지 않는다.
#
# ## 생각해 볼 질문
#
# 1. '검증 불가 문장'(평가·권고 문장)을 사용자 화면에 어떻게 보여 주는 것이 좋을까? 아예 지우는 것과 표시하는 것 중 어느 쪽이 안전한가?
# 2. 인용 부적합이지만 지식그래프 전체로는 지지되는 주장은 채택해야 할까, 거부해야 할까? 맥락을 넓히면(2-홉) 이 문제가 줄어드는 대신 무엇이 늘어날까?
#
# ## 연습문제
#
# **문제 33-1.** `GOLD`에 주장 10개를 더 만들어 넣으세요(특히 판정기가 **틀릴 것 같은** 경우). 불일치가 나오면 판정기를 고칠지, 정답 라벨을 고칠지 판단 근거를 적으세요.
#
# **문제 33-2.** 같은 내용을 표현만 바꿔 쓴 답변 세 개(예: "rv1은 원자로실 소재", "원자로실 내부에 위치한 rv1")를 만들어 `decompose`의 재현율이 어떻게 떨어지는지 재 보세요. 규칙을 보완하거나, LLM 분해 셀을 써서 비교해 보세요.
#
# **문제 33-3.** `graph_context`를 2-홉으로 바꾸고 같은 질문의 맥락 크기, 인용 부적합 사례 수가 어떻게 바뀌는지 측정하세요.

# %%
# 문제 33-1 ~ 33-3 풀이 공간
