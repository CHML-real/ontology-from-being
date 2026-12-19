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
# # 25. SHACL 기초 — 데이터가 규칙을 지키는지 검사하기
#
# **학습 목표**
# - OWL(세계에 대한 추론)과 SHACL(데이터에 대한 검증)의 역할 차이를 설명할 수 있다.
# - **형상 그래프(shapes graph)**와 **데이터 그래프**, **대상 선언(target)**, **노드 형상과 속성 형상**의 구조를 이해한다.
# - 개수·자료형·클래스·값 범위·문자열 패턴·값 목록·언어 제약을 작성한다.
# - 검증 보고서(validation report)를 읽고, 심각도(severity)와 메시지를 활용한다.
# - sh:or, sh:not, sh:closed로 논리 조합과 닫힌 형상을 만든다.
#
# ---
#
# ## 들어가며
#
# 23~24장에서 OWL이 데이터 검증에 약하다는 것을 여러 번 봤습니다.
# - 장비를 두 개 적은 작업 → 모순이 아니라 "두 장비가 같다"고 추론 (23장 8절)
# - 와이어 정보가 없는 톱 → "어딘가 와이어가 있겠지" (23장 8절)
# - 목록에 없는 폐기물 등급 → "목록 중 하나의 다른 이름이겠지" (23장 9절)
# - 커피 타임이 usesTool을 가짐 → "커피 타임은 작업이다" (22장 5절)
#
# 모두 열린 세계 가정과 UNA 부재 때문입니다. OWL은 **세계에 대한 주장**이므로, 데이터가 불완전하다고 오류를 내지 않습니다.
#
# 그런데 업무에서는 "작업 기록에는 **반드시** 장비가 하나 적혀 있어야 한다", "등급은 이 목록 중 **하나여야** 한다" 같은 **기록 규범**이 필요합니다.
# 이것을 위해 W3C가 2017년 표준화한 것이 **SHACL(Shapes Constraint Language)**입니다.
#
# 14장의 정리를 다시 쓰면: **추론은 OWA(OWL), 검증은 CWA(SHACL).**

# %% [markdown]
# ## 1. SHACL의 구조
#
# SHACL은 두 개의 그래프를 다룹니다.
# - **데이터 그래프**: 검증할 데이터
# - **형상 그래프(shapes graph)**: 데이터가 따라야 할 '모양(shape)'의 정의. 이것도 RDF로 씁니다.
#
# 형상은 두 종류입니다.
# - **노드 형상 (sh:NodeShape)**: "이런 노드는 이런 모양이어야 한다"
# - **속성 형상 (sh:PropertyShape)**: "이 노드의 이 속성은 이런 값이어야 한다" (보통 노드 형상 안에 `sh:property [...]`로 씀)
#
# 형상이 **어떤 노드에 적용되는지**는 대상 선언(target)으로 정합니다.
#
# | 대상 선언 | 적용 대상 |
# |---|---|
# | `sh:targetClass ex:C` | C의 인스턴스 (rdf:type C, 하위 클래스 포함) |
# | `sh:targetNode ex:a` | 특정 노드 a |
# | `sh:targetSubjectsOf ex:p` | p의 주어가 되는 모든 노드 |
# | `sh:targetObjectsOf ex:p` | p의 목적어가 되는 모든 노드 |

# %%
from rdflib import Graph, Namespace, URIRef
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
    rows = []
    nm = report.namespace_manager
    for r in report.subjects(RDF.type, SH.ValidationResult):
        v = lambda p: report.value(r, p)
        short = lambda x: x.n3(nm).replace("<http://example.org/decom#", "ex:").rstrip(">") if x is not None else ""
        val = v(SH.value)
        val_s = "" if val is None else (short(val) if isinstance(val, URIRef) else str(val))
        rows.append((str(v(SH.resultSeverity)).split("#")[-1], short(v(SH.focusNode)), short(v(SH.resultPath)),
                     val_s, str(v(SH.resultMessage) or "")))
    if show:
        print("적합(conforms):", conforms)
        for sev, focus, path, val, msg in sorted(rows, key=lambda r: (r[1], r[2])):
            print(f"  [{sev:9s}] {focus:12s} {path:16s} 값={val[:20]:20s} {msg}")
    return conforms, rows

# %% [markdown]
# ## 2. 첫 형상: 개수와 자료형
#
# "모든 절단 작업에는 장비가 **정확히 하나**, 절단 면적이 **하나 이상**, 면적은 **0보다 큰 소수**"

# %%
shapes = """
ex:CuttingOperationShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:usesTool ;
        sh:minCount 1 ; sh:maxCount 1 ;
        sh:message "절단 작업에는 장비가 정확히 하나 기록되어야 합니다." ;
    ] ;
    sh:property [
        sh:path ex:cutAreaM2 ;
        sh:minCount 1 ;
        sh:datatype xsd:decimal ;
        sh:minExclusive 0 ;
        sh:message "절단 면적(m²)은 0보다 큰 소수로 기록해야 합니다." ;
    ] .
"""
data = """
ex:op1 a ex:CuttingOperation ; ex:usesTool ex:saw1 ; ex:cutAreaM2 "1.8"^^xsd:decimal .
ex:op2 a ex:CuttingOperation ; ex:usesTool ex:saw1 , ex:saw_A ; ex:cutAreaM2 "-3"^^xsd:decimal .
ex:op3 a ex:CuttingOperation ; ex:cutAreaM2 "2.5" .
"""
run(data, shapes);

# %% [markdown]
# **결과 읽기.**
# - **op2**: 장비가 두 개 → `maxCount 1` 위반. 23장에서 OWL은 같은 상황에서 "saw1 = saw_A"라고 추론했습니다. SHACL은 **UNA처럼** 동작해 "값이 두 개"라고 셉니다.
# - **op2**: 면적이 음수 → `minExclusive 0` 위반.
# - **op3**: 장비 없음 → `minCount 1` 위반. OWL이라면 "어딘가 있겠지"였습니다. SHACL은 **닫힌 세계처럼** "없으니 위반"입니다.
# - **op3**: 면적이 문자열("2.5", 자료형 없음) → `datatype` 위반.
#
# 같은 메시지가 두 번 나온 줄은, 한 속성 형상 안의 제약 두 개(예: 자료형과 값 범위)를 함께 어겨 각각 보고된 것입니다. 제약마다 다른 메시지를 주고 싶으면 속성 형상을 나눠 쓰면 됩니다.
#
# 같은 요구사항이 OWL과 SHACL에서 이렇게 다르게 동작한다는 것이 이 장의 핵심입니다.

# %% [markdown]
# ## 3. 자주 쓰는 제약 모음
#
# | 범주 | 제약 | 뜻 |
# |---|---|---|
# | 개수 | `sh:minCount`, `sh:maxCount` | 값의 개수 |
# | 값의 종류 | `sh:datatype` | 리터럴 자료형 |
# | | `sh:class` | 값이 이 클래스의 인스턴스 |
# | | `sh:nodeKind` | `sh:IRI`, `sh:Literal`, `sh:BlankNode` 등 |
# | 값 범위 | `sh:minInclusive`, `sh:maxInclusive`, `sh:minExclusive`, `sh:maxExclusive` | 숫자·날짜 범위 |
# | 문자열 | `sh:pattern`, `sh:minLength`, `sh:maxLength` | 정규 표현식, 길이 |
# | | `sh:languageIn`, `sh:uniqueLang` | 언어 태그 |
# | 값 목록 | `sh:in ( ... )` | 이 목록 중 하나 |
# | | `sh:hasValue` | 이 값을 반드시 포함 |
# | 한정 개수 | `sh:qualifiedValueShape` + `sh:qualifiedMinCount` | "이런 모양의 값이 적어도 n개" |
# | 속성 비교 | `sh:equals`, `sh:disjoint`, `sh:lessThan` | 두 속성 값 비교 |
# | 메타 | `sh:severity`, `sh:message`, `sh:deactivated` | 심각도, 메시지, 끄기 |

# %% [markdown]
# ## 4. 실습: 장비 기록 검증
#
# 여러 제약을 한꺼번에 써 봅시다.
# - 일련번호: 형식 `DWS-연도4자리-번호4자리`, 정확히 하나
# - 이름: 한국어 이름 필수, 언어별 하나씩
# - 부품: 와이어가 적어도 하나 (한정 개수)
# - 위치: 반드시 시설 구역(FacilityZone)
# - 점검 기한: 날짜 형식

# %%
equip_shapes = """
ex:WireSawShape a sh:NodeShape ;
    sh:targetClass ex:WireSaw ;
    sh:property [
        sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ;
        sh:pattern "^DWS-[0-9]{4}-[0-9]{4}$" ;
        sh:message "일련번호는 DWS-YYYY-NNNN 형식으로 정확히 하나여야 합니다." ;
    ] ;
    sh:property [
        sh:path rdfs:label ; sh:minCount 1 ; sh:uniqueLang true ;
        sh:message "이름이 필요하며, 같은 언어로 두 개를 적을 수 없습니다." ;
    ] ;
    sh:property [
        sh:path ex:hasPart ;
        sh:qualifiedValueShape [ sh:class ex:Wire ] ; sh:qualifiedMinCount 1 ;
        sh:message "와이어 톱에는 와이어가 적어도 하나 부품으로 있어야 합니다." ;
    ] ;
    sh:property [
        sh:path ex:locatedIn ; sh:maxCount 1 ; sh:class ex:FacilityZone ; sh:nodeKind sh:IRI ;
        sh:message "위치는 시설 구역(IRI) 하나여야 합니다." ;
    ] ;
    sh:property [
        sh:path ex:inspectionValidUntil ; sh:datatype xsd:date ;
        sh:severity sh:Warning ;
        sh:message "점검 기한은 xsd:date 형식을 권장합니다." ;
    ] .
"""
equip_data = """
ex:roomA a ex:FacilityZone .
ex:saw1 a ex:WireSaw ; ex:serialNumber "DWS-2021-0007" ; rdfs:label "와이어 톱 1호기"@ko , "Wire saw 1"@en ;
    ex:hasPart ex:wire1 ; ex:locatedIn ex:roomA ; ex:inspectionValidUntil "2026-12-31"^^xsd:date .
ex:wire1 a ex:Wire .

ex:saw2 a ex:WireSaw ; ex:serialNumber "DWS20220013" ; rdfs:label "톱 2"@ko , "2호기"@ko ;
    ex:hasPart ex:pulley2 ; ex:locatedIn "증기발생기실" ; ex:inspectionValidUntil "2026/11/30" .
ex:pulley2 a ex:Pulley .
"""
run(equip_data, equip_shapes);

# %% [markdown]
# saw2의 기록에서 다섯 가지 문제가 한 번에 드러났습니다.
# - 일련번호 형식 오류(하이픈 없음)
# - 한국어 이름 두 개(uniqueLang)
# - 와이어가 없음(풀리만 있음)
# - 위치가 IRI가 아니라 문자열 → 연결된 데이터가 아님(19장: 값이 아니라 대상을 가리켜야 함)
# - 점검 기한 형식 → **Warning**(경고). 심각도를 나눠 두면 반드시 고칠 것과 권고를 구분할 수 있습니다.

# %% [markdown]
# ## 5. 값 목록과 닫힌 목록 — sh:in
#
# 23장 9절에서 OWL의 `oneOf`는 목록에 없는 값을 막지 못했습니다(다른 이름일 수 있으므로). SHACL의 `sh:in`은 막습니다.

# %%
waste_shapes = """
ex:WasteDrumShape a sh:NodeShape ;
    sh:targetClass ex:WasteDrum ;
    sh:property [
        sh:path ex:wasteClass ; sh:minCount 1 ; sh:maxCount 1 ;
        sh:in ( ex:VLLW ex:LLW ex:ILW ex:HLW ) ;
        sh:message "폐기물 등급은 VLLW / LLW / ILW / HLW 중 하나여야 합니다." ;
    ] ;
    sh:property [
        sh:path ex:massKg ; sh:minCount 1 ; sh:datatype xsd:decimal ;
        sh:minExclusive 0 ; sh:maxInclusive 1000 ;
        sh:message "드럼 질량은 0 초과 1000kg 이하의 소수여야 합니다." ;
    ] .
"""
waste_data = """
ex:drum1 a ex:WasteDrum ; ex:wasteClass ex:LLW ; ex:massKg "320.5"^^xsd:decimal .
ex:drum2 a ex:WasteDrum ; ex:wasteClass ex:MediumLevel ; ex:massKg "1250.0"^^xsd:decimal .
ex:drum3 a ex:WasteDrum ; ex:massKg "88.0"^^xsd:decimal .
"""
run(waste_data, waste_shapes);

# %% [markdown]
# ## 6. 논리 조합: sh:or, sh:not, sh:and, sh:xone
#
# "작업의 행위자는 **사람이거나 로봇**이어야 한다", "대상은 **장비가 아니어야** 한다"처럼 조건을 조합할 수 있습니다.

# %%
logic_shapes = """
ex:OpLogicShape a sh:NodeShape ;
    sh:targetClass ex:CuttingOperation ;
    sh:property [
        sh:path ex:hasAgent ; sh:minCount 1 ;
        sh:or ( [ sh:class ex:Person ] [ sh:class ex:Robot ] ) ;
        sh:message "행위자는 사람이나 로봇이어야 합니다." ;
    ] ;
    sh:property [
        sh:path ex:targets ;
        sh:not [ sh:class ex:Equipment ] ;
        sh:message "절단 대상으로 장비를 지정할 수 없습니다 (장비 해체는 별도 작업 유형)." ;
    ] .
"""
logic_data = """
ex:kim a ex:Person . ex:robot1 a ex:Robot . ex:dog1 a ex:Animal . ex:saw1 a ex:Equipment . ex:pipe7 a ex:Pipe .
ex:op1 a ex:CuttingOperation ; ex:hasAgent ex:kim ;    ex:targets ex:pipe7 .
ex:op2 a ex:CuttingOperation ; ex:hasAgent ex:robot1 ; ex:targets ex:saw1 .
ex:op3 a ex:CuttingOperation ; ex:hasAgent ex:dog1 ;   ex:targets ex:pipe7 .
"""
run(logic_data, logic_shapes);

# %% [markdown]
# ## 7. 닫힌 형상 — sh:closed
#
# 열린 세계의 RDF에서는 아무 속성이나 추가할 수 있습니다. 하지만 어떤 데이터는 **정해진 속성만** 가져야 할 때가 있습니다(예: 외부 기관 제출용 양식).
# `sh:closed true`는 "여기 나열된 속성 외에는 허용하지 않는다"를 뜻합니다.

# %%
closed_shapes = """
ex:SubmissionShape a sh:NodeShape ;
    sh:targetClass ex:WasteSubmission ;
    sh:closed true ;
    sh:ignoredProperties ( rdf:type ) ;
    sh:property [ sh:path ex:drum ; sh:minCount 1 ] ;
    sh:property [ sh:path ex:submittedAt ; sh:minCount 1 ; sh:datatype xsd:date ] .
"""
closed_data = """
ex:sub1 a ex:WasteSubmission ; ex:drum ex:drum1 ; ex:submittedAt "2026-12-15"^^xsd:date .
ex:sub2 a ex:WasteSubmission ; ex:drum ex:drum2 ; ex:submittedAt "2026-12-15"^^xsd:date ; ex:internalNote "단가 협상 중" .
"""
run(closed_data, closed_shapes);

# %% [markdown]
# sub2에는 내부 메모가 들어가 있어 위반입니다. 외부 제출 데이터에 내부 정보가 새어 나가는 것을 막는 실용적인 쓰임입니다.
# `sh:closed`는 열린 세계 가정과 정반대의 태도입니다. **같은 RDF 데이터라도, 용도에 따라 열린 세계로도 닫힌 세계로도 다룰 수 있다**는 것을 보여 줍니다.

# %% [markdown]
# ## 8. 검증 보고서의 구조
#
# 검증 결과도 RDF 그래프입니다. 그래서 다른 도구로 저장·질의·시각화할 수 있습니다. 결과 하나는 다음 정보를 담습니다.
#
# | 속성 | 뜻 |
# |---|---|
# | `sh:focusNode` | 위반한 노드 |
# | `sh:resultPath` | 문제의 속성 경로 |
# | `sh:value` | 문제의 값 (있을 때) |
# | `sh:sourceConstraintComponent` | 어긴 제약 종류 (예: `sh:MinCountConstraintComponent`) |
# | `sh:sourceShape` | 어긴 형상 |
# | `sh:resultSeverity` | `sh:Violation`, `sh:Warning`, `sh:Info` |
# | `sh:resultMessage` | 사람이 읽을 메시지 |
#
# 보고서를 SPARQL로 집계하면 "가장 많이 어기는 규칙", "문제가 가장 많은 장비" 같은 데이터 품질 지표를 만들 수 있습니다.

# %%
_, rows = run(equip_data + waste_data, equip_shapes + waste_shapes, show=False)
from collections import Counter
print("노드별 위반 수:", dict(Counter(r[1] for r in rows)))
print("심각도별:", dict(Counter(r[0] for r in rows)))

# %% [markdown]
# ## 핵심 정리
#
# 1. **SHACL = 데이터 검증**, OWL = 세계 추론. SHACL은 데이터를 **닫힌 세계처럼, UNA처럼** 센다.
# 2. 구조: **형상 그래프**(규칙) + **데이터 그래프**. 노드 형상 + 속성 형상, **대상 선언**(targetClass 등).
# 3. 핵심 제약: minCount/maxCount, datatype, class, nodeKind, 값 범위, pattern, languageIn/uniqueLang, **in**, qualifiedValueShape.
# 4. OWL에서 sameAs나 "어딘가 있겠지"가 되던 상황이 SHACL에서는 **위반**으로 드러난다.
# 5. sh:or/not/and로 조합, **sh:closed**로 허용 속성 제한, **sh:severity**로 위반과 경고 구분.
# 6. 검증 보고서도 RDF다 → 저장·질의·품질 지표화.
#
# ## 생각해 볼 질문
#
# 1. 같은 요구사항 "모든 와이어 톱에는 와이어가 있다"를 OWL 공리로 넣을 때와 SHACL 형상으로 넣을 때, 각각 무엇을 주장하는가? 둘 다 넣는다면 모순인가?
# 2. 위반(Violation)과 경고(Warning)를 나누는 기준을 어떻게 정해야 할까? 해체 현장에서 '반드시'와 '권고'의 예를 들어 보자.
#
# ## 연습문제
#
# **문제 25-1.** 사람(ex:Person) 형상을 만드세요: 이름(한국어) 필수, 방사선 작업 종사자 번호(`ex:workerId`, 형식 `RW-` + 숫자 6자리) 정확히 하나, 소속(`ex:memberOf`)은 ex:Team 인스턴스.
#
# **문제 25-2.** `sh:lessThan`을 써서 "작업 시작 시각(`ex:startedAt`)은 종료 시각(`ex:endedAt`)보다 앞서야 한다"를 검사하세요.
#
# **문제 25-3.** `sh:targetSubjectsOf ex:usesTool`로 대상을 바꿔, 유형(rdf:type)이 적혀 있지 않은 작업 기록도 검사되게 하세요. targetClass와 결과가 어떻게 달라지나요?

# %%
# 문제 25-1 ~ 25-3 풀이 공간
