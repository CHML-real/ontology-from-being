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
# # 28. 캡스톤 I — 원전 해체 공정 온톨로지 모델링 (TBox)
#
# **학습 목표**
# - 27장의 절차를 따라, 실제 영역 하나의 온톨로지를 **범위 → 역량 질문 → 용어집 → 분류 → 관계·공리** 순서로 처음부터 만든다.
# - 각 설계 결정의 근거를 Part I~III의 장과 연결해 설명할 수 있다.
# - 완성한 TBox를 **OntoClean, 린터, 추론기 일관성 검사**로 점검하고 파일로 저장한다.
#
# 이 장은 스키마(TBox)를 만들고, 29장은 데이터(ABox)를 넣어 추론·테스트·검증을 합니다.
#
# > 이 장의 영역 설명과 데이터는 **학습용으로 만든 가상의 예**이며 실제 설비·수치·규제 기준과 관계없습니다.

# %% [markdown]
# ## 1단계. 범위
#
# **목적**: 해체 대상 구성품의 **절단 계획과 기록**을 지원한다.
# - 무엇이 어디에 있고, 무엇으로 이루어졌는가
# - 어떤 장치로 자를 수 있는가
# - 누가 어떤 장치로 무엇을 잘랐고, 어떤 폐기물이 나왔는가
# - 원격 작업이 필요한가
#
# **범위 밖**: 인허가 절차 전체, 비용·일정, 인력 피폭 관리, 폐기물 처분 이후 단계.
# 범위 밖을 명시하는 것이 중요합니다. 범위가 흐리면 온톨로지는 끝없이 커집니다(27장).

# %% [markdown]
# ## 2단계. 역량 질문
#
# | ID | 질문 | 답의 형태 | 추론 필요? |
# |---|---|---|---|
# | CQ1 | 격납건물 안에 있는 구성품은 무엇인가? | 목록 | 예 (위치 사슬) |
# | CQ2 | 구성품 X를 자를 수 있는 절단 장치는 무엇인가? | 목록 | 예 (재료 적합성 규칙) |
# | CQ3 | 원격 절단이 필요한 작업은 무엇인가? | 목록 | 예 (선량 기준 규칙) |
# | CQ4 | 폐기물 등급별로 발생한 폐기물의 총 질량은? | 표 | 예 (폐기물 분류: 정의된 클래스) |
# | CQ5 | 어떤 다이아몬드 와이어 톱이 어떤 구성품을 잘랐는가? | 목록 | 예 (정의된 클래스 + 속성 사슬) |
# | CQ6 | 폐기물 조각 W는 어느 구성품에서, 어느 작업으로 나왔는가? | 목록 | 아니오 (추적) |
#
# 여섯 질문 중 다섯이 추론을 필요로 합니다. 단순 조회만으로 답할 수 있다면 데이터베이스로 충분했을 것입니다.

# %% [markdown]
# ## 3단계. 재사용
#
# - **BFO**: 상위 범주. 실제 BFO IRI(`http://purl.obolibrary.org/obo/BFO_...`)를 그대로 참조합니다(17장).
# - 관계는 OBO RO의 정신을 따르되, 학습 편의를 위해 `ex:` 이름공간에 단순한 이름으로 둡니다.
# - 문서화: `rdfs:label`, `skos:definition`.

# %% [markdown]
# ## 4단계. 용어집과 BFO 정렬
#
# 17장의 결정 절차로 각 용어를 정렬했습니다.
#
# | 용어 | 영문 이름 | BFO 범주 | 근거 |
# |---|---|---|---|
# | 구성품 (압력용기, 증기발생기, 배관, 콘크리트 구조물) | Component … | object | 하나로 통일된 물체 |
# | 재료 (강철, 스테인리스강, 콘크리트) | Material … | object aggregate (물질) | 구성품이 '~로 만들어짐' (09장 재료 관계) |
# | 시설 구역 (부지, 건물, 방) | FacilityZone | site | 물체가 둘러싼 공간 |
# | 절단 장치 (와이어 톱, 플라즈마 토치) | CuttingDevice … | object | 종류(강성). '장비'는 역할 |
# | 와이어, 다이아몬드 비드 | Wire, DiamondBead | object | 장치의 부품 |
# | 사람 | Person | object | |
# | 절단 작업 | CuttingOperation | process | 사건 (11장) |
# | 폐기물 조각 | WastePiece | object | 작업의 산출물 |
# | 폐기물 지위 | WasteStatus | role | 규제 판정에서 오는 지위 (11, 17, 18장) |
# | 폐기물 등급 (VLLW, LLW, ILW) | WasteClass | (값 목록) | 판정 결과의 범주 값 |
# | 표면 선량률 | doseRate (데이터 속성) | quality의 값 | 단순화를 위해 데이터 속성으로 (27장 측정 패턴은 CQ가 요구하지 않아 생략) |

# %% [markdown]
# ## 5단계. 분류 체계와 OntoClean 점검
#
# TBox를 쓰기 전에 핵심 계층을 OntoClean으로 먼저 점검합니다(18장).

# %%
META = {  # (R, I, U, D)
    "Object":            ("+R", "+I", "+U", "-D"),
    "Component":         ("+R", "+I", "+U", "-D"),
    "ReactorVessel":     ("+R", "+I", "+U", "-D"),
    "SteamGenerator":    ("+R", "+I", "+U", "-D"),
    "Pipe":              ("+R", "+I", "+U", "-D"),
    "ConcreteStructure": ("+R", "+I", "+U", "-D"),
    "CuttingDevice":     ("+R", "+I", "+U", "-D"),
    "WireSaw":           ("+R", "+I", "+U", "-D"),
    "PlasmaTorch":       ("+R", "+I", "+U", "-D"),
    "WastePiece":        ("+R", "+I", "+U", "+D"),   # 산출한 작업에 의존
    "Role":              ("-R", "-I", "-U", "+D"),
    "WasteStatus":       ("-R", "-I", "-U", "+D"),
}
TAXONOMY = [
    ("Component", "Object"), ("ReactorVessel", "Component"), ("SteamGenerator", "Component"),
    ("Pipe", "Component"), ("ConcreteStructure", "Component"),
    ("CuttingDevice", "Object"), ("WireSaw", "CuttingDevice"), ("PlasmaTorch", "CuttingDevice"),
    ("WastePiece", "Object"), ("WasteStatus", "Role"),
]
def ontoclean_check(pairs):
    bad = []
    for p, q in pairs:
        (Rp, Ip, Up, Dp), (Rq, Iq, Uq, Dq) = META[p], META[q]
        if Rq == "~R" and Rp != "~R": bad.append(f"강성 위반 {p} ⊑ {q}")
        if Iq == "+I" and Ip != "+I": bad.append(f"동일성 위반 {p} ⊑ {q}")
        if Dq == "+D" and Dp != "+D": bad.append(f"의존성 위반 {p} ⊑ {q}")
    return bad
print(ontoclean_check(TAXONOMY) or "OntoClean 통과 ✔")

# %% [markdown]
# 의도적으로 피한 설계를 기록해 둡니다.
# - **`SteelPipe ⊑ RadioactiveWaste`를 쓰지 않는다.** 폐기물은 `WasteStatus` 역할로 둔다(18장).
# - **`WireSaw ⊑ Equipment`를 쓰지 않는다.** '장비'는 이 범위의 CQ에 필요하지 않아 아예 두지 않는다(27장: CQ가 요구하지 않으면 만들지 않음).
# - **`Wire ⊑ WireSaw`를 쓰지 않는다.** 와이어는 톱의 부분이다(07, 09장).

# %% [markdown]
# ## 6단계. 관계와 공리 (OWL, Turtle)
#
# 이제 TBox를 Turtle로 씁니다. 블록마다 근거가 된 장을 주석으로 붙였습니다.

# %%
TBOX = """
@prefix ex:   <http://example.org/decom#> .
@prefix bfo:  <http://purl.obolibrary.org/obo/> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

<http://example.org/decom> a owl:Ontology ;
    rdfs:label "원전 해체 절단 공정 온톨로지 (학습용)"@ko ;
    owl:versionInfo "0.1" ;
    dcterms:description "ontology-from-being 레포 28장 캡스톤. 가상의 예이며 실제 설비와 무관."@ko .

# ===== BFO 상위 범주 참조 (17장) =====
bfo:BFO_0000030 a owl:Class ; rdfs:label "object" .
bfo:BFO_0000029 a owl:Class ; rdfs:label "site" .
bfo:BFO_0000015 a owl:Class ; rdfs:label "process" .
bfo:BFO_0000023 a owl:Class ; rdfs:label "role" .
bfo:BFO_0000027 a owl:Class ; rdfs:label "object aggregate" .
# 연속체와 발생체는 서로소, 독립 연속체(물체)와 역할은 서로소 (17장 6절)
bfo:BFO_0000030 owl:disjointWith bfo:BFO_0000015 , bfo:BFO_0000023 .
bfo:BFO_0000029 owl:disjointWith bfo:BFO_0000015 .

# ===== 구성품 (05장 유+종차, 18장 뼈대) =====
ex:Component a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ;
    rdfs:label "구성품"@ko , "component"@en ;
    skos:definition "해체 대상 시설을 이루는 물체로서, 절단·철거의 대상이 되는 것"@ko .
ex:ReactorVessel a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "원자로 압력용기"@ko ;
    skos:definition "원자로 노심을 담는 압력 경계 용기인 구성품"@ko .
ex:SteamGenerator a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "증기발생기"@ko ;
    skos:definition "1차 계통의 열로 2차 계통의 증기를 만드는 열교환 구성품"@ko .
ex:Pipe a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "배관"@ko ;
    skos:definition "유체를 나르는 관 형태의 구성품"@ko .
ex:ConcreteStructure a owl:Class ; rdfs:subClassOf ex:Component ; rdfs:label "콘크리트 구조물"@ko ;
    skos:definition "콘크리트로 된 벽·바닥·차폐체 등의 구성품"@ko .
[] a owl:AllDisjointClasses ; owl:members ( ex:ReactorVessel ex:SteamGenerator ex:Pipe ex:ConcreteStructure ) .

# ===== 재료 (09장: 재료 관계는 부분 관계와 다르다) =====
ex:Material a owl:Class ; rdfs:subClassOf bfo:BFO_0000027 ; rdfs:label "재료"@ko ;
    skos:definition "구성품이나 장치를 이루는 물질의 일정량"@ko .
ex:Steel a owl:Class ; rdfs:subClassOf ex:Material ; rdfs:label "강철"@ko ;
    skos:definition "철을 주성분으로 하는 금속 재료"@ko .
ex:StainlessSteel a owl:Class ; rdfs:subClassOf ex:Steel ; rdfs:label "스테인리스강"@ko ;
    skos:definition "크롬을 함유해 부식에 강한 강철"@ko .
ex:Concrete a owl:Class ; rdfs:subClassOf ex:Material ; rdfs:label "콘크리트"@ko ;
    skos:definition "시멘트·골재·물을 굳힌 재료"@ko .
ex:Steel owl:disjointWith ex:Concrete .

# ===== 시설 구역 =====
ex:FacilityZone a owl:Class ; rdfs:subClassOf bfo:BFO_0000029 ; rdfs:label "시설 구역"@ko ;
    skos:definition "시설의 구조물이 둘러싸 만든 공간"@ko .

# ===== 절단 장치와 부품 (18장: 장치는 종류, '장비'는 역할이므로 두지 않음) =====
ex:CuttingDevice a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "절단 장치"@ko ;
    skos:definition "대상을 둘 이상으로 분리하도록 설계된 물체"@ko .
ex:WireSaw a owl:Class ; rdfs:subClassOf ex:CuttingDevice ; rdfs:label "와이어 톱"@ko ;
    skos:definition "회전하는 와이어로 대상을 절단하는 절단 장치"@ko .
ex:PlasmaTorch a owl:Class ; rdfs:subClassOf ex:CuttingDevice ; rdfs:label "플라즈마 토치"@ko ;
    skos:definition "플라즈마 아크로 금속을 녹여 절단하는 절단 장치"@ko .
ex:WireSaw owl:disjointWith ex:PlasmaTorch .
ex:Wire a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "와이어"@ko ;
    skos:definition "와이어 톱에 장착되는 고강도 강선 부품"@ko .
ex:DiamondBead a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "다이아몬드 비드"@ko ;
    skos:definition "와이어에 끼워 절삭면을 이루는 다이아몬드 입자 구슬"@ko .

ex:Person a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "사람"@ko ;
    skos:definition "작업에 참여하는 인간"@ko .
ex:Robot a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "원격 조작 로봇"@ko ;
    skos:definition "원격으로 조작되어 작업을 수행하는 기계 물체"@ko .

# ===== 작업과 산출물 (11장 사건, 19장 n항 관계) =====
ex:CuttingOperation a owl:Class ; rdfs:subClassOf bfo:BFO_0000015 ; rdfs:label "절단 작업"@ko ;
    skos:definition "절단 장치로 구성품을 분리하는 과정"@ko .
ex:WastePiece a owl:Class ; rdfs:subClassOf bfo:BFO_0000030 ; rdfs:label "폐기물 조각"@ko ;
    skos:definition "절단 작업으로 생겨난 물체"@ko .

# ===== 폐기물 지위와 등급 (11, 17, 18장: 폐기물은 종류가 아니라 지위) =====
ex:WasteStatus a owl:Class ; rdfs:subClassOf bfo:BFO_0000023 ; rdfs:label "폐기물 지위"@ko ;
    skos:definition "규제 판정에 따라 물체가 방사성 폐기물로 취급되는 역할"@ko .
ex:WasteClass a owl:Class ; rdfs:label "폐기물 등급"@ko ;
    skos:definition "폐기물 지위에 부여되는 방사능 준위 범주"@ko .
ex:VLLW a ex:WasteClass ; rdfs:label "극저준위"@ko .
ex:LLW  a ex:WasteClass ; rdfs:label "저준위"@ko .
ex:ILW  a ex:WasteClass ; rdfs:label "중준위"@ko .
ex:VLLW owl:differentFrom ex:LLW , ex:ILW . ex:LLW owl:differentFrom ex:ILW .

# ===== 관계: 메레올로지와 위치 (09, 24장) =====
ex:partOf a owl:ObjectProperty , owl:TransitiveProperty ; owl:inverseOf ex:hasPart ;
    rdfs:label "~의 부분이다"@ko ; skos:definition "구성품-통합체 관계 (추이적)"@ko .
ex:hasPart a owl:ObjectProperty ; rdfs:label "~를 부분으로 가진다"@ko .
ex:locatedIn a owl:ObjectProperty ; rdfs:label "~에 위치한다"@ko ;
    owl:propertyChainAxiom ( ex:locatedIn ex:partOf ) ;
    skos:definition "물체가 시설 구역 안에 있음. 방이 건물의 부분이면 방 안의 것은 건물 안에도 있다"@ko .

# ===== 관계: 재료와 적합성 =====
ex:madeOf a owl:ObjectProperty ; rdfs:range ex:Material ; rdfs:label "~로 만들어졌다"@ko .
ex:suitableFor a owl:ObjectProperty ; rdfs:domain ex:CuttingDevice ; rdfs:range ex:Material ;
    rdfs:label "~에 적합하다"@ko ; skos:definition "절단 장치가 특정 재료의 절단에 적합함"@ko .
ex:canCut a owl:ObjectProperty ; rdfs:label "~를 자를 수 있다"@ko ;
    skos:definition "규칙 층에서 도출: 장치가 구성품의 재료에 적합하면 자를 수 있다"@ko .

# ===== 관계: 작업의 참여자 (11장 의미역, 17장 참여) =====
ex:usesDevice a owl:ObjectProperty , owl:FunctionalProperty ;
    rdfs:domain ex:CuttingOperation ; rdfs:range ex:CuttingDevice ; owl:inverseOf ex:deviceOf ;
    rdfs:label "~를 장치로 쓴다"@ko ; skos:definition "작업 하나는 장치 하나를 쓴다 (함수적)"@ko .
ex:deviceOf a owl:ObjectProperty .
ex:targets a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:range ex:Component ;
    rdfs:label "~를 대상으로 한다"@ko .
ex:hasAgent a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:label "행위자"@ko .
ex:produced a owl:ObjectProperty ; rdfs:domain ex:CuttingOperation ; rdfs:range ex:WastePiece ;
    owl:inverseOf ex:producedBy ; rdfs:label "~를 산출했다"@ko .
ex:producedBy a owl:ObjectProperty .
# 장치가 자른 구성품: 장치 ←usesDevice─ 작업 ─targets→ 구성품 (24장 속성 사슬)
ex:hasCut a owl:ObjectProperty ; owl:propertyChainAxiom ( ex:deviceOf ex:targets ) ;
    rdfs:label "~를 잘랐다"@ko .

# ===== 관계: 지위 =====
ex:bearerOf a owl:ObjectProperty ; rdfs:range ex:WasteStatus ; rdfs:label "~의 담지자다"@ko .
ex:wasteClass a owl:ObjectProperty ; rdfs:domain ex:WasteStatus ; rdfs:range ex:WasteClass ;
    rdfs:label "등급"@ko .

# ===== 데이터 속성 =====
# 함수적 데이터 속성: 한 대상은 (한 시점에) 값을 하나만 가진다 — 32장 수치 검증의 근거 (10, 24장)
ex:doseRate a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:decimal ;
    rdfs:label "표면 선량률(mSv/h)"@ko ; skos:definition "구성품 표면의 대표 선량률. 단위 mSv/h"@ko .
ex:massKg a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:decimal ;
    rdfs:label "질량(kg)"@ko ; skos:definition "물체의 질량. 단위 kg"@ko .
ex:serialNumber a owl:DatatypeProperty , owl:FunctionalProperty ; rdfs:range xsd:string ;
    rdfs:label "일련번호"@ko ; skos:definition "장치의 동일성 기준이 되는 제조 일련번호"@ko .

# ===== 정의된 클래스 (05, 15, 23장) =====
ex:DiamondWireSaw a owl:Class ; rdfs:label "다이아몬드 와이어 톱"@ko ;
    skos:definition "다이아몬드 비드가 달린 와이어를 부분으로 가진 와이어 톱"@ko ;
    owl:equivalentClass [ owl:intersectionOf ( ex:WireSaw
        [ a owl:Restriction ; owl:onProperty ex:hasPart ;
          owl:someValuesFrom [ owl:intersectionOf ( ex:Wire
              [ a owl:Restriction ; owl:onProperty ex:hasPart ; owl:someValuesFrom ex:DiamondBead ] ) ] ] ) ] .

ex:ContainmentComponent a owl:Class ; rdfs:label "격납건물 내 구성품"@ko ;
    skos:definition "격납건물 안에 위치한 구성품"@ko ;
    owl:equivalentClass [ owl:intersectionOf ( ex:Component
        [ a owl:Restriction ; owl:onProperty ex:locatedIn ; owl:hasValue ex:containment ] ) ] .

ex:WasteObject a owl:Class ; rdfs:label "폐기물 지위를 가진 물체"@ko ;
    skos:definition "폐기물 지위의 담지자인 물체"@ko ;
    owl:equivalentClass [ owl:intersectionOf ( bfo:BFO_0000030
        [ a owl:Restriction ; owl:onProperty ex:bearerOf ; owl:someValuesFrom ex:WasteStatus ] ) ] .

ex:RemoteCuttingRequired a owl:Class ; rdfs:subClassOf ex:CuttingOperation ;
    rdfs:label "원격 절단 필요 작업"@ko ;
    skos:definition "선량률 기준을 넘는 구성품을 대상으로 하는 절단 작업 (규칙 층에서 분류)"@ko .

# 원격 작업 기준이 되는 개체 (부지 구역 중 격납건물 이름은 데이터에서 씀)
ex:containment a ex:FacilityZone ; rdfs:label "격납건물"@ko .
"""

# %% [markdown]
# 몇 가지 설계 결정의 근거입니다.
#
# - **`usesDevice`를 함수적 속성으로**: "작업 하나 = 장치 하나"라는 업무 동일성 기준(11장 5절). 32장 LLM 검증에서 모순 판정에 쓰입니다(24장 4절).
# - **폐기물 등급 값들에 `differentFrom`**: UNA가 없으므로(14장), 등급이 서로 다르다는 것을 명시해야 모순을 잡을 수 있습니다.
# - **`canCut`과 `RemoteCuttingRequired`는 TBox에서 정의하지 않고 '규칙 층'에서 도출**: 재료 적합성 조인과 수치 기준은 OWL-RL로 표현하기 어렵습니다(26장 5절). 29장에서 SPARQL 규칙으로 채웁니다.
# - **`WasteObject`를 정의된 클래스로**: 폐기물 조각에 '폐기물'이라는 유형을 직접 적지 않아도, 폐기물 지위를 지니면 자동으로 분류됩니다.
#
# ### 프로파일에 대한 주의 (OWL 2 RL의 한계)
#
# 이 TBox는 **OWL 2 DL**로는 올바르지만, 전부가 **OWL 2 RL** 문법 안에 있지는 않습니다.
# OWL 2 RL에서 `owl:equivalentClass`는 양쪽 모두 RL이 허용하는 클래스 식이어야 하는데, `∃hasPart.(…)` 같은 존재 제한은 **상위 클래스 쪽(⊒ 방향)**에 올 수 없습니다.
# 즉 `DiamondWireSaw ≡ WireSaw ⊓ ∃hasPart.(Wire ⊓ ∃hasPart.DiamondBead)`는 RL 프로파일을 벗어납니다.
#
# 그래도 29장에서 `owlrl`로 saw_A가 DiamondWireSaw로 분류되는 것은, owlrl이 **RL 규칙 중 적용 가능한 것**(조건을 만족하는 개체를 클래스로 올리는 방향)을 그대로 돌리기 때문입니다.
# 반대 방향("DiamondWireSaw라면 다이아몬드 비드 달린 와이어가 있다")은 RL 규칙으로 추론되지 않습니다.
# 그래서 이 레포에서는 **"원하는 추론이 나왔다"와 "온톨로지 전체의 논리적 귀결을 빠짐없이 계산했다"를 구별**합니다.
# 실무 권장 구성은 다음과 같습니다(29장 2절에서 실제로 교차 검증합니다).
# - OWL-RL 추론기: 대량 데이터의 빠른 규칙 추론
# - OWL-DL 추론기(HermiT 등): 일관성과 분류의 교차 검증
# - 프로파일 적합성 검사: 어느 공리가 어느 프로파일을 벗어나는지 확인
# - SHACL: 업무 제약 검증

# %% [markdown]
# ## 7단계(일부). TBox 점검
#
# 데이터를 넣기 전에 TBox 자체를 점검합니다.
# 1. 파싱과 기본 통계
# 2. 추론기로 **일관성** 확인 (모순이 있으면 모든 것이 따라 나오므로 가장 먼저)
# 3. 27장 린터의 핵심 항목(label·정의 누락, is-a 순환)
# 4. 추론된 클래스 계층 출력

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, OWL
import owlrl
import networkx as nx

DATA = Path("../data"); DATA.mkdir(exist_ok=True)
EX = Namespace("http://example.org/decom#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")

tbox = Graph().parse(data=TBOX, format="turtle")
n_classes = len([c for c in tbox.subjects(RDF.type, OWL.Class) if isinstance(c, URIRef) and str(c).startswith(str(EX))])
n_obj = len(set(tbox.subjects(RDF.type, OWL.ObjectProperty)))
n_data = len(set(tbox.subjects(RDF.type, OWL.DatatypeProperty)))
print(f"트리플 {len(tbox)}개 / 도메인 클래스 {n_classes}개 / 객체 속성 {n_obj}개 / 데이터 속성 {n_data}개")

reasoned = Graph() + tbox
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(reasoned)
errs = list(reasoned.objects(None, ERR))
print("일관성 (OWL-RL 규칙 기준):", "✔ 모순 없음" if not errs else f"✘ {errs}")

# %%
issues = []
for c in tbox.subjects(RDF.type, OWL.Class):
    if not isinstance(c, URIRef) or not str(c).startswith(str(EX)): continue
    n = str(c).split("#")[-1]
    if (c, RDFS.label, None) not in tbox: issues.append(f"{n}: label 없음")
    if (c, SKOS.definition, None) not in tbox: issues.append(f"{n}: 정의 없음")
G = nx.DiGraph([(s, o) for s, o in tbox.subject_objects(RDFS.subClassOf) if isinstance(o, URIRef)])
cycles = list(nx.simple_cycles(G))
print("린터:", issues or "label·정의 모두 있음 ✔", "/ 순환:", cycles or "없음 ✔")

# %% [markdown]
# ### 추론된 클래스 계층
#
# 추론 후의 `subClassOf`에서 직접 상위만 남겨 나무 모양으로 출력합니다(15장 9절의 추이적 축약).
# 정의된 클래스(DiamondWireSaw 등)가 추론기에 의해 어디에 자리 잡는지 확인하세요.

# %%
BFO_LABEL = {str(s): str(o) for s, o in tbox.subject_objects(RDFS.label) if "obolibrary" in str(s)}
def nm(x):
    s = str(x)
    return f"BFO:{BFO_LABEL.get(s, s.split('/')[-1])}" if "obolibrary" in s else s.split("#")[-1]

named = {c for c in reasoned.subjects(RDF.type, OWL.Class)
         if isinstance(c, URIRef) and (str(c).startswith(str(EX)) or "obolibrary" in str(c))}
H = nx.DiGraph()
for c in named:
    for sup in reasoned.objects(c, RDFS.subClassOf):
        if sup in named and sup != c:
            H.add_edge(nm(c), nm(sup))
H.add_nodes_from(nm(c) for c in named)
H = nx.transitive_reduction(H)

def print_tree(node, depth=0):
    print("    " * depth + ("└─ " if depth else "") + node)
    for child in sorted(H.predecessors(node)):
        print_tree(child, depth + 1)

for root in sorted(n for n in H.nodes if H.out_degree(n) == 0):
    print_tree(root)

# %% [markdown]
# 정의된 클래스 `DiamondWireSaw`는 우리가 subClassOf를 적지 않았는데도 **WireSaw 아래에** 자리 잡았습니다(정의의 교집합에 WireSaw가 있으므로).
# `ContainmentComponent`도 Component 아래로 들어갔습니다. 이것이 15장에서 본 '분류'를 표준 추론기가 한 결과입니다.
#
# 반면 `WasteClass`는 BFO 아래에 정렬하지 않은 채 최상위에 남아 있습니다. 등급은 '값의 범주'라 BFO에 어울리는 자리가 마땅치 않습니다(BFO는 추상적 대상을 다루지 않음, 17장 7절). 실무에서는 이런 것을 정보 개체(IAO)로 정렬하기도 합니다. 연습문제로 남겨 둡니다.

# %%
tbox.serialize(DATA / "28_decom_tbox.ttl", format="turtle")
print("저장:", DATA / "28_decom_tbox.ttl", "→ 29장에서 읽습니다.")

# %% [markdown]
# ## 정리: 이 TBox에 들어간 Part I~III
#
# | 설계 결정 | 근거 |
# |---|---|
# | BFO IRI 참조, 물체/과정/역할 서로소 | 17장 상위 온톨로지 |
# | 장치는 종류, '장비'는 두지 않음 | 18장 OntoClean 강성 |
# | 폐기물을 조각(물체)과 지위(역할)로 분리 | 03장 실체/우유성, 11장 역할, 18장 |
# | 절단 작업을 개체로 | 11장 사건 의미론, 19장 n항 관계 |
# | partOf 추이적, locatedIn 사슬, madeOf 분리 | 09장 메레올로지, 24장 |
# | DiamondWireSaw를 유+종차로 정의 | 05장, 15장, 23장 |
# | usesDevice 함수적, 등급 differentFrom | 10장 동일성, 14장 UNA, 24장 |
# | 수치·조인 규칙은 TBox 밖 규칙 층으로 | 26장 분업 |
# | 모든 항목에 label과 정의 | 02장 명시성, 27장 문서화 |
#
# ## 생각해 볼 질문
#
# 1. "원격 조작 로봇"(Robot)은 행위자(hasAgent)가 될 수 있는가? 로봇은 의도를 가지는가? 11장의 행위자(agent) 정의와 맞추려면 무엇을 바꿔야 할까?
# 2. 이 TBox에 `Equipment`가 필요해지는 CQ가 생긴다면(예: "장비 대여 현황") 어떻게 추가해야 OntoClean 위반 없이 넣을 수 있을까?
#
# ## 연습문제
#
# **문제 28-1.** 절단 기술로 `ex:AbrasiveWaterJet`(연마재 워터젯)을 추가하세요. label·정의·서로소 선언까지 포함하고, 일관성 검사를 다시 돌리세요.
#
# **문제 28-2.** `WasteClass`를 BFO에 정렬하는 방법 두 가지를 제안하세요. (a) 정보 개체로 보는 방법, (b) 역할의 종류(WasteStatus의 하위 클래스: VLLWStatus 등)로 보는 방법. 각각 CQ4 질의가 어떻게 달라지는지 적으세요.
#
# **문제 28-3.** 작업 순서(`ex:precedes`, 추이적·비반사적)를 TBox에 추가하고, 그것을 쓰는 CQ7을 하나 만드세요.

# %%
# 문제 28-1 ~ 28-3 풀이 공간
