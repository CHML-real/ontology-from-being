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
# # 07. 클래스, 인스턴스, 메타클래스 — 존재의 층위
#
# **학습 목표**
# - **instance-of(∈)**와 **subclass-of(⊆)**를 정확히 구분하고, 둘의 논리적 성질(추이성 등)이 다르다는 것을 설명할 수 있다.
# - 유형(type)과 개별 사례(token)의 구분을 이해한다.
# - 파이썬의 클래스·인스턴스·메타클래스로 '보편자의 보편자'라는 층위를 체험한다.
# - 실무에서 가장 흔한 모델링 오류(인스턴스를 하위 클래스로, 클래스 수준 속성을 인스턴스에 상속)를 찾아내는 검사기를 만든다.
#
# ---
#
# ## 들어가며
#
# "소크라테스는 사람이다."
# "사람은 동물이다."
#
# 두 문장 모두 "A는 B이다" 꼴이지만, 논리적으로는 전혀 다른 관계입니다.
# - 첫 문장: 개별자 **소크라테스**가 보편자 **사람**에 **속한다** (instance-of, ∈)
# - 둘째 문장: 보편자 **사람**이 보편자 **동물**에 **포함된다** (subclass-of, ⊆)
#
# 03장의 사각형에서 이미 개별자와 보편자의 구분을 봤습니다. 이 장에서는 그 구분이 만드는 **두 관계**와, 보편자 위에 또 보편자가 쌓이는 **층위**를 다룹니다.
# 프레게가 강조하고 러셀이 유형 이론으로 정리한 이 구분은, OWL에서 `rdf:type`과 `rdfs:subClassOf`의 구분으로 그대로 나타납니다.
# 그리고 이 둘을 혼동하는 것이 실무 온톨로지에서 **가장 흔한 오류**입니다.

# %% [markdown]
# ## 1. 두 관계의 논리적 성질
#
# | 성질 | subclass-of (⊆) | instance-of (∈) |
# |---|---|---|
# | 관계항 | 클래스 – 클래스 | 개별자 – 클래스 (또는 클래스 – 메타클래스) |
# | 반사적? | 예 (모든 클래스는 자기의 하위 클래스) | 아니오 |
# | 추이적? | **예**: A⊆B, B⊆C → A⊆C | **아니오**: a∈B, B∈C 이어도 a∈C 아님 |
# | 상속 | 상위 클래스의 조건이 하위로 내려감 | 클래스의 조건이 인스턴스에 적용됨 |
# | 결합 규칙 | a∈A, A⊆B → **a∈B** | |
#
# 마지막 줄의 규칙(인스턴스는 상위 클래스에도 속한다)과, instance-of가 추이적이지 **않다**는 점이 핵심입니다.
#
# 추이성이 왜 실패하는지 고전적 예로 봅시다.
# - 소크라테스 ∈ 사람
# - 사람 ∈ 종(species) ("사람은 하나의 종이다")
# - 그러나 소크라테스 ∈ 종? → **아니오.** 소크라테스는 종이 아니라 한 명의 사람입니다.

# %% [markdown]
# ### 실습 1: 두 관계를 구분하는 작은 지식 베이스

# %%
subclass_of = {("Human", "Mammal"), ("Mammal", "Animal"), ("Animal", "PhysicalObject"),
               ("WireSaw", "CuttingDevice"), ("CuttingDevice", "PhysicalObject")}
instance_of = {("socrates", "Human"), ("saw1", "WireSaw"),
               ("Human", "Species"), ("WireSaw", "EquipmentModel")}   # 클래스가 메타클래스의 인스턴스

def superclasses(c):
    out, frontier = set(), [c]
    while frontier:
        x = frontier.pop()
        for (a, b) in subclass_of:
            if a == x and b not in out:
                out.add(b); frontier.append(b)
    return out

def types_of(x):
    """직접 유형 + 직접 유형의 모든 상위 클래스 (a∈A, A⊆B → a∈B). instance-of는 따라 올라가지 않는다."""
    direct = {c for (i, c) in instance_of if i == x}
    return direct | set().union(*(superclasses(c) for c in direct)) if direct else set()

print("socrates의 유형:", sorted(types_of("socrates")))
print("Human의 유형(메타 수준):", sorted(types_of("Human")))
print("socrates는 Species의 인스턴스인가?", "Species" in types_of("socrates"))

# %% [markdown]
# `types_of`는 **subclass-of는 따라 올라가지만 instance-of는 따라 올라가지 않습니다.**
# 그래서 socrates는 Mammal, Animal, PhysicalObject이지만 Species는 아닙니다. 이것이 올바른 결과입니다.
#
# 만약 두 관계를 구분하지 않고 하나의 'is-a'로 뭉뚱그리면 어떻게 될까요?

# %%
naive_is_a = subclass_of | instance_of

def naive_types(x):
    out, frontier = set(), [x]
    while frontier:
        y = frontier.pop()
        for (a, b) in naive_is_a:
            if a == y and b not in out:
                out.add(b); frontier.append(b)
    return out

print("[뭉뚱그린 is-a] socrates의 유형:", sorted(naive_types("socrates")))
print("[뭉뚱그린 is-a] saw1의 유형:", sorted(naive_types("saw1")))

# %% [markdown]
# **"소크라테스는 종(Species)이다"**, **"saw1은 장비 모델(EquipmentModel)이다"**라는 틀린 결론이 나왔습니다.
# saw1은 장비 모델이 아니라 **어떤 모델(WireSaw)의 한 대**입니다. 시소러스의 느슨한 `broader`나 태그 시스템에서 이런 오류가 흔히 생깁니다.

# %% [markdown]
# ## 2. 유형과 사례 (type / token)
#
# 퍼스(C. S. Peirce)는 **유형(type)**과 **사례(token)**를 구분했습니다.
# "장미는 장미는 장미다"라는 문장에 단어가 몇 개인가? 사례로 세면 5개, 유형으로 세면 3개입니다.
#
# 공학 영역에서 이 구분은 아주 실용적입니다.
#
# | 유형 (type) | 사례 (token) |
# |---|---|
# | 장비 모델 "DWS-3000" | 일련번호 DWS-2021-0007인 그 한 대 |
# | 절차서 "PRO-CUT-012 개정 3" (내용) | 현장에 비치된 그 인쇄본 한 부 |
# | 부품 번호 "BEAD-11mm" | 와이어에 끼워진 이 비드 하나 |
#
# 문제는 **장비 모델**입니다. "DWS-3000"은 클래스(그 모델의 모든 기계)로 볼 수도, 개체(카탈로그에 실린 하나의 제품 모델, 출시일·제조사·단가를 가진)로 볼 수도 있습니다.
# 이 이중성 때문에 메타클래스가 필요해집니다.

# %% [markdown]
# ## 3. 실습 2: 파이썬의 층위 — 클래스도 객체다
#
# 파이썬에서는 모든 것이 객체이고, 클래스도 객체입니다. 클래스는 **메타클래스**의 인스턴스입니다(기본 메타클래스는 `type`).
# 이 구조로 '개별자 → 보편자 → 보편자의 종류'라는 층위를 직접 만들어 봅시다.

# %%
class Species(type):
    """메타클래스: '종(species)'이라는 종류 — 보편자들의 보편자."""
    registry = []
    def __new__(mcls, name, bases, ns, **kw):
        cls = super().__new__(mcls, name, bases, ns)
        Species.registry.append(cls)
        return cls

class Animal(metaclass=Species): pass
class Human(Animal): pass
class Eagle(Animal): pass

socrates = Human()

print("socrates ∈ Human ?   ", isinstance(socrates, Human))      # 개별자 ∈ 보편자
print("Human ⊆ Animal ?     ", issubclass(Human, Animal))        # 보편자 ⊆ 보편자
print("socrates ∈ Animal ?  ", isinstance(socrates, Animal))     # a∈A, A⊆B → a∈B
print("Human ∈ Species ?    ", isinstance(Human, Species))       # 보편자 ∈ 2차 보편자
print("socrates ∈ Species ? ", isinstance(socrates, Species))    # 추이성 없음 → False
print("등록된 종:", [c.__name__ for c in Species.registry])

# %% [markdown]
# 파이썬이 정확히 1절의 표대로 동작합니다. `isinstance`는 subclass를 따라 올라가지만 메타 수준으로는 올라가지 않습니다.

# %% [markdown]
# ## 4. 클래스 수준 속성과 인스턴스 수준 속성
#
# "독수리는 멸종위기종이다."
# 이 문장을 어떻게 모델링해야 할까요?
#
# - **틀린 방법**: `Eagle ⊆ EndangeredSpecies`. 그러면 a∈Eagle → a∈EndangeredSpecies 규칙에 의해 **개별 독수리 한 마리 한 마리가 멸종위기종**이 됩니다. 한 마리의 독수리는 종이 아닙니다.
# - **옳은 방법**: `Eagle ∈ EndangeredSpecies`. 독수리라는 **종 자체**가 멸종위기종의 한 사례입니다.
#
# 같은 문제가 "와이어 톱 DWS-3000은 단종 모델이다", "펌프 P-200의 단가는 300만 원이다"에서 생깁니다.
# '단종됨', '단가'는 **모델(유형)**의 속성이지 개별 기계의 속성이 아닙니다.

# %%
class EndangeredSpecies(Species): pass       # 메타클래스의 하위: '멸종위기종'이라는 종류

class Vulture(Animal, metaclass=EndangeredSpecies):
    population_estimate = 15_000             # 종 수준의 속성 (개체 하나의 속성이 아님)

v1 = Vulture()
print("Vulture ∈ EndangeredSpecies ?", isinstance(Vulture, EndangeredSpecies))
print("v1 ∈ Species ?               ", isinstance(v1, Species), "← 개별 독수리는 '종'이 아니다 (올바름)")
print("v1.population_estimate =", v1.population_estimate, "← 그런데 파이썬은 클래스 속성을 인스턴스에서도 읽게 해 준다!")

# %% [markdown]
# 마지막 줄을 보세요. 파이썬은 클래스 속성을 인스턴스에서도 읽을 수 있게 하므로, "독수리 v1의 개체 수 추정치는 15,000"이라는 이상한 문장이 만들어집니다.
# 프로그래밍 언어의 상속은 **편의**를 위한 것이고, 존재론적 구분을 보장하지 않습니다.
# 그래서 온톨로지에서는 **어떤 속성이 어느 층위의 것인지** 명시하고 검사해야 합니다.

# %% [markdown]
# ## 5. 실습 3: 층위 오류 검사기
#
# 속성마다 "이 속성은 개별자에 붙는가, 클래스(유형)에 붙는가"를 선언해 두고, 데이터가 이를 어기는지 검사합니다.

# %%
PROPERTY_LEVEL = {
    "serialNumber":    "individual",   # 개별 기계의 일련번호
    "operatingHours":  "individual",
    "unitPrice":       "class",        # 모델의 단가
    "discontinued":    "class",        # 모델의 단종 여부
    "manufacturer":    "class",
    "population":      "class",
}

entities = {
    "DWS3000": {"kind": "class"},
    "Vulture": {"kind": "class"},
    "saw1":    {"kind": "individual", "type": "DWS3000"},
    "v1":      {"kind": "individual", "type": "Vulture"},
}

statements = [
    ("saw1", "serialNumber", "DWS-2021-0007"),
    ("DWS3000", "unitPrice", 120_000_000),
    ("DWS3000", "discontinued", True),
    ("saw1", "discontinued", True),         # ✘ 개별 기계가 단종?
    ("v1", "population", 15000),            # ✘ 독수리 한 마리의 개체 수?
    ("DWS3000", "operatingHours", 1240),    # ✘ 모델의 운전 시간?
]

def check_levels(stmts):
    for s, p, o in stmts:
        expected = PROPERTY_LEVEL[p]
        actual = entities[s]["kind"]
        mark = "✔" if expected == actual else "✘"
        hint = "" if mark == "✔" else f"  ← '{p}'는 {expected} 수준 속성인데 {actual}에 붙었음"
        print(f"{mark} {s:8s} {p:15s} {o!s:15s}{hint}")

check_levels(statements)

# %% [markdown]
# 오류가 난 세 문장은 각각 다르게 고쳐야 합니다.
# - `saw1 discontinued True` → 의도가 "saw1의 **모델**이 단종되었다"라면 `DWS3000 discontinued True`로 옮깁니다. "이 기계를 폐기했다"라면 다른 속성(`decommissioned`)이 필요합니다.
# - `v1 population 15000` → 종 수준으로 옮깁니다.
# - `DWS3000 operatingHours 1240` → 아마 특정 기계의 운전 시간을 잘못 적은 것입니다.
#
# 이렇게 층위 오류는 대개 **의도가 모호하게 기록된 것**을 드러내 줍니다.

# %% [markdown]
# ## 6. OWL에서의 층위: 펀닝(punning)
#
# OWL 2 DL은 원칙적으로 클래스와 개체를 엄격히 구분합니다. 그런데 위의 DWS3000처럼 **같은 이름을 클래스로도, 개체로도** 쓰고 싶을 때가 있습니다.
# OWL 2는 이를 **펀닝(punning, 말장난)**으로 허용합니다.
#
# ```turtle
# ex:DWS3000 a owl:Class .                       # 클래스로서: 그 모델의 모든 기계
# ex:saw1 a ex:DWS3000 .
#
# ex:DWS3000 a ex:EquipmentModel ;               # 개체로서: 카탈로그 속의 한 모델
#            ex:unitPrice 120000000 ;
#            ex:discontinued true .
# ```
#
# 펀닝에서 추론기는 두 쓰임을 **서로 다른 대상**으로 취급합니다(이름만 같음). 그래서 개체 DWS3000의 단가가 클래스 DWS3000의 인스턴스(saw1)에 상속되지 않습니다.
# 4절에서 본 파이썬의 문제(클래스 속성이 인스턴스로 새어 나감)를 논리 수준에서 막아 주는 셈입니다.
#
# 다른 방법으로는 **유형과 사례를 별도 클래스로 분리**하는 패턴이 있습니다(`EquipmentModel` 개체와 `Equipment` 개체를 `modelOf` 관계로 연결). 27장 설계 패턴에서 다시 다룹니다.

# %% [markdown]
# ## 7. 자주 보는 오류 모음
#
# | 오류 | 예 | 고친 형태 |
# |---|---|---|
# | 개별자를 하위 클래스로 | `Seoul ⊆ City` | `Seoul ∈ City` |
# | 클래스를 개별자로 | `saw1 ∈ WireSaw`, `WireSaw ∈ CuttingDevice` | `WireSaw ⊆ CuttingDevice` |
# | 클래스 수준 속성을 인스턴스에 | `v1 population 15000` | `Vulture population 15000` (펀닝/메타클래스) |
# | 역할을 하위 클래스로 | `Kim ∈ Supervisor`, `Supervisor ⊆ Person` 후 발령이 바뀜 | 역할 개체로 분리 (18장 OntoClean) |
# | 부분을 하위 클래스로 | `Wire ⊆ WireSaw` | `Wire partOf WireSaw` (09장) |
#
# 마지막 두 오류는 is-a를 다른 관계(역할, 부분)와 혼동한 것으로, 각각 18장과 09장에서 자세히 다룹니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. **instance-of(∈)**: 개별자 → 클래스. 추이적이지 않다. **subclass-of(⊆)**: 클래스 → 클래스. 추이적이다.
# 2. 결합 규칙: a∈A, A⊆B → a∈B. 그러나 a∈A, A∈M 이어도 a∈M은 아니다.
# 3. 둘을 하나의 'is-a'로 뭉뚱그리면 "소크라테스는 종이다" 같은 오류가 나온다.
# 4. 유형과 사례를 구분하라. 장비 모델처럼 **클래스이면서 개체**인 것은 메타클래스나 펀닝으로 다룬다.
# 5. 속성에는 **층위**가 있다. 모델의 단가를 개별 기계에 붙이면 안 된다. 프로그래밍 언어의 상속은 이것을 막아 주지 않는다.
#
# ## 생각해 볼 질문
#
# 1. "한국어는 교착어다"와 "이 문장은 한국어다"에서 '한국어'는 각각 어느 층위인가?
# 2. 메타클래스 위에 메타-메타클래스를 둘 필요가 있는 영역이 있을까? (예: "멸종위기종 등급 체계"는 무엇의 인스턴스인가?)
#
# ## 연습문제
#
# **문제 7-1.** 실습 1의 지식 베이스에 `("EquipmentModel", "CommercialProduct")`를 subclass_of에 추가했을 때, `types_of("WireSaw")`와 `types_of("saw1")`이 각각 어떻게 바뀌는지 예상하고 확인하세요.
#
# **문제 7-2.** `PROPERTY_LEVEL`에 "both"(두 수준 모두 가능, 예: `weightKg` — 모델의 공칭 무게와 개별 기계의 실측 무게)를 추가하고, 같은 속성이 두 수준에서 쓰일 때 값이 크게 다르면 경고하는 기능을 만드세요.

# %%
# 문제 7-1, 7-2 풀이 공간
