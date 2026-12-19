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
# # 22. RDFS — 어휘에 의미를 넣는 첫걸음
#
# **학습 목표**
# - RDF 스키마(RDFS)의 핵심 어휘(`rdfs:Class`, `subClassOf`, `subPropertyOf`, `domain`, `range`, `label`, `comment`)를 안다.
# - RDFS **함축 규칙**을 직접 구현해 보고, 표준 추론기(`owlrl`)의 결과와 비교한다.
# - `rdfs:domain`/`range`가 **제약이 아니라 추론 규칙**이라는 것을 확인하고, 여러 domain을 선언할 때의 함정을 안다.
# - RDFS 추론 후 20장의 UNION 질의가 한 줄로 바뀌는 것을 확인한다.
# - RDFS로는 모순이 생기지 않는 이유(부정 표현이 없음)를 이해한다.
#
# ---
#
# ## 들어가며
#
# 20장 5절에서 "절단 장비를 모두 찾아라"를 하려고 WireSaw와 PlasmaTorch를 UNION으로 나열했습니다. 21장에서는 역관계를 CONSTRUCT로 손수 만들었습니다.
# 이런 지식(와이어 톱은 절단 장비다, hasPart의 역은 partOf다)은 질의마다 반복해서 적을 것이 아니라, **어휘 자체에 한 번** 적어 두어야 합니다.
#
# RDFS(RDF Schema)는 그 첫 단계입니다. 클래스와 속성의 **계층**, 속성이 연결하는 **대상의 종류**를 적을 수 있게 해 줍니다.
# 07장의 instance-of/subclass-of 구분이 여기서 `rdf:type`과 `rdfs:subClassOf`로 표준화됩니다.

# %% [markdown]
# ## 1. RDFS 어휘
#
# | 어휘 | 뜻 | 예 | Part I·II |
# |---|---|---|---|
# | `rdf:type` | ~의 인스턴스다 (∈) | `ex:saw1 rdf:type ex:WireSaw` | 07장 instance-of |
# | `rdfs:Class` | 클래스 | `ex:WireSaw a rdfs:Class` | 03장 보편자 |
# | `rdfs:subClassOf` | 하위 클래스 (⊆) | `ex:WireSaw rdfs:subClassOf ex:CuttingDevice` | 07장 subclass-of, 13장 ⊑ |
# | `rdfs:subPropertyOf` | 하위 속성 | `ex:usesPrimaryTool rdfs:subPropertyOf ex:usesTool` | 13장 역할 포함(H) |
# | `rdfs:domain` | 속성의 주어는 이 클래스 | `ex:usesTool rdfs:domain ex:Operation` | |
# | `rdfs:range` | 속성의 목적어는 이 클래스 | `ex:usesTool rdfs:range ex:Tool` | |
# | `rdfs:label` | 사람이 읽을 이름 | `"와이어 톱"@ko` | 02장 용어집 |
# | `rdfs:comment` | 설명 | 정의 문장 | 02장 용어집 |
# | `rdfs:seeAlso` | 참고 자료 | | |

# %% [markdown]
# ## 2. RDFS 함축 규칙
#
# W3C RDF 1.1 Semantics는 RDFS의 의미를 몇 가지 **규칙**으로 정리합니다(규칙 번호는 표준 문서의 것). 핵심은 다음 여섯 개입니다.
#
# | 규칙 | 조건 | 결론 |
# |---|---|---|
# | rdfs2 (domain) | `p rdfs:domain C`, `x p y` | `x rdf:type C` |
# | rdfs3 (range) | `p rdfs:range C`, `x p y` | `y rdf:type C` |
# | rdfs5 (속성 추이) | `p subPropertyOf q`, `q subPropertyOf r` | `p subPropertyOf r` |
# | rdfs7 (속성 상속) | `p subPropertyOf q`, `x p y` | `x q y` |
# | rdfs9 (타입 상속) | `C subClassOf D`, `x type C` | `x type D` |
# | rdfs11 (클래스 추이) | `C subClassOf D`, `D subClassOf E` | `C subClassOf E` |
#
# rdfs9가 07장의 결합 규칙 "a∈A, A⊆B → a∈B"이고, rdfs11이 subclass-of의 추이성입니다.
# 이 규칙들을 더 이상 새 트리플이 생기지 않을 때까지 반복 적용하는 것을 **포화(saturation)** 또는 **전방 연쇄(forward chaining)**라고 합니다. 15장 EL 분류기와 같은 방식입니다.

# %% [markdown]
# ## 3. 실습 1: RDFS 추론기를 직접 만들기

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import RDF, RDFS
import owlrl

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")

def rdfs_closure(g, verbose=False):
    """RDFS 핵심 6규칙을 포화될 때까지 적용한다. 추가된 트리플과 근거를 돌려준다."""
    g = Graph() + g
    added = []
    while True:
        new = set()
        dom = list(g.subject_objects(RDFS.domain)); rng = list(g.subject_objects(RDFS.range))
        subP = list(g.subject_objects(RDFS.subPropertyOf)); subC = list(g.subject_objects(RDFS.subClassOf))
        for p, C in dom:
            for x, y in g.subject_objects(p):
                new.add(((x, RDF.type, C), f"rdfs2: {p.n3(g.namespace_manager)} 의 domain"))
        for p, C in rng:
            for x, y in g.subject_objects(p):
                if not isinstance(y, Literal):
                    new.add(((y, RDF.type, C), f"rdfs3: {p.n3(g.namespace_manager)} 의 range"))
        for p, q in subP:
            for q2, r in subP:
                if q == q2: new.add(((p, RDFS.subPropertyOf, r), "rdfs5: 하위 속성 추이"))
            for x, y in g.subject_objects(p):
                new.add(((x, q, y), f"rdfs7: {p.n3(g.namespace_manager)} ⊑ {q.n3(g.namespace_manager)}"))
        for C, D in subC:
            for x in g.subjects(RDF.type, C):
                new.add(((x, RDF.type, D), f"rdfs9: {C.n3(g.namespace_manager)} ⊑ {D.n3(g.namespace_manager)}"))
            for D2, E in subC:
                if D == D2: new.add(((C, RDFS.subClassOf, E), "rdfs11: 하위 클래스 추이"))
        fresh = {}
        for t, why in sorted(new, key=lambda x: x[1]):
            if t not in g and t not in fresh:
                fresh[t] = why        # 같은 트리플은 근거 하나만 기록
        fresh = list(fresh.items())
        if not fresh:
            return g, added
        for t, why in fresh:
            g.add(t); added.append((t, why))

schema_and_data = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

# --- 스키마 (TBox에 해당) ---
ex:WireSaw     rdfs:subClassOf ex:CuttingDevice .
ex:PlasmaTorch rdfs:subClassOf ex:CuttingDevice .
ex:CuttingDevice rdfs:subClassOf ex:Equipment .
ex:usesTool    rdfs:domain ex:Operation ; rdfs:range ex:Equipment .
ex:usesPrimaryTool rdfs:subPropertyOf ex:usesTool .

# --- 데이터 (ABox에 해당) ---
ex:saw1   a ex:WireSaw .
ex:torch1 a ex:PlasmaTorch .
ex:op1    ex:usesPrimaryTool ex:saw9 .
"""
g0 = Graph().parse(data=schema_and_data, format="turtle"); g0.bind("ex", EX)
g1, added = rdfs_closure(g0)
print(f"원래 {len(g0)} 트리플 → 추론 후 {len(g1)} 트리플")
for (s, p, o), why in sorted(added, key=lambda x: str(x[0])):
    print(f"  + {s.n3(g0.namespace_manager):18s} {p.n3(g0.namespace_manager):18s} {o.n3(g0.namespace_manager):18s} ← {why}")

# %% [markdown]
# **결과 읽기.**
# - `saw1 a CuttingDevice`, `saw1 a Equipment`: rdfs9를 두 번 연쇄 적용.
# - `op1 usesTool saw9`: rdfs7(하위 속성 상속).
# - `op1 a Operation`, `saw9 a Equipment`: 그 결과에 다시 rdfs2, rdfs3 적용. **saw9에 대해서는 아무 유형도 적지 않았는데** 장비라는 것이 추론되었습니다.
# - 규칙이 **연쇄**된다는 것이 핵심입니다. 21장의 CONSTRUCT는 이 연쇄를 손으로 반복해야 했습니다.

# %% [markdown]
# ## 4. 표준 추론기와 비교: owlrl
#
# `owlrl` 패키지는 W3C 표준 RDFS·OWL-RL 규칙을 모두 구현한 순수 파이썬 추론기입니다. 우리 구현과 결과를 비교해 봅시다.

# %%
g_std = Graph() + g0
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(g_std)

ours = {t for t in g1 if str(t[0]).startswith(str(EX))}
theirs = {t for t in g_std if str(t[0]).startswith(str(EX))}
print("우리 추론기의 결과가 모두 표준 결과에 들어 있는가?", ours <= theirs)
extra = sorted(theirs - ours)
print(f"표준 추론기만 낸 트리플 {len(extra)}개 (예시):")
for s, p, o in extra[:8]:
    print("   ", s.n3(g0.namespace_manager), p.n3(g0.namespace_manager), o.n3(g0.namespace_manager))

# %% [markdown]
# 표준 추론기는 우리 결과를 모두 포함하고, 추가로 "ex:usesTool은 rdf:Property다", "ex:WireSaw는 rdfs:Class다", "모든 클래스는 자기 자신의 하위 클래스다" 같은 **사소한(axiomatic) 트리플**을 더 냅니다.
# 표준 규칙에는 이런 메타 수준의 규칙이 더 있기 때문입니다. 실무에서는 이런 트리플을 걸러서 봅니다.

# %% [markdown]
# ## 5. 함정 1: domain과 range는 제약이 아니다
#
# 데이터베이스에 익숙하면 `rdfs:domain ex:Operation`을 "이 속성의 주어는 **반드시** 작업이어야 한다(아니면 거부)"로 읽기 쉽습니다.
# RDFS에서는 **정반대**로 작동합니다. "이 속성의 주어가 무엇이든, 그것은 **작업이다**"라고 **추론**합니다.

# %%
oops = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:usesTool rdfs:domain ex:Operation ; rdfs:range ex:Equipment .
ex:coffeeBreak ex:usesTool ex:mug .          # 누군가 잘못 쓴 데이터
""", format="turtle"); oops.bind("ex", EX)
_, added = rdfs_closure(oops)
for (s, p, o), why in added:
    print(f"  + {s.n3(oops.namespace_manager)} {p.n3(oops.namespace_manager)} {o.n3(oops.namespace_manager)}   ← {why}")
print("\n→ 오류를 내는 대신 '커피 타임은 작업이고, 머그잔은 장비다'라고 결론 내린다.")

# %% [markdown]
# 철학적으로 말하면, RDFS 공리는 **세계에 대한 주장**입니다. "usesTool을 가진 것은 모두 작업이다"라고 주장했으니, 커피 타임이 usesTool을 가진다면 커피 타임은 작업일 **수밖에 없습니다.**
# 데이터가 틀렸다고 말해 줄 방법이 없습니다. 14장의 열린 세계 + RDFS에는 부정 표현이 없기 때문입니다.
# 데이터 품질 검사는 25장 SHACL의 몫입니다.

# %% [markdown]
# ## 6. 함정 2: domain을 여러 개 선언하면
#
# 어떤 속성이 "작업이나 점검 모두에 쓰인다"고 생각해서 domain을 두 개 적었다고 합시다.

# %%
multi = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:hasAgent rdfs:domain ex:CuttingOperation , ex:Inspection .
ex:insp1 ex:hasAgent ex:park .
""", format="turtle"); multi.bind("ex", EX)
_, added = rdfs_closure(multi)
for (s, p, o), why in added:
    print(f"  + {s.n3(multi.namespace_manager)} {p.n3(multi.namespace_manager)} {o.n3(multi.namespace_manager)}")
print("\n→ insp1은 점검이면서 '절단 작업'이 되었다. domain 여러 개 = 합집합이 아니라 교집합!")

# %% [markdown]
# domain 선언 하나하나가 독립된 주장이므로, 두 개를 적으면 "주어는 절단 작업**이고 또한** 점검이다"(교집합)가 됩니다.
# 의도가 "절단 작업 **또는** 점검"(합집합)이라면 두 가지 해결책이 있습니다.
# 1. 공통 상위 클래스를 만들어 domain으로 쓴다: `ex:hasAgent rdfs:domain ex:Activity`, `ex:CuttingOperation rdfs:subClassOf ex:Activity`, `ex:Inspection rdfs:subClassOf ex:Activity`
# 2. OWL의 `owl:unionOf`를 쓴다(23장).
#
# 대부분의 경우 1번이 더 깔끔합니다. 04장에서 본 '공통 유(genus)'를 찾는 작업이기도 합니다.

# %% [markdown]
# ## 7. RDFS 추론의 효과: 질의가 단순해진다
#
# 이제 19~21장의 데이터에 스키마를 붙이고 추론한 뒤, 20장의 질문을 다시 해 봅시다.

# %%
kg = Graph().parse(DATA / "decom_sample.ttl", format="turtle"); kg.bind("ex", EX)
schema = Graph().parse(data="""
@prefix ex: <http://example.org/decom#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:WireSaw     rdfs:subClassOf ex:CuttingDevice .
ex:PlasmaTorch rdfs:subClassOf ex:CuttingDevice .
ex:CuttingRobot rdfs:subClassOf ex:Equipment .
ex:CuttingDevice rdfs:subClassOf ex:Equipment .
ex:CuttingOperation rdfs:subClassOf ex:Activity .
ex:Inspection  rdfs:subClassOf ex:Activity .
ex:SteelPipe rdfs:subClassOf ex:Component . ex:ConcreteWall rdfs:subClassOf ex:Component . ex:Insulation rdfs:subClassOf ex:Component .
ex:hasAgent  rdfs:domain ex:Activity ; rdfs:range ex:Person .
ex:usesTool  rdfs:domain ex:CuttingOperation ; rdfs:range ex:Equipment .
ex:targets   rdfs:domain ex:CuttingOperation ; rdfs:range ex:Component .
ex:usesTool  rdfs:subPropertyOf ex:involves .
ex:targets   rdfs:subPropertyOf ex:involves .
ex:inspects  rdfs:subPropertyOf ex:involves .
""", format="turtle")
inferred = Graph() + kg + schema
owlrl.DeductiveClosure(owlrl.RDFS_Semantics).expand(inferred)
inferred.bind("ex", EX)
print(f"데이터 {len(kg)} + 스키마 {len(schema)} → 추론 후 {len(inferred)} 트리플")

P = "PREFIX ex: <http://example.org/decom#>\n"
print("\n[절단 장비 — 이제 UNION 없이 한 줄]")
for r in inferred.query(P + "SELECT ?d WHERE { ?d a ex:CuttingDevice }"):
    print("  ", r.d.n3(inferred.namespace_manager))

print("\n[saw2가 관련된 모든 활동 — involves 하위 속성 덕분에 작업과 점검 모두]")
for r in inferred.query(P + "SELECT ?act ?type WHERE { ?act ex:involves ex:saw2 ; a ?type . ?type <http://www.w3.org/2000/01/rdf-schema#subClassOf> ex:Activity . FILTER(?type != ex:Activity) }"):
    print("  ", r.act.n3(inferred.namespace_manager), r.type.n3(inferred.namespace_manager))

# %% [markdown]
# - 20장에서는 UNION으로 나열해야 했던 "절단 장비"가 `?d a ex:CuttingDevice` 한 줄이 되었습니다. 새 장비 종류가 생겨도 스키마에 `subClassOf` 한 줄만 추가하면 질의는 그대로입니다.
# - `involves`라는 상위 속성 덕분에 "saw2가 쓰인 작업"과 "saw2를 점검한 활동"을 한 번에 찾았습니다.
#
# **지식을 질의에서 어휘로 옮기는 것**이 시맨틱 웹의 핵심 가치입니다. 질의를 쓰는 사람은 영역 지식을 몰라도 됩니다.

# %% [markdown]
# ## 8. RDFS의 한계
#
# RDFS로 할 수 **없는** 것:
# - **부정·서로소**: "와이어 톱은 플라즈마 토치가 아니다"를 쓸 수 없습니다 → 모순이 절대 생기지 않음(14장의 '아니오'를 얻을 수 없음)
# - **정의(필요충분조건)**: "다이아몬드 와이어 톱 ≡ 와이어 톱 ⊓ ∃hasPart.(...)"를 쓸 수 없습니다 → 15장의 자동 분류 불가
# - **속성의 성질**: 추이성, 역관계, 대칭성, 함수성
# - **수 제한**: "작업은 장비를 정확히 하나 쓴다"
# - **지역적 range**: "와이어 톱의 부분은 와이어나 풀리다"처럼 클래스에 따라 달라지는 제약 (RDFS의 range는 전역적)
#
# 이것들이 모두 OWL의 영역입니다. 23장(클래스 공리)과 24장(속성 공리)에서 다룹니다.
#
# 참고로, 02장의 시소러스 단계에 해당하는 W3C 표준은 **SKOS**(`skos:broader`, `skos:narrower`, `skos:altLabel`)입니다.
# SKOS의 broader는 rdfs:subClassOf와 달리 is-a를 보장하지 않습니다(02장 3절). 용어 체계를 관리할 때는 SKOS, 논리적 분류에는 RDFS/OWL을 씁니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. RDFS = 클래스·속성 **계층**(subClassOf, subPropertyOf)과 속성의 **domain/range**를 적는 어휘.
# 2. 함축 규칙(rdfs2, 3, 5, 7, 9, 11)을 **포화될 때까지 연쇄 적용**하면 새 트리플이 나온다.
# 3. **domain/range는 제약이 아니라 추론 규칙**이다. 잘못된 데이터를 거부하지 않고 엉뚱한 유형을 추론한다.
# 4. domain을 여러 개 선언하면 **교집합**이다. 합집합을 원하면 공통 상위 클래스를 쓴다.
# 5. RDFS 추론 후에는 질의가 단순해진다. **지식을 질의에서 어휘로** 옮기는 것이 핵심 가치.
# 6. RDFS에는 부정·정의·속성 성질·수 제한이 없다 → OWL.
#
# ## 생각해 볼 질문
#
# 1. 추론 결과를 그래프에 **저장**해 두는 방식(구체화, materialization)과, 질의할 때마다 **계산**하는 방식의 장단점은? 데이터가 자주 바뀌면?
# 2. `rdfs:range ex:Person`인 `hasAgent`에 로봇이 행위자로 들어오면 어떤 일이 생기는가? 이것은 스키마의 문제인가, 데이터의 문제인가?
#
# ## 연습문제
#
# **문제 22-1.** `rdfs_closure`에 규칙 rdfs4(어떤 트리플의 주어와 목적어(IRI)는 rdfs:Resource다)를 추가하고, 결과 트리플 수가 얼마나 늘어나는지 확인하세요. 이런 규칙이 왜 실무에서 걸러지는지 생각해 보세요.
#
# **문제 22-2.** 6절의 문제를 공통 상위 클래스로 고친 스키마를 작성하고, insp1이 더 이상 절단 작업으로 추론되지 않는지 확인하세요.
#
# **문제 22-3.** 7절의 스키마에 `ex:locatedIn rdfs:range ex:FacilityZone`을 추가하면 데이터의 어떤 개체들이 FacilityZone으로 추론되는지 예상하고 확인하세요. 예상과 다른 결과가 있나요?

# %%
# 문제 22-1 ~ 22-3 풀이 공간
