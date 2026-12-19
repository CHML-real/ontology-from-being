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
# # 13. 서술논리 ALC — 개념을 집합으로 계산하기
#
# **학습 목표**
# - 서술논리(DL)의 기본 요소인 **개념(concept)**, **역할(role)**, **개체(individual)**를 이해한다.
# - ALC의 개념 생성자(⊤, ⊥, ¬, ⊓, ⊔, ∃r.C, ∀r.C)의 **집합 의미론**을 정확히 알고, 해석기(evaluator)를 직접 구현한다.
# - `∀r.C`의 **공허한 참**을 직접 확인하고, 왜 OWL 초보자가 가장 많이 틀리는 지점인지 이해한다.
# - 드모르간 법칙, ∃/∀ 쌍대성 같은 개념 동치를 무작위 해석으로 검증하고, **부정 정규형(NNF)** 변환을 구현한다.
# - ALC, SHOIN, SROIQ 같은 **서술논리 이름의 뜻**을 읽을 수 있다(OWL 2 = SROIQ(D)).
#
# ---
#
# ## 들어가며
#
# 12장 끝에서 본 것처럼, 서술논리는 1차 논리를 **결정 가능하게** 제한한 것입니다.
# 1980년대 KL-ONE이라는 지식 표현 시스템에서 출발했고, 1990년대에 논리적 기반이 정리되어, 2004년 W3C의 OWL, 2009년 OWL 2의 기반이 되었습니다.
#
# 서술논리의 핵심 발상은 이렇습니다. 변항을 겉으로 쓰지 말고, **개념(클래스)을 조립해서** 말하자.
# - 1차 논리: `∃y (hasPart(x, y) ∧ Wire(y))`
# - 서술논리: `∃hasPart.Wire` — "와이어를 부분으로 가진 것들"이라는 **개념**
#
# 이렇게 하면 05장의 "유 + 종차" 정의가 그대로 공식이 됩니다.
# `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`

# %% [markdown]
# ## 1. 세 가지 기본 요소
#
# | DL 용어 | 1차 논리 | 철학 (Part I) | OWL |
# |---|---|---|---|
# | 개념 (concept) | 1항 술어 | 보편자, 종류, 성질 | Class |
# | 역할 (role) | 2항 술어 | 관계 | ObjectProperty |
# | 개체 (individual) | 상수 | 개별자 | Individual |
#
# 개념에는 **원자 개념**(이름만 있는 것: `Wire`, `Person`)과 **복합 개념**(생성자로 조립한 것: `Wire ⊓ ∃hasPart.Bead`)이 있습니다.

# %% [markdown]
# ## 2. ALC의 문법과 의미
#
# ALC는 'Attributive Language with Complements'의 약자로, 가장 기본적인 '완전한 부울 연산이 있는' 서술논리입니다.
#
# 해석 𝓘 = (Δᴵ, ·ᴵ)에서 각 개념은 Δᴵ의 **부분집합**으로, 각 역할은 Δᴵ × Δᴵ의 **부분집합**으로 해석됩니다.
#
# | 생성자 | 읽기 | 의미 (집합) |
# |---|---|---|
# | ⊤ | 모든 것 (Thing) | Δᴵ |
# | ⊥ | 아무것도 아님 (Nothing) | ∅ |
# | A | 원자 개념 | Aᴵ ⊆ Δᴵ |
# | ¬C | C가 아닌 것 | Δᴵ \ Cᴵ |
# | C ⊓ D | C이면서 D인 것 | Cᴵ ∩ Dᴵ |
# | C ⊔ D | C이거나 D인 것 | Cᴵ ∪ Dᴵ |
# | ∃r.C | r로 연결된 C가 **적어도 하나** 있는 것 | { x \| ∃y. (x,y)∈rᴵ ∧ y∈Cᴵ } |
# | ∀r.C | r로 연결된 것이 **모두** C인 것 | { x \| ∀y. (x,y)∈rᴵ → y∈Cᴵ } |
#
# ∃r.C를 **존재 제한(existential restriction)**, ∀r.C를 **값 제한(value restriction)**이라고 부릅니다. OWL에서는 각각 `someValuesFrom`, `allValuesFrom`입니다.

# %% [markdown]
# ## 3. 실습 1: ALC 해석기 구현
#
# 개념을 파이썬 객체로 표현하고, 해석에서 외연을 계산하는 함수 `ext(C, I)`를 만듭니다.
# 파이썬 연산자 `&`, `|`, `~`로 ⊓, ⊔, ¬을 쓸 수 있게 해서 공식을 자연스럽게 적을 수 있게 합니다.

# %%
from dataclasses import dataclass

class Concept:
    def __and__(self, o): return And(self, o)
    def __or__(self, o):  return Or(self, o)
    def __invert__(self): return Not(self)

@dataclass(frozen=True)
class Atomic(Concept):
    name: str
    def __repr__(self): return self.name

@dataclass(frozen=True)
class TopC(Concept):
    def __repr__(self): return "⊤"

@dataclass(frozen=True)
class BottomC(Concept):
    def __repr__(self): return "⊥"

@dataclass(frozen=True)
class Not(Concept):
    c: Concept
    def __repr__(self): return f"¬{self.c}"

@dataclass(frozen=True)
class And(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊓ {self.b})"

@dataclass(frozen=True)
class Or(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊔ {self.b})"

@dataclass(frozen=True)
class Exists(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∃{self.r}.{self.c}"

@dataclass(frozen=True)
class Forall(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∀{self.r}.{self.c}"

Top, Bottom = TopC(), BottomC()

def ext(C, I):
    """개념 C의 외연 Cᴵ (해석 I에서 C에 속하는 대상들의 집합)."""
    D = I["domain"]
    if isinstance(C, TopC):    return set(D)
    if isinstance(C, BottomC): return set()
    if isinstance(C, Atomic):  return set(I["concepts"].get(C.name, set()))
    if isinstance(C, Not):     return set(D) - ext(C.c, I)
    if isinstance(C, And):     return ext(C.a, I) & ext(C.b, I)
    if isinstance(C, Or):      return ext(C.a, I) | ext(C.b, I)
    R = I["roles"].get(C.r, set())
    filler = ext(C.c, I)
    if isinstance(C, Exists):  return {x for x in D if any((x, y) in R and y in filler for y in D)}
    if isinstance(C, Forall):  return {x for x in D if all((x, y) not in R or y in filler for y in D)}
    raise TypeError(C)

# %% [markdown]
# 작은 세계를 하나 만들어 여러 개념의 외연을 계산해 봅시다.

# %%
Tool, Wire, Diamond, Concrete, Steel = map(Atomic, ["Tool", "Wire", "Diamond", "Concrete", "Steel"])

I = {
    "domain": {"saw1", "saw2", "wire1", "wire2", "bead1", "wall1", "pipe1"},
    "concepts": {
        "Tool": {"saw1", "saw2"},
        "Wire": {"wire1", "wire2"},
        "Diamond": {"bead1"},
        "Concrete": {"wall1"},
        "Steel": {"pipe1", "wire2"},
    },
    "roles": {
        "hasPart": {("saw1", "wire1"), ("wire1", "bead1"), ("saw2", "wire2")},
        "canCut":  {("saw1", "wall1"), ("saw1", "pipe1"), ("saw2", "pipe1")},
    },
}

queries = {
    "Tool ⊓ ∃hasPart.Wire":            Tool & Exists("hasPart", Wire),
    "∃hasPart.∃hasPart.Diamond":       Exists("hasPart", Exists("hasPart", Diamond)),
    "Tool ⊓ ∃canCut.Concrete":         Tool & Exists("canCut", Concrete),
    "Tool ⊓ ∀canCut.Steel":            Tool & Forall("canCut", Steel),
    "¬Tool":                           ~Tool,
    "Wire ⊔ Diamond":                  Wire | Diamond,
}
for label, C in queries.items():
    print(f"{label:28s} → {sorted(ext(C, I))}")

# %% [markdown]
# 하나씩 확인해 봅시다.
# - `Tool ⊓ ∃hasPart.Wire`: 와이어를 부분으로 가진 도구 → saw1, saw2
# - `∃hasPart.∃hasPart.Diamond`: 다이아몬드를 부분으로 가진 무언가를 부분으로 가진 것 → saw1 (saw1 → wire1 → bead1). 중첩이 '경로'를 따라간다는 것을 보세요.
# - `Tool ⊓ ∃canCut.Concrete`: 콘크리트를 자를 수 있는 도구 → saw1
# - `Tool ⊓ ∀canCut.Steel`: 자를 수 있는 것이 **모두** 강철인 도구 → saw2 (saw1은 벽도 자르므로 제외)

# %% [markdown]
# ## 4. 함정: ∀r.C의 공허한 참
#
# 이제 `Tool ⊓` 없이 `∀canCut.Steel`만 계산해 봅시다.

# %%
print("∀canCut.Steel           →", sorted(ext(Forall("canCut", Steel), I)))
print("∃canCut.⊤ ⊓ ∀canCut.Steel →", sorted(ext(Exists("canCut", Top) & Forall("canCut", Steel), I)))

# %% [markdown]
# `∀canCut.Steel`에 wall1, bead1, wire1 같은 **아무것도 자르지 않는 것들**까지 들어갑니다.
# "자르는 것이 모두 강철이다"는 자르는 것이 **하나도 없을 때도 참**이기 때문입니다(공허한 참, vacuous truth). 12장의 `∀x (A(x) → B(x))`와 같은 원리입니다.
#
# 이것이 OWL 초보자가 가장 많이 틀리는 지점입니다. "채식주의 피자 ≡ ∀hasTopping.VegetableTopping"이라고 정의하면, **토핑이 하나도 없는 것**(피자가 아닌 것 포함!)이 모두 채식주의 피자가 됩니다.
# 그래서 보통 두 번째 줄처럼 **∃와 ∀를 함께** 씁니다. "적어도 하나는 자르고(∃canCut.⊤), 자르는 것은 모두 강철(∀canCut.Steel)".
# 08장 콰인의 관점으로 보면, ∀만으로는 아무것도 존재를 요구하지 않는다는 것이 이 함정의 원인입니다.

# %% [markdown]
# ## 5. 개념 동치: 무작위 해석으로 검증하기
#
# 두 개념 C, D가 **동치(C ≡ D)**라는 것은 **모든 해석**에서 Cᴵ = Dᴵ라는 뜻입니다.
# 모든 해석을 확인할 수는 없지만, **많은 무작위 해석**에서 확인해 보면 동치인지 감을 잡을 수 있고, 동치가 아니라면 반례를 찾을 수 있습니다.
#
# ALC에서 중요한 동치 법칙들:
# - 드모르간: ¬(C ⊓ D) ≡ ¬C ⊔ ¬D, ¬(C ⊔ D) ≡ ¬C ⊓ ¬D
# - **∃/∀ 쌍대성**: ¬∃r.C ≡ ∀r.¬C, ¬∀r.C ≡ ∃r.¬C
# - 분배: ∃r.(C ⊔ D) ≡ ∃r.C ⊔ ∃r.D, ∀r.(C ⊓ D) ≡ ∀r.C ⊓ ∀r.D

# %%
import random

def random_interpretation(n=4, concept_names=("A", "B"), role_names=("r",), p=0.4, seed=None):
    rng = random.Random(seed)
    D = [f"d{i}" for i in range(n)]
    return {
        "domain": set(D),
        "concepts": {c: {d for d in D if rng.random() < p} for c in concept_names},
        "roles": {r: {(a, b) for a in D for b in D if rng.random() < p} for r in role_names},
    }

def equivalent_on_samples(C, D, trials=2000, **kw):
    for i in range(trials):
        I_ = random_interpretation(seed=i, **kw)
        if ext(C, I_) != ext(D, I_):
            return False, I_
    return True, None

A, B = Atomic("A"), Atomic("B")
laws = {
    "¬(A ⊓ B) ≡ ¬A ⊔ ¬B":         (~(A & B), ~A | ~B),
    "¬∃r.A ≡ ∀r.¬A":             (~Exists("r", A), Forall("r", ~A)),
    "¬∀r.A ≡ ∃r.¬A":             (~Forall("r", A), Exists("r", ~A)),
    "∃r.(A ⊔ B) ≡ ∃r.A ⊔ ∃r.B":  (Exists("r", A | B), Exists("r", A) | Exists("r", B)),
    "∀r.(A ⊓ B) ≡ ∀r.A ⊓ ∀r.B":  (Forall("r", A & B), Forall("r", A) & Forall("r", B)),
    "∃r.(A ⊓ B) ≡ ∃r.A ⊓ ∃r.B ?": (Exists("r", A & B), Exists("r", A) & Exists("r", B)),
    "∀r.(A ⊔ B) ≡ ∀r.A ⊔ ∀r.B ?": (Forall("r", A | B), Forall("r", A) | Forall("r", B)),
}
for name, (C, D) in laws.items():
    ok, counter = equivalent_on_samples(C, D)
    print(f"{name:30s} {'✔ (반례 없음)' if ok else '✘ 반례 있음'}")

# %% [markdown]
# 마지막 두 줄은 **동치가 아닙니다.** 왜 그런지 반례를 보면 분명해집니다.

# %%
ok, counter = equivalent_on_samples(Exists("r", A & B), Exists("r", A) & Exists("r", B))
x_in_right_not_left = ext(Exists("r", A) & Exists("r", B), counter) - ext(Exists("r", A & B), counter)
x = sorted(x_in_right_not_left)[0]
succ = sorted(y for (a, y) in counter["roles"]["r"] if a == x)
print(f"반례: {x}는 r-후계 {succ}를 가진다")
for y in succ:
    print(f"   {y}: A={y in counter['concepts']['A']}, B={y in counter['concepts']['B']}")
print(f"→ {x}는 A인 후계와 B인 후계를 따로 가지지만, A이면서 B인 후계는 없다.")

# %% [markdown]
# "∃hasPart.(Wire ⊓ Diamond)" (다이아몬드로 된 와이어를 부분으로 가짐)과 "∃hasPart.Wire ⊓ ∃hasPart.Diamond" (와이어도 있고 다이아몬드 부품도 있음)는 다릅니다.
# 온톨로지 정의를 쓸 때 괄호 위치 하나가 의미를 바꾸는 이유입니다.

# %% [markdown]
# ## 6. 부정 정규형 (NNF)
#
# 쌍대성 법칙을 써서 부정(¬)을 **원자 개념 바로 앞까지 밀어 넣은** 형태를 부정 정규형(Negation Normal Form)이라고 합니다.
# 16장의 타블로 추론기는 NNF로 바꾼 개념에서 작업하므로, 여기서 변환 함수를 만들어 둡니다.

# %%
def nnf(C):
    if isinstance(C, (Atomic, TopC, BottomC)): return C
    if isinstance(C, And):    return And(nnf(C.a), nnf(C.b))
    if isinstance(C, Or):     return Or(nnf(C.a), nnf(C.b))
    if isinstance(C, Exists): return Exists(C.r, nnf(C.c))
    if isinstance(C, Forall): return Forall(C.r, nnf(C.c))
    # C는 Not
    inner = C.c
    if isinstance(inner, Atomic):  return C
    if isinstance(inner, TopC):    return Bottom
    if isinstance(inner, BottomC): return Top
    if isinstance(inner, Not):     return nnf(inner.c)                       # ¬¬C ≡ C
    if isinstance(inner, And):     return Or(nnf(Not(inner.a)), nnf(Not(inner.b)))
    if isinstance(inner, Or):      return And(nnf(Not(inner.a)), nnf(Not(inner.b)))
    if isinstance(inner, Exists):  return Forall(inner.r, nnf(Not(inner.c)))  # ¬∃r.C ≡ ∀r.¬C
    if isinstance(inner, Forall):  return Exists(inner.r, nnf(Not(inner.c)))  # ¬∀r.C ≡ ∃r.¬C

C_complex = ~(Exists("hasPart", Wire & ~Diamond) | Forall("canCut", Steel))
C_nnf = nnf(C_complex)
print("원래:", C_complex)
print("NNF: ", C_nnf)
print("동치 확인(무작위 해석):", equivalent_on_samples(C_complex, C_nnf,
      concept_names=("Wire", "Diamond", "Steel"), role_names=("hasPart", "canCut"))[0])

# %% [markdown]
# ## 7. 서술논리 가족의 이름 읽기
#
# ALC에 기능을 하나씩 더하면 표현력이 커지고, 이름에 글자가 붙습니다. OWL 2의 논리적 기반 **SROIQ(D)**를 읽을 수 있게 정리해 봅시다.
#
# | 글자 | 추가되는 것 | 예 | Part I 연결 |
# |---|---|---|---|
# | **AL** | 기본 (원자 부정, ⊓, ∀, 제한된 ∃) | | |
# | **C** | 완전한 부정(Complement) → ⊔, ∃ 사용 가능 | ¬(A ⊓ B) | |
# | **S** | ALC + **추이적 역할** | partOf 추이적 | 09장 메레올로지 |
# | **H** | 역할 포함 (role Hierarchy) | directPartOf ⊑ partOf | 09장 직접 부분 |
# | **R** | 역할 사슬, 역할의 반사·비반사 등 | locatedIn ∘ partOf ⊑ locatedIn | 09장 관계 사슬 |
# | **O** | 명목(nOminal): 특정 개체로 이루어진 개념 | {containment} | 개별자 |
# | **I** | 역역할 (Inverse) | hasPart ≡ partOf⁻ | |
# | **N** | 수 제한 (Number) | ≤1 usesDevice | 08장 유일성 |
# | **Q** | 한정 수 제한 (Qualified) | ≥2 hasPart.Wire | |
# | **(D)** | 자료형 (Datatype) | massKg some xsd:decimal | 03장 양 |
#
# - **SHOIN(D)** = OWL 1 DL
# - **SROIQ(D)** = OWL 2 DL
# - **EL** = ⊓, ∃, ⊤만 (부정·합·∀ 없음) → OWL 2 EL 프로파일. 15장에서 이것의 추론기를 구현합니다.
#
# 표현력이 커질수록 추론의 계산 복잡도도 올라갑니다. ALC의 개념 만족 가능성은 PSPACE-완전, SROIQ는 N2EXPTIME-완전이지만, EL은 **다항 시간**입니다.
# 이 차이 때문에 수십만 개념을 가진 의료 온톨로지(SNOMED CT)는 EL로 설계됩니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. 서술논리 = **개념**(1항), **역할**(2항), **개체**를 조립하는 결정 가능한 논리. 변항을 겉으로 쓰지 않는다.
# 2. ALC의 생성자: ⊤, ⊥, ¬, ⊓, ⊔, **∃r.C**(적어도 하나), **∀r.C**(모두). 의미는 모두 집합 연산이다.
# 3. **∀r.C는 공허하게 참일 수 있다.** 보통 ∃r.⊤ ⊓ ∀r.C처럼 함께 쓴다.
# 4. 동치 C ≡ D는 모든 해석에서 외연이 같다는 뜻이다. ∃는 ⊔에, ∀는 ⊓에 분배되지만 그 반대는 아니다.
# 5. **NNF**: 쌍대성으로 부정을 원자 앞으로 밀어 넣은 형태. 추론 알고리즘의 입력 형식이다.
# 6. 이름의 글자가 기능을 뜻한다. **OWL 2 DL = SROIQ(D)**, OWL 2 EL은 ⊓·∃만 쓰는 다항 시간 프로파일.
#
# ## 생각해 볼 질문
#
# 1. "모든 부품이 국산인 장비 ≡ ∀hasPart.DomesticPart"라고 정의하면, 부품 정보가 아직 입력되지 않은 장비는 어떻게 분류될까? 이것이 바람직한가?
# 2. 05장의 '종차'는 ∃r.C로 표현하는 경우가 많다. ∀r.C로 표현하는 종차가 자연스러운 예를 찾을 수 있는가?
#
# ## 연습문제
#
# **문제 13-1.** 해석 `I`에서 "강철을 자를 수 있고, 콘크리트는 자를 수 없는 도구"의 개념을 쓰고 외연을 계산하세요.
#
# **문제 13-2.** `equivalent_on_samples`로 다음이 동치인지 확인하고, 동치가 아니면 반례를 해석하세요: (a) ∀r.∀r.A와 ∀r.A, (b) ∃r.⊤ ⊓ ∀r.⊥와 ⊥.
#
# **문제 13-3.** `nnf`에 대해 "NNF 결과에는 ¬가 원자 개념 바로 앞에만 나타난다"를 확인하는 검사 함수를 만들고, 무작위로 생성한 복합 개념 100개에 적용해 보세요.

# %%
# 문제 13-1 ~ 13-3 풀이 공간
