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
# # 12. 1차 논리와 모형 — 철학을 계산 가능한 형식으로
#
# **학습 목표**
# - 1차 논리의 문법(항, 술어, 연결사, 양화사)과 의미(해석, 만족)를 구분할 수 있다.
# - **만족 가능성, 타당성, 함축(귀결)**을 '모형' 개념으로 정의하고, 작은 영역에서 직접 계산할 수 있다.
# - "공리로부터 따라 나온다(⊨)"가 정확히 무슨 뜻인지 이해한다. 이것이 모든 추론기가 하는 일의 정의다.
# - 1차 논리가 왜 그대로는 온톨로지 언어로 쓰기 어려운지(결정 불가능성) 알고, 서술논리가 등장하는 이유를 설명할 수 있다.
#
# ---
#
# ## 들어가며
#
# Part I에서 철학적 구분을 여러 번 '논리 형식'으로 옮겼습니다. 존재는 ∃(01, 08장), 부분 관계의 공리(09장), 사건 의미론(11장).
# 이 장에서는 그 도구인 **1차 논리(first-order logic, FOL)**를 제대로 정리합니다.
#
# 가장 중요한 개념은 **모형(model)**입니다.
# 공학 온톨로지에서 "추론기가 새 사실을 알아냈다"는 말의 정확한 뜻은 이것입니다.
# **"공리를 참으로 만드는 모든 모형에서, 그 사실도 참이다."**
# 이 문장을 정확히 이해하면 Part II~III의 모든 추론(분류, 일관성 검사, 열린 세계 가정)이 하나로 이어집니다.

# %% [markdown]
# ## 1. 문법: 무엇을 쓸 수 있는가
#
# **어휘(signature)**
# - **상수**: 특정 대상의 이름. `saw1`, `kim`
# - **술어**: 대상의 성질이나 관계. `WireSaw(x)` (1항), `partOf(x, y)` (2항)
# - **변항**: `x`, `y`, `z` — 대상의 자리
#
# **공식(formula)**
# - 원자 공식: `WireSaw(saw1)`, `partOf(x, y)`, `x = y`
# - 연결사: ¬A, A ∧ B, A ∨ B, A → B, A ↔ B
# - 양화사: ∀x A (모든 x에 대해 A), ∃x A (어떤 x가 있어 A)
#
# '1차'라는 이름은 양화사가 **대상**에만 걸린다는 뜻입니다. "모든 **성질** P에 대해"처럼 술어에 양화하면 2차 논리가 됩니다.
# 07장의 메타클래스 문제(클래스에 대한 성질)는 1차 논리의 경계를 건드리는 문제였습니다.
#
# **문장(sentence)**: 자유 변항이 없는 공식. `∀x (WireSaw(x) → CuttingDevice(x))`는 문장, `WireSaw(x)`는 문장이 아닙니다(x가 무엇인지 정해지지 않음).

# %% [markdown]
# ## 2. 의미: 해석과 만족
#
# 문장 자체는 참도 거짓도 아닙니다. **해석(interpretation, 구조)**이 주어져야 참/거짓이 정해집니다.
#
# 해석 𝓘 = (Δ, ·ᴵ)
# - **Δ (영역, domain)**: 대상들의 비어 있지 않은 집합
# - **상수**의 해석: cᴵ ∈ Δ — 이름이 가리키는 대상
# - **1항 술어**의 해석: Pᴵ ⊆ Δ — 그 성질을 가진 대상들
# - **2항 술어**의 해석: Rᴵ ⊆ Δ × Δ — 그 관계에 있는 쌍들
#
# 해석 𝓘가 문장 φ를 참으로 만들면 **𝓘 ⊨ φ** ("𝓘가 φ를 만족한다", "𝓘는 φ의 모형이다")라고 씁니다.
#
# 08장에서 만든 평가기가 바로 "𝓘 ⊨ φ인가?"를 계산하는 함수였습니다. 여기서는 조금 더 다듬습니다.

# %%
from itertools import product

def holds(f, I, env=None):
    """해석 I에서 공식 f가 참인가 (환경 env는 변항의 값)."""
    env = env or {}
    op = f[0]
    val = lambda t: env.get(t, I.get("const", {}).get(t, t))
    if op == "pred":
        _, P, *args = f
        vals = tuple(val(a) for a in args)
        return (vals[0] if len(vals) == 1 else vals) in I["pred"].get(P, set())
    if op == "eq":     return val(f[1]) == val(f[2])
    if op == "not":    return not holds(f[1], I, env)
    if op == "and":    return holds(f[1], I, env) and holds(f[2], I, env)
    if op == "or":     return holds(f[1], I, env) or holds(f[2], I, env)
    if op == "implies": return (not holds(f[1], I, env)) or holds(f[2], I, env)
    if op == "iff":    return holds(f[1], I, env) == holds(f[2], I, env)
    if op == "forall": return all(holds(f[2], I, {**env, f[1]: d}) for d in I["domain"])
    if op == "exists": return any(holds(f[2], I, {**env, f[1]: d}) for d in I["domain"])
    raise ValueError(op)

# 공식을 읽기 좋게 출력하는 함수
def show(f):
    op = f[0]
    if op == "pred":   return f"{f[1]}({', '.join(f[2:])})"
    if op == "eq":     return f"{f[1]} = {f[2]}"
    if op == "not":    return f"¬{show(f[1])}"
    sym = {"and": "∧", "or": "∨", "implies": "→", "iff": "↔"}
    if op in sym:      return f"({show(f[1])} {sym[op]} {show(f[2])})"
    if op == "forall": return f"∀{f[1]} {show(f[2])}"
    if op == "exists": return f"∃{f[1]} {show(f[2])}"

# 편의 생성자
P = lambda name, *args: ("pred", name, *args)
Not = lambda a: ("not", a)
And = lambda a, b: ("and", a, b)
Or = lambda a, b: ("or", a, b)
Imp = lambda a, b: ("implies", a, b)
All = lambda v, a: ("forall", v, a)
Ex = lambda v, a: ("exists", v, a)

I1 = {
    "domain": {"saw1", "torch1", "wall3"},
    "const": {},
    "pred": {"WireSaw": {"saw1"}, "CuttingDevice": {"saw1", "torch1"}, "Concrete": {"wall3"},
             "canCut": {("saw1", "wall3")}},
}

sentences = [
    All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
    Ex("x", And(P("CuttingDevice", "x"), Not(P("WireSaw", "x")))),
    All("x", Imp(P("CuttingDevice", "x"), Ex("y", P("canCut", "x", "y")))),
    All("x", Imp(P("Concrete", "x"), Ex("y", P("canCut", "y", "x")))),
]
for s in sentences:
    print(f"I1 ⊨ {show(s):55s} ? {holds(s, I1)}")

# %% [markdown]
# **결과 읽기.**
# 1. "모든 와이어 톱은 절단 장치다" — I1에서 참.
# 2. "와이어 톱이 아닌 절단 장치가 있다" — torch1이 있으니 참.
# 3. "모든 절단 장치는 무언가를 자를 수 있다" — torch1은 아무것도 자르지 않으므로 **거짓**.
# 4. "모든 콘크리트는 무언가에 의해 잘릴 수 있다" — 참.
#
# 3번에서 양화사의 **순서**를 주목하세요. ∀x ∃y는 "각 x마다 (x마다 다를 수 있는) y가 있다"이고, ∃y ∀x는 "모든 x에 공통인 y 하나가 있다"로 전혀 다릅니다.

# %% [markdown]
# ## 3. 세 가지 핵심 개념: 만족 가능성, 타당성, 함축
#
# 이제 '하나의 해석'에서 '모든 해석'으로 시야를 넓힙니다.
#
# - **만족 가능 (satisfiable)**: φ를 참으로 만드는 해석이 **적어도 하나** 있다. → "모순이 아니다"
# - **타당 (valid)**: φ가 **모든** 해석에서 참이다. → "논리적 진리"
# - **함축 (entailment)**: 공리 집합 Γ의 모든 모형이 φ의 모형이기도 하다. **Γ ⊨ φ**
#   → "Γ가 참이라면 φ도 반드시 참이다"
#
# 세 개념은 서로 연결되어 있습니다.
# - Γ ⊨ φ  ⟺  Γ ∪ {¬φ}가 **만족 불가능**
#
# 이 마지막 관계가 16장 타블로 추론기의 원리입니다. "φ가 따라 나오는지" 알고 싶으면, "Γ와 ¬φ를 동시에 참으로 만드는 해석을 찾아보고, 그런 해석이 없음을 보이면" 됩니다.

# %% [markdown]
# ### 실습 1: 작은 영역에서 모든 해석을 열거하기
#
# 진짜 '모든 해석'은 무한히 많습니다(영역 크기에 제한이 없으므로). 하지만 학습을 위해 **영역 크기를 1~3으로 제한**하고 모든 해석을 열거해 봅시다.
# 이렇게 하면 "모든 모형에서 참"을 눈으로 확인할 수 있습니다. (작은 영역에서 반례가 없다고 해서 일반적으로 타당한 것은 아니라는 점은 주의하세요.)

# %%
def all_interpretations(unary, binary, max_size=2):
    """주어진 술어 어휘에 대해 영역 크기 1..max_size의 모든 해석을 생성한다."""
    for n in range(1, max_size + 1):
        D = [f"d{i}" for i in range(n)]
        pairs = [(a, b) for a in D for b in D]
        unary_choices = [list(product([0, 1], repeat=n)) for _ in unary]
        binary_choices = [list(product([0, 1], repeat=len(pairs))) for _ in binary]
        for ub in product(*unary_choices):
            for bb in product(*binary_choices):
                pred = {}
                for name, bits in zip(unary, ub):
                    pred[name] = {d for d, b in zip(D, bits) if b}
                for name, bits in zip(binary, bb):
                    pred[name] = {p for p, b in zip(pairs, bits) if b}
                yield {"domain": set(D), "const": {}, "pred": pred}

def entails(gamma, phi, unary, binary, max_size=2):
    """Γ ⊨ φ 를 작은 영역에서 검사. 반례 해석이 있으면 돌려준다."""
    count = 0
    for I in all_interpretations(unary, binary, max_size):
        if all(holds(g, I) for g in gamma):
            count += 1
            if not holds(phi, I):
                return False, I, count
    return True, None, count

def satisfiable(gamma, unary, binary, max_size=2):
    for I in all_interpretations(unary, binary, max_size):
        if all(holds(g, I) for g in gamma):
            return True, I
    return False, None

# %% [markdown]
# ### 실습 2: 함축 확인 — 삼단논법
#
# 아리스토텔레스의 고전적 삼단논법(Barbara)을 확인해 봅시다.
# - 모든 와이어 톱은 절단 장치다.
# - 모든 절단 장치는 장비다.
# - ⊨ 모든 와이어 톱은 장비다.

# %%
gamma = [All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
         All("x", Imp(P("CuttingDevice", "x"), P("Equipment", "x")))]
phi = All("x", Imp(P("WireSaw", "x"), P("Equipment", "x")))
ok, counter, n_models = entails(gamma, phi, ["WireSaw", "CuttingDevice", "Equipment"], [], max_size=3)
print(f"Γ ⊨ {show(phi)} ? {ok}  (Γ를 만족하는 해석 {n_models}개를 모두 확인)")

# 반대 방향은?
phi2 = All("x", Imp(P("Equipment", "x"), P("WireSaw", "x")))
ok2, counter2, _ = entails(gamma, phi2, ["WireSaw", "CuttingDevice", "Equipment"], [], max_size=3)
print(f"Γ ⊨ {show(phi2)} ? {ok2}")
print("   반례 해석:", {k: sorted(v) for k, v in counter2["pred"].items()}, "영역:", sorted(counter2["domain"]))

# %% [markdown]
# 첫 번째는 Γ를 만족하는 모든 해석에서 참이므로 **함축됩니다.**
# 두 번째("모든 장비는 와이어 톱이다")는 반례 해석이 있습니다. 와이어 톱이 아닌 장비가 있는 해석이 Γ와 모순되지 않기 때문입니다. 그래서 **함축되지 않습니다.**
#
# 반례 해석을 보여 줄 수 있다는 것이 중요합니다. "왜 이건 추론되지 않나요?"라는 질문에 "이런 세계가 가능하기 때문입니다"라고 답할 수 있습니다.

# %% [markdown]
# ### 실습 3: 함축되지 않음 ≠ 거짓 (열린 세계의 씨앗)
#
# Γ에 "saw1은 와이어 톱이다"를 넣고, "saw1은 플라즈마 토치가 아니다"가 따라 나오는지 물어봅시다.

# %%
I_const = lambda I: {**I, "const": {"saw1": "d0"}}

gamma3 = [P("WireSaw", "saw1"), All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x")))]
query_pos = P("PlasmaTorch", "saw1")
query_neg = Not(P("PlasmaTorch", "saw1"))

def entails_c(gamma, phi, unary, binary, max_size=2):
    for I in all_interpretations(unary, binary, max_size):
        I = I_const(I)
        if all(holds(g, I) for g in gamma) and not holds(phi, I):
            return False
    return True

U = ["WireSaw", "CuttingDevice", "PlasmaTorch"]
print("Γ ⊨ PlasmaTorch(saw1) ?  ", entails_c(gamma3, query_pos, U, []))
print("Γ ⊨ ¬PlasmaTorch(saw1) ? ", entails_c(gamma3, query_neg, U, []))

gamma4 = gamma3 + [All("x", Not(And(P("WireSaw", "x"), P("PlasmaTorch", "x"))))]   # 서로소 공리 추가
print("\n서로소 공리 추가 후")
print("Γ' ⊨ ¬PlasmaTorch(saw1) ?", entails_c(gamma4, query_neg, U, []))

# %% [markdown]
# **결과 읽기.** 처음에는 PlasmaTorch(saw1)도, ¬PlasmaTorch(saw1)도 함축되지 않습니다. **모릅니다.**
# saw1이 와이어 톱이면서 플라즈마 토치이기도 한 해석이 Γ와 모순되지 않기 때문입니다(공리가 그걸 막지 않음).
# "와이어 톱과 플라즈마 토치는 겹치지 않는다"는 **서로소 공리**를 추가해야 비로소 "saw1은 플라즈마 토치가 아니다"가 따라 나옵니다.
#
# 이것이 14장에서 자세히 다룰 **열린 세계 가정**의 논리적 뿌리입니다. 1차 논리의 함축은 본래 열린 세계입니다.
# 데이터베이스는 "적혀 있지 않으면 거짓"(닫힌 세계)이라고 가정하지만, 논리는 "공리가 배제하지 않으면 가능"이라고 봅니다.
# 그래서 온톨로지를 만들 때 **부정적 지식(서로소, 불가능성)을 명시**하는 것이 중요합니다.

# %% [markdown]
# ### 실습 4: 만족 불가능 = 모순
#
# 이번에는 서로 모순되는 공리 집합을 만들어 봅시다.

# %%
gamma5 = [
    All("x", Imp(P("WireSaw", "x"), P("CuttingDevice", "x"))),
    All("x", Not(And(P("CuttingDevice", "x"), P("Furniture", "x")))),
    Ex("x", And(P("WireSaw", "x"), P("Furniture", "x"))),             # "가구이기도 한 와이어 톱이 있다"
]
sat, model = satisfiable(gamma5, ["WireSaw", "CuttingDevice", "Furniture"], [], max_size=3)
print("만족 가능한가?", sat)

# %% [markdown]
# 와이어 톱은 절단 장치이고, 절단 장치는 가구가 아닌데, 가구인 와이어 톱이 있다 — **어떤 해석도 이 셋을 동시에 참으로 만들 수 없습니다.**
# 만족 불가능한 공리 집합에서는 **아무 문장이나** 함축됩니다(모형이 하나도 없으니 "모든 모형에서 참"이 공허하게 성립). 이것을 '폭발 원리'라고 합니다.
# 그래서 추론기는 다른 일을 하기 전에 반드시 **일관성(consistency)**부터 검사합니다(24장 OWL 불일치 탐지).

# %% [markdown]
# ## 4. 왜 1차 논리를 그대로 쓰지 않는가
#
# 1차 논리는 표현력이 매우 큽니다. 그런데 큰 약점이 있습니다.
#
# - **결정 불가능성 (undecidability)**: 처치와 튜링(1936)이 증명했듯이, 임의의 1차 문장이 타당한지 판정하는 알고리즘은 존재하지 않습니다.
#   추론기에 질문을 던졌을 때 **영원히 답이 안 나올 수** 있습니다.
# - 우리의 열거 방식도 영역 크기를 제한했기 때문에 끝난 것입니다. 일반적으로는 무한히 많은 영역 크기를 확인해야 합니다.
#
# 온톨로지 시스템은 "질문하면 반드시 답이 나오는" 보장이 필요합니다. 그래서 1차 논리의 **결정 가능한 조각(fragment)**을 찾게 되었고, 그 대표가 **서술논리(Description Logic)**입니다.
#
# | 논리 | 표현력 | 추론 |
# |---|---|---|
# | 명제 논리 | 낮음 (양화 없음) | 결정 가능 (NP-완전) |
# | 서술논리 (ALC, SROIQ…) | 중간 (1항·2항 술어, 제한된 양화) | **결정 가능** |
# | 1차 논리 | 높음 | 결정 불가능 |
# | 2차 논리 | 매우 높음 | 완전한 증명 체계조차 없음 |
#
# 서술논리는 이렇게 1차 논리를 제한합니다.
# - 술어는 **1항(개념)**과 **2항(역할)**만
# - 양화는 **관계를 따라가는 형태**만: ∃r.C = ∃y (r(x, y) ∧ C(y)), ∀r.C = ∀y (r(x, y) → C(y))
# - 변항을 겉으로 쓰지 않음 (변항이 하나만 있는 것처럼 동작)
#
# 이 제한 덕분에 추론이 반드시 끝납니다. 13장에서 서술논리를 시작합니다.

# %% [markdown]
# ### 미리 보기: 서술논리 공식을 1차 논리로 옮기기
#
# 서술논리는 1차 논리의 '줄임 표기'처럼 볼 수 있습니다. 번역 함수를 만들어 두면 13장에서 두 표기를 오가며 이해하기 쉽습니다.

# %%
def dl_to_fol(concept, var="x", depth=0):
    """간단한 서술논리 개념을 1차 논리 문자열로 번역."""
    kind = concept[0]
    nxt = "y" if var == "x" else ("z" if var == "y" else "w")
    if kind == "atom":   return f"{concept[1]}({var})"
    if kind == "not":    return f"¬{dl_to_fol(concept[1], var)}"
    if kind == "and":    return f"({dl_to_fol(concept[1], var)} ∧ {dl_to_fol(concept[2], var)})"
    if kind == "or":     return f"({dl_to_fol(concept[1], var)} ∨ {dl_to_fol(concept[2], var)})"
    if kind == "some":   return f"∃{nxt} ({concept[1]}({var}, {nxt}) ∧ {dl_to_fol(concept[2], nxt)})"
    if kind == "only":   return f"∀{nxt} ({concept[1]}({var}, {nxt}) → {dl_to_fol(concept[2], nxt)})"

examples = {
    "WireSaw ⊓ ∃hasPart.Wire": ("and", ("atom", "WireSaw"), ("some", "hasPart", ("atom", "Wire"))),
    "∀canCut.Steel": ("only", "canCut", ("atom", "Steel")),
    "∃hasPart.(Wire ⊓ ∃hasPart.Bead)": ("some", "hasPart", ("and", ("atom", "Wire"), ("some", "hasPart", ("atom", "Bead")))),
}
for dl, c in examples.items():
    print(f"{dl:35s}  ≡  {dl_to_fol(c)}")

# %% [markdown]
# ## 핵심 정리
#
# 1. 1차 논리 = 상수·술어·변항·연결사·양화사(대상에 대해서만). 문장은 해석이 주어져야 참/거짓이 정해진다.
# 2. 해석 = 영역 Δ + 이름·술어의 외연. 𝓘 ⊨ φ는 "𝓘가 φ의 모형이다".
# 3. **만족 가능**(모형이 하나라도 있음), **타당**(모든 해석에서 참), **함축** Γ ⊨ φ(Γ의 모든 모형에서 φ가 참).
# 4. Γ ⊨ φ ⟺ Γ ∪ {¬φ} 만족 불가능. 반례 해석이 함축되지 않는 이유를 보여 준다.
# 5. 함축되지 않음 ≠ 거짓. 부정적 지식은 **명시해야** 따라 나온다(열린 세계의 뿌리).
# 6. 1차 논리는 결정 불가능하다 → 결정 가능한 조각인 **서술논리**를 쓴다.
#
# ## 생각해 볼 질문
#
# 1. "작은 영역에서 반례가 없으면 타당하다"고 가정하면 어떤 오류가 생길 수 있을까? 영역이 커야만 반례가 나오는 문장을 생각해 볼 수 있는가?
# 2. 데이터베이스 질의(SQL)는 하나의 해석(현재 데이터)에서의 참을 계산하고, 추론기는 모든 모형에서의 참을 계산한다. 업무에서 각각 언제 필요한가?
#
# ## 연습문제
#
# **문제 12-1.** 2항 술어 `partOf`에 대해, 09장의 반사성·반대칭성·추이성 공리를 Γ로 두고 "∀x∀y (partOf(x,y) ∧ partOf(y,x) → x=y)"가 함축되는지, "∀x∀y (partOf(x,y) → partOf(y,x))"는 함축되지 않는지 `entails`로 확인하세요. (힌트: `binary=["partOf"]`, 등호는 `("eq", "x", "y")`)
#
# **문제 12-2.** ∀x ∃y canCut(x, y)와 ∃y ∀x canCut(x, y) 중 어느 것이 다른 것을 함축하는지 확인하고, 함축되지 않는 방향의 반례 해석을 출력하세요.

# %%
# 문제 12-1, 12-2 풀이 공간
