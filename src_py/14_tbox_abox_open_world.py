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
# # 14. TBox, ABox, 그리고 열린 세계 — 지식 베이스와 추론 과제
#
# **학습 목표**
# - 지식 베이스 𝒦 = (TBox, ABox)의 구조를 이해하고, 두 부분이 각각 철학의 무엇에 대응하는지 설명할 수 있다.
# - 추론 과제(일관성, 만족 가능성, 포섭, 인스턴스 판정, 검색, 분류, 실현)를 구분하고, 서로 어떻게 환원되는지 안다.
# - 작은 영역에서 **지식 베이스의 모든 모형을 열거**해, 각 질문의 답이 '예 / 아니오 / 모름' 중 무엇인지 직접 계산한다.
# - **열린 세계 가정(OWA)**과 **닫힌 세계 가정(CWA)**, **고유 이름 가정(UNA)**의 차이를 데이터베이스와 비교하며 체감한다.
#
# ---
#
# ## 들어가며
#
# 같은 데이터를 데이터베이스에 넣었을 때와 온톨로지에 넣었을 때 질문의 답이 다를 수 있습니다.
# "saw1이 자를 수 있는 것은 모두 강철인가?" 데이터베이스는 "예"라고 답하는데 추론기는 "모른다"고 답합니다.
# 처음 온톨로지를 쓰는 사람들이 가장 당황하는 지점이고, 이 차이를 이해하지 못하면 OWL과 SHACL을 엉뚱하게 쓰게 됩니다.
#
# 이 장은 12장의 **모형 의미론**과 13장의 **서술논리**를 합쳐, 지식 베이스가 무엇이고 추론기가 무엇을 계산하는지 정확히 정리합니다.

# %% [markdown]
# ## 1. 지식 베이스의 두 부분
#
# 서술논리의 지식 베이스는 두 부분으로 나뉩니다.
#
# **TBox (Terminological Box, 용어 상자)** — 개념 사이의 일반적인 진술
# - 포함 공리 (GCI): `C ⊑ D` — "모든 C는 D다"
# - 동치 공리 (정의): `C ≡ D` — "C는 정확히 D인 것이다"
# - 예: `WireSaw ⊑ CuttingDevice`, `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`
#
# **ABox (Assertional Box, 단언 상자)** — 특정 개체에 대한 사실
# - 개념 단언: `C(a)` — "a는 C다"
# - 역할 단언: `r(a, b)` — "a는 b와 r 관계다"
# - 예: `WireSaw(saw1)`, `hasPart(saw1, wire1)`
#
# 철학과의 대응은 01장에서 이미 예고했습니다.
#
# | | TBox | ABox |
# |---|---|---|
# | 중세 철학 | 본질 (무엇임) | 존재 (실제로 있음) |
# | 아리스토텔레스 | 제2실체에 대한 진술 | 제1실체에 대한 진술 |
# | 07장 | subclass-of 층위 | instance-of 층위 |
# | 데이터베이스 | 스키마 + 제약 | 행(레코드) |
# | 성격 | 일반 법칙, 잘 안 바뀜 | 개별 사실, 자주 바뀜 |
#
# 데이터베이스와의 결정적 차이: 데이터베이스 스키마는 **무엇을 저장할 수 있는가**의 틀이지만, TBox 공리는 **세계에 대한 주장**입니다. 그래서 TBox는 새 사실을 **추론**하는 데 쓰입니다.

# %% [markdown]
# ## 2. 모형과 추론 과제
#
# 해석 𝓘가 지식 베이스 𝒦 = (𝒯, 𝒜)의 **모형**이려면:
# - 𝒯의 모든 공리를 만족: C ⊑ D이면 Cᴵ ⊆ Dᴵ, C ≡ D이면 Cᴵ = Dᴵ
# - 𝒜의 모든 단언을 만족: C(a)이면 aᴵ ∈ Cᴵ, r(a, b)이면 (aᴵ, bᴵ) ∈ rᴵ
#
# 이제 추론 과제를 모형으로 정의할 수 있습니다.
#
# | 과제 | 질문 | 모형으로 정의 |
# |---|---|---|
# | **일관성** | 𝒦에 모순이 없는가? | 𝒦의 모형이 하나라도 있다 |
# | **개념 만족 가능성** | C가 비어 있지 않을 수 있는가? | Cᴵ ≠ ∅인 𝒦의 모형이 있다 |
# | **포섭** | C ⊑ D가 따라 나오는가? | 𝒦의 모든 모형에서 Cᴵ ⊆ Dᴵ |
# | **인스턴스 판정** | C(a)가 따라 나오는가? | 𝒦의 모든 모형에서 aᴵ ∈ Cᴵ |
# | **검색 (retrieval)** | C의 인스턴스는 누구인가? | 모든 a에 대해 인스턴스 판정 |
# | **분류 (classification)** | TBox의 모든 이름 사이의 포섭 계층은? | 모든 이름 쌍에 대해 포섭 검사 |
# | **실현 (realization)** | 각 개체의 가장 구체적인 개념은? | 모든 개체에 대해 인스턴스 판정 + 계층 |
#
# 이 과제들은 서로 **환원**됩니다. 핵심은 모두 '만족 가능성/일관성'으로 바뀐다는 것입니다(12장: Γ ⊨ φ ⟺ Γ ∪ {¬φ} 불일치).
# - C ⊑ D ⟺ C ⊓ ¬D가 만족 불가능
# - 𝒦 ⊨ C(a) ⟺ 𝒦 ∪ {¬C(a)}가 비일관적
#
# 그래서 추론기 하나가 일관성만 잘 검사하면 나머지는 모두 할 수 있습니다. 16장의 타블로가 그런 추론기입니다.

# %% [markdown]
# ## 3. 실습 1: 지식 베이스의 모든 모형을 열거하는 '무식한 추론기'
#
# 영역을 개체 3개로 제한하고(UNA를 가정해 각 개체가 서로 다른 원소를 가리킨다고 둡니다), 개념 2개, 역할 1개의 가능한 모든 해석을 만들어 지식 베이스의 모형만 걸러 냅니다.
# 그러면 각 질문에 대해 **모든 모형에서 참(예) / 모든 모형에서 거짓(아니오) / 모형마다 다름(모름)**을 판정할 수 있습니다.
# 실제 추론기는 이렇게 하지 않지만(지수적으로 느림), 정의 그대로 계산하므로 개념을 이해하는 데는 가장 좋습니다.

# %%
from itertools import product

# 13장의 개념 표현을 간단히 다시 정의 (튜플 형식)
def ext(C, I):
    D = I["domain"]; k = C[0]
    if k == "top":  return set(D)
    if k == "atom": return set(I["concepts"].get(C[1], set()))
    if k == "not":  return set(D) - ext(C[1], I)
    if k == "and":  return ext(C[1], I) & ext(C[2], I)
    if k == "or":   return ext(C[1], I) | ext(C[2], I)
    R = I["roles"].get(C[1], set()); F = ext(C[2], I)
    if k == "some": return {x for x in D if any((x, y) in R and y in F for y in D)}
    if k == "only": return {x for x in D if all((x, y) not in R or y in F for y in D)}

A = lambda n: ("atom", n)
TOP = ("top",)
some = lambda r, c: ("some", r, c)
only = lambda r, c: ("only", r, c)
neg = lambda c: ("not", c)
conj = lambda a, b: ("and", a, b)

def models(tbox, abox, individuals, concept_names, role_names):
    D = list(individuals)                       # UNA + 영역 = 개체들 (학습용 단순화)
    pairs = [(a, b) for a in D for b in D]
    for cbits in product(*[list(product([0, 1], repeat=len(D))) for _ in concept_names]):
        concepts = {c: {d for d, b in zip(D, bits) if b} for c, bits in zip(concept_names, cbits)}
        for rbits in product(*[list(product([0, 1], repeat=len(pairs))) for _ in role_names]):
            roles = {r: {p for p, b in zip(pairs, bits) if b} for r, bits in zip(role_names, rbits)}
            I = {"domain": set(D), "concepts": concepts, "roles": roles}
            if all(ext(c, I) <= ext(d, I) for (c, d) in tbox) and \
               all((a in ext(c, I)) if kind == "type" else ((a, c) in I["roles"][r])
                   for (kind, a, r, c) in abox):
                yield I

def answer(query_concept, individual, model_list):
    vals = {individual in ext(query_concept, I) for I in model_list}
    return "예" if vals == {True} else ("아니오" if vals == {False} else "모름")

# %% [markdown]
# 이제 작은 지식 베이스를 만듭니다.
# - TBox: "무언가를 자를 수 있는 것은 장치다" (∃canCut.⊤ ⊑ Device)
# - ABox: saw1은 pipe1을 자를 수 있다. pipe1은 강철이다.
# - wall1은 영역에 있지만 아무 정보도 없다.

# %%
individuals = ["saw1", "pipe1", "wall1"]
tbox = [(some("canCut", TOP), A("Device"))]
abox = [("role", "saw1", "canCut", "pipe1"),
        ("type", "pipe1", None, A("Steel"))]

M = list(models(tbox, abox, individuals, ["Device", "Steel"], ["canCut"]))
print(f"이 지식 베이스의 모형 수: {len(M)}개")

questions = [
    ("saw1은 장치인가?", A("Device"), "saw1"),
    ("pipe1은 강철인가?", A("Steel"), "pipe1"),
    ("wall1은 강철인가?", A("Steel"), "wall1"),
    ("wall1은 강철이 아닌가?", neg(A("Steel")), "wall1"),
    ("saw1이 자르는 것은 모두 강철인가? (∀canCut.Steel)", only("canCut", A("Steel")), "saw1"),
    ("saw1은 강철을 자를 수 있는가? (∃canCut.Steel)", some("canCut", A("Steel")), "saw1"),
]
for q, C, a in questions:
    print(f"  {q:45s} → {answer(C, a, M)}")

# %% [markdown]
# **결과 읽기.**
# - "saw1은 장치인가?" → **예.** 모든 모형에서 saw1은 무언가를 자르므로 TBox에 의해 장치입니다. 아무도 적지 않았지만 **추론**되었습니다.
# - "wall1은 강철인가?" → **모름.** "wall1은 강철이 아닌가?"도 **모름.** wall1이 강철인 모형도, 아닌 모형도 지식 베이스와 모순되지 않습니다.
# - "saw1이 자르는 것은 모두 강철인가?" → **모름.** saw1이 wall1도 자르고 wall1이 강철이 아닌 모형이 가능하기 때문입니다.
#
# 이것이 **열린 세계 가정**입니다. 지식 베이스에 적혀 있지 않은 것은 거짓이 아니라 **알려지지 않은 것**입니다.

# %% [markdown]
# ## 4. 실습 2: 같은 데이터, 데이터베이스의 답
#
# 이번에는 같은 ABox를 데이터베이스처럼 다뤄 봅시다. 데이터베이스는 **닫힌 세계 가정(CWA)**을 씁니다. 저장된 것만이 참이고, 나머지는 모두 거짓입니다.
# 이것은 수학적으로는 **하나의 해석**(ABox에 적힌 것만 참인 최소 해석)에서 질문을 평가하는 것과 같습니다.

# %%
db = {"domain": set(individuals),
      "concepts": {"Steel": {"pipe1"}, "Device": set()},      # Device는 저장되어 있지 않다
      "roles": {"canCut": {("saw1", "pipe1")}}}

def db_answer(C, a): return "예" if a in ext(C, db) else "아니오"

print(f"{'질문':45s} {'OWA(추론기)':>10s} {'CWA(DB)':>8s}")
for q, C, a in questions:
    print(f"  {q:43s} {answer(C, a, M):>10s} {db_answer(C, a):>8s}")

# %% [markdown]
# 표를 나란히 보면 차이가 선명합니다.
#
# 1. **"saw1은 장치인가?"** — DB는 "아니오"(저장 안 됨), 추론기는 "예"(TBox로 추론). 데이터베이스는 스키마 제약을 **추론에 쓰지 않습니다**.
# 2. **"wall1은 강철이 아닌가?"** — DB는 "예"(저장 안 됐으니 아님), 추론기는 "모름".
# 3. **"saw1이 자르는 것은 모두 강철인가?"** — DB는 "예", 추론기는 "모름".
#
# 어느 쪽이 맞을까요? **둘 다 맞습니다. 다른 질문에 답하고 있을 뿐입니다.**
# - DB: "**우리가 기록한 바에 따르면** 그런가?" → 재고 관리, 회계처럼 기록이 완전하다고 볼 수 있을 때 적합
# - 추론기: "**우리가 아는 것으로부터 반드시** 그런가?" → 여러 출처의 불완전한 지식을 합칠 때 적합(웹, 연구, 지식 통합)

# %% [markdown]
# ### 언제 어느 가정을 써야 하나
#
# | 상황 | 적합한 가정 | 이유 |
# |---|---|---|
# | 사내 자산 대장: "등록된 톱이 몇 대인가?" | CWA | 대장이 완전하다는 것이 업무 전제 |
# | 문헌에서 모은 재료 물성: "이 합금은 방사화되지 않는가?" | OWA | 기록이 없다고 성질이 없는 게 아님 |
# | 여러 협력사의 장비 데이터 통합 | OWA | 각 출처가 부분적 |
# | 작업 허가서 필수 항목 검사: "허가 번호가 있는가?" | CWA (검증) | 기록에 없으면 문제 |
#
# 마지막 줄처럼 **같은 시스템에서도 둘이 모두 필요합니다.** 추론은 OWA(OWL)로 하고, 데이터 검증은 CWA 방식(SHACL, 25~26장)으로 하는 것이 현대 시맨틱 웹의 표준적인 분업입니다.

# %% [markdown]
# ## 5. 실습 3: 부정적 지식을 명시하면
#
# OWA에서 "아니오"를 얻으려면 **부정적 지식**을 명시해야 합니다(12장 실습 3과 같은 원리).
# "와이어 톱은 콘크리트가 아니다"처럼 서로소 공리를 추가하거나, 개체에 대해 직접 부정을 단언해 봅시다.

# %%
abox2 = abox + [("type", "wall1", None, neg(A("Steel")))]          # wall1은 강철이 아니다
M2 = list(models(tbox, abox2, individuals, ["Device", "Steel"], ["canCut"]))
print("wall1이 강철이 아니라고 단언한 뒤")
for q, C, a in questions[2:5]:
    print(f"  {q:45s} → {answer(C, a, M2)}")

# %% [markdown]
# wall1에 대한 질문은 이제 확정적으로 답이 나옵니다. 그러나 "saw1이 자르는 것은 모두 강철인가?"는 **여전히 모름**입니다.
# 왜일까요? saw1이 wall1을 자르는 모형이 아직 가능하기 때문입니다. saw1이 자르는 것이 **pipe1뿐**이라는 정보는 어디에도 없습니다.
#
# 닫힌 세계의 "saw1이 자르는 것은 저장된 것뿐"이라는 가정을 OWA에서 표현하려면, "saw1이 자르는 것은 정확히 1개다"(수 제한, ≤1 canCut) 같은 공리가 필요합니다.
# 이처럼 **"이것이 전부다"라는 지식은 OWA에서 명시하기 가장 어려운 종류**입니다.

# %% [markdown]
# ## 6. 고유 이름 가정 (UNA)
#
# 데이터베이스에서 기본 키가 다르면 다른 행입니다. 이것이 **고유 이름 가정(Unique Name Assumption)**입니다. 다른 이름 = 다른 대상.
# OWL은 UNA를 **쓰지 않습니다**. 10장의 샛별/개밥바라기처럼, 다른 이름이 같은 대상을 가리킬 수 있기 때문입니다.
#
# 이 차이를 확인하기 위해, 이번에는 개체 이름이 영역의 **같은 원소를 가리킬 수도 있는** 해석을 허용해 봅시다.

# %%
def models_no_una(abox_types, names, concept_names, domain_size=3):
    D = [f"d{i}" for i in range(domain_size)]
    for mapping in product(D, repeat=len(names)):
        name_of = dict(zip(names, mapping))
        for cbits in product(*[list(product([0, 1], repeat=len(D))) for _ in concept_names]):
            concepts = {c: {d for d, b in zip(D, bits) if b} for c, bits in zip(concept_names, cbits)}
            I = {"domain": set(D), "concepts": concepts, "roles": {}, "names": name_of}
            if all(name_of[a] in ext(C, I) for (a, C) in abox_types):
                yield I

names = ["asset_0042", "field_saw1"]
kb_types = [("asset_0042", A("WireSaw")), ("field_saw1", A("WireSaw"))]
M3 = list(models_no_una(kb_types, names, ["WireSaw"]))
same = {I["names"]["asset_0042"] == I["names"]["field_saw1"] for I in M3}
print("asset_0042와 field_saw1이 같은 대상인가?",
      "예" if same == {True} else ("아니오" if same == {False} else "모름"))

# %% [markdown]
# UNA가 없으면, 두 기록이 같은 톱인지는 **모름**입니다. 같은 톱을 가리키는 모형도, 다른 톱을 가리키는 모형도 가능합니다.
# - 같다는 것을 알려면: 동일성 근거가 필요합니다(같은 일련번호 + "일련번호는 동일성 기준" 공리 → `sameAs` 추론, 24장).
# - 다르다는 것을 알려면: `differentFrom`을 명시해야 합니다.
#
# 이 성질이 32장의 LLM 검증에서 중요해집니다. "op2는 saw_B를 썼다"는 주장이 "op2는 torch1을 썼다"는 기록과 모순인지 판단하려면, saw_B와 torch1이 **다르다**는 것을 명시해야 합니다. 그렇지 않으면 추론기는 "아, saw_B와 torch1은 같은 장치구나"라고 결론 내립니다.

# %% [markdown]
# ## 7. 정리: 데이터베이스 vs 온톨로지
#
# | | 데이터베이스 | 서술논리 / OWL |
# |---|---|---|
# | 세계 가정 | 닫힌 세계 (CWA) | 열린 세계 (OWA) |
# | 이름 | 고유 이름 가정 (UNA) | UNA 없음 |
# | 스키마/TBox의 역할 | 저장 제약 (어기면 거부) | 추론 규칙 (새 사실 도출) |
# | 질문의 의미 | 이 하나의 데이터에서 참인가? | 모든 모형에서 참인가? |
# | 답 | 예 / 아니오 | 예 / 아니오 / **모름** |
# | 모순 처리 | 입력 거부 | 지식 베이스 비일관 → 모든 것이 따라 나옴 |
# | 강점 | 완전한 기록, 빠른 집계 | 불완전한 지식 통합, 의미 기반 추론 |

# %% [markdown]
# ## 핵심 정리
#
# 1. 지식 베이스 = **TBox**(개념 공리, 본질) + **ABox**(개체 단언, 존재).
# 2. 추론 과제(일관성, 포섭, 인스턴스 판정, 분류, 실현)는 모두 **모형**으로 정의되며, 결국 **일관성 검사로 환원**된다.
# 3. **OWA**: 적혀 있지 않은 것은 '모름'. **CWA**: 적혀 있지 않은 것은 '거짓'. 둘은 서로 다른 질문에 답한다.
# 4. OWA에서 "아니오"를 얻으려면 **부정적 지식**(서로소, 부정 단언, 수 제한)을 명시해야 한다. "이것이 전부다"는 가장 표현하기 어렵다.
# 5. OWL은 **UNA를 쓰지 않는다.** 같음·다름 모두 근거나 명시가 필요하다.
# 6. 현대적 분업: **추론은 OWA(OWL), 검증은 CWA(SHACL).**
#
# ## 생각해 볼 질문
#
# 1. 방사선 관리 구역 출입 기록 시스템은 CWA와 OWA 중 무엇을 가정해야 하는가? "출입 기록이 없다"는 "출입하지 않았다"를 뜻하는가?
# 2. LLM에게 "이 문서에 언급되지 않은 장비는 없다고 보고 답하라"고 지시하는 것은 어떤 가정을 강제하는 것인가?
#
# ## 연습문제
#
# **문제 14-1.** TBox에 `Steel ⊑ ¬Device`(강철은 장치가 아니다)를 추가하고(포함 공리 `(A("Steel"), neg(A("Device")))`), 모형 수와 각 질문의 답이 어떻게 바뀌는지 확인하세요. 특히 "saw1은 강철인가?"의 답을 예상해 보세요.
#
# **문제 14-2.** ABox에 `("role", "saw1", "canCut", "saw1")`처럼 이상한 단언을 넣으면 어떤 추론이 나오는지 확인하세요. 이런 데이터를 막으려면 TBox 공리와 SHACL 중 무엇이 적합할까요?
#
# **문제 14-3.** 6절의 `kb_types`에서 field_saw1의 단언을 `("field_saw1", neg(A("WireSaw")))`(와이어 톱이 아니다)로 바꾸면 두 이름이 같은 대상인지에 대한 답이 어떻게 바뀌나요? 라이프니츠 법칙(10장)으로 설명해 보세요.

# %%
# 문제 14-1 ~ 14-3 풀이 공간
