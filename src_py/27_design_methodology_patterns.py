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
# # 27. 온톨로지 설계 방법론과 패턴
#
# **학습 목표**
# - 온톨로지 개발의 단계(범위 → 역량 질문 → 재사용 → 용어집 → 분류 → 관계·공리 → 인스턴스 → 검증)를 설명할 수 있다.
# - 좋은 **역량 질문(competency question)**을 쓰고, 그것을 테스트로 바꾸는 법을 안다.
# - 이름 짓기·문서화·모듈화의 관례를 안다.
# - Part I~III에서 반복해 나온 해법을 **설계 패턴**(n항 관계, 부분-전체, 역할, 유형-사례, 측정값, 시간 색인, 출처)으로 정리하고, 패턴을 트리플로 생성하는 함수를 만든다.
# - 자주 보는 **안티패턴**을 자동으로 찾는 간단한 **온톨로지 린터**를 만든다.
#
# ---
#
# ## 들어가며
#
# 지금까지 우리는 철학적 구분(Part I), 논리와 추론(Part II), 표준 도구(Part III)를 익혔습니다.
# 그런데 실제로 빈 파일 앞에 앉으면 "어디서부터 시작하지?"라는 질문이 남습니다.
# 이 장은 그 질문에 답합니다. 28~29장의 캡스톤은 이 장의 절차를 그대로 따릅니다.

# %% [markdown]
# ## 1. 개발 절차
#
# 대표적인 방법론으로 METHONTOLOGY(Fernández-López 등, 1997), NeOn(Suárez-Figueroa 등, 2012), 그리고 입문용으로 널리 쓰이는 Noy & McGuinness의 "Ontology Development 101"(2001)이 있습니다.
# 세부는 다르지만 핵심 단계는 비슷합니다. 이 레포의 장들과 연결해 정리하면 다음과 같습니다.
#
# | 단계 | 할 일 | 산출물 | 관련 장 |
# |---|---|---|---|
# | 1. 범위 정하기 | 무엇을 위한 온톨로지인가, 무엇이 범위 밖인가 | 범위 문서 | 02 |
# | 2. 역량 질문 | 답할 수 있어야 하는 질문 목록 | CQ 목록 (= 요구사항 = 테스트) | 이 장 |
# | 3. 재사용 검토 | 상위 온톨로지, 기존 표준 어휘 | 재사용 목록 | 17, 이 장 |
# | 4. 용어집 | 영역 용어 수집, 정의, BFO 정렬 | 용어집 표 | 05, 17 |
# | 5. 분류 체계 | is-a 계층, 서로소 | 클래스 계층 | 05, 07, 18 |
# | 6. 관계와 공리 | 속성, domain/range, 성질, 정의된 클래스 | OWL 파일 | 09, 22~24 |
# | 7. 인스턴스 | 실제 또는 시험 데이터 | ABox | 19 |
# | 8. 검증 | 추론 일관성, CQ 테스트, SHACL, OntoClean | 테스트 결과 | 16, 18, 25~26 |
#
# 이 단계는 **한 번에 끝나지 않고 반복**됩니다. CQ 테스트가 실패하면 공리를 고치고, 새 요구가 생기면 CQ를 추가합니다. 소프트웨어 개발의 테스트 주도 개발(TDD)과 같은 리듬입니다.

# %% [markdown]
# ## 2. 역량 질문 (Competency Questions)
#
# 그뤼닝거와 폭스(Grüninger & Fox, 1995)가 제안한 개념입니다. **"이 온톨로지가 답할 수 있어야 하는 질문"**을 자연어로 먼저 적습니다.
# CQ는 세 가지 역할을 합니다.
# 1. **범위**: CQ에 나오지 않는 개념은 일단 만들지 않는다. (과잉 설계 방지)
# 2. **요구사항**: 각 CQ는 필요한 클래스·속성을 드러낸다.
# 3. **테스트**: 각 CQ를 SPARQL로 옮기고 기대 답을 적어 두면 자동 테스트가 된다.
#
# **좋은 CQ의 조건**
# - 구체적이다: "장비 정보는?"(✘) → "격납건물 안에 있는 절단 장비는 무엇인가?"(✔)
# - 답의 형태가 분명하다: 목록인가, 예/아니오인가, 숫자인가
# - 추론이 필요한 CQ를 일부러 포함한다: 단순 조회만 있으면 온톨로지가 아니라 DB로 충분하다
# - 사용자(현장 담당자, 규제 기관, 분석가)별로 나눠 수집한다
#
# ### 실습 1: CQ에서 어휘 뽑기
#
# CQ에 나오는 명사는 후보 클래스, 동사·관계 표현은 후보 속성이 됩니다. 아주 단순한 추출기로 감을 잡아 봅시다.

# %%
import re
from collections import Counter

CQS = [
    "격납건물 안에 있는 구성품은 무엇인가?",
    "구성품 X를 자를 수 있는 절단 장치는 무엇인가?",
    "원격 절단이 필요한 절단 작업은 무엇인가?",
    "폐기물 등급별로 발생한 폐기물 조각의 총 질량은 얼마인가?",
    "어떤 다이아몬드 와이어 톱이 어떤 구성품을 잘랐는가?",
    "점검 기한이 지난 절단 장치로 수행된 절단 작업이 있는가?",
]
CANDIDATE_TERMS = ["격납건물", "구성품", "절단 장치", "절단 작업", "폐기물 등급", "폐기물 조각",
                   "다이아몬드 와이어 톱", "점검 기한", "질량", "원격 절단"]
RELATION_CUES = {"안에 있는": "locatedIn", "자를 수 있는": "canCut", "발생한": "produced",
                 "잘랐는가": "hasCut / targets", "수행된": "usesDevice", "필요한": "(규칙: 선량 기준)"}

term_count = Counter(t for cq in CQS for t in CANDIDATE_TERMS if t in cq)
rel_found = {cue: prop for cue, prop in RELATION_CUES.items() if any(cue in cq for cq in CQS)}
print("후보 클래스(등장 횟수):", dict(term_count.most_common()))
print("후보 속성:", rel_found)

# %% [markdown]
# 실제로는 사람이 판단해 다듬어야 합니다(31장에서는 LLM에게 이 초안 작업을 맡겨 봅니다).
# 그래도 CQ에서 시작하면 "필요한 만큼만" 만들게 되고, 각 개념이 **왜 있는지** 답할 수 있습니다.

# %% [markdown]
# ## 3. 재사용할 표준 어휘
#
# 바퀴를 다시 발명하지 마세요. 자주 쓰는 표준 어휘들입니다.
#
# | 어휘 | 용도 | 이 레포와의 관계 |
# |---|---|---|
# | **BFO** | 상위 범주 | 17장, 28장에서 IRI 그대로 사용 |
# | **RO** (OBO Relation Ontology) | part_of, participates_in 등 표준 관계 | 17장 관계 표 |
# | **IAO** | 정보 개체(문서, 데이터) | 11, 17장 일반 의존 연속체 |
# | **QUDT / OM** | 물리량과 단위 | 03장 측정값 패턴 |
# | **PROV-O** | 출처, 생성 활동, 행위자 | 19, 21장 출처 기록 |
# | **SKOS** | 시소러스, 용어 체계 | 02, 22장 |
# | **Dublin Core (dcterms)** | 제목, 작성자, 날짜, 라이선스 | 문서화 |
# | **schema.org** | 웹 콘텐츠 일반 | 검색 엔진용 |
# | **IOF Core** | 산업·제조 (BFO 기반) | 산업 영역 확장 시 |
#
# 재사용 방법은 두 가지입니다. 전체를 `owl:imports`로 가져오거나, 필요한 항목만 IRI로 참조합니다(MIREOT 원칙: 최소한의 외부 항목만 가져오기). 28장에서는 후자를 씁니다.

# %% [markdown]
# ## 4. 이름 짓기와 문서화
#
# **이름 짓기 관례**
# - 클래스: 단수, 대문자로 시작하는 CamelCase — `WireSaw`, `CuttingOperation` (복수 `WireSaws` ✘)
# - 속성: 소문자로 시작하는 camelCase, 동사구 — `hasPart`, `locatedIn`, `usesDevice`
# - 역관계는 짝을 맞춤 — `hasPart` / `partOf`
# - 데이터 속성에는 단위를 넣거나 측정 패턴을 씀 — `massKg` 또는 측정 개체
# - IRI에 의미 없는 ID를 쓰는 방식(`OBI_0000070`)도 있음: 이름이 바뀌어도 IRI가 유지되는 장점. 이때 `rdfs:label`이 필수
#
# **문서화 관례**: 모든 클래스와 속성에
# - `rdfs:label` (한국어·영어 등 언어 태그와 함께)
# - `skos:definition` 또는 `rdfs:comment` — **유 + 종차 형식의 정의 문장** (05장)
# - 필요하면 `skos:example`, `rdfs:seeAlso`, `dcterms:source`

# %% [markdown]
# ## 5. 설계 패턴 (Ontology Design Patterns)
#
# 온톨로지 설계 패턴(ODP)은 자주 반복되는 모델링 문제에 대한 검증된 해법입니다(ontologydesignpatterns.org).
# Part I~III에서 이미 여러 번 만난 해법들을 패턴으로 정리하고, 각 패턴을 **트리플로 만들어 주는 함수**를 작성합니다. 패턴을 함수로 만들어 두면 모델링이 일관됩니다.

# %%
from rdflib import Graph, Namespace, Literal, BNode
from rdflib.namespace import RDF, RDFS, XSD, OWL

EX = Namespace("http://example.org/decom#")

def pattern_nary_event(g, event, event_type, **roles):
    """[n항 관계 / 사건 패턴] (11, 19장) 사건을 개체로 세우고 참여자를 역할 속성으로 연결."""
    g.add((EX[event], RDF.type, EX[event_type]))
    for role, value in roles.items():
        g.add((EX[event], EX[role], EX[value] if isinstance(value, str) and not value.startswith('"') else Literal(value)))

def pattern_part_whole(g, part, whole):
    """[부분-전체 패턴] (09, 24장) 직접 부분만 단언하고, 추이적 partOf는 추론에 맡긴다."""
    g.add((EX[part], EX.directPartOf, EX[whole]))

def pattern_role(g, bearer, role_type, role_id, start=None, basis=None):
    """[역할 패턴] (11, 17, 18장) 역할을 하위 클래스가 아니라 담지되는 개체로 둔다."""
    g.add((EX[bearer], EX.bearerOf, EX[role_id]))
    g.add((EX[role_id], RDF.type, EX[role_type]))
    if start: g.add((EX[role_id], EX.since, Literal(start, datatype=XSD.date)))
    if basis: g.add((EX[role_id], EX.basedOn, EX[basis]))

def pattern_measurement(g, meas_id, bearer, quantity, value, unit, at=None, method=None):
    """[측정값 패턴] (03장) 값에 맥락(시각, 방법, 단위)을 붙이기 위해 측정을 개체로 둔다."""
    g.add((EX[meas_id], RDF.type, EX.Measurement))
    g.add((EX[meas_id], EX.ofBearer, EX[bearer]))
    g.add((EX[meas_id], EX.quantityKind, EX[quantity]))
    g.add((EX[meas_id], EX.numericValue, Literal(value, datatype=XSD.decimal)))
    g.add((EX[meas_id], EX.unit, EX[unit]))
    if at: g.add((EX[meas_id], EX.measuredAt, Literal(at, datatype=XSD.dateTime)))
    if method: g.add((EX[meas_id], EX.method, Literal(method, lang="ko")))

def pattern_type_token(g, model, item, **model_props):
    """[유형-사례 패턴] (07장) 장비 모델(유형)과 개별 장비(사례)를 별도 개체로 두고 연결."""
    g.add((EX[model], RDF.type, EX.EquipmentModel))
    for p, v in model_props.items(): g.add((EX[model], EX[p], Literal(v)))
    g.add((EX[item], EX.instanceOfModel, EX[model]))

def pattern_time_indexed(g, rel_id, subject, prop, obj, start, end=None):
    """[시간 색인 관계 패턴] (10장) 시간에 따라 바뀌는 관계를 기간이 있는 개체로 둔다."""
    g.add((EX[rel_id], RDF.type, EX.TimeIndexedSituation))
    g.add((EX[rel_id], EX.subject, EX[subject]))
    g.add((EX[rel_id], EX.relation, EX[prop]))
    g.add((EX[rel_id], EX.object, EX[obj]))
    g.add((EX[rel_id], EX.validFrom, Literal(start, datatype=XSD.date)))
    if end: g.add((EX[rel_id], EX.validUntil, Literal(end, datatype=XSD.date)))

def pattern_provenance(g, fact_graph_id, source_doc, activity, agent):
    """[출처 패턴] (19, 21장, PROV-O 단순화) 어떤 사실 묶음이 어느 문서·활동·행위자에서 왔는지 기록."""
    g.add((EX[fact_graph_id], EX.wasDerivedFrom, EX[source_doc]))
    g.add((EX[fact_graph_id], EX.wasGeneratedBy, EX[activity]))
    g.add((EX[activity], EX.wasAssociatedWith, EX[agent]))

g = Graph(); g.bind("ex", EX)
pattern_nary_event(g, "op1", "CuttingOperation", hasAgent="kim", usesDevice="saw1", targets="wall3")
pattern_part_whole(g, "wire1", "saw1")
pattern_role(g, "pipe7", "WasteStatus", "pipe7_waste_role", start="2026-12-05", basis="judgement_doc_331")
pattern_measurement(g, "m1", "pipe7", "SurfaceDoseRate", "0.8", "mSv_per_h", at="2026-12-04T10:00:00", method="휴대용 선량계")
pattern_type_token(g, "DWS3000", "saw1", manufacturer="A사", discontinued="false")
pattern_time_indexed(g, "loc_saw1_1", "saw1", "locatedIn", "roomA", "2026-11-01", "2026-12-09")
pattern_time_indexed(g, "loc_saw1_2", "saw1", "locatedIn", "auxBldg", "2026-12-10")
pattern_provenance(g, "batch_2026_12_04", "field_report_17", "data_entry_77", "lee")
print(g.serialize(format="turtle"))

# %% [markdown]
# 패턴별로 언제 쓰는지 정리합니다.
#
# | 패턴 | 문제 | 해법 | 대가 |
# |---|---|---|---|
# | n항 관계 / 사건 | 3개 이상이 얽힌 관계, 관계에 정보를 붙여야 함 | 관계를 개체로 세움 | 노드 수 증가, 질의 한 단계 깊어짐 |
# | 부분-전체 | 부품표, 공간 포함 | directPartOf + 추이적 partOf | 추론 필요 |
# | 역할 | 지위·용도가 바뀜 | 역할 개체 + bearerOf | 클래스로 바로 묻기 어려움 |
# | 측정값 | 값에 시각·방법·불확도·단위 | 측정 개체 | 단순 조회가 복잡해짐 |
# | 유형-사례 | 모델 속성과 개별 속성의 혼동 | 모델 개체 + instanceOfModel | 두 계층 관리 |
# | 시간 색인 | 시간에 따라 바뀌는 관계 | 기간이 있는 상황 개체 | "현재 값" 질의에 날짜 조건 필요 |
# | 출처 | 누가, 어디서 말했나 | 이름 있는 그래프 + PROV | 관리 비용 |
#
# 모든 곳에 패턴을 쓰면 모델이 무거워집니다. **CQ가 요구할 때만** 패턴을 쓰세요. "saw1의 위치 이력"을 묻는 CQ가 없다면 `saw1 locatedIn roomA` 한 줄로 충분합니다.

# %% [markdown]
# ## 6. 안티패턴과 온톨로지 린터
#
# Part I~III에서 만난 실수들을 모아 자동 점검기를 만들어 봅시다. 실제 도구(OOPS! 등)는 수십 가지 함정을 검사하지만, 여기서는 이 레포에서 다룬 것 위주로 만듭니다.
#
# | 안티패턴 | 장 | 검사 방법 |
# |---|---|---|
# | 클래스 이름이 복수형 / 소문자 시작 | 이 장 | 이름 규칙 |
# | label·정의 없음 | 이 장 | rdfs:label, skos:definition 존재 |
# | is-a 순환 | 05 | 그래프 순환 탐지 |
# | 역할·지위 이름의 클래스가 물체 클래스 아래에 / 물체가 역할 아래에 | 18 | 이름 힌트 + 계층 |
# | 부분을 하위 클래스로 | 07, 09 | 이름에 Part, Component 등이 있는데 subClassOf로 연결 |
# | 개체를 클래스처럼 (클래스이면서 인스턴스인데 의도 표시 없음) | 07 | type과 subClassOf에 동시에 등장 |
# | domain 여러 개 | 22 | 같은 속성에 domain 2개 이상 |
# | 역관계 짝 없음 | 24 | hasX만 있고 inverseOf 없음 |

# %%
import networkx as nx
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")

sample_ontology = """
@prefix ex: <http://example.org/decom#> . @prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . @prefix skos: <http://www.w3.org/2004/02/skos/core#> .

ex:Equipment a owl:Class ; rdfs:label "장비"@ko ; skos:definition "작업에 쓰이는 물체가 맡는 역할"@ko .
ex:WireSaw a owl:Class ; rdfs:subClassOf ex:Equipment ; rdfs:label "와이어 톱"@ko .
ex:wireSaws a owl:Class ; rdfs:subClassOf ex:WireSaw .
ex:WirePart a owl:Class ; rdfs:subClassOf ex:WireSaw ; rdfs:label "와이어 부품"@ko .
ex:WasteRole a owl:Class ; rdfs:label "폐기물 역할"@ko .
ex:SteelPipe a owl:Class ; rdfs:subClassOf ex:WasteRole ; rdfs:label "강관"@ko .
ex:A a owl:Class ; rdfs:subClassOf ex:B . ex:B a owl:Class ; rdfs:subClassOf ex:A .
ex:DWS3000 a owl:Class ; rdfs:subClassOf ex:WireSaw ; a ex:EquipmentModel .
ex:hasAgent a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation , ex:Inspection .
ex:hasPart a owl:ObjectProperty ; rdfs:label "부분을 가짐"@ko .
"""
onto = Graph().parse(data=sample_ontology, format="turtle")

def lint(g):
    issues = []
    classes = set(g.subjects(RDF.type, OWL.Class))
    name = lambda x: str(x).split("#")[-1]
    for c in sorted(classes):
        n = name(c)
        if not n[0].isupper(): issues.append(("이름", n, "클래스 이름은 대문자로 시작하는 CamelCase로"))
        if n.endswith("s") and not n.endswith("ss"): issues.append(("이름", n, "클래스 이름은 단수형으로 (복수형 의심)"))
        if (c, RDFS.label, None) not in g: issues.append(("문서화", n, "rdfs:label 없음"))
        if (c, SKOS.definition, None) not in g and (c, RDFS.comment, None) not in g:
            issues.append(("문서화", n, "정의(skos:definition / rdfs:comment) 없음"))
        if any(k in n for k in ["Part", "Component"]) and (c, RDFS.subClassOf, None) in g:
            parent = name(g.value(c, RDFS.subClassOf))
            if parent not in ("Component", "Part", "PhysicalObject"):
                issues.append(("부분/is-a", n, f"'{parent}'의 부분을 하위 클래스로 둔 것 아닌가? partOf 관계를 검토"))
        if (c, RDF.type, None) in g and any(t != OWL.Class for t in g.objects(c, RDF.type)):
            issues.append(("층위", n, "클래스이면서 다른 클래스의 인스턴스 (07장 펀닝 의도인지 확인)"))
    for c in classes:
        for parent in g.objects(c, RDFS.subClassOf):
            pn = name(parent)
            if any(k in pn for k in ["Role", "Status", "Equipment"]) and not any(k in name(c) for k in ["Role", "Status", "Equipment"]):
                issues.append(("강성(18장)", name(c), f"역할·지위로 보이는 '{pn}' 아래에 종류 클래스가 있음 → 역할 패턴 검토"))
    G = nx.DiGraph([(s, o) for s, o in g.subject_objects(RDFS.subClassOf)])
    for cyc in nx.simple_cycles(G):
        issues.append(("순환(05장)", " → ".join(name(x) for x in cyc), "is-a 순환: 같은 개념이거나 방향 오류"))
    for p in set(g.subjects(RDF.type, OWL.ObjectProperty)):
        doms = list(g.objects(p, RDFS.domain))
        if len(doms) > 1:
            issues.append(("domain(22장)", name(p), f"domain {len(doms)}개 = 교집합. 공통 상위 클래스를 쓰세요"))
        if name(p).startswith("has") and (p, OWL.inverseOf, None) not in g and (None, OWL.inverseOf, p) not in g:
            issues.append(("역관계(24장)", name(p), "역관계 짝이 선언되지 않음"))
    return issues

for kind, target, msg in sorted(lint(onto)):
    print(f"[{kind:10s}] {target:20s} {msg}")

# %% [markdown]
# 작은 온톨로지에서 열 가지가 넘는 문제가 나왔습니다. 이 린터는 이름 힌트에 기대는 **휴리스틱**이라 오탐도 있습니다(예: Equipment를 역할로 보는 판단은 18장의 논의를 따른 것).
# 그래도 리뷰 회의 전에 돌려 보면, 사람이 논의해야 할 지점을 빠르게 추려 줍니다.

# %% [markdown]
# ## 7. 모듈화와 버전 관리
#
# 온톨로지가 커지면 나눠야 합니다.
# - **상위 모듈**(BFO 정렬), **도메인 코어**(장비, 구성품, 작업), **응용 모듈**(특정 사업장의 규칙), **데이터**(ABox)를 파일로 분리
# - `owl:imports`로 연결
# - 온톨로지 IRI와 별도로 `owl:versionIRI`, `owl:versionInfo`로 버전 표시
# - **TBox와 ABox를 다른 파일로**: 스키마는 천천히, 데이터는 빠르게 바뀐다(14장)
# - **원본과 추론 결과를 다른 파일로**: 24장 7절
# - 깃(Git)으로 관리할 때는 Turtle이 diff 보기 좋습니다(이 레포가 노트북과 함께 `.py`를 두는 이유와 같음)

# %% [markdown]
# ## 핵심 정리
#
# 1. 절차: 범위 → **역량 질문** → 재사용 → 용어집·정렬 → 분류 → 관계·공리 → 인스턴스 → 검증. 반복한다.
# 2. **CQ = 범위 + 요구사항 + 테스트.** 구체적으로, 답의 형태가 분명하게, 추론이 필요한 질문을 포함해서.
# 3. 표준 어휘(BFO, RO, IAO, QUDT, PROV-O, SKOS, dcterms)를 재사용하라.
# 4. 이름: 클래스는 단수 CamelCase, 속성은 camelCase 동사구. 모든 항목에 label과 **유+종차 정의**.
# 5. **설계 패턴**: n항 사건, 부분-전체, 역할, 측정값, 유형-사례, 시간 색인, 출처. CQ가 요구할 때만 쓴다.
# 6. **린터**로 안티패턴을 미리 걸러 내고, 사람의 판단이 필요한 지점에 집중한다.
#
# ## 생각해 볼 질문
#
# 1. 역량 질문을 현장 작업자, 방사선 안전 담당자, 규제 기관 심사관에게 각각 받는다면 어떻게 다를까? 서로 충돌하는 요구가 있다면?
# 2. 패턴을 쓸수록 모델은 정확해지지만 무거워진다. 어디까지가 적절한지 판단하는 기준은 무엇일까?
#
# ## 연습문제
#
# **문제 27-1.** 관심 영역(예: 수능 국어 문항, 화학 실험, 소설 등장인물)에 대한 CQ를 6개 쓰고, 그중 추론이 필요한 것이 무엇인지 표시하세요.
#
# **문제 27-2.** `lint`에 검사 두 가지를 더하세요: (a) 속성 이름이 대문자로 시작하면 경고, (b) 클래스에 부모가 없고 BFO 클래스에도 정렬되지 않으면 경고.
#
# **문제 27-3.** `pattern_time_indexed`로 만든 위치 이력에서 "2026-12-05 시점의 saw1 위치"를 구하는 SPARQL 질의를 작성하세요.

# %%
# 문제 27-1 ~ 27-3 풀이 공간
