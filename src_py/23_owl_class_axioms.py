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
# # 23. OWL 클래스 공리 — 정의, 제약, 서로소
#
# **학습 목표**
# - OWL 2가 서술논리 SROIQ(D)를 RDF 문법으로 쓴 것임을 이해하고, **DL 표기 ↔ Turtle ↔ 맨체스터 문법**을 오갈 수 있다.
# - 클래스 생성자(교집합, 합집합, 여집합, 존재 제한, 값 제한, hasValue, 수 제한, 열거)를 쓸 수 있다.
# - **정의된 클래스(equivalentClass)**로 개체를 자동 분류하고, **서로소(disjointWith)**로 모순을 탐지한다.
# - OWL-RL 추론기(`owlrl`)가 **할 수 있는 것과 없는 것**을 구분한다(규칙 기반 프로파일의 한계).
#
# ---
#
# ## 들어가며
#
# 22장 끝에서 RDFS의 한계를 정리했습니다. 부정·서로소가 없어 모순을 못 잡고, 정의(필요충분조건)가 없어 자동 분류를 못 합니다.
# **OWL(Web Ontology Language)**은 이 한계를 넘기 위해 2004년 W3C 권고안이 되었고, 2009년 OWL 2로 확장되었습니다.
#
# OWL 2의 논리적 실체는 13장에서 본 **SROIQ(D)**입니다. 즉 OWL은 새로운 논리가 아니라, 우리가 13~16장에서 다룬 서술논리를 **RDF 트리플로 쓰는 방법**입니다.
# 이 장은 클래스에 대한 공리를, 24장은 속성에 대한 공리를 다룹니다.

# %% [markdown]
# ## 1. 세 가지 표기 대응표
#
# 같은 내용을 세 가지로 쓸 수 있습니다. 논문은 DL 표기, 파일은 Turtle, 사람이 편집할 때(Protégé 등)는 맨체스터 문법을 주로 씁니다.
#
# | 의미 | DL (13장) | OWL Turtle | 맨체스터 문법 |
# |---|---|---|---|
# | 하위 클래스 | C ⊑ D | `C rdfs:subClassOf D` | `C SubClassOf: D` |
# | 동치(정의) | C ≡ D | `C owl:equivalentClass D` | `C EquivalentTo: D` |
# | 교집합 | C ⊓ D | `[owl:intersectionOf (C D)]` | `C and D` |
# | 합집합 | C ⊔ D | `[owl:unionOf (C D)]` | `C or D` |
# | 여집합 | ¬C | `[owl:complementOf C]` | `not C` |
# | 존재 제한 | ∃r.C | `[a owl:Restriction; owl:onProperty r; owl:someValuesFrom C]` | `r some C` |
# | 값 제한 | ∀r.C | `[... owl:allValuesFrom C]` | `r only C` |
# | 특정 값 | ∃r.{a} | `[... owl:hasValue a]` | `r value a` |
# | 수 제한 | ≥n r.C | `[... owl:minQualifiedCardinality n; owl:onClass C]` | `r min n C` |
# | 열거 | {a, b} | `[owl:oneOf (a b)]` | `{a, b}` |
# | 서로소 | C ⊓ D ⊑ ⊥ | `C owl:disjointWith D` | `DisjointClasses: C, D` |
#
# 제한(restriction)은 이름 없는 클래스(빈 노드)로 표현됩니다. "hasPart로 와이어를 하나라도 가진 것들"이라는 **익명 클래스**입니다.

# %% [markdown]
# ## 2. 준비: 추론 도우미

# %%
from rdflib import Graph, Namespace, URIRef, BNode
from rdflib.namespace import RDF, RDFS, OWL
import owlrl

EX = Namespace("http://example.org/decom#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")
PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
"""

def reason(ttl):
    g = Graph(); g.bind("ex", EX)
    g.parse(data=PREFIXES + ttl, format="turtle")
    before = set(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g, before

def types_of(g, ind):
    return sorted(local(t) for t in g.objects(EX[ind], RDF.type) if str(t).startswith(str(EX)))

def local(x): return str(x).split("#")[-1]

def errors(g):
    return [str(o).replace(str(EX), "ex:") for o in g.objects(None, ERR)]

# %% [markdown]
# ## 3. 교집합으로 정의하기 — 유 + 종차 (05장)
#
# "다이아몬드 와이어 톱 = 다이아몬드 비드가 달린 와이어를 가진 와이어 톱"을 OWL로 정의합니다.
#
# - DL: `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`
# - 맨체스터: `DiamondWireSaw EquivalentTo: WireSaw and (hasPart some (Wire and (hasPart some DiamondBead)))`

# %%
g, _ = reason("""
ex:DiamondWireSaw owl:equivalentClass [
    owl:intersectionOf ( ex:WireSaw
        [ a owl:Restriction ; owl:onProperty ex:hasPart ;
          owl:someValuesFrom [ owl:intersectionOf ( ex:Wire
              [ a owl:Restriction ; owl:onProperty ex:hasPart ; owl:someValuesFrom ex:DiamondBead ] ) ] ] ) ] .

ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .
ex:wire1 a ex:Wire ; ex:hasPart ex:bead1 .
ex:bead1 a ex:DiamondBead .

ex:saw2 a ex:WireSaw ; ex:hasPart ex:wire2 .
ex:wire2 a ex:Wire .                         # 비드 정보 없음
""")
for s in ["saw1", "saw2"]:
    print(f"{s}: {types_of(g, s)}")

# %% [markdown]
# - **saw1**은 데이터에 "WireSaw"라고만 적혀 있었지만, 정의를 만족하므로 `DiamondWireSaw`로 **자동 분류**되었습니다(15장에서 직접 구현한 '실현').
# - **saw2**는 분류되지 **않았습니다**. 비드가 없다고 적힌 것이 아니라 비드 정보가 **없을** 뿐이므로, 다이아몬드 와이어 톱인지 아닌지 **모릅니다**(14장 OWA). 추론기는 모르는 것을 단정하지 않습니다.
#
# > **프로파일 주의.** 이 정의처럼 `equivalentClass`의 한쪽에 존재 제한(∃)이 들어간 공리는 엄밀히는 OWL 2 **RL** 프로파일 밖입니다(RL에서 ∃는 하위 클래스 쪽에만 허용).
# > owlrl은 그래도 "조건을 만족하면 분류" 방향의 규칙을 적용하므로 saw1이 분류되지만, 반대 방향("DiamondWireSaw라면 그런 와이어가 있다")은 추론하지 않습니다.
# > 원하는 결과가 나왔다는 것과 모든 논리적 귀결이 계산되었다는 것은 다릅니다. 24장에서 RL과 DL 추론기의 차이를 직접 비교합니다.

# %% [markdown]
# ## 4. 합집합과 여집합
#
# - "절단 장치 = 와이어 톱이거나 플라즈마 토치" → `CuttingDevice ≡ WireSaw ⊔ PlasmaTorch`
# - "비금속 재료 = 재료이면서 금속이 아닌 것" → `NonMetal ≡ Material ⊓ ¬Metal`

# %%
g, _ = reason("""
ex:CuttingDevice owl:equivalentClass [ owl:unionOf ( ex:WireSaw ex:PlasmaTorch ) ] .
ex:saw1 a ex:WireSaw .
ex:torch1 a ex:PlasmaTorch .
ex:dev9 a ex:CuttingDevice .
""")
for s in ["saw1", "torch1", "dev9"]:
    print(f"{s}: {types_of(g, s)}")

# %% [markdown]
# saw1과 torch1은 `CuttingDevice`로 분류되었습니다(합집합의 각 구성원 → 합집합).
# 그런데 dev9는 `CuttingDevice`라고만 적혀 있습니다. 논리적으로 dev9는 "와이어 톱이거나 플라즈마 토치"지만 **어느 쪽인지 모르므로** 둘 다 추론되지 않는 것이 맞습니다.
#
# 여기서 OWL-RL의 한계 하나를 볼 수 있습니다. "dev9가 플라즈마 토치가 **아니라면** 와이어 톱이다" 같은 추론에는 16장의 **경우 나누기**가 필요한데, 규칙 기반인 OWL-RL은 이것을 하지 않습니다(24장에서 HermiT로 비교).

# %% [markdown]
# ## 5. hasValue — 특정 개체로 정의하기
#
# "격납건물에 있는 장비"처럼 **특정 개체**와의 관계로 클래스를 정의할 때 씁니다.

# %%
g, _ = reason("""
ex:ContainmentEquipment owl:equivalentClass [
    owl:intersectionOf ( ex:Equipment [ a owl:Restriction ; owl:onProperty ex:locatedIn ; owl:hasValue ex:containment ] ) ] .
ex:saw1 a ex:Equipment ; ex:locatedIn ex:containment .
ex:torch1 a ex:Equipment ; ex:locatedIn ex:auxBldg .
ex:saw3 a ex:ContainmentEquipment .          # 역방향: 이 분류에서 위치가 추론되는가?
""")
for s in ["saw1", "torch1", "saw3"]:
    print(f"{s}: 유형 {types_of(g, s)}, 위치 {[local(o) for o in g.objects(EX[s], EX.locatedIn)]}")

# %% [markdown]
# - saw1 → 분류됨. torch1 → 분류 안 됨.
# - **saw3**는 "격납건물용 장비"라고만 적었는데 **위치가 격납건물로 추론**되었습니다. 동치(≡)는 양방향이기 때문입니다. "격납건물용 장비라면 격납건물에 있다"(필요조건)도 포함됩니다.
#
# 이것이 정의된 클래스의 양면입니다. 조건을 만족하면 클래스로 분류되고(충분), 클래스에 속하면 조건이 추론됩니다(필요).

# %% [markdown]
# ## 6. 서로소 — 모순 탐지
#
# OWL에서 '틀렸다'고 말할 수 있는 것은 **모순**이 생길 때뿐입니다(12장: 만족 불가능). 서로소 공리가 그 대표입니다.
# 17~18장의 결론("물체와 역할은 서로소", "강관은 폐기물이 아니라 폐기물 지위를 가진다")을 공리로 넣어 봅시다.

# %%
g, _ = reason("""
ex:PhysicalObject owl:disjointWith ex:Role .
ex:SteelPipe rdfs:subClassOf ex:PhysicalObject .
ex:WasteStatus rdfs:subClassOf ex:Role .

ex:pipe7 a ex:SteelPipe , ex:WasteStatus .      # 18장의 잘못된 모델링 그대로
""")
print("[잘못된 모델링]", "모순 발견!" if errors(g) else "일관적")
for e in errors(g): print("   ", e)

g, _ = reason("""
ex:PhysicalObject owl:disjointWith ex:Role .
ex:SteelPipe rdfs:subClassOf ex:PhysicalObject .
ex:WasteStatus rdfs:subClassOf ex:Role .
ex:hasStatus rdfs:range ex:Role .

ex:pipe7 a ex:SteelPipe ; ex:hasStatus ex:pipe7_status .
ex:pipe7_status a ex:WasteStatus .
""")
print("\n[올바른 모델링]", "모순 발견!" if errors(g) else "일관적 ✔")

# %% [markdown]
# 서로소 공리는 **부정적 지식**입니다. 14장에서 "OWA에서 '아니오'를 얻으려면 부정적 지식을 명시해야 한다"고 했습니다.
# 서로소를 넣지 않았다면, pipe7이 강관이면서 폐기물 지위인 것은 그냥 허용되었을 것입니다.
#
# **실무 권고**: 같은 상위 클래스 아래의 형제 클래스들은 대부분 서로소입니다(와이어 톱 ⊥ 플라즈마 토치). 이것을 **명시하는 습관**이 모델 품질을 크게 올립니다.
# OWL 2의 `owl:AllDisjointClasses`로 여러 클래스를 한 번에 서로소로 선언할 수 있습니다.

# %% [markdown]
# ## 7. 값 제한(allValuesFrom)과 그 한계
#
# "플라즈마 토치는 금속만 자를 수 있다" → `PlasmaTorch ⊑ ∀canCut.Metal`
# 이 공리와 "콘크리트는 금속이 아니다"를 함께 두면, "플라즈마 토치로 콘크리트를 자른다"는 데이터가 모순으로 드러나야 합니다(16장 7절에서 타블로로 확인한 것).

# %%
g, _ = reason("""
ex:PlasmaTorch rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:canCut ; owl:allValuesFrom ex:Metal ] .
ex:Concrete owl:disjointWith ex:Metal .

ex:torch1 a ex:PlasmaTorch ; ex:canCut ex:wall3 , ex:pipe7 .
ex:wall3 a ex:Concrete .
""")
print("pipe7의 유형:", types_of(g, "pipe7"), "← ∀ 제한으로 금속임이 추론됨")
print("모순:", errors(g) or "없음")

# %% [markdown]
# - pipe7은 플라즈마 토치가 자를 수 있다고 했으므로 **금속으로 추론**되었습니다. ∀ 제한은 "자르는 대상은 모두 금속"이니까요.
# - wall3도 같은 이유로 금속으로 추론되는데, 콘크리트와 금속은 서로소라 **모순**이 탐지되었습니다.
#
# 13장 4절의 경고도 다시 기억하세요. ∀ 제한만으로 클래스를 **정의**하면(≡ ∀canCut.Metal) 아무것도 자르지 않는 것까지 그 클래스가 됩니다(공허한 참). ∀는 위처럼 **필요조건(⊑)**으로 쓰는 것이 안전합니다.

# %% [markdown]
# ## 8. 수 제한 — 그리고 열린 세계의 함정
#
# "작업은 정확히 하나의 주 장비를 쓴다" → `CuttingOperation ⊑ =1 usesTool`
# 데이터베이스라면 장비를 두 개 적은 작업은 거부됩니다. OWL은 어떻게 할까요?

# %%
g, _ = reason("""
ex:CuttingOperation rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:usesTool ; owl:maxCardinality "1"^^xsd:nonNegativeInteger ] .
ex:op9 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A .
""")
same = [(local(s), local(o)) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))]
print("모순:", errors(g) or "없음")
print("추론된 동일성:", same)

# %% [markdown]
# 모순이 아니라 **"saw1과 saw_A는 같은 장비다"**라는 결론이 나왔습니다!
# OWL에는 고유 이름 가정(UNA)이 없으므로(14장 6절), "장비는 많아야 하나"인데 두 이름이 적혀 있다면 **두 이름이 같은 것을 가리킨다**고 보는 것이 모순 없는 해석입니다.
# 모순을 원한다면 두 장비가 **다르다**는 것을 명시해야 합니다.

# %%
g, _ = reason("""
ex:CuttingOperation rdfs:subClassOf [ a owl:Restriction ; owl:onProperty ex:usesTool ; owl:maxCardinality "1"^^xsd:nonNegativeInteger ] .
ex:op9 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A .
ex:saw1 owl:differentFrom ex:saw_A .
""")
print("differentFrom 추가 후 모순:", errors(g)[:1] or "없음")

# %% [markdown]
# 수 제한의 다른 쪽, `minCardinality`(적어도 n개)는 더 놀랍습니다. "모든 와이어 톱은 적어도 와이어 하나를 가진다"인데 와이어 정보가 없는 톱이 있으면, OWL은 "**어딘가에 와이어가 있겠지**"라고 생각합니다. 모순도 아니고 경고도 아닙니다.
# 08장 콰인의 관점으로는, 존재 제약은 개입을 만들지만 그 존재를 **데이터에 요구하지는 않습니다.**
# 기록 누락을 잡으려면 25장의 SHACL `sh:minCount`가 필요합니다.

# %% [markdown]
# ## 9. 열거(oneOf)와 닫힌 목록
#
# 값이 정해진 목록 중 하나여야 할 때(예: 폐기물 등급 VLLW, LLW, ILW, HLW) `owl:oneOf`로 클래스를 열거할 수 있습니다.

# %%
g, _ = reason("""
ex:WasteClass owl:equivalentClass [ owl:oneOf ( ex:VLLW ex:LLW ex:ILW ex:HLW ) ] .
ex:hasWasteClass rdfs:range ex:WasteClass .
ex:drum1 ex:hasWasteClass ex:LLW .
ex:drum2 ex:hasWasteClass ex:MediumLevel .    # 목록에 없는 값
""")
print("LLW의 유형:", types_of(g, "LLW"))
print("MediumLevel의 유형:", types_of(g, "MediumLevel"))
same = [(local(s), local(o)) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))]
print("모순:", errors(g) or "없음", "/ sameAs:", same or "없음")

# %% [markdown]
# 목록에 없는 MediumLevel도 range 때문에 WasteClass로 추론되었고, **모순이 없습니다.** 왜일까요?
# UNA가 없으므로 "MediumLevel은 사실 VLLW, LLW, ILW, HLW 중 하나의 다른 이름일 수 있다"는 해석이 가능하기 때문입니다.
# (OWL-RL 규칙은 이 경우 sameAs를 특정하지 못해 아무것도 추론하지 않습니다.)
# 닫힌 목록 검사는 OWL보다 **SHACL의 `sh:in`**이 훨씬 자연스럽습니다(25장).

# %% [markdown]
# ## 10. 정리: OWL 클래스 공리를 쓸 때의 감각
#
# | 하고 싶은 일 | OWL로 할 때 일어나는 일 | 더 나은 도구 |
# |---|---|---|
# | 조건으로 자동 분류 | ✔ equivalentClass로 잘 됨 | OWL |
# | 서로 다른 종류의 혼동 탐지 | ✔ disjointWith로 모순 탐지 | OWL |
# | 값의 종류 추론 | ✔ allValuesFrom (⊑로 사용) | OWL |
# | "정확히 하나" 강제 | ✘ sameAs가 추론됨 (UNA 없음) | SHACL `sh:maxCount` |
# | "적어도 하나" 기록 요구 | ✘ 어딘가 있다고 가정 | SHACL `sh:minCount` |
# | 값 목록 강제 | ✘ 다른 이름일 수 있다고 봄 | SHACL `sh:in` |
#
# OWL은 **세계에 대해 추론**하는 데 강하고, **데이터를 검증**하는 데는 약합니다. 26장에서 둘의 분업을 정리합니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. OWL 2 = SROIQ(D)를 RDF로 쓴 것. DL 표기 ↔ Turtle ↔ 맨체스터 문법을 오갈 수 있어야 한다.
# 2. 생성자: intersectionOf(⊓), unionOf(⊔), complementOf(¬), someValuesFrom(∃), allValuesFrom(∀), hasValue, 수 제한, oneOf.
# 3. **equivalentClass**는 양방향: 조건을 만족하면 분류(충분), 클래스면 조건 추론(필요).
# 4. **disjointWith**가 모순 탐지의 핵심. 형제 클래스의 서로소를 명시하는 습관을 들여라.
# 5. ∀는 ⊑로 쓰고 ≡로 정의하지 마라(공허한 참).
# 6. UNA가 없어서 수 제한과 열거는 **모순 대신 sameAs**를 낳는다. 검증은 SHACL로.
# 7. OWL-RL(owlrl)은 규칙 기반이라 경우 나누기가 필요한 추론은 하지 않는다.
#
# ## 생각해 볼 질문
#
# 1. 정의된 클래스를 많이 쓰면 추론기가 개체를 여러 클래스로 자동 분류한다. 이것이 사용자에게 혼란을 줄 때는 언제인가? 어떻게 설명해야 할까(15장 근거 추적)?
# 2. "모든 장비는 정확히 하나의 소유자가 있다"를 OWL 공리로 넣을지, SHACL 형상으로 넣을지, 둘 다 넣을지 결정해 보자. 각각은 무엇을 뜻하는가?
#
# ## 연습문제
#
# **문제 23-1.** "원격 작업이 필요한 절단 작업 ≡ 절단 작업 ⊓ ∃targets.HighDoseComponent"를 정의하고, HighDoseComponent에 속하는 구성품을 대상으로 한 작업이 분류되는지 확인하세요.
#
# **문제 23-2.** `owl:AllDisjointClasses`로 WireSaw, PlasmaTorch, AbrasiveWaterJet을 서로소로 선언하고, 한 장비를 두 종류로 적었을 때 모순이 탐지되는지 확인하세요.
#
# **문제 23-3.** 8절의 maxCardinality 예에서, `saw1`과 `saw_A`의 일련번호가 다르다는 정보(`ex:serialNumber`)만으로 모순을 얻으려면 어떤 공리가 더 필요할까요? (힌트: 24장의 함수적 속성)

# %%
# 문제 23-1 ~ 23-3 풀이 공간
