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
# # 32. 온톨로지로 LLM 주장 검증하기 — 함축, 모순, 제약 위반, 모름
#
# **학습 목표**
# - LLM 주장에 대한 **여섯 가지 판정**(지지됨 / 모순 / 제약 위반 / 근거 없음 / 미지의 어휘 / 형식 오류)을 구분하고, 각각의 인식론적 지위를 설명할 수 있다.
# - **논리적 모순**과 **닫힌 세계 가정에 기댄 제약 위반**을 구별해야 하는 이유를 열린 세계 가정(14장)으로 설명할 수 있다.
# - **수치 주장**을 단위 환산과 허용 오차로 판정한다.
# - 개별 주장이 모두 일관적이어도 **주장 집합은 비일관**일 수 있음을 확인하고, **최소 충돌 집합**을 찾는다.
# - 판정 결과를 출처와 함께 지식그래프에 기록한다.
#
# > 이 장의 판정 로직은 `lib/ontoverify.py` 모듈에 있습니다. 33장도 같은 모듈을 씁니다.
# > 노트북에서는 각 함수의 핵심 부분을 보여 주며 설명합니다.
#
# ---
#
# ## 들어가며
#
# 31장에서 LLM이 보고서에서 추출한 주장 중에는 그럴듯하지만 틀린 것들이 섞여 있었습니다. 이 장은 그것을 판정합니다.
#
# 이전 판(v2)의 판정기에는 세 가지 결함이 있었습니다. 이 장은 그 결함을 고친 판입니다.
# 1. 기록되지 않은 구역에 대한 위치 주장을 **'모순'**으로 판정했다 → 열린 세계 가정 위반
# 2. 주장을 **하나씩만** 검사해서, 함께 참일 수 없는 주장 쌍을 놓쳤다
# 3. **수치(데이터 속성)** 주장을 '미지의 어휘'로 판정했다
#
# 결함을 고치는 과정 자체가 14장(열린 세계), 12장(만족 가능성), 10·24장(동일성과 함수성)의 복습이 됩니다.

# %%
from pathlib import Path
import sys, json, inspect
sys.path.insert(0, str(Path("..").resolve() / "lib"))
import ontoverify as ov
from ontoverify import Claim, judge, judge_set, print_results, ICON

DATA = Path("../data")
for f in ["28_decom_tbox.ttl", "29_decom_abox.ttl", "29_decom_full_inferred.ttl", "31_extracted.json"]:
    assert (DATA / f).exists(), f"먼저 28~31장 노트북을 실행하세요 ({f} 없음)."
kb = ov.load_kb(DATA)
print(f"클래스 {len(kb.classes)}개 / 객체 속성 {len(kb.obj_props)}개 / 데이터 속성 {len(kb.data_props)}개 "
      f"(함수적: {sorted(kb.functional)}) / 개체 {len(kb.individuals)}개")

# %% [markdown]
# ## 1. 여섯 가지 판정
#
# | 판정 | 조건 | 인식론적 지위 | 처리 |
# |---|---|---|---|
# | **지지됨** | 지식 베이스가 함축 (K ⊨ c) | 함축됨 (12장) | 채택 |
# | **모순** | K ∪ {c}가 만족 불가능 | 반증됨 (12, 16장) | 거부 |
# | **제약 위반** | 논리적 모순은 아니지만, **명시한 닫힌 세계 가정**을 어김 | 업무 규범 위반 (26장) | 사람 검토 |
# | **근거 없음** | 위 어느 것도 아님 | 모름 (14장 OWA) | 보류 |
# | **미지의 어휘** | 온톨로지에 없는 클래스·속성 | 개념 체계 밖 (02장) | 어휘 검토 |
# | **형식 오류** | 주장 자체가 잘못된 형식 | — | 거부 |
#
# 가장 중요한 구분은 **모순과 제약 위반**입니다.
# - **모순**은 지식 베이스의 공리만으로 불가능함이 **증명**됩니다. 어떤 해석(모형)에서도 함께 참일 수 없습니다.
# - **제약 위반**은 "기록이 완전하다"는 **추가 가정** 아래에서만 문제가 됩니다. 그 가정이 틀리면(기록이 덜 되었으면) 주장은 참일 수도 있습니다.
#
# 둘을 섞으면, 판정기는 자기가 가정한 것을 증명한 것처럼 보고하게 됩니다. 철학적으로는 **무지를 반증으로 착각하는 오류**입니다.

# %% [markdown]
# ## 2. 결함 1 고치기: 기록되지 않은 구역
#
# 리뷰에서 지적된 사례입니다. 지식그래프에 없는 새 구역에 대해 "rv1은 NEW_zone에 있다"는 주장이 들어왔습니다.
# 이전 판정기는 "rv1의 기록된 위치(원자로실)는 NEW_zone의 부분이 아니다 → 모순"이라고 했습니다.
#
# 그러나 NEW_zone이 **원자로실을 포함하는 상위 구역**(예: '1호기 원자로 건물 전체')일 가능성이 있습니다.
# 그런 관계가 **기록되지 않았다**는 것만으로 성립할 수 없다고 결론 내리는 것은 닫힌 세계 가정입니다.
#
# 고친 판정기는 위치 제약을 이렇게 다룹니다.

# %%
print(inspect.getsource(ov._constraint_check))
print("가정:", ov.CWA_ASSUMPTIONS["zone_hierarchy"])

# %%
for c in [Claim("rv1", "locatedIn", "NEW_zone"),        # 기록되지 않은 구역
          Claim("rv1", "locatedIn", "containment"),     # 추론으로 함축됨
          Claim("sg1", "locatedIn", "aux_bldg")]:       # 기록된 구역 — 계층에 없음
    v, why = judge(c, kb)
    print(f"{ICON[v]} {v:6s} {str(c):34s} {why}")

# %% [markdown]
# - **NEW_zone** → **근거 없음.** 상위 구역일 수 있으므로 판단할 수 없습니다.
# - **containment** → **지지됨.** 원자로실 ⊂ 격납건물이 기록되어 있어 속성 사슬로 함축됩니다.
# - **aux_bldg** → **제약 위반.** 보조건물과 증기발생기실은 둘 다 기록된 구역이고, 계층에서 포함 관계가 없습니다. 그러나 이것도 **논리적 모순은 아닙니다.** OWL 관점에서는 "보조건물이 증기발생기실을 포함한다"는 기록이 없을 뿐, 불가능하다고 적힌 것은 아니기 때문입니다. 그래서 판정 근거에 **어떤 가정 위에서 위반인지**를 함께 적습니다.
#
# 이 구분은 26장에서 정리한 OWL(세계에 대한 주장)과 SHACL(기록에 대한 규범)의 구분과 정확히 같습니다.

# %% [markdown]
# ## 3. 결함 3 고치기: 수치 주장
#
# 공학 데이터의 핵심은 수치입니다. 선량률, 질량, 절단 깊이, 작업 시간. 이전 판정기는 객체 속성만 어휘로 알고 있어서 수치 주장을 '미지의 어휘'로 판정했습니다.
#
# 수치 주장을 판정하려면 세 가지가 필요합니다.
# 1. **단위 환산**: "120000 μSv/h"와 "120 mSv/h"는 같은 값이다.
# 2. **허용 오차**: 측정값 120과 주장 118은 같다고 볼 것인가? 이것은 논리가 아니라 **측정과 업무의 결정**이다.
# 3. **함수성**: 한 구성품의 (한 시점의) 선량률은 하나다. 28장 TBox에서 `doseRate`, `massKg`, `serialNumber`를 **함수적 속성**으로 선언한 이유입니다. 함수적이지 않다면 다른 값이 있어도 모순이 아닙니다(값이 여럿일 수 있으므로).

# %%
print("단위표:", ov.UNITS)
print("허용 오차:", ov.TOLERANCE)

# %%
numeric_tests = [
    Claim("rv1", "doseRate", "120.0"),           # 기록값과 일치
    Claim("rv1", "doseRate", "120000 μSv/h"),    # 단위 환산 후 일치
    Claim("rv1", "doseRate", "115 mSv/h"),       # 허용 오차(10%) 안
    Claim("rv1", "doseRate", "95 mSv/h"),        # 허용 오차 밖 + 함수적 → 모순
    Claim("pipe7", "massKg", "80 kg"),           # 기록 없음 → 모름
    Claim("wp4", "massKg", "3 t"),               # 300kg vs 3000kg → 모순
    Claim("rv1", "doseRate", "높음"),            # 수치가 아님 → 형식 오류
    Claim("rv1", "doseRate", "120 kg"),          # 단위가 맞지 않음 → 형식 오류
    Claim("saw_A", "serialNumber", "DWS-2021-0007"),
    Claim("saw_A", "serialNumber", "DWS-2021-0070"),   # 함수적 문자열 속성의 다른 값
]
for c in numeric_tests:
    v, why = judge(c, kb)
    print(f"{ICON[v]} {v:6s} {str(c):38s} {why}")

# %% [markdown]
# **"pipe7의 질량 80kg"**은 '근거 없음'입니다. pipe7의 질량이 기록되지 않았을 뿐, 질량이 없는 것이 아니기 때문입니다(14장). 이전 판정기라면 '미지의 어휘'로 떨어졌을 주장입니다.
#
# 허용 오차 10%, 5%는 **학습용 가정**입니다. 실제로는 측정 장비의 불확도, 반올림 관행, 규제 보고 기준에 따라 속성마다 정해야 합니다. 그리고 그 결정은 코드 깊숙이 숨기지 말고 이렇게 **표로 드러내** 두어야 검토할 수 있습니다.

# %% [markdown]
# ## 4. 결함 2 고치기: 주장 집합의 일관성
#
# 리뷰에서 만든 반례입니다.
# - ("NEW_op", "usesDevice", "saw_A")
# - ("NEW_op", "usesDevice", "torch1")
#
# 각각은 문제가 없습니다. NEW_op은 기록에 없는 새 작업이니, 어떤 장치를 썼다고 해도 '근거 없음'입니다.
# 그러나 둘을 **함께** 받아들이면, usesDevice가 함수적이고 saw_A ≠ torch1이므로 모순입니다.

# %%
pair = [Claim("NEW_op", "usesDevice", "saw_A"), Claim("NEW_op", "usesDevice", "torch1")]
print("[하나씩]")
for c in pair:
    v, why = judge(c, kb)
    print(f"  {ICON[v]} {v} {c}")
print("\n[함께]")
print("  논리 오류:", ov.logical_errors(kb, pair)[:1])

# %% [markdown]
# 이것은 12장의 정의에서 바로 나오는 사실입니다.
#
# $$\forall i,\ \mathrm{Consistent}(K \cup \{c_i\}) \;\not\Rightarrow\; \mathrm{Consistent}(K \cup \{c_1, \ldots, c_n\})$$
#
# 하나씩 만족 가능하다는 것은 "각각을 참으로 만드는 모형이 하나씩 있다"는 뜻일 뿐, "모두를 동시에 참으로 만드는 **하나의** 모형이 있다"는 뜻이 아닙니다.
# 그래서 LLM의 답변 하나에서 나온 주장들은 **집합으로도** 검사해야 합니다.
#
# 비일관인 집합을 찾았다면, 어느 주장들이 충돌하는지 알려 줘야 쓸모가 있습니다. **최소 비일관 부분집합(MUS, minimal unsatisfiable subset)**을 찾습니다.
# 방법은 간단한 **삭제법**입니다. 주장을 하나씩 빼 보고, 빼도 여전히 비일관이면 그 주장은 충돌의 원인이 아니므로 버립니다. 끝까지 남은 것이 최소 충돌 집합입니다.

# %%
print(inspect.getsource(ov._minimal_conflict))

# %% [markdown]
# `judge_set`은 개별 판정 → 논리적 충돌 탐색(MUS를 하나 찾고, 가장 근거가 약한 주장을 빼고 반복) → 수치 충돌 탐색(같은 대상·같은 함수적 속성에 허용 오차 밖의 다른 값) 순서로 동작합니다.
# 충돌에 걸린 주장 중 '지지됨'은 그대로 채택하고(상대가 틀렸을 가능성이 높음), '근거 없음'·'제약 위반'은 **보류**로 바꿉니다. 함께 참일 수 없는데 어느 쪽이 맞는지는 지식 베이스만으로 정할 수 없기 때문입니다.

# %%
results, conflicts = judge_set(pair + [Claim("op3", "targets", "rv1"),
                                       Claim("rv1", "doseRate", "120"), Claim("rv1", "doseRate", "80 mSv/h")], kb)
print_results(results, conflicts)

# %% [markdown]
# ## 5. 31장 추출 결과 판정
#
# 이제 31장에서 LLM이 보고서에서 뽑은 주장 전체를 집합으로 판정합니다.

# %%
raw = json.loads((DATA / "31_extracted.json").read_text(encoding="utf-8"))
claims, rejected = ov.parse_claims(raw)
print(f"주장 {len(claims)}개, 형식 거부 {len(rejected)}개\n")
results, conflicts = judge_set(claims, kb)
print_results(results, conflicts)

# %% [markdown]
# ### 판정 결과 읽기 — 어떤 공리가 어떤 판정을 가능하게 했나
#
# **❌ 모순 (논리적으로 증명됨)**
# - `bioshield type CuttingOperation` → 구성품은 BFO **물체**, 작업은 **과정**이고 둘은 서로소입니다(17장). LLM이 "차폐체 해체는 … 작업이었다"는 **환유**를 글자 그대로 옮긴 **범주 착오**(라일)를 상위 온톨로지가 잡았습니다.
# - `op2 usesDevice saw_B` → op2는 이미 torch1을 썼고, usesDevice는 **함수적**이며, saw_B ≠ torch1이 **명시**되어 있습니다(24장). differentFrom이 없었다면 추론기는 "saw_B = torch1"이라고 결론 내렸을 것입니다(14장 UNA).
# - `rv1 doseRate 95 mSv/h`, `wp4 massKg 3 t` → 기록값(120, 300kg)과 허용 오차 밖이고 **함수적** 속성입니다. 특히 "3 t"는 단위 하나로 열 배가 틀린, 공학 문서에서 흔한 오류입니다.
#
# **🟧 제약 위반 (닫힌 세계 가정 아래에서만 문제)**
# - `sg1 locatedIn aux_bldg` → 구역 계층이 완전히 기록되었다고 가정할 때만 위반입니다. 이전 판에서는 '모순'으로 판정했던 것을 바로잡았습니다.
#
# **❔ 근거 없음**
# - `torch1 canCut bioshield` → 플라즈마 토치가 콘크리트에 적합하다는 기록이 없을 뿐, 불가능하다고 적힌 것도 없습니다. 원문도 추측("~것으로 보인다")이었습니다.
#
# **⚠️ 미지의 어휘**
# - `saw_A type LaserCutter` → 우리 개념 체계에 없는 범주입니다.

# %%
from collections import Counter
cnt = Counter(r["verdict"] for r in results)
print("판정 요약:", dict(cnt))
print("처리 요약:", dict(Counter(r["action"] for r in results)))

# %% [markdown]
# ## 6. 판정 기록과 출처 남기기
#
# 판정 결과에 따라 주장을 **서로 다른 이름 있는 그래프**에 넣고(19장 6절), 모든 판정을 근거와 함께 기록합니다.
# 거부된 주장은 그래프에 넣지 않지만 **판정 기록은 남깁니다.** "이 보고서에서 어떤 주장이 왜 거부되었나"를 감사(audit)할 수 있어야 하기 때문입니다.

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
    g_audit.add((node, EX.verdict, Literal(r["verdict"], lang="ko")))
    g_audit.add((node, EX.action, Literal(r["action"], lang="ko")))
    g_audit.add((node, EX.reason, Literal(r["reason"], lang="ko")))
    for partner in r["conflicts_with"]:
        g_audit.add((node, EX.conflictsWith, Literal(partner)))
    if not isinstance(c, Claim): continue
    if r["action"].startswith("채택"):
        g_accept.add(as_triple(c))
    elif r["action"].startswith("보류"):
        g_pending.add(as_triple(c))

for g_, name in [(g_accept, "채택"), (g_pending, "보류")]:
    print(f"[{name}] {len(g_)} 트리플")
    for s, p, o in g_: print("    ", ov.local(s), ov.local(p), ov.local(o))
print(f"[감사 기록] 주장 {len(results)}건")
ds.serialize(DATA / "32_verification.trig", format="trig")
print("저장:", DATA / "32_verification.trig")

# %% [markdown]
# ## 7. 왜 "근거 없음"을 "거짓"으로 처리하면 안 되는가
#
# 판정기를 단순하게 만들고 싶은 유혹이 있습니다. "지식그래프에 있으면 참, 없으면 거짓."
# 이것은 닫힌 세계 가정을 몰래 들여오는 것이고(14장), 다음 문제를 낳습니다.
#
# 1. 지식그래프는 언제나 불완전합니다. LLM이 문서에서 **새로운 참인 사실**을 찾아내도 거짓으로 버리게 됩니다.
# 2. 지식그래프에 있는 것만 받아들인다면 LLM을 쓸 이유가 없습니다.
# 3. 반대로 근거 없는 주장을 참으로 받아들이면 그래프가 오염됩니다.
#
# 그래서 처리는 세 갈래입니다. **모순 → 거부, 지지 → 채택, 근거 없음 → 보류**(사람 확인 또는 추가 출처). 제약 위반은 그 가정이 이 상황에 맞는지 사람이 판단합니다.

# %% [markdown]
# ## 8. 이 판정기의 한계
#
# 고쳤지만 여전히 남는 한계를 정직하게 적어 둡니다.
# - **OWL-RL의 불완전성**: 모순 검사는 owlrl(RL 규칙)로 합니다. RL 밖의 공리가 얽힌 모순(경우 나누기가 필요한 것)은 놓칠 수 있습니다(24장 6절). 중요한 판정은 DL 추론기로 교차 검증해야 합니다(29장 2절).
# - **MUS는 하나씩 찾는다**: 삭제법은 MUS를 하나 찾을 뿐, 가능한 모든 충돌 집합을 열거하지 않습니다. 주장이 많아지면 더 효율적인 알고리즘(QuickXplain 등)이 필요합니다.
# - **허용 오차는 업무 결정**입니다. 판정기가 정한 것이 아니라 표에 적힌 가정입니다.
# - **시간**: 선량률은 시간에 따라 바뀝니다. "측정 시점이 다른 두 값"은 모순이 아닐 수 있습니다. 시간 색인 패턴(27장)으로 모델링하면 판정도 시점을 고려해야 합니다.
# - **주장 추출의 정확성**: 판정은 31장의 추출이 맞다는 전제 위에 있습니다. 추출 단계의 재현율과 정밀도는 33장에서 함께 평가합니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. 판정은 여섯 가지: **지지됨(함축) / 모순(반증) / 제약 위반(닫힌 세계 가정 위반) / 근거 없음(모름) / 미지의 어휘 / 형식 오류.**
# 2. **모순과 제약 위반을 섞지 마라.** 기록되지 않은 것을 불가능한 것으로 판정하는 것은 무지를 반증으로 착각하는 오류다. 제약 위반에는 그 가정을 문장으로 밝힌다.
# 3. 수치 주장은 **단위 환산 + 허용 오차 + 함수성**으로 판정한다. 허용 오차는 드러내 놓은 업무 결정이다.
# 4. **개별 일관성은 집합 일관성을 보장하지 않는다.** 주장 집합을 함께 검사하고, 삭제법으로 **최소 충돌 집합**을 찾는다.
# 5. 채택·보류·감사 기록을 **출처와 함께** 이름 있는 그래프에 남긴다.
#
# ## 생각해 볼 질문
#
# 1. 판정기가 '모순'이라고 했지만 실제로는 지식그래프의 기록이 틀린 경우, 시스템은 어떻게 그것을 알아차리고 고칠 수 있을까?
# 2. 제약 위반과 근거 없음 중 어느 쪽을 사용자에게 더 강하게 경고해야 할까? 해체 현장의 안전 관점에서 생각해 보자.
#
# ## 연습문제
#
# **문제 32-1.** `ov.TOLERANCE`에 절단 깊이(`cutDepthMm`, 허용 오차 2%)를 추가하려면 TBox, UNITS, TOLERANCE를 각각 어떻게 고쳐야 하는지 적고 실제로 추가해 판정해 보세요.
#
# **문제 32-2.** 주장 세 개가 서로 얽혀 있어 **어느 두 개도 충돌하지 않지만 세 개는 함께 참일 수 없는** 예를 만들어 `judge_set`이 찾아내는지 확인하세요. (힌트: 서로소 클래스 셋과 같은 개체)
#
# **문제 32-3.** 측정 시각을 고려하도록 `doseRate` 판정을 확장하는 설계를 제안하세요. 주장에 시각이 없을 때는 어떻게 판정해야 할까요?

# %%
# 문제 32-1 ~ 32-3 풀이 공간
