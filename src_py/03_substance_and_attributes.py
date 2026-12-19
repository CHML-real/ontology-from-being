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
# # 03. 실체와 속성 — 아리스토텔레스의 존재자 사각형
#
# **학습 목표**
# - 『범주론』 2장의 두 기준 **'~에 대해 말해진다(said of)'**와 **'~안에 있다(present in)'**를 정확히 설명할 수 있다.
# - 제1실체, 제2실체, 개별 속성, 보편 속성의 네 칸을 예를 들어 구분할 수 있다.
# - '안에 있음' = **존재론적 의존**이라는 생각이 데이터 모델(개체 vs 속성 값)에 어떻게 나타나는지 이해한다.
# - 현대판 사각형인 **로우(E. J. Lowe)의 4범주 존재론**을 코드로 구현하고, 그 관계들로 추론을 해 본다.
#
# ---
#
# ## 들어가며
#
# 데이터를 설계할 때 가장 먼저 하는 결정 중 하나는 "이것을 **개체(엔티티)**로 둘까, 개체의 **속성(칼럼)**으로 둘까"입니다.
# 펌프는 개체입니다. 펌프의 '정격 유량'은 속성 같습니다. 그런데 정격 유량이 시험할 때마다 다르게 측정되고, 측정 이력을 남겨야 한다면?
# 그때는 '유량 측정값'을 독립 개체(측정 레코드)로 세워야 할지도 모릅니다.
#
# 이 고민의 원형이 아리스토텔레스의 **실체(substance)와 속성(attribute, 우유성 accident)** 구분입니다.
# 아리스토텔레스는 이 구분을 단 두 가지 기준으로 정리했고, 그 결과 생긴 네 칸짜리 표는 2300년이 지난 지금도 형식 존재론의 기본 틀로 쓰입니다.

# %% [markdown]
# ## 1. 두 기준
#
# ### 기준 1: '~에 대해 말해진다' (said of a subject)
#
# 어떤 것이 다른 것의 **술어로 붙어서, 그것이 무엇인지 말해 줄 수 있는가**의 기준입니다.
# "소크라테스는 사람이다"에서 '사람'은 소크라테스에 대해 말해집니다. 또 플라톤에 대해서도, 아리스토텔레스에 대해서도 말해집니다.
# 즉 '말해지는 것'은 **여럿에 공통으로 붙을 수 있는 것 = 보편적인 것**입니다.
# 반대로 '소크라테스'는 어떤 것에 대해서도 술어로 말해지지 않습니다. "무엇은 소크라테스이다"라고 할 대상이 소크라테스 자신 외에 없습니다. 이것은 **개별적인 것**입니다.
#
# ### 기준 2: '~안에 있다' (present in a subject)
#
# 아리스토텔레스의 정의를 옮기면 이렇습니다.
#
# > '안에 있다'는 것은, 어떤 것 안에 **부분으로서가 아니라** 있으면서, 그것이 있는 그것과 **떨어져서는 있을 수 없는** 것을 말한다.
#
# 두 조건을 나눠 봅시다.
# - **부분으로서가 아니라**: 손은 몸 '안에' 있지만 몸의 부분이므로 이 의미의 '안에 있음'이 아닙니다.
# - **떨어져서는 있을 수 없다**: 이 종이의 흰색은 이 종이 없이 따로 존재할 수 없습니다. 종이를 태우면 그 흰색도 사라집니다.
#
# 즉 '안에 있는 것'은 **다른 것에 기대어서만 존재하는 것 = 의존적인 것**입니다.
# 오늘날 용어로는 **존재론적 의존(ontological dependence)**입니다(11장에서 자세히 다룹니다).

# %% [markdown]
# ## 2. 네 칸
#
# 두 기준을 교차하면 네 칸이 나옵니다.
#
# |  | 안에 있지 않음 (독립적) | 안에 있음 (의존적) |
# |---|---|---|
# | **말해지지 않음 (개별적)** | **제1실체** — 이 사람, 이 말, 이 펌프 | **개별 속성** — 이 종이의 이 흰색, 소크라테스의 이 앎 |
# | **말해짐 (보편적)** | **제2실체** — 사람, 동물, 펌프 | **보편 속성** — 흰색, 앎, 무게 |
#
# 각 칸을 조금 더 살펴봅시다.
#
# **제1실체 (primary substance).** 아리스토텔레스가 가장 근본적으로 '있다'고 본 것입니다.
# 다른 모든 것은 제1실체에 대해 말해지거나 제1실체 안에 있습니다. "제1실체가 없다면 다른 어떤 것도 있을 수 없다."
# 01장에서 본 "있음은 실체를 중심으로 말해진다"는 말의 구체적 내용이 이것입니다.
#
# **제2실체 (secondary substance).** 제1실체가 **무엇인지** 말해 주는 종(species)과 유(genus)입니다.
# '사람'은 소크라테스에 대해 말해지지만(보편적) 소크라테스 '안에' 있는 것은 아닙니다. 소크라테스가 사람인 것은 그가 가진 성질이 아니라 **그가 무엇인지 그 자체**이기 때문입니다.
#
# **개별 속성 (particular accident).** 특정 실체에 매여 있는 이 하나의 성질입니다.
# 오늘날 철학에서는 **트로프(trope)** 또는 **모드(mode)**라고 부르고, 17장의 BFO에서는 **quality**라고 부릅니다.
# "이 펌프의 이 무게"는 다른 펌프의 무게와 값(500kg)이 같아도 **다른 개별자**입니다.
#
# **보편 속성 (universal accident).** 여러 실체 안에 있을 수 있는 성질의 종류입니다. '흰색', '500kg의 무게'.

# %% [markdown]
# ### 실습 1: 사각형 분류기
#
# 각 후보에 대해 두 질문(여럿에 술어로 붙는가? 다른 것에 기대어서만 있는가?)에 답하면 칸이 결정됩니다.

# %%
from dataclasses import dataclass

@dataclass
class Candidate:
    name: str
    said_of: bool      # 여러 대상에 술어로 말해질 수 있는가 (보편성)
    present_in: bool   # 다른 것 안에 있어야만 존재하는가 (의존성)

def square(c: Candidate) -> str:
    return {
        (False, False): "제1실체",
        (True,  False): "제2실체",
        (False, True):  "개별 속성 (트로프)",
        (True,  True):  "보편 속성",
    }[(c.said_of, c.present_in)]

items = [
    Candidate("소크라테스", False, False),
    Candidate("사람", True, False),
    Candidate("소크라테스의 이 흰 피부색", False, True),
    Candidate("흰색", True, True),
    Candidate("원자로 압력용기 RV-1", False, False),
    Candidate("원자로 압력용기 (종류)", True, False),
    Candidate("RV-1의 현재 방사화 준위", False, True),
    Candidate("방사화되어 있음", True, True),
]
for c in items:
    print(f"{c.name:20s} → {square(c)}")

# %% [markdown]
# **흔한 오해 하나.** "보편 = 추상적, 개별 = 구체적"이 아닙니다.
# '소크라테스의 이 흰색'은 개별적이지만 실체는 아닙니다(의존적). '사람'은 보편적이지만 속성은 아닙니다(실체의 종류).
# 두 기준은 **서로 독립된 축**이고, 그래서 네 칸이 모두 채워집니다. 이 독립성을 놓치면 "종류(kind)"와 "성질(property)"을 같은 것으로 취급하는 실수를 하게 됩니다(18장 OntoClean이 잡아내는 대표 오류).

# %% [markdown]
# ## 3. 의존성 실험: 실체를 없애면 무엇이 사라지는가
#
# '안에 있음'의 핵심은 **떨어져서는 있을 수 없다**는 것입니다. 이것을 시뮬레이션으로 확인해 봅시다.
# 작은 세계를 만들고, 어떤 실체를 제거했을 때 함께 사라지는 것과 남는 것을 비교합니다.

# %%
world = {
    "substances": {"saw1", "saw2", "pipe7"},
    # 개별 속성(트로프): 이름 → (담지자, 보편 속성)
    "tropes": {
        "saw1_mass":  ("saw1", "Mass500kg"),
        "saw2_mass":  ("saw2", "Mass500kg"),
        "pipe7_mass": ("pipe7", "Mass80kg"),
        "pipe7_activation": ("pipe7", "Activated"),
    },
    # 제2실체(종류): 실체 → 종류
    "kinds": {"saw1": "WireSaw", "saw2": "WireSaw", "pipe7": "Pipe"},
}

def remove_substance(w, s):
    w2 = {
        "substances": w["substances"] - {s},
        "tropes": {t: v for t, v in w["tropes"].items() if v[0] != s},   # 담지자가 사라지면 트로프도 사라짐
        "kinds": {k: v for k, v in w["kinds"].items() if k != s},
    }
    return w2

def report(w, title):
    universals_exemplified = sorted({u for (_, u) in w["tropes"].values()})
    kinds_exemplified = sorted(set(w["kinds"].values()))
    print(f"== {title} ==")
    print("  실체:", sorted(w["substances"]))
    print("  개별 속성:", sorted(w["tropes"]))
    print("  예화된 보편 속성:", universals_exemplified)
    print("  예화된 종류:", kinds_exemplified)

report(world, "처음 세계")
w1 = remove_substance(world, "saw1")
report(w1, "saw1을 폐기한 뒤")
w2 = remove_substance(w1, "pipe7")
report(w2, "pipe7도 폐기한 뒤")

# %% [markdown]
# **결과 읽기.**
# - saw1을 없애자 **saw1_mass라는 개별 속성은 함께 사라졌습니다.** 이것이 '안에 있음(의존)'입니다.
# - 그러나 **Mass500kg이라는 보편 속성은 여전히 예화되어 있습니다.** saw2가 같은 무게를 가지기 때문입니다.
# - pipe7을 없애자 Activated, Mass80kg, Pipe가 더 이상 **어떤 것에서도 예화되지 않습니다.**
#
# 그렇다면 "아무것도 방사화되어 있지 않은 세계에서 '방사화되어 있음'이라는 보편자는 여전히 있는가?"
# 이것이 06장의 보편자 논쟁입니다. 아리스토텔레스는 "아니다, 보편자는 개별자 안에서만 있다"고, 플라톤은 "그렇다, 보편자는 독립적으로 있다"고 답할 것입니다.

# %% [markdown]
# ## 4. 데이터 모델에 나타나는 사각형
#
# 관계형 데이터베이스나 객체 모델을 설계할 때 우리는 사각형의 네 칸을 무의식적으로 씁니다.
#
# | 사각형의 칸 | 흔한 데이터 표현 |
# |---|---|
# | 제1실체 | 테이블의 **행**, 고유 ID를 가진 개체 (saw1) |
# | 제2실체 | **테이블 자체**나 유형 코드 (WireSaw 테이블) |
# | 개별 속성 | 행의 **칼럼 값**, 또는 측정 레코드 (saw1의 무게 = 500) |
# | 보편 속성 | **칼럼 정의**나 값의 범주 (무게, "500kg") |
#
# 그런데 이 매핑에는 함정이 있습니다. 개별 속성을 칼럼 값으로 두면 그것은 **그 행에 완전히 종속**되어, 자기 고유의 정보(언제 측정했나, 누가, 어떤 장비로, 불확도는?)를 가질 수 없습니다.
# 개별 속성을 **독립된 개체(트로프)**로 세우면 그 정보를 매달 수 있습니다. 이 차이를 코드로 봅시다.

# %%
# 방식 1: 개별 속성을 칼럼 값으로 — 간단하지만 측정 맥락을 담을 수 없다
saw_table = {"saw1": {"kind": "WireSaw", "mass_kg": 500}}

# 방식 2: 개별 속성을 독립 개체로 — 트로프 각각이 자기 정보를 가진다
quality_records = [
    {"id": "q1", "bearer": "saw1", "universal": "Mass", "value": 500, "unit": "kg",
     "measured_at": "2026-03-02", "method": "크레인 로드셀", "uncertainty": 5},
    {"id": "q2", "bearer": "saw1", "universal": "Mass", "value": 512, "unit": "kg",
     "measured_at": "2026-11-20", "method": "크레인 로드셀", "uncertainty": 5},
]

print("방식 1: saw1 무게 =", saw_table["saw1"]["mass_kg"], "kg (언제? 어떻게? 알 수 없음)")
print("방식 2: saw1 무게 이력")
for q in quality_records:
    print(f"   {q['measured_at']}  {q['value']} ± {q['uncertainty']} {q['unit']}  ({q['method']})")

# %% [markdown]
# 방식 2에서 무게가 바뀐 것은 무엇을 뜻할까요? 와이어 교체로 실제 무게가 늘었다면, **같은 실체 saw1이 서로 다른 시점에 서로 다른 개별 속성을 가진 것**입니다.
# 실체는 지속하면서 속성은 바뀔 수 있다 — 아리스토텔레스가 실체를 "반대되는 속성을 차례로 받아들일 수 있는 것"이라고 특징지은 이유입니다(10장 동일성과 지속에서 이어집니다).

# %% [markdown]
# ## 5. 현대판 사각형: 로우의 4범주 존재론
#
# 영국 철학자 E. J. 로우(2006)는 아리스토텔레스의 사각형을 현대적으로 다듬어 **4범주 존재론**을 제안했습니다.
#
# |  | 실체적 | 비실체적 |
# |---|---|---|
# | **개별** | 대상 (Object) | 모드 (Mode) = 트로프 |
# | **보편** | 종류 (Kind) | 속성 (Attribute) |
#
# 로우의 공헌은 네 범주 사이의 **관계**를 명확히 한 것입니다.
#
# - **예화 (instantiation)**: 대상 → 종류 (saw1은 WireSaw를 예화), 모드 → 속성 (saw1_mass는 Mass500kg을 예화)
# - **특징화 (characterization)**: 모드 → 대상 (saw1_mass는 saw1을 특징화), 속성 → 종류 (Mass는 WireSaw를 특징화: 와이어 톱이라는 종류는 무게를 가짐)
# - **예시 (exemplification)**: 대상 → 속성. 이것은 기본 관계가 아니라 **위 관계들로부터 파생**된다.
#
# 로우의 흥미로운 주장은, 예시가 **두 가지 경로**로 파생된다는 것입니다.
# 1. **발생적(occurrent) 예시**: 대상이 어떤 모드에 의해 특징지어지고, 그 모드가 속성을 예화한다 → "이 톱은 **지금 실제로** 500kg이다"
# 2. **성향적(dispositional) 예시**: 대상이 어떤 종류를 예화하고, 그 종류가 속성에 의해 특징지어진다 → "이 톱은 와이어 톱**이기 때문에** 무게를 가진다(가지게 되어 있다)"
#
# 이 구분은 "법칙적·본질적 성질"과 "우연적·현재적 성질"의 구분이며, 온톨로지에서는 **클래스 수준의 공리**(모든 WireSaw는 무게를 가진다)와 **개체 수준의 사실**(saw1의 무게는 500kg)의 구분으로 나타납니다.

# %% [markdown]
# ### 실습 2: 4범주 존재론으로 추론하기

# %%
class FourCategoryOntology:
    def __init__(self):
        self.objects, self.kinds, self.modes, self.attributes = set(), set(), set(), set()
        self.inst = set()   # 예화: (개별, 보편)
        self.char = set()   # 특징화: (비실체적, 실체적)

    def add(self, cat, name):
        getattr(self, cat).add(name)

    def instantiates(self, particular, universal):
        # 범주 규칙: 대상은 종류만, 모드는 속성만 예화할 수 있다
        if particular in self.objects and universal not in self.kinds:
            raise ValueError(f"대상 {particular}는 종류만 예화할 수 있음 ({universal}은 종류가 아님)")
        if particular in self.modes and universal not in self.attributes:
            raise ValueError(f"모드 {particular}는 속성만 예화할 수 있음 ({universal}은 속성이 아님)")
        self.inst.add((particular, universal))

    def characterizes(self, nonsubstantial, substantial):
        ok = (nonsubstantial in self.modes and substantial in self.objects) or \
             (nonsubstantial in self.attributes and substantial in self.kinds)
        if not ok:
            raise ValueError(f"특징화 범주 오류: {nonsubstantial} → {substantial}")
        self.char.add((nonsubstantial, substantial))

    def exemplifies(self, obj):
        """대상이 예시하는 속성을 두 경로로 파생한다."""
        occurrent = {a for (m, o) in self.char if o == obj and m in self.modes
                       for (m2, a) in self.inst if m2 == m}
        dispositional = {a for (o, k) in self.inst if o == obj and k in self.kinds
                           for (a, k2) in self.char if k2 == k and a in self.attributes}
        return occurrent, dispositional

O = FourCategoryOntology()
for k in ["WireSaw", "Pipe"]: O.add("kinds", k)
for a in ["HasMass", "Mass500kg", "Activated", "Cuts"]: O.add("attributes", a)
for o in ["saw1", "pipe7"]: O.add("objects", o)
for m in ["saw1_mass", "pipe7_activation"]: O.add("modes", m)

O.instantiates("saw1", "WireSaw");  O.instantiates("pipe7", "Pipe")
O.instantiates("saw1_mass", "Mass500kg"); O.instantiates("pipe7_activation", "Activated")
O.characterizes("saw1_mass", "saw1"); O.characterizes("pipe7_activation", "pipe7")
O.characterizes("HasMass", "WireSaw"); O.characterizes("Cuts", "WireSaw"); O.characterizes("HasMass", "Pipe")

for obj in ["saw1", "pipe7"]:
    occ, disp = O.exemplifies(obj)
    print(f"{obj}: 발생적 예시(지금 실제로) = {sorted(occ)}, 성향적 예시(종류 때문에) = {sorted(disp)}")

# %% [markdown]
# **결과 읽기.**
# - saw1은 **지금 실제로** 500kg이고(발생적), 와이어 톱이기 때문에 **무게를 가지며 자르는 일을 하게 되어 있습니다**(성향적).
#   창고에 보관 중이라 지금 아무것도 자르고 있지 않아도 '자르는 것'이라는 성향적 예시는 유지됩니다.
# - pipe7은 지금 방사화되어 있지만(발생적), 배관이라는 **종류 때문에** 방사화된 것은 아닙니다. 그래서 성향적 예시에는 Activated가 없습니다.
#
# 이 차이는 18장 OntoClean에서 **강성(rigidity)**으로, 23장 OWL에서 **클래스 공리 vs 개체 단언**으로 다시 만납니다.
#
# 마지막으로 범주 규칙 위반이 어떻게 잡히는지 봅시다.

# %%
try:
    O.instantiates("saw1", "Activated")     # 대상이 '속성'을 직접 예화하려 함
except ValueError as e:
    print("범주 오류 탐지:", e)

try:
    O.characterizes("WireSaw", "saw1")      # 종류가 대상을 특징화하려 함
except ValueError as e:
    print("범주 오류 탐지:", e)

# %% [markdown]
# 첫 번째 오류는 실무에서 매우 흔한 모델링 실수입니다.
# "pipe7은 Activated의 인스턴스다"(`pipe7 rdf:type ActivatedThing`)라고 적는 것은, 방사화되어 있다는 **우연적 상태**를 배관의 **종류**처럼 다루는 것입니다.
# 그러면 제염 후 방사화가 사라졌을 때 pipe7이 '다른 종류의 것'이 되어 버리는 이상한 결과가 나옵니다.
# 이 문제를 어떻게 다룰지는 18장(OntoClean)과 28장(캡스톤의 '폐기물 지위' 설계)에서 다시 봅니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. 아리스토텔레스의 두 기준: **말해짐 = 보편성**, **안에 있음 = 의존성**. 두 축은 서로 독립적이다.
# 2. 네 칸: 제1실체(이 톱), 제2실체(톱이라는 종류), 개별 속성(이 톱의 이 무게), 보편 속성(무게, 500kg임).
# 3. 개별 속성은 담지자와 함께 사라진다. 보편 속성은 다른 담지자에서 계속 예화될 수 있다.
# 4. 개별 속성을 칼럼 값으로 둘지, 독립 개체(트로프/quality)로 세울지는 **그 속성에 대해 무엇을 기록해야 하는가**로 결정한다.
# 5. 로우의 4범주: 예화·특징화 관계로부터 예시가 **발생적**(지금 실제로)과 **성향적**(종류 때문에) 두 경로로 파생된다.
# 6. 우연적 상태를 종류처럼 모델링하는 것은 범주 오류다.
#
# ## 생각해 볼 질문
#
# 1. "고객의 등급(VIP)"은 사각형의 어느 칸인가? 고객이 VIP가 아니게 되어도 같은 고객인가?
# 2. 로우의 체계에서 '관계'(예: saw1이 pipe7을 잘랐다)는 어디에 들어갈까? 관계도 개별 관계(이 절단 사건)와 보편 관계(자르다)로 나눌 수 있을까?
#
# ## 연습문제
#
# **문제 3-1.** `world`에 `saw3`(WireSaw, Mass500kg)를 추가한 뒤 saw2를 제거하면 Mass500kg이 여전히 예화되는지 확인하세요. 모든 500kg 톱을 제거하는 함수를 만들고, 그때 "Mass500kg은 있는가?"에 대해 아리스토텔레스와 플라톤이 각각 어떻게 답할지 적으세요.
#
# **문제 3-2.** `FourCategoryOntology`에 `Kind`의 상하 관계(`WireSaw ⊑ CuttingDevice`)를 추가하고, 상위 종류를 특징화하는 속성이 하위 종류의 대상에게도 성향적으로 예시되도록 `exemplifies`를 고치세요.

# %%
# 문제 3-1, 3-2 풀이 공간
