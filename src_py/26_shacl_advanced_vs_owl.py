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
# # 26. SHACL 심화, 그리고 OWL과의 분업
#
# **학습 목표**
# - `sh:path`에 **속성 경로**(연결, 역방향, 반복)를 써서 그래프 구조를 따라가며 검증한다.
# - **SPARQL 기반 제약**으로 여러 개체에 걸친 업무 규칙을 표현한다.
# - 형상을 **재사용·조합**(`sh:node`)해 큰 검증 체계를 만든다.
# - **추론 후 검증**으로 22장의 '커피 타임' 문제를 잡아낸다.
# - SHACL **규칙**(SHACL-AF)으로 새 사실을 만드는 방법을 알고, OWL 추론과 비교한다.
# - 같은 요구사항을 OWL과 SHACL로 각각 썼을 때의 의미 차이를 정리하고, **설계 판단 기준**을 세운다.
#
# ---
#
# ## 들어가며
#
# 25장에서 SHACL의 기본 제약을 익혔습니다. 실무 검증 규칙은 더 복잡합니다.
# - "작업 시작 시점에 장비의 점검 기한이 유효해야 한다" → 작업과 장비, 두 개체에 걸친 규칙
# - "같은 장비가 같은 시각에 두 작업에 쓰일 수 없다" → 여러 작업 사이의 규칙
# - "와이어 톱의 와이어의 비드는…" → 경로를 따라가는 규칙
#
# 그리고 마지막으로, Part III 전체의 결론인 **"OWL은 언제, SHACL은 언제?"**를 정리합니다.

# %%
from rdflib import Graph, Namespace, URIRef, BNode
from rdflib.namespace import RDF
from pyshacl import validate

EX = Namespace("http://example.org/decom#")
SH = Namespace("http://www.w3.org/ns/shacl#")
PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
"""

def run(data_ttl, shapes_ttl, inference="none", ont_ttl=None, show=True):
    data = Graph().parse(data=PREFIXES + data_ttl, format="turtle")
    shapes = Graph().parse(data=PREFIXES + shapes_ttl, format="turtle")
    ont = Graph().parse(data=PREFIXES + ont_ttl, format="turtle") if ont_ttl else None
    conforms, report, _ = validate(data, shacl_graph=shapes, ont_graph=ont, inference=inference)
    nm = report.namespace_manager
    def short(x):
        if x is None: return ""
        if isinstance(x, BNode): return "(경로식)"
        return x.n3(nm).replace("<http://example.org/decom#", "ex:").rstrip(">")
    rows = []
    for r in report.subjects(RDF.type, SH.ValidationResult):
        rows.append((short(report.value(r, SH.focusNode)), short(report.value(r, SH.resultPath)),
                     str(report.value(r, SH.resultMessage) or "").replace("http://example.org/decom#", "ex:")))
    if show:
        print("적합(conforms):", conforms)
        for focus, path, msg in sorted(set(rows)):
            print(f"  ✗ {focus:14s} {path[:28]:28s} {msg}")
    return conforms

# %% [markdown]
# ## 1. sh:path의 속성 경로
#
# 21장 SPARQL의 속성 경로를 SHACL에서도 씁니다. 문법만 RDF 형식입니다.
#
# | SPARQL | SHACL `sh:path` | 뜻 |
# |---|---|---|
# | `ex:a/ex:b` | `( ex:a ex:b )` | 연결 |
# | `^ex:a` | `[ sh:inversePath ex:a ]` | 역방향 |
# | `ex:a*` | `[ sh:zeroOrMorePath ex:a ]` | 0번 이상 |
# | `ex:a+` | `[ sh:oneOrMorePath ex:a ]` | 1번 이상 |
# | `ex:a\|ex:b` | `[ sh:alternativePath ( ex:a ex:b ) ]` | 둘 중 하나 |

# %%
path_shapes = """
# 와이어 톱은 (몇 단계 아래든) 다이아몬드 비드를 적어도 10개 가져야 한다
ex:SawBeadShape a sh:NodeShape ;
    sh:targetClass ex:WireSaw ;
    sh:property [
        sh:path [ sh:oneOrMorePath ex:hasPart ] ;
        sh:qualifiedValueShape [ sh:class ex:DiamondBead ] ;
        sh:qualifiedMinCount 10 ;
        sh:message "와이어 톱에는 다이아몬드 비드가 (하위 부품 포함) 10개 이상 있어야 합니다." ;
    ] .

# 모든 와이어는 어떤 와이어 톱의 부분이어야 한다 (역방향 경로)
ex:WireOwnerShape a sh:NodeShape ;
    sh:targetClass ex:Wire ;
    sh:property [
        sh:path [ sh:inversePath ex:hasPart ] ;
        sh:minCount 1 ;
        sh:message "와이어는 반드시 어떤 장비의 부품으로 등록되어야 합니다(고아 부품 금지)." ;
    ] .
"""
beads1 = " , ".join(f"ex:b{i}" for i in range(12))
beads2 = " , ".join(f"ex:c{i}" for i in range(4))
path_data = f"""
ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .
ex:wire1 a ex:Wire ; ex:hasPart {beads1} .
ex:saw2 a ex:WireSaw ; ex:hasPart ex:wire2 .
ex:wire2 a ex:Wire ; ex:hasPart {beads2} .
ex:wire9 a ex:Wire .
""" + "\n".join(f"ex:b{i} a ex:DiamondBead ." for i in range(12)) + "\n" + "\n".join(f"ex:c{i} a ex:DiamondBead ." for i in range(4))
run(path_data, path_shapes);

# %% [markdown]
# - saw2는 비드가 4개뿐이라 위반 → 경로 `hasPart+`로 와이어를 거쳐 비드까지 세었습니다.
# - wire9는 어떤 장비에도 속하지 않은 '고아 부품'이라 위반 → 역방향 경로로 "나를 부분으로 가진 것"을 찾았습니다.
#
# 두 번째 규칙은 09장 메레올로지와 연결됩니다. OWL로 "모든 와이어는 무언가의 부분이다(Wire ⊑ ∃partOf.⊤)"라고 쓰면 "어딘가 전체가 있겠지"가 되지만, SHACL은 기록에 전체가 **없다는 것**을 잡아냅니다.

# %% [markdown]
# ## 2. SPARQL 기반 제약
#
# 기본 제약으로 표현할 수 없는 규칙은 `sh:sparql`로 SPARQL SELECT를 직접 씁니다.
# - `$this`: 검사 중인 대상 노드
# - SELECT가 **행을 돌려주면 위반**입니다. (위반 사례를 찾는 질의를 쓴다고 생각하면 됩니다.)
# - 메시지에 `{?변수}`를 넣으면 값이 채워집니다.

# %%
sparql_shapes = """
ex: sh:declare [ sh:prefix "ex" ; sh:namespace "http://example.org/decom#"^^xsd:anyURI ] .

# 규칙 1: 작업 시작 시점에 장비의 점검 기한이 유효해야 한다 (20장 Q2의 질의를 규칙으로)
ex:InspectionRuleShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "작업 시작 시점에 장비 {?tool}의 점검 기한({?until})이 지났습니다." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?tool ?until WHERE {
                $this ex:usesTool ?tool ; ex:startedAt ?t .
                ?tool ex:inspectionValidUntil ?until .
                FILTER (SUBSTR(STR(?t), 1, 10) > STR(?until))
            }\"\"\" ;
    ] .

# 규칙 2: 같은 장비가 같은 시각에 두 작업에 쓰일 수 없다
ex:DoubleBookingShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "장비 {?tool}이(가) 같은 시각에 작업 {?other}에도 배정되어 있습니다." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?tool ?other WHERE {
                $this ex:usesTool ?tool ; ex:startedAt ?t .
                ?other ex:usesTool ?tool ; ex:startedAt ?t .
                FILTER ($this != ?other)
            }\"\"\" ;
    ] .

# 규칙 3: 선량률 1 mSv/h 초과 대상은 원격 작업(로봇 행위자)이어야 한다 (기준값은 학습용 가정)
ex:RemoteRuleShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:sparql [
        a sh:SPARQLConstraint ;
        sh:message "대상 {?c}의 선량률이 {?d} mSv/h인데 행위자가 로봇이 아닙니다." ;
        sh:prefixes ex: ;
        sh:select \"\"\"
            SELECT $this ?c ?d WHERE {
                $this ex:targets ?c . ?c ex:doseRate ?d .
                FILTER (?d > 1.0)
                FILTER NOT EXISTS { $this ex:hasAgent ?a . ?a a ex:Robot }
            }\"\"\" ;
    ] .
"""
sparql_data = """
ex:saw1 ex:inspectionValidUntil "2026-12-31"^^xsd:date .
ex:saw2 ex:inspectionValidUntil "2026-11-30"^^xsd:date .
ex:robot1 a ex:Robot . ex:kim a ex:Person .
ex:wall3 ex:doseRate "3.5"^^xsd:decimal . ex:pipe7 ex:doseRate "0.8"^^xsd:decimal .

ex:opA a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ;
       ex:targets ex:wall3 ; ex:hasAgent ex:robot1 .
ex:opB a ex:CuttingOperation ; ex:usesTool ex:saw2 ; ex:startedAt "2026-12-10T13:00:00"^^xsd:dateTime ;
       ex:targets ex:pipe7 ; ex:hasAgent ex:kim .
ex:opC a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ;
       ex:targets ex:wall3 ; ex:hasAgent ex:kim .
"""
run(sparql_data, sparql_shapes);

# %% [markdown]
# 세 업무 규칙이 한 번에 검사되었습니다.
# - **opB**: saw2의 점검 기한(11월 30일)이 지난 상태로 작업
# - **opA / opC**: saw1이 같은 시각에 두 작업에 배정(이중 배정)
# - **opC**: 고선량 대상인데 사람이 직접 작업
#
# 이 규칙들은 21장의 BIND·FILTER 질의와 같은 내용이지만, **형상으로 등록해 두면** 데이터가 바뀔 때마다 같은 기준으로 자동 검사할 수 있습니다.

# %% [markdown]
# ## 3. 형상 재사용과 조합: sh:node
#
# 형상이 많아지면 공통 부분을 따로 정의해 재사용합니다. `sh:node`는 "값이 이 형상을 만족해야 한다"는 뜻입니다.

# %%
compose_shapes = """
# 공통 형상: '식별 가능한 장비' — 일련번호와 이름이 있어야 함
ex:IdentifiableEquipment a sh:NodeShape ;
    sh:property [ sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ] ;
    sh:property [ sh:path rdfs:label ; sh:minCount 1 ] .

# 작업 형상: 사용 장비는 '식별 가능한 장비' 형상을 만족해야 함
ex:OpShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:usesTool ; sh:minCount 1 ;
        sh:node ex:IdentifiableEquipment ;
        sh:message "작업에 쓰인 장비는 일련번호와 이름이 등록된 장비여야 합니다." ;
    ] .
"""
compose_data = """
ex:saw1 ex:serialNumber "DWS-2021-0007" ; rdfs:label "톱 1"@ko .
ex:mysterySaw rdfs:label "출처 불명 톱"@ko .
ex:op1 a ex:CuttingOperation ; ex:usesTool ex:saw1 .
ex:op2 a ex:CuttingOperation ; ex:usesTool ex:mysterySaw .
"""
run(compose_data, compose_shapes);

# %% [markdown]
# 보고서에는 작업 op2의 위반과 함께, 그 원인이 된 세부 위반(mysterySaw에 일련번호가 없음)도 나옵니다. `sh:node` 검사가 어디서 실패했는지 추적할 수 있게 해 줍니다.
#
# 10장의 교훈("동일성 없이는 존재자도 없다")을 검증 규칙으로 바꾼 셈입니다. 일련번호(동일성 기준)가 없는 장비는 작업 기록에 쓸 수 없습니다.

# %% [markdown]
# ## 4. 추론 후 검증: 커피 타임 문제
#
# 22장 5절에서 `usesTool rdfs:domain Operation` 때문에 커피 타임이 작업으로 추론되었습니다. OWL/RDFS는 이것을 막을 수 없습니다.
# 그런데 **추론을 먼저 하고 검증**하면, 억지로 작업이 된 커피 타임은 작업이 갖춰야 할 정보를 갖추지 못해 위반으로 드러납니다.
# pySHACL은 `inference="rdfs"`(또는 `"owlrl"`) 옵션으로 검증 전에 추론을 돌려 줍니다.

# %%
ontology = """
ex:usesTool rdfs:domain ex:CuttingOperation .
ex:WireSaw rdfs:subClassOf ex:CuttingTool .
"""
op_shapes = """
ex:OpShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [ sh:path ex:usesTool ; sh:minCount 1 ; sh:maxCount 1 ; sh:class ex:CuttingTool ;
                  sh:message "절단 작업의 장비는 절단 도구 하나여야 합니다." ] ;
    sh:property [ sh:path ex:cutAreaM2 ; sh:minCount 1 ;
                  sh:message "절단 면적 기록이 필요합니다." ] .
"""
coffee_data = """
ex:saw1 a ex:WireSaw .
ex:op1 ex:usesTool ex:saw1 ; ex:cutAreaM2 "1.0"^^xsd:decimal .   # 유형이 적혀 있지 않은 작업
ex:coffeeBreak ex:usesTool ex:mug .
"""
print("[추론 없이 검증]")
run(coffee_data, op_shapes)
print("\n[RDFS 추론 후 검증]")
run(coffee_data, op_shapes, inference="rdfs", ont_ttl=ontology);

# %% [markdown]
# - **추론 없이**: op1도 coffeeBreak도 `CuttingOperation`이라고 적혀 있지 않아 검사 대상이 아닙니다. 둘 다 그냥 통과(놓침).
# - **추론 후**: 둘 다 `CuttingOperation`으로 추론되어 검사 대상이 됩니다. op1은 saw1이 절단 도구로 추론되어 통과하고, coffeeBreak은 면적 없음 + 머그잔이 절단 도구가 아님으로 위반됩니다.
#
# **추론은 검사 대상을 넓히고, 검증은 기준을 지킨다.** 둘은 경쟁이 아니라 짝입니다.

# %% [markdown]
# ## 5. SHACL 규칙: 검증 언어로 사실 만들기
#
# SHACL에는 고급 기능(SHACL-AF)으로 **규칙(sh:rule)**이 있습니다. 형상이 대상을 고르고, 규칙이 새 트리플을 만듭니다.
# 21장의 CONSTRUCT와 같은 일을, 형상 체계 안에서 관리하는 것입니다. 28장의 '규칙 층'을 이렇게 구현할 수도 있습니다.

# %%
from pyshacl import shacl_rules

rule_shapes = Graph().parse(data=PREFIXES + """
ex:RemoteRequiredRule a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:rule [
        a sh:SPARQLRule ;
        sh:construct \"\"\"
            PREFIX ex: <http://example.org/decom#>
            CONSTRUCT { $this a ex:RemoteCuttingRequired }
            WHERE { $this ex:targets ?c . ?c ex:doseRate ?d . FILTER (?d > 1.0) }
        \"\"\" ;
    ] .
""", format="turtle")
rule_data = Graph().parse(data=PREFIXES + sparql_data, format="turtle")
expanded = shacl_rules(rule_data, shacl_graph=rule_shapes, advanced=True)
remote = sorted({str(q[0]).split("#")[-1] for q in expanded
                 if q[1] == RDF.type and q[2] == EX.RemoteCuttingRequired})
print("원격 작업이 필요한 작업 (SHACL 규칙으로 추론):", remote)

# %% [markdown]
# OWL로는 "선량률 > 1"같은 **수치 비교**를 클래스 정의에 쓰기 어렵습니다(OWL 2의 자료형 제한으로 일부 가능하지만 추론기 지원이 제한적).
# 그래서 실무에서는 다음과 같이 나눠 쓰는 경우가 많습니다.
# - **OWL**: 범주·계층·관계의 의미 (분류, 동일성, 모순)
# - **SHACL 규칙 / SPARQL CONSTRUCT**: 수치 기준·업무 규칙에 따른 파생 사실
# - **SHACL 제약**: 데이터 품질 검증

# %% [markdown]
# ## 6. 같은 요구사항, 두 가지 의미
#
# 이제 Part III의 결론입니다. 같은 문장을 OWL로 쓸 때와 SHACL로 쓸 때 **무엇을 주장하는지**가 다릅니다.
#
# | 요구사항 | OWL로 쓰면 | SHACL로 쓰면 |
# |---|---|---|
# | 모든 와이어 톱은 와이어를 가진다 | 세계에 대한 주장: 와이어 톱이면 와이어가 **있다** (기록이 없으면 '어딘가 있다'고 추론) | 기록 규범: 와이어 톱 기록에는 와이어가 **적혀 있어야** 한다 (없으면 위반) |
# | 작업은 장비를 정확히 하나 쓴다 | 두 장비가 적히면 **같은 장비**로 추론 | 두 개가 적히면 **위반** |
# | 등급은 목록 중 하나 | 목록 밖 이름은 **목록 중 하나의 다른 이름**일 수 있음 | 목록 밖이면 **위반** |
# | usesTool의 주어는 작업 | 주어가 무엇이든 **작업으로 추론** | 주어가 작업이 아니면 **위반** |
# | 와이어 톱과 플라즈마 토치는 서로소 | 둘 다인 개체가 있으면 **모순** (추론기가 탐지) | `sh:not`으로 **위반** 보고 |
#
# 마지막 줄만 두 쪽이 비슷하게 동작합니다. **부정적 지식은 OWL에서도 오류를 낼 수 있기 때문**입니다.

# %% [markdown]
# ### 설계 판단 기준
#
# 다음 질문에 답하면 어느 쪽에 쓸지 정할 수 있습니다.
#
# 1. **이 문장은 세계에 대한 진리인가, 우리 기록의 규범인가?**
#    - "강관은 물체다", "부분의 부분은 부분이다" → 세계 → **OWL**
#    - "작업 기록에는 허가 번호가 있어야 한다" → 규범 → **SHACL**
# 2. **정보가 없을 때 무엇을 원하는가?**
#    - "모르는 것으로 두라" → **OWL**
#    - "누락으로 알려 달라" → **SHACL**
# 3. **이 지식으로 새 사실을 끌어내고 싶은가?**
#    - 분류, 계층, 관계 상속, 동일성 병합 → **OWL**
#    - 수치 기준 파생 → **SHACL 규칙 / SPARQL**
# 4. **여러 출처의 지식을 합치는가?**
#    - 예 → OWL로 의미를 맞추고, 출처별로 SHACL 검증
#
# 많은 요구사항은 **둘 다** 쓸 만합니다. "모든 와이어 톱은 와이어를 가진다"는 OWL로는 세계 지식으로, SHACL로는 기록 완결성 검사로 동시에 둘 수 있고, 둘은 모순되지 않습니다. **서로 다른 질문에 답하기 때문입니다.**

# %% [markdown]
# ## Part III 마무리
#
# | 장 | 도구 | 하는 일 |
# |---|---|---|
# | 19 | RDF | 세계를 트리플로 쓴다 (이름·값·존재) |
# | 20~21 | SPARQL | 그래프에 패턴으로 묻고, 집계하고, 새 그래프를 만든다 (닫힌 세계식 질의) |
# | 22 | RDFS | 어휘에 계층과 domain/range를 넣는다 (추론의 시작) |
# | 23~24 | OWL | 정의·서로소·속성 성질·동일성으로 추론한다 (열린 세계) |
# | 25~26 | SHACL | 데이터가 기록 규범을 지키는지 검증한다 (닫힌 세계식 검사) |
#
# Part IV에서는 이 도구들을 모두 써서, 실제 영역 하나를 처음부터 모델링합니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. `sh:path`에 경로(연결·역방향·반복)를 써서 그래프 구조를 따라가며 검증한다(고아 부품, 하위 부품 개수).
# 2. **SPARQL 제약**: 위반 사례를 찾는 SELECT를 쓴다. 여러 개체에 걸친 업무 규칙에 적합.
# 3. **sh:node**로 형상을 재사용·조합한다.
# 4. **추론 후 검증**: 추론이 대상을 넓히고, 검증이 기준을 지킨다.
# 5. **SHACL 규칙**으로 수치 기준 파생 사실을 만든다. OWL(의미) + SHACL 규칙(업무 규칙) + SHACL 제약(품질)의 분업.
# 6. 같은 요구사항이라도 OWL은 **세계에 대한 주장**, SHACL은 **기록에 대한 규범**이다. 둘은 다른 질문에 답한다.
#
# ## 생각해 볼 질문
#
# 1. 32장에서 LLM이 생성한 주장을 검증할 때 OWL 추론과 SHACL 검증은 각각 어떤 종류의 오류를 잡을 수 있을까?
# 2. 규제 기준(선량률 기준값)이 바뀌면 OWL 공리, SHACL 규칙, SPARQL 질의 중 어디를 고쳐야 하는가? 기준값을 어디에 두는 것이 관리하기 좋을까?
#
# ## 연습문제
#
# **문제 26-1.** "작업자는 하루에 고선량 작업(대상 선량률 > 1)에 두 번 이상 배정될 수 없다"를 SPARQL 제약으로 작성하고 위반 데이터를 만들어 확인하세요.
#
# **문제 26-2.** 6절 표의 첫 줄을 실제로 확인하세요: 같은 데이터(와이어 정보가 없는 톱)에 대해 OWL 공리 `WireSaw ⊑ ∃hasPart.Wire`로 추론했을 때와, SHACL 형상으로 검증했을 때의 결과를 나란히 출력하세요.
#
# **문제 26-3.** 5절의 SHACL 규칙에서 기준값 1.0을 데이터 그래프의 `ex:policy ex:remoteThreshold 1.0`으로 옮기고, 규칙이 그 값을 읽도록 고치세요. 기준값이 바뀌어도 규칙을 고칠 필요가 없게 됩니다.

# %%
# 문제 26-1 ~ 26-3 풀이 공간
