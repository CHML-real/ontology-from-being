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
# # 24. OWL 속성 공리, 동일성, 그리고 추론기
#
# **학습 목표**
# - 객체 속성·데이터 속성·주석 속성을 구분한다.
# - 속성의 성질(추이성, 대칭성, 비대칭성, 함수성, 역함수성, 역관계, 속성 사슬)을 선언하고 그 추론 결과를 확인한다.
# - **owl:sameAs / differentFrom**과 함수적 속성으로 **동일성 기준**(10장)을 선언하고, 데이터 통합에 적용한다.
# - OWL 2 프로파일(EL, QL, RL, DL)의 차이를 알고, 규칙 기반 추론기(owlrl)와 타블로 추론기(HermiT)의 결과 차이를 직접 비교한다.
#
# ---
#
# ## 들어가며
#
# 23장이 클래스에 대한 공리였다면, 이 장은 **관계(속성)**에 대한 공리입니다.
# 09장 메레올로지에서 "부분의 부분은 부분"(추이성), "방 안에 있으면 건물 안에도 있다"(관계 사슬)를 배웠고, 21장에서는 이것을 질의마다 속성 경로로 적었습니다.
# OWL에서는 이런 성질을 **속성 자체에 한 번 선언**하면 됩니다.
#
# 10장의 동일성 문제도 여기서 형식적인 도구를 얻습니다. "일련번호가 같으면 같은 장비다"를 공리로 선언할 수 있습니다.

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
def local(x): return str(x).split("#")[-1]

def reason(ttl):
    g = Graph(); g.bind("ex", EX)
    g.parse(data=PREFIXES + ttl, format="turtle")
    before = set(g)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g, before

def new_facts(g, before, preds=None):
    out = []
    for s, p, o in set(g) - before:
        if not (str(s).startswith(str(EX)) and str(o).startswith(str(EX))): continue
        if s == o and p in (OWL.sameAs, RDFS.subPropertyOf, RDFS.subClassOf, OWL.equivalentClass, OWL.equivalentProperty): continue
        if preds and p not in preds: continue
        out.append(f"{local(s)} {g.namespace_manager.normalizeUri(p)} {local(o)}")
    return sorted(out)

def errors(g): return [str(o).replace(str(EX), "ex:") for o in g.objects(None, ERR)]

# %% [markdown]
# ## 1. 세 종류의 속성
#
# | 종류 | 목적어 | 예 | 추론에 쓰이나 |
# |---|---|---|---|
# | `owl:ObjectProperty` | 개체 (IRI) | `ex:hasPart`, `ex:locatedIn` | 예 |
# | `owl:DatatypeProperty` | 리터럴 (값) | `ex:massKg`, `ex:serialNumber` | 예 |
# | `owl:AnnotationProperty` | 무엇이든 | `rdfs:label`, `rdfs:comment`, `ex:source` | **아니오** (설명용) |
#
# 주석 속성은 추론기가 무시합니다. 사람을 위한 설명, 출처, 작성자, 버전 같은 **메타데이터**에 씁니다.
# 03장의 구분으로 보면, 객체 속성은 **관계**, 데이터 속성은 **양·질의 값**입니다.

# %% [markdown]
# ## 2. 속성의 성질
#
# | 성질 | 공리 | 의미 | 예 |
# |---|---|---|---|
# | 추이적 | `p a owl:TransitiveProperty` | p(a,b), p(b,c) → p(a,c) | partOf (09장) |
# | 대칭적 | `p a owl:SymmetricProperty` | p(a,b) → p(b,a) | adjacentTo, connectedTo |
# | 비대칭적 | `p a owl:AsymmetricProperty` | p(a,b) → ¬p(b,a) | properPartOf |
# | 비반사적 | `p a owl:IrreflexiveProperty` | ¬p(a,a) | properPartOf, precedes |
# | 함수적 | `p a owl:FunctionalProperty` | 값이 많아야 하나 | hasSerialNumber, birthDate |
# | 역함수적 | `p a owl:InverseFunctionalProperty` | 값이 같으면 주어도 같다 | serialNumber → 동일성 기준 |
# | 역관계 | `p owl:inverseOf q` | p(a,b) ↔ q(b,a) | hasPart / partOf |
# | 하위 속성 | `p rdfs:subPropertyOf q` | p(a,b) → q(a,b) | directPartOf ⊑ partOf |
# | 속성 사슬 | `t owl:propertyChainAxiom (p q)` | p(a,b), q(b,c) → t(a,c) | locatedIn ∘ partOf → locatedIn |
# | 서로소 속성 | `p owl:propertyDisjointWith q` | p(a,b)와 q(a,b)가 함께 성립할 수 없음 | inputOf / outputOf |

# %% [markdown]
# ## 3. 실습 1: 메레올로지를 OWL로
#
# 09장의 결론("직접 부분과 추이적 부분을 함께 두라", "관계 사슬로 위치를 상속하라")을 OWL 공리로 씁니다.

# %%
g, before = reason("""
ex:directPartOf rdfs:subPropertyOf ex:partOf .
ex:partOf a owl:TransitiveProperty ; owl:inverseOf ex:hasPart .
ex:locatedIn owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) .
ex:properPartOf a owl:AsymmetricProperty , owl:IrreflexiveProperty .
ex:adjacentTo a owl:SymmetricProperty .

ex:bead1  ex:directPartOf ex:wire1 .
ex:wire1  ex:directPartOf ex:saw1 .
ex:saw1   ex:directPartOf ex:robot1 .
ex:robot1 ex:locatedIn ex:roomA .
ex:roomA  ex:partOf ex:floor2 .
ex:floor2 ex:partOf ex:containment .
ex:roomA  ex:adjacentTo ex:roomB .
""")
print("[partOf — 추이성]")
for f in new_facts(g, before, {EX.partOf}): print("  ", f)
print("[hasPart — 역관계]")
for f in new_facts(g, before, {EX.hasPart}): print("  ", f)
print("[locatedIn — 속성 사슬]")
for f in new_facts(g, before, {EX.locatedIn}): print("  ", f)
print("[adjacentTo — 대칭성]")
for f in new_facts(g, before, {EX.adjacentTo}): print("  ", f)

# %% [markdown]
# 직접 부분 관계 3개만 적었는데:
# - 하위 속성 → partOf, 추이성 → 비드는 로봇의 부분, 역관계 → 로봇은 비드를 부분으로 가짐
# - 사슬 → 로봇은 2층에도, 격납건물에도 있음 (21장에서 `locatedIn/partOf*` 경로로 질의하던 것이 이제 **사실**이 됨)
# - 대칭 → roomB는 roomA에 인접
#
# 이제 "격납건물 안에 있는 것"을 물을 때 누구든 `?x ex:locatedIn ex:containment` 한 줄로 물으면 됩니다. 지식이 질의에서 어휘로 옮겨졌습니다.

# %% [markdown]
# ### 비대칭·비반사 속성으로 오류 잡기

# %%
g, _ = reason("""
ex:properPartOf a owl:AsymmetricProperty , owl:IrreflexiveProperty .
ex:wire1 ex:properPartOf ex:saw1 .
ex:saw1  ex:properPartOf ex:wire1 .    # 서로가 서로의 진부분?
ex:bead9 ex:properPartOf ex:bead9 .    # 자기 자신의 진부분?
""")
for e in errors(g): print("모순:", e[:120])

# %% [markdown]
# 09장의 반대칭성 공리(서로의 부분이면 같은 것)를 '진부분' 관계에 적용하면 비대칭성이 됩니다. 데이터 입력 실수(방향을 거꾸로 적음)를 잡아 줍니다.

# %% [markdown]
# ## 4. 동일성: sameAs, differentFrom, 그리고 동일성 기준
#
# 10장에서 "어느 기준으로 같은지를 명시하라"고 했습니다. OWL은 그 기준을 **속성의 성질**로 선언하게 해 줍니다.
#
# - **InverseFunctionalProperty**: "이 값이 같으면 같은 대상이다" → 일련번호, 주민번호, 자산 번호
# - **FunctionalProperty**: "이 대상의 값은 많아야 하나다" → 두 값이 적혀 있으면 두 값이 같다고 추론
# - **owl:hasKey**: 여러 속성의 조합으로 동일성 기준 선언 (데이터 속성에도 쓸 수 있음)
#
# 추론기가 `a owl:sameAs b`를 얻으면, 라이프니츠의 '동일자 식별 불가능성'(10장)에 따라 a의 모든 사실이 b에도, b의 모든 사실이 a에도 적용됩니다.

# %%
g, before = reason("""
ex:serialNumber a owl:InverseFunctionalProperty .

ex:asset_DB_0042  ex:serialNumber "DWS-2021-0007" ; ex:lastInspection "2026-11-02" ; ex:owner ex:decom_team1 .
ex:field_log_saw1 ex:serialNumber "DWS-2021-0007" ; ex:operatingHours 1240 ; ex:locatedIn ex:roomA .
ex:field_log_saw2 ex:serialNumber "DWS-2022-0013" ; ex:locatedIn ex:roomB .
""")
same = sorted({tuple(sorted((local(s), local(o)))) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))})
print("추론된 동일성:", same)
print("\n병합 효과 — asset_DB_0042에서 볼 수 있게 된 정보:")
for p, o in sorted(g.predicate_objects(EX.asset_DB_0042)):
    if p not in (OWL.sameAs, RDF.type):
        print(f"   {g.namespace_manager.normalizeUri(p):20s} {local(o) if isinstance(o, URIRef) else o}")

# %% [markdown]
# 자산 DB와 현장 로그의 두 기록이 **같은 톱**이라는 결론이 나왔고, 자산 DB 쪽에서도 위치와 운전 시간을 볼 수 있게 되었습니다.
# 이것이 OWL 기반 **엔티티 해결(entity resolution)**입니다. 10장의 데이터 통합 실습을 표준 방식으로 한 것입니다.
#
# **주의**: 동일성 기준을 잘못 고르면 추론기가 다른 두 대상을 합쳐 버립니다. 10장 연습문제의 '명판을 옮겨 단 톱'처럼, 기준이 실제로 동일성을 보장하는지 따져야 합니다.

# %% [markdown]
# ### 함수적 속성과 UNA — 모순을 원한다면
#
# 23장 8절에서 수 제한이 모순이 아니라 sameAs를 낳는 것을 봤습니다. 함수적 속성도 마찬가지입니다.

# %%
g, _ = reason("""
ex:usesDevice a owl:FunctionalProperty .
ex:op2 ex:usesDevice ex:torch1 .
ex:op2 ex:usesDevice ex:saw_B .
""")
print("differentFrom 없이:", "모순" if errors(g) else "모순 없음 →",
      sorted({tuple(sorted((local(s), local(o)))) for s, o in g.subject_objects(OWL.sameAs) if s != o and str(s).startswith(str(EX))}))

g, _ = reason("""
ex:usesDevice a owl:FunctionalProperty .
ex:op2 ex:usesDevice ex:torch1 .
ex:op2 ex:usesDevice ex:saw_B .
ex:torch1 owl:differentFrom ex:saw_B .
""")
print("differentFrom 추가:", errors(g)[0][:100] if errors(g) else "모순 없음")

# %% [markdown]
# 이 패턴은 32장에서 결정적입니다. LLM이 "op2는 saw_B를 썼다"고 주장했는데 기록에는 torch1이 있을 때, 이것을 **모순**으로 판정하려면
# (1) usesDevice가 함수적이고 (2) 장비들이 서로 다르다는 것이 명시되어 있어야 합니다. 그렇지 않으면 추론기는 "saw_B는 torch1의 다른 이름이구나"라고 결론 내립니다.
#
# 실무에서는 같은 출처 안의 개체들이 서로 다르다는 것을 `owl:AllDifferent`로 한꺼번에 선언하거나, 처음부터 UNA를 가정하는 추론기 설정을 쓰기도 합니다.

# %% [markdown]
# ## 5. OWL 2 프로파일
#
# OWL 2 전체(DL)는 추론이 매우 어렵습니다(N2EXPTIME). 그래서 용도별로 **잘라 낸 부분 언어(프로파일)**가 정의되어 있습니다.
#
# | 프로파일 | 허용하는 것 | 추론 복잡도 | 적합한 용도 | 대표 추론기 |
# |---|---|---|---|---|
# | **OWL 2 EL** | ⊓, ∃, 속성 사슬, 추이성 (⊔, ∀, 부정 거의 없음) | 다항 시간 | 클래스가 매우 많은 분류 (SNOMED CT) | ELK (15장 방식) |
# | **OWL 2 QL** | 관계형 DB로 번역 가능한 부분 | 데이터 크기에 대해 로그 공간 | 기존 DB 위에서 온톨로지 질의 (OBDA) | Ontop |
# | **OWL 2 RL** | 규칙(IF-THEN)으로 구현 가능한 부분 | 다항 시간 | 대량 데이터에 규칙 추론 | owlrl, RDFox, GraphDB |
# | **OWL 2 DL** | 전부 (SROIQ(D)) | N2EXPTIME | 표현력이 꼭 필요한 정밀 모델 | HermiT, Pellet (16장 방식) |
#
# 이 레포가 주로 쓰는 `owlrl`은 **RL 프로파일**의 규칙을 구현합니다. 그래서 경우 나누기가 필요한 추론(⊔, ¬이 얽힌 것)은 하지 않습니다.
#
# 주의할 점이 하나 더 있습니다. owlrl은 입력이 RL 프로파일 안에 있는지 **검사하지 않고**, 적용할 수 있는 RL 규칙을 그냥 적용합니다.
# 그래서 RL 밖의 공리(예: 23장의 존재 제한이 들어간 equivalentClass)가 섞여 있으면 **일부 귀결만** 계산됩니다. 결과가 그럴듯해도 "빠짐없이 추론했다"고 말할 수는 없습니다.
# 중요한 온톨로지라면 DL 추론기로 교차 검증하고(29장), 프로파일 검사 도구(예: OWL API의 프로파일 검사기, ROBOT의 `validate-profile`)로 어느 공리가 프로파일을 벗어나는지 확인하는 것이 좋습니다.

# %% [markdown]
# ## 6. 실습 2: owlrl(RL) vs HermiT(DL) 비교
#
# 경우 나누기가 필요한 문제를 두 추론기에 줘 봅시다.
#
# - 절단 장치 ≡ 와이어 톱 ⊔ 플라즈마 토치
# - dev9는 절단 장치이고, 플라즈마 토치가 **아니다**
# - 질문: dev9는 와이어 톱인가? → 논리적으로는 **예** (16장의 ⊔-규칙: 플라즈마 토치 쪽 가지가 충돌하므로 와이어 톱 쪽만 남음)

# %%
g, _ = reason("""
ex:CuttingDevice owl:equivalentClass [ owl:unionOf ( ex:WireSaw ex:PlasmaTorch ) ] .
ex:dev9 a ex:CuttingDevice , [ owl:complementOf ex:PlasmaTorch ] .
""")
print("[owlrl, RL] dev9의 유형:", sorted(local(t) for t in g.objects(EX.dev9, RDF.type) if str(t).startswith(str(EX))))

# %% [markdown]
# owlrl은 dev9를 와이어 톱으로 추론하지 **못합니다.** RL 규칙에는 "합집합 + 한쪽 배제 → 다른 쪽"이라는 경우 나누기 규칙이 없기 때문입니다.
#
# 이제 타블로(하이퍼타블로) 추론기 HermiT로 같은 문제를 풀어 봅니다. HermiT는 Java로 동작하므로, **Java가 설치되어 있을 때만** 아래 셀이 실행됩니다. 없으면 건너뛰어도 이후 장에는 영향이 없습니다.

# %%
import shutil
if shutil.which("java"):
    from owlready2 import get_ontology, Thing, sync_reasoner, Not
    onto = get_ontology("http://example.org/hermit_compare.owl")
    with onto:
        class WireSaw(Thing): pass
        class PlasmaTorch(Thing): pass
        class CuttingDevice(Thing):
            equivalent_to = [WireSaw | PlasmaTorch]
        dev9 = CuttingDevice("dev9")
        dev9.is_a.append(Not(PlasmaTorch))
    sync_reasoner(debug=0)
    print("[HermiT, DL] dev9의 유형:", dev9.is_a)
else:
    print("Java가 없어 HermiT 예제를 건너뜁니다. (결과: HermiT는 dev9를 WireSaw로 추론합니다.)")

# %% [markdown]
# HermiT는 dev9가 **WireSaw**임을 추론합니다. 16장에서 직접 만든 타블로가 하던 바로 그 경우 나누기입니다.
#
# **어떤 추론기를 쓸까?**
# - 데이터가 많고, 공리가 대부분 하위 클래스·도메인·역관계·추이성·사슬·정의(⊓, ∃) 정도라면 → **RL/EL 추론기**(빠르고 예측 가능)
# - ⊔, ¬, 수 제한이 얽힌 정밀한 추론이 필요하고 데이터가 많지 않다면 → **DL 추론기**
# - 이 레포의 28~32장은 RL(owlrl)로 충분하도록 설계했습니다. 실무에서도 대규모 지식그래프는 대부분 RL 계열을 씁니다.

# %% [markdown]
# ## 7. 실습 3: 추론기 결과를 '구체화'해서 저장하기
#
# 추론 결과를 그래프에 저장해 두는 것을 **구체화(materialization)**라고 합니다. 질의가 빨라지는 대신, 원본 데이터가 바뀌면 다시 추론해야 합니다.
# 원본과 추론 결과를 **분리**해 저장하면 관리가 쉽습니다.

# %%
from pathlib import Path
DATA = Path("../data")

base = Graph().parse(data=PREFIXES + """
ex:partOf a owl:TransitiveProperty ; owl:inverseOf ex:hasPart .
ex:locatedIn owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) .
ex:robot1 ex:locatedIn ex:roomA . ex:roomA ex:partOf ex:containment .
ex:bead1 ex:partOf ex:wire1 . ex:wire1 ex:partOf ex:saw1 .
""", format="turtle")
full = Graph() + base
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(full)
inferred_only = Graph()
for t in full - base:
    s, p, o = t
    if str(s).startswith(str(EX)) and not (s == o and p in (OWL.sameAs,)) and str(p).startswith(str(EX)):
        inferred_only.add(t)
inferred_only.bind("ex", EX)
base.serialize(DATA / "24_base.ttl", format="turtle")
inferred_only.serialize(DATA / "24_inferred.ttl", format="turtle")
print(f"원본 {len(base)} 트리플 → 24_base.ttl")
print(f"추론된 도메인 사실 {len(inferred_only)} 트리플 → 24_inferred.ttl")
print(inferred_only.serialize(format="turtle"))

# %% [markdown]
# ## 핵심 정리
#
# 1. 속성 종류: **객체 속성**(관계), **데이터 속성**(값), **주석 속성**(설명, 추론 안 함).
# 2. 속성 성질: 추이·대칭·비대칭·비반사·함수·역함수·역관계·하위 속성·**속성 사슬**. 메레올로지와 위치 상속을 어휘에 넣는다.
# 3. **역함수적 속성 / hasKey = 동일성 기준 선언.** sameAs가 추론되면 정보가 병합된다(동일자 식별 불가능성).
# 4. UNA가 없으므로 함수적 속성·수 제한은 sameAs를 낳는다. **모순을 원하면 differentFrom을 명시**하라.
# 5. **프로파일**: EL(분류), QL(DB 위 질의), RL(규칙, 대량 데이터), DL(전체). owlrl은 RL이라 경우 나누기를 하지 않는다.
# 6. 추론 결과는 원본과 **분리해 구체화**하면 관리가 쉽다.
#
# ## 생각해 볼 질문
#
# 1. `ex:serialNumber`를 역함수적 속성으로 선언했는데, 협력사 데이터에 일련번호 형식이 달라("DWS-2021-0007" vs "DWS20210007") 같은 장비가 연결되지 않는다면? 어디서 해결해야 할까?
# 2. 속성 사슬 `locatedIn ∘ partOf → locatedIn`은 항상 참인가? "배관 안의 물은 배관의 부분인 플랜지 안에 있다"처럼 이상한 결론이 나오는 경우를 생각해 보자.
#
# ## 연습문제
#
# **문제 24-1.** `ex:precedes`(작업 순서)를 추이적이고 비반사적인 속성으로 선언하고, op1 → op2 → op3 → op1처럼 순환하는 일정을 넣으면 모순이 탐지되는지 확인하세요. 왜 그런지 설명하세요.
#
# **문제 24-2.** `owl:hasKey`로 (제조사, 모델명, 제조 연도, 일련번호) 조합을 장비의 동일성 기준으로 선언하는 Turtle을 작성하세요. (OWL-RL에서 hasKey는 이름 있는 개체에만 적용됩니다.)
#
# **문제 24-3.** 4절의 엔티티 해결 예에 "현장 로그 2"를 추가해 같은 일련번호인데 위치가 roomB로 적힌 기록을 넣으세요. 병합 후 saw1의 위치가 두 개가 됩니다. 이것을 모순으로 잡으려면 어떤 공리가 필요할까요?

# %%
# 문제 24-1 ~ 24-3 풀이 공간
