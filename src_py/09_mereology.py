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
# # 09. 메레올로지 — 부분과 전체의 논리
#
# **학습 목표**
# - 메레올로지(mereology)가 집합론과 어떻게 다른지 설명할 수 있다.
# - 기초 공리(반사성·반대칭성·추이성)와 정의되는 관계(진부분, 겹침, 분리)를 이해하고 코드로 검증한다.
# - 보충 원리(약한·강한 보충)가 **모델링 누락**을 찾아 주는 것을 체험한다.
# - 합(fusion)과 원자(atom), 합성의 문제(무엇이 모이면 하나가 되는가)를 이해한다.
# - 일상의 '부분'이 여러 관계로 나뉘며, 섞으면 추이성이 깨진다는 것을 확인한다.
#
# ---
#
# ## 들어가며
#
# 해체 장비를 기술하다 보면 '부분' 관계가 끝없이 나옵니다.
# 다이아몬드 비드는 와이어의 부분이고, 와이어는 와이어 톱의 부분이고, 와이어 톱은 절단 시스템의 부분입니다.
# 방은 층의 부분이고, 층은 건물의 부분입니다. 절단 단계는 해체 작업의 부분입니다.
#
# 이 관계를 아무렇게나 쓰면 이상한 결론이 나옵니다. "작업자의 손은 작업자의 부분, 작업자는 작업팀의 부분, 그러므로 손은 작업팀의 부분."
# 부분 관계에도 **논리**가 있어야 합니다. 그것이 **메레올로지(mereology, 그리스어 meros = 부분)**입니다.
#
# 폴란드 논리학자 레시니에프스키(Leśniewski, 1916)가 집합론의 역설을 피하려고 만든 체계에서 출발했고, 지금은 형식 존재론의 핵심 도구입니다.
# BFO, DOLCE 같은 상위 온톨로지와 OBO 관계 온톨로지의 `part_of`가 모두 메레올로지에 기반합니다.

# %% [markdown]
# ## 1. 집합론과 무엇이 다른가
#
# | | 집합론 | 메레올로지 |
# |---|---|---|
# | 기본 관계 | 원소 ∈ | 부분 ≤ (part-of) |
# | 추이성 | ∈는 추이적이지 않음 (a ∈ {a} ∈ {{a}} 이지만 a ∉ {{a}}) | ≤는 추이적 |
# | 공집합 | 있음 | 보통 '빈 부분'은 없음 |
# | 같은 원소, 다른 대상? | {a}와 {{a}}는 다름 | 같은 부분들로 이루어진 것은 같음(외연성, 강한 체계에서) |
# | 추상성 | 집합은 추상적 대상 | 합(sum)은 구체적 대상일 수 있음 |
#
# 와이어 톱은 부품들의 **집합**이 아닙니다. 부품들의 집합은 추상적 대상이고, 무게도 없고 무엇을 자르지도 못합니다.
# 와이어 톱은 부품들이 **모여 이룬 구체적인 전체**입니다. 메레올로지는 이 '모여 이룸'을 다룹니다.

# %% [markdown]
# ## 2. 기초 메레올로지 (Ground Mereology, M)
#
# 기본 관계 하나 **P(x, y): x는 y의 부분이다**와 세 개의 공리로 시작합니다.
#
# | 공리 | 식 | 뜻 |
# |---|---|---|
# | 반사성 | P(x, x) | 모든 것은 자기 자신의 (비진)부분이다 |
# | 반대칭성 | P(x, y) ∧ P(y, x) → x = y | 서로가 서로의 부분이면 같은 것이다 |
# | 추이성 | P(x, y) ∧ P(y, z) → P(x, z) | 부분의 부분은 부분이다 |
#
# 이 세 공리는 P가 **부분 순서(partial order)**라는 뜻입니다. 02장에서 공리 세 개로 512개의 해석이 19개로 줄었던 것이 바로 이것이었습니다.
#
# 이 P로부터 다른 관계를 **정의**합니다.
#
# - **진부분 PP(x, y)** := P(x, y) ∧ x ≠ y — 자기 자신이 아닌 부분
# - **겹침 O(x, y)** := ∃z (P(z, x) ∧ P(z, y)) — 공통 부분이 있음
# - **분리 D(x, y)** := ¬O(x, y) — 공통 부분이 없음
# - **아래겹침 U(x, y)** := ∃z (P(x, z) ∧ P(y, z)) — 둘 다를 부분으로 갖는 무언가가 있음

# %% [markdown]
# ## 3. 실습 1: 메레올로지 검증기

# %%
from itertools import product

class Mereology:
    def __init__(self, things, direct_parts):
        """direct_parts: {(부분, 전체), ...} 직접 관계만 적으면 반사·추이 폐포를 계산한다."""
        self.things = set(things)
        self.P = {(x, x) for x in self.things} | set(direct_parts)
        self._closure()

    def _closure(self):
        changed = True
        while changed:
            changed = False
            for (a, b), (c, d) in product(list(self.P), repeat=2):
                if b == c and (a, d) not in self.P:
                    self.P.add((a, d)); changed = True

    def part(self, x, y):        return (x, y) in self.P
    def proper_part(self, x, y): return self.part(x, y) and x != y
    def overlap(self, x, y):     return any(self.part(z, x) and self.part(z, y) for z in self.things)
    def disjoint(self, x, y):    return not self.overlap(x, y)
    def parts_of(self, y):       return {x for x in self.things if self.part(x, y)}
    def atoms(self):             return {x for x in self.things if not any(self.proper_part(z, x) for z in self.things)}

    def check(self):
        T = self.things
        res = {
            "반사성": all(self.part(x, x) for x in T),
            "반대칭성": all(not (self.part(x, y) and self.part(y, x)) or x == y for x in T for y in T),
            "추이성": all(not (self.part(x, y) and self.part(y, z)) or self.part(x, z) for x in T for y in T for z in T),
        }
        weak = [(x, y) for x in T for y in T if self.proper_part(x, y)
                and not any(self.part(z, y) and self.disjoint(z, x) for z in T)]
        res["약한 보충"] = not weak
        return res, weak

# 절단 로봇 시스템 (일반적인 구성, 학습용)
things = ["CuttingSystem", "RobotArm", "WireSawUnit", "Wire", "DiamondBead", "Pulley",
          "Joint1", "Joint2", "Controller"]
direct = {
    ("RobotArm", "CuttingSystem"), ("WireSawUnit", "CuttingSystem"), ("Controller", "CuttingSystem"),
    ("Joint1", "RobotArm"), ("Joint2", "RobotArm"),
    ("Wire", "WireSawUnit"), ("Pulley", "WireSawUnit"), ("DiamondBead", "Wire"),
}
M = Mereology(things, direct)
report, weak_violations = M.check()
print("공리 검사:", report)
print()
print("DiamondBead는 CuttingSystem의 부분인가? (추이성으로 도출)", M.part("DiamondBead", "CuttingSystem"))
print("Wire와 WireSawUnit은 겹치는가?", M.overlap("Wire", "WireSawUnit"))
print("Wire와 RobotArm은 분리되어 있는가?", M.disjoint("Wire", "RobotArm"))
print("원자(더 쪼갤 부분이 없는 것):", sorted(M.atoms()))

# %% [markdown]
# 직접 관계 8개만 적었는데, 추이성 덕분에 "비드는 절단 시스템의 부분이다" 같은 사실이 자동으로 나왔습니다.
# 그런데 **약한 보충**이 실패했습니다. 이것이 무슨 뜻인지 보겠습니다.

# %% [markdown]
# ## 4. 보충 원리 — 부분이 하나뿐인 전체는 없다
#
# 다음 상황을 생각해 봅시다. x가 y의 진부분인데, y에는 x 말고 다른 부분이 **전혀 없다**.
# 그렇다면 y는 x보다 '더 큰' 무엇인가요? y에서 x를 빼면 아무것도 남지 않습니다. 이상합니다.
# 이 직관을 공리로 만든 것이 보충 원리입니다.
#
# - **약한 보충 (Weak Supplementation)**: PP(x, y) → ∃z (P(z, y) ∧ D(z, x))
#   "y에 진부분 x가 있다면, y에는 x와 겹치지 않는 다른 부분도 있다."
# - **강한 보충 (Strong Supplementation)**: ¬P(y, x) → ∃z (P(z, y) ∧ D(z, x))
#   "y가 x의 부분이 아니라면, y에는 x와 겹치지 않는 부분이 있다." (같은 부분을 가진 둘은 같다는 외연성을 함축)
#
# 기초 메레올로지 M에 약한 보충을 더하면 **최소 메레올로지(MM)**, 강한 보충을 더하면 **외연적 메레올로지(EM)**라고 부릅니다.

# %%
print("약한 보충 위반:", weak_violations)

# %% [markdown]
# **위반: (DiamondBead, Wire).** 우리는 와이어의 부분으로 다이아몬드 비드 **하나만** 적었습니다.
# 그러면 와이어 = 비드 + (아무것도 없음)이 되어, 와이어가 비드와 다른 무엇이라는 게 설명되지 않습니다.
# 실제로 와이어에는 비드를 꿰고 있는 **강선 코어**가 있습니다. 우리가 **빼먹은** 것입니다.

# %%
M2 = Mereology(things + ["SteelCore"], direct | {("SteelCore", "Wire")})
print("강선 코어 추가 후:", M2.check()[0])

# %% [markdown]
# 공리 검사가 **모델링 누락**을 찾아 주었습니다. 형식 공리의 실무적 가치가 바로 여기에 있습니다.
# 공리는 "세계는 이래야 한다"는 주장이고, 데이터가 공리를 어기면 데이터가 불완전하거나 틀렸다는 신호입니다.
# (OWL에서는 이런 검사를 직접 하기 어렵고, 25~26장의 SHACL로 하게 됩니다.)

# %% [markdown]
# ## 5. 합(fusion)과 합성의 문제
#
# **합(sum, fusion)**: 여러 대상 a, b, …의 합은 "그것들을 모두 부분으로 가지면서, 그것들과 겹치지 않는 부분은 없는 것"입니다.
# 대략 "그것들을 딱 모아 놓은 것"입니다.
#
# 이제 어려운 질문이 생깁니다. **아무 것들이나 모으면 그 합이 존재하는가?**
#
# - **무제한 합성 (unrestricted composition)**: 그렇다. 내 왼쪽 신발과 달의 합도 하나의 대상이다. (고전 외연적 메레올로지, 루이스)
# - **허무주의 (nihilism)**: 아니다. 진짜로 있는 것은 부분 없는 원자들뿐이고, '와이어 톱'은 "와이어 톱 모양으로 배열된 원자들"일 뿐이다.
# - **중간 입장**: 반 인와겐(van Inwagen)의 **특수 합성 질문**: "언제 여러 것이 모여 하나가 되는가?" 그의 답은 "그것들의 활동이 하나의 생명을 이룰 때"였다(생물만 진짜 복합체).
#
# 공학 온톨로지는 보통 실용적인 중간 입장을 택합니다. **기능적으로 통합된 것**(조립된 장비, 건물)은 하나의 대상으로 인정하고, 임의의 모음(신발 + 달)은 인정하지 않습니다.
# 이 판단 기준이 18장 OntoClean의 **통일성(unity)** 메타속성입니다.

# %%
def fusion_candidates(M, members):
    """members를 모두 부분으로 가지는 것들 중 가장 작은 것(최소 상한)을 찾는다 — 이 유한 모형 안에서의 합."""
    uppers = [y for y in M.things if all(M.part(m, y) for m in members)]
    minimal = [y for y in uppers if not any(M.proper_part(z, y) for z in uppers)]
    return minimal

print("Wire와 Pulley의 합:", fusion_candidates(M2, ["Wire", "Pulley"]))
print("Joint1과 Wire의 합:", fusion_candidates(M2, ["Joint1", "Wire"]))
print("Joint1과 Joint2의 합:", fusion_candidates(M2, ["Joint1", "Joint2"]))

# %% [markdown]
# **결과 읽기.**
# - Wire + Pulley의 합은 WireSawUnit입니다. 와이어 톱 유닛이 딱 이 둘로 이루어졌기 때문입니다.
# - Joint1 + Wire를 모두 포함하는 가장 작은 것은 CuttingSystem 전체입니다. 그러나 엄밀히 말해 CuttingSystem은 이 둘의 **합이 아닙니다**(Controller 등 둘과 겹치지 않는 부분이 있으므로). 이 모형에는 "Joint1 + Wire"라는 대상이 따로 없습니다.
# - 무제한 합성을 받아들인다면 "Joint1 + Wire"라는 이름 없는 대상을 영역에 추가해야 합니다. 그것이 정말 필요한가? 이것이 합성의 문제입니다.

# %% [markdown]
# ## 6. '부분'은 하나가 아니다
#
# 언어학자·심리학자 Winston, Chaffin, Herrmann(1987)은 일상 언어의 '부분'을 여러 관계로 분류했습니다.
#
# | 종류 | 예 | 특징 |
# |---|---|---|
# | 구성품 – 통합체 (component / integral object) | 바퀴 – 자동차, 비드 – 와이어 | 구조적·기능적 역할이 있음 |
# | 구성원 – 집합체 (member / collection) | 나무 – 숲, 작업자 – 작업팀 | 구성원은 같은 종류, 역할 구분 없음 |
# | 몫 – 덩어리 (portion / mass) | 조각 – 파이, 시료 – 콘크리트 | 몫과 전체가 같은 종류의 물질 |
# | 재료 – 대상 (stuff / object) | 강철 – 와이어, 콘크리트 – 차폐벽 | "~로 만들어졌다" |
# | 단계 – 활동 (feature / activity) | 절단 – 해체 작업 | 시간적 부분 |
# | 장소 – 영역 (place / area) | 방 – 건물, 오아시스 – 사막 | 공간적 포함 |
#
# 같은 종류끼리는 추이성이 대체로 성립하지만, **종류를 섞으면 추이성이 깨지는 것처럼 보입니다.**

# %%
typed_parts = {
    ("hand_of_kim", "kim"): "component",
    ("kim", "team_A"): "member",
    ("steel", "wire1"): "stuff",
    ("wire1", "saw1"): "component",
    ("room_RV", "containment"): "place",
}

def naive_chain(rel):
    out = []
    for (a, b), t1 in rel.items():
        for (c, d), t2 in rel.items():
            if b == c:
                out.append(((a, d), t1, t2))
    return out

for (pair, t1, t2) in naive_chain(typed_parts):
    ok = "✔ 그럴듯함" if t1 == t2 else "✘ 이상함"
    print(f"{pair[0]:12s} part-of {pair[1]:8s}  (근거: {t1} + {t2})  {ok}")

# %% [markdown]
# - "김 기사의 손은 작업팀 A의 부분이다" — 이상합니다. 구성품 관계와 구성원 관계를 이었기 때문입니다.
# - "강철은 톱의 부분이다" — 미묘합니다. 재료 관계와 구성품 관계를 이었습니다. "톱은 (부분적으로) 강철로 만들어졌다"는 참이지만 "강철이 톱의 부분"이라고 하지는 않습니다.
#
# 그래서 잘 설계된 온톨로지는 관계를 **나눕니다**.
# - OBO 관계 온톨로지: `part_of`(추이적), `member_of`(추이적이지 않음), `has_component`
# - 이 레포의 캡스톤(28장): `partOf`(구성품, 추이적), `madeOf`(재료), `locatedIn`(장소)
#
# 그리고 서로 다른 관계 사이에 **허용되는 사슬만** 명시합니다. 예를 들어 "locatedIn ∘ partOf → locatedIn"(방 안에 있으면, 방이 속한 건물 안에도 있다)은 허용됩니다(24장 OWL 속성 사슬).

# %% [markdown]
# ## 7. 직접 부분과 추이적 부분
#
# 추이성은 강력하지만 실무에서는 문제도 만듭니다. "와이어 톱의 부품 목록을 보여 달라"고 하면, 추이적 partOf는 비드 수백 개와 나사 하나하나까지 모두 돌려줍니다.
# 그래서 많은 온톨로지는 **직접 부분(directPartOf, 추이적이지 않음)**과 **부분(partOf, 추이적)**을 함께 두고, 직접 부분을 부분의 하위 속성으로 선언합니다.

# %%
direct_part_of = {("DiamondBead", "Wire"), ("SteelCore", "Wire"), ("Wire", "WireSawUnit"),
                  ("Pulley", "WireSawUnit"), ("WireSawUnit", "CuttingSystem")}
M3 = Mereology({x for p in direct_part_of for x in p}, direct_part_of)

whole = "CuttingSystem"
print("직접 부분 (BOM 1단계):", sorted(a for (a, b) in direct_part_of if b == whole))
print("모든 진부분 (전개 BOM):", sorted(x for x in M3.parts_of(whole) if x != whole))

# %% [markdown]
# 제조업의 부품표(BOM)에서 '1단계 BOM'과 '전개 BOM'의 구분이 바로 이것입니다.
# 온톨로지에서는 `directPartOf rdfs:subPropertyOf partOf`, `partOf a owl:TransitiveProperty`로 표현합니다(22, 24장).

# %% [markdown]
# ## 핵심 정리
#
# 1. 메레올로지는 **부분(≤)**을 기본 관계로 하는 형식 체계다. 원소(∈)와 달리 추이적이고, 합은 구체적 대상일 수 있다.
# 2. 기초 공리: **반사성, 반대칭성, 추이성** → 부분 순서. 진부분·겹침·분리는 정의된다.
# 3. **보충 원리**: 부분이 하나뿐인 전체는 없다. 이 공리 검사가 모델링 누락을 찾아 준다.
# 4. **합성의 문제**: 무엇이 모이면 하나의 대상이 되는가. 공학은 기능적 통합(통일성)을 기준으로 삼는다.
# 5. 일상의 '부분'은 여러 관계(구성품, 구성원, 재료, 장소, 단계)다. **섞으면 추이성이 깨진다** → 관계를 나눠라.
# 6. 실무에서는 **직접 부분**과 **추이적 부분**을 함께 둔다.
#
# ## 생각해 볼 질문
#
# 1. 방사화된 원자로 부품을 절단해 여러 조각으로 나눴을 때, 각 조각은 원래 부품의 무엇인가? (부분? 몫? 산출물?) 절단 후에도 원래 부품은 존재하는가?
# 2. 무제한 합성을 받아들이면 "격납건물 + 보조건물의 모든 강철"이라는 대상이 생긴다. 방사성 폐기물 재고 관리에서 이런 대상이 유용할 수 있을까?
#
# ## 연습문제
#
# **문제 9-1.** `Mereology` 클래스에 **강한 보충** 검사 메서드를 추가하고, 약한 보충은 만족하지만 강한 보충은 어기는 작은 예를 만드세요. (힌트: 서로 다른 두 대상이 정확히 같은 부분들을 가진 경우)
#
# **문제 9-2.** `typed_parts`에서 "같은 종류끼리만 추이적으로 잇고, 'locatedIn ∘ place → locatedIn' 같은 허용된 사슬만 추가로 허용하는" 추론 함수를 만드세요.

# %%
# 문제 9-1, 9-2 풀이 공간
