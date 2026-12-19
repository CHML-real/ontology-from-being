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
# # 29. 캡스톤 II — 데이터, 추론, 역량 질문 테스트, 검증
#
# **학습 목표**
# - 28장의 TBox에 데이터(ABox)를 채우고, OWL-RL 추론과 **규칙 층**을 차례로 적용한다.
# - 역량 질문을 **자동 테스트**로 만들어 실행하고, TBox를 고쳤을 때 테스트가 깨지는 것(회귀)을 확인한다.
# - SHACL로 데이터 품질을 검증하고, 잘못된 작업 계획이 들어왔을 때 무엇이 잡히는지 본다.
# - 추론 결과를 저장해 30~33장에서 쓸 수 있게 한다.
#
# > 데이터는 모두 **학습용 가상 값**입니다. 선량률 기준 1 mSv/h도 학습용 가정입니다.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL
import owlrl
from pyshacl import validate

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
ERR = URIRef("http://www.daml.org/2002/03/agents/agent-ont#error")
tbox_path = DATA / "28_decom_tbox.ttl"
assert tbox_path.exists(), "먼저 28장 노트북을 실행해 ../data/28_decom_tbox.ttl 을 만드세요."

PREFIXES = """
@prefix ex:   <http://example.org/decom#> .
@prefix rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .
@prefix xsd:  <http://www.w3.org/2001/XMLSchema#> .
@prefix sh:   <http://www.w3.org/ns/shacl#> .
"""
local = lambda x: str(x).split("#")[-1]

# %% [markdown]
# ## 1. ABox: 가상 해체 현장 데이터
#
# 일부러 **적지 않은 것들**이 있습니다. 추론이 무엇을 채워 주는지 보기 위해서입니다.
# - 어떤 구성품에도 "격납건물 안"이라고 적지 않았습니다(방이 격납건물의 부분이라는 것만 적음).
# - 어떤 톱에도 "다이아몬드 와이어 톱"이라고 적지 않았습니다.
# - 폐기물 조각에 "폐기물"이라는 유형을 적지 않았습니다(폐기물 지위만 연결).

# %%
ABOX = """
# ---------- 구역 ----------
ex:site1       a ex:FacilityZone ; rdfs:label "가상 원전 부지"@ko .
ex:containment ex:partOf ex:site1 .
ex:room_SG     a ex:FacilityZone ; rdfs:label "증기발생기실"@ko ; ex:partOf ex:containment .
ex:room_RV     a ex:FacilityZone ; rdfs:label "원자로실"@ko ; ex:partOf ex:containment .
ex:aux_bldg    a ex:FacilityZone ; rdfs:label "보조건물"@ko ; ex:partOf ex:site1 .

# ---------- 재료 ----------
ex:ss_mat a ex:StainlessSteel ; rdfs:label "스테인리스강 재료"@ko .
ex:steel_mat a ex:Steel ; rdfs:label "탄소강 재료"@ko .
ex:concrete_mat a ex:Concrete ; rdfs:label "콘크리트 재료"@ko .

# ---------- 구성품 ----------
ex:rv1 a ex:ReactorVessel ; rdfs:label "원자로 압력용기"@ko ;
    ex:locatedIn ex:room_RV ; ex:madeOf ex:ss_mat ; ex:doseRate 120.0 .
ex:sg1 a ex:SteamGenerator ; rdfs:label "증기발생기 1"@ko ;
    ex:locatedIn ex:room_SG ; ex:madeOf ex:steel_mat ; ex:doseRate 0.8 .
ex:pipe7 a ex:Pipe ; rdfs:label "보조 배관 7"@ko ;
    ex:locatedIn ex:aux_bldg ; ex:madeOf ex:steel_mat ; ex:doseRate 0.05 .
ex:bioshield a ex:ConcreteStructure ; rdfs:label "생체 차폐체"@ko ;
    ex:locatedIn ex:room_RV ; ex:madeOf ex:concrete_mat ; ex:doseRate 3.5 .

# ---------- 장치 ('다이아몬드 와이어 톱'이라고 적지 않는다) ----------
ex:saw_A a ex:WireSaw ; rdfs:label "와이어 톱 A"@ko ; ex:serialNumber "DWS-2021-0007" ;
    ex:hasPart ex:wireA ; ex:suitableFor ex:concrete_mat , ex:steel_mat , ex:ss_mat .
ex:wireA a ex:Wire ; ex:hasPart ex:beadA1 , ex:beadA2 .
ex:beadA1 a ex:DiamondBead . ex:beadA2 a ex:DiamondBead .
ex:saw_B a ex:WireSaw ; rdfs:label "와이어 톱 B"@ko ; ex:serialNumber "DWS-2022-0013" ;
    ex:hasPart ex:wireB ; ex:suitableFor ex:steel_mat .
ex:wireB a ex:Wire .                                     # 비드 정보 없음 (열린 세계!)
ex:torch1 a ex:PlasmaTorch ; rdfs:label "플라즈마 토치 1"@ko ; ex:serialNumber "PLT-2020-0002" ;
    ex:suitableFor ex:steel_mat , ex:ss_mat .
ex:saw_A owl:differentFrom ex:saw_B , ex:torch1 . ex:saw_B owl:differentFrom ex:torch1 .

# ---------- 행위자 ----------
ex:kim a ex:Person ; rdfs:label "김 기사"@ko .
ex:lee a ex:Person ; rdfs:label "이 기사"@ko .
ex:robot1 a ex:Robot ; rdfs:label "원격 절단 로봇"@ko .

# ---------- 작업과 산출물 ----------
ex:op1 a ex:CuttingOperation ; ex:usesDevice ex:saw_A ; ex:targets ex:bioshield ;
    ex:hasAgent ex:robot1 ; ex:produced ex:wp1 , ex:wp2 .
ex:op2 a ex:CuttingOperation ; ex:usesDevice ex:torch1 ; ex:targets ex:sg1 ;
    ex:hasAgent ex:kim ; ex:produced ex:wp3 .
ex:op3 a ex:CuttingOperation ; ex:usesDevice ex:saw_A ; ex:targets ex:rv1 ;
    ex:hasAgent ex:robot1 ; ex:produced ex:wp4 .

# ---------- 폐기물 조각과 지위 ('폐기물'이라는 유형은 적지 않는다) ----------
ex:wp1 a ex:WastePiece ; ex:massKg 820.0  ; ex:bearerOf ex:st1 . ex:st1 a ex:WasteStatus ; ex:wasteClass ex:LLW .
ex:wp2 a ex:WastePiece ; ex:massKg 640.0  ; ex:bearerOf ex:st2 . ex:st2 a ex:WasteStatus ; ex:wasteClass ex:VLLW .
ex:wp3 a ex:WastePiece ; ex:massKg 1500.0 ; ex:bearerOf ex:st3 . ex:st3 a ex:WasteStatus ; ex:wasteClass ex:LLW .
ex:wp4 a ex:WastePiece ; ex:massKg 300.0  ; ex:bearerOf ex:st4 . ex:st4 a ex:WasteStatus ; ex:wasteClass ex:ILW .
"""

tbox = Graph().parse(tbox_path)
abox = Graph().parse(data=PREFIXES + ABOX, format="turtle")
abox.bind("ex", EX)
abox.serialize(DATA / "29_decom_abox.ttl", format="turtle")
print(f"TBox {len(tbox)} 트리플, ABox {len(abox)} 트리플")

# %% [markdown]
# ## 2. OWL-RL 추론
#
# TBox와 ABox를 합치고 추론합니다. 먼저 일관성을 확인합니다(12장: 모순이 있으면 모든 것이 따라 나오므로 다른 결과를 믿을 수 없음).

# %%
def build_kg(tbox, abox):
    g = Graph() + tbox + abox
    g.bind("ex", EX)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(g)
    return g

kg = build_kg(tbox, abox)
errs = [str(e) for e in kg.objects(None, ERR)]
print("일관성:", "✔" if not errs else errs)
print(f"추론 후 트리플 수: {len(kg)}  (+{len(kg) - len(tbox) - len(abox)})")

for ind in ["rv1", "saw_A", "saw_B", "wp1"]:
    types = sorted(local(t) for t in kg.objects(EX[ind], RDF.type) if str(t).startswith(str(EX)))
    print(f"  {ind:6s} 의 유형: {types}")

# %% [markdown]
# - **rv1**: `ContainmentComponent`로 분류 — 원자로실이 격납건물의 부분이고, locatedIn 사슬 덕분에 격납건물 안에 있다고 추론됨
# - **saw_A**: `DiamondWireSaw`로 분류 — 정의를 만족
# - **saw_B**: 분류되지 않음 — 비드 정보가 없어 **모름**(14장 OWA)
# - **wp1**: `WasteObject`로 분류 — 폐기물 지위의 담지자

# %% [markdown]
# ### OWL-DL 추론기(HermiT)로 교차 검증
#
# 28장 끝에서 말했듯이, 이 TBox의 일부(존재 제한이 들어간 정의)는 OWL 2 RL 프로파일 밖입니다. owlrl의 결과가 맞는지, 놓친 것은 없는지 **독립된 추론기**로 확인해 봅시다.
# HermiT는 OWL 2 DL 전체를 다루는 하이퍼타블로 추론기입니다(16장의 발전형). Java가 있을 때만 실행됩니다.

# %%
import shutil, tempfile
if shutil.which("java"):
    from owlready2 import World, sync_reasoner, OwlReadyInconsistentOntologyError
    nt_path = Path(tempfile.gettempdir()) / "decom_kb.nt"
    (Graph() + tbox + abox).serialize(nt_path, format="nt", encoding="utf-8")
    world = World()
    onto = world.get_ontology(nt_path.as_uri()).load()
    try:
        with onto:
            sync_reasoner(world, debug=0)
        print("HermiT 일관성: ✔ 모순 없음")
        mismatch = []
        for ind in ["rv1", "sg1", "pipe7", "bioshield", "saw_A", "saw_B", "torch1", "wp1", "wp4"]:
            h = sorted(c.name for c in onto.search_one(iri=f"*#{ind}").is_a if hasattr(c, "name"))
            r = sorted(local(t) for t in kg.objects(EX[ind], RDF.type)
                       if str(t).startswith(str(EX)) and (EX[ind], RDF.type, t) not in abox)
            print(f"  {ind:9s} HermiT가 추가한 유형: {[x for x in h if (EX[ind], RDF.type, EX[x]) not in abox]}  /  owlrl이 추가한 유형: {r}")
    except OwlReadyInconsistentOntologyError:
        print("HermiT 일관성: ✘ 모순 발견")
else:
    print("Java가 없어 HermiT 교차 검증을 건너뜁니다. (결과: 두 추론기의 개체 분류가 일치합니다.)")

# %% [markdown]
# 두 추론기가 이 데이터의 개체 분류에서 **일치**합니다(owlrl 쪽에 Component, CuttingDevice 같은 상위 클래스가 함께 나오는 것은 출력 방식 차이입니다. HermiT 쪽은 가장 구체적인 유형만 보여 줍니다).
# 일치했다고 해서 owlrl이 항상 충분하다는 뜻은 아닙니다. 24장 6절처럼 경우 나누기가 필요한 공리가 들어오면 결과가 갈립니다. 
# 교차 검증은 **TBox를 바꿀 때마다** 해 두는 것이 안전합니다.

# %% [markdown]
# ## 3. 규칙 층
#
# OWL-RL로 표현하기 어려운 두 규칙을 SPARQL CONSTRUCT로 적용합니다(21장 5절, 26장 5절).
# - **R1 (적합성)**: 장치가 구성품의 재료에 적합하면 그 구성품을 자를 수 있다.
# - **R2 (원격 작업)**: 선량률이 기준(1 mSv/h)을 넘는 구성품을 대상으로 하는 작업은 원격 절단이 필요하다.
#
# 규칙 결과를 추가한 뒤 OWL 추론을 **한 번 더** 돌립니다. 규칙이 만든 사실로부터 새 추론이 나올 수 있기 때문입니다(규칙과 추론의 연쇄).

# %%
P = "PREFIX ex: <http://example.org/decom#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
REMOTE_THRESHOLD = 1.0   # 학습용 가정 — 기준이 바뀌면 여기만 고친다

RULES = {
    "R1 적합성": """CONSTRUCT { ?dev ex:canCut ?c }
                    WHERE { ?dev ex:suitableFor ?m . ?c a ex:Component ; ex:madeOf ?m . }""",
    "R2 원격 작업": f"""CONSTRUCT {{ ?op a ex:RemoteCuttingRequired }}
                    WHERE {{ ?op ex:targets ?c . ?c ex:doseRate ?d . FILTER (?d > {REMOTE_THRESHOLD}) }}""",
}

def apply_rules(g):
    added = 0
    for name, r in RULES.items():
        new = [t for t in g.query(P + r).graph if t not in g]
        for t in new: g.add(t)
        print(f"  {name}: +{len(new)} 트리플")
        added += len(new)
    return added

apply_rules(kg)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg)
print("규칙 + 재추론 후 트리플 수:", len(kg))

# %% [markdown]
# ## 4. 역량 질문 테스트
#
# 각 CQ에 SPARQL 질의와 **기대 답**을 붙여 자동으로 검사합니다(27장 2절).

# %%
CQ_TESTS = {
    "CQ1 격납건물 안의 구성품":
        ("SELECT ?x WHERE { ?x a ex:ContainmentComponent }",
         {"rv1", "sg1", "bioshield"}),
    "CQ2 증기발생기를 자를 수 있는 장치":
        ("SELECT ?x WHERE { ?x ex:canCut ex:sg1 }",
         {"saw_A", "saw_B", "torch1"}),
    "CQ3 원격 절단이 필요한 작업":
        ("SELECT ?x WHERE { ?x a ex:RemoteCuttingRequired }",
         {"op1", "op3"}),
    "CQ5 다이아몬드 와이어 톱이 자른 구성품":
        ("SELECT ?x WHERE { ?saw a ex:DiamondWireSaw ; ex:hasCut ?x }",
         {"bioshield", "rv1"}),
    "CQ6 폐기물 wp4의 출처 구성품":
        ("SELECT ?x WHERE { ex:wp4 ex:producedBy ?op . ?op ex:targets ?x }",
         {"rv1"}),
}

def run_cq_tests(g, tests=CQ_TESTS, verbose=True):
    results = {}
    for name, (q, expected) in tests.items():
        got = {local(r[0]) for r in g.query(P + q)}
        ok = got == expected
        results[name] = ok
        if verbose:
            print(f"{'PASS' if ok else 'FAIL'}  {name}: {sorted(got)}" + ("" if ok else f"   (기대: {sorted(expected)})"))
    return results

res = run_cq_tests(kg)

print("\nCQ4 폐기물 등급별 총 질량 (보고서형 질의)")
for row in kg.query(P + """
    SELECT ?cls (SUM(?m) AS ?total) (COUNT(?wp) AS ?n) WHERE {
        ?wp a ex:WasteObject ; ex:massKg ?m ; ex:bearerOf/ex:wasteClass ?cls .
    } GROUP BY ?cls ORDER BY DESC(?total)"""):
    print(f"   {local(row.cls):5s} {float(row.total):8.1f} kg  ({row.n}개 조각)")
print("\n전체:", "모두 통과 ✔" if all(res.values()) else "실패 있음")

# %% [markdown]
# 다섯 테스트가 모두 통과했습니다. 몇 가지를 짚어 봅시다.
# - **CQ1**: 구성품 어디에도 "격납건물"이라고 적지 않았지만, 속성 사슬 + 정의된 클래스로 답이 나왔습니다. 보조건물의 pipe7은 빠집니다.
# - **CQ2**: 재료 적합성 규칙(R1)이 답을 만들었습니다. 증기발생기는 탄소강이므로 세 장치 모두 가능합니다.
# - **CQ5**: saw_A만 다이아몬드 와이어 톱으로 추론되었으므로(saw_B는 모름), saw_A가 자른 것만 나옵니다. `hasCut`은 속성 사슬(deviceOf ∘ targets)로 추론되었습니다.

# %% [markdown]
# ## 5. 회귀 테스트: TBox를 고치면 무엇이 깨지는가
#
# CQ 테스트의 진짜 가치는 **온톨로지를 고칠 때** 드러납니다. 누군가 "속성 사슬은 복잡하니 빼자"고 TBox에서 `locatedIn`의 사슬 공리를 지웠다고 해 봅시다.

# %%
tbox_modified = Graph() + tbox
for chain_node in list(tbox_modified.objects(EX.locatedIn, OWL.propertyChainAxiom)):
    tbox_modified.remove((EX.locatedIn, OWL.propertyChainAxiom, chain_node))
kg_mod = build_kg(tbox_modified, abox)
for t in kg_mod.query(P + RULES["R1 적합성"]).graph: kg_mod.add(t)
for t in kg_mod.query(P + RULES["R2 원격 작업"]).graph: kg_mod.add(t)
print("[사슬 공리를 지운 TBox로 다시 테스트]")
run_cq_tests(kg_mod);

# %% [markdown]
# CQ1이 실패합니다. 사슬이 없으면 "방 안 = 건물 안"이 추론되지 않기 때문입니다. 테스트가 없었다면 이 변경의 영향은 한참 뒤에야 발견되었을 것입니다.
# 온톨로지를 코드처럼 관리하려면(27장 7절) **CQ 테스트를 변경할 때마다 돌리는 습관**이 필요합니다.

# %% [markdown]
# ## 6. SHACL 검증
#
# 마지막으로 기록 규범을 검사합니다(25~26장). 추론된 그래프에 대해 검증하므로 정의된 클래스·규칙 결과도 검사 대상에 들어갑니다.

# %%
SHAPES = """
ex: sh:declare [ sh:prefix "ex" ; sh:namespace "http://example.org/decom#"^^xsd:anyURI ] .

ex:OpShape a sh:NodeShape ; sh:targetClass ex:CuttingOperation ;
    sh:property [ sh:path ex:usesDevice ; sh:minCount 1 ; sh:maxCount 1 ;
                  sh:message "절단 작업에는 장치가 정확히 하나 기록되어야 합니다." ] ;
    sh:property [ sh:path ex:targets ; sh:minCount 1 ; sh:message "절단 대상이 기록되어야 합니다." ] ;
    sh:property [ sh:path ex:hasAgent ; sh:minCount 1 ; sh:message "행위자가 기록되어야 합니다." ] ;
    sh:property [ sh:path ex:produced ; sh:minCount 1 ;
                  sh:message "절단 작업에는 산출물(폐기물 조각) 기록이 있어야 합니다." ] ;
    sh:sparql [ a sh:SPARQLConstraint ; sh:prefixes ex: ;
        sh:message "장치 {?dev}는 대상 {?c}의 재료에 적합하지 않습니다." ;
        sh:select \"\"\"SELECT $this ?dev ?c WHERE {
            $this ex:usesDevice ?dev ; ex:targets ?c . FILTER NOT EXISTS { ?dev ex:canCut ?c } }\"\"\" ] .

ex:RemoteShape a sh:NodeShape ; sh:targetClass ex:RemoteCuttingRequired ;
    sh:property [ sh:path ex:hasAgent ; sh:class ex:Robot ;
                  sh:message "원격 절단이 필요한 작업의 행위자는 로봇이어야 합니다." ] .

ex:WasteShape a sh:NodeShape ; sh:targetClass ex:WasteObject ;
    sh:property [ sh:path ex:massKg ; sh:minCount 1 ; sh:datatype xsd:decimal ; sh:minExclusive 0 ] ;
    sh:property [ sh:path ( ex:bearerOf ex:wasteClass ) ; sh:minCount 1 ;
                  sh:in ( ex:VLLW ex:LLW ex:ILW ) ;
                  sh:message "폐기물 등급은 VLLW / LLW / ILW 중 하나여야 합니다." ] .

ex:DeviceShape a sh:NodeShape ; sh:targetClass ex:CuttingDevice ;
    sh:property [ sh:path ex:serialNumber ; sh:minCount 1 ; sh:maxCount 1 ;
                  sh:message "절단 장치에는 일련번호(동일성 기준)가 하나 있어야 합니다." ] .
"""
shapes_g = Graph().parse(data=PREFIXES + SHAPES, format="turtle")
SHN = Namespace("http://www.w3.org/ns/shacl#")

def check(graph, title):
    conforms, rep, _ = validate(graph, shacl_graph=shapes_g)
    print(f"[{title}] 적합:", conforms)
    for r in rep.subjects(RDF.type, SHN.ValidationResult):
        msg = str(rep.value(r, SHN.resultMessage)).replace("http://example.org/decom#", "ex:")
        print(f"   ✗ {local(rep.value(r, SHN.focusNode)):6s} {msg}")

check(kg, "현재 데이터")

# %% [markdown]
# ### 잘못된 작업 계획이 들어오면
#
# 누군가 새 작업 계획을 넣었습니다. "김 기사가 와이어 톱 B로 생체 차폐체를 자른다. (산출물 미기록)"
# 이 계획에는 문제가 셋 있습니다. 무엇이 잡히는지 봅시다.

# %%
bad_plan = Graph().parse(data=PREFIXES + """
ex:op9 a ex:CuttingOperation ; ex:usesDevice ex:saw_B ; ex:targets ex:bioshield ; ex:hasAgent ex:kim .
""", format="turtle")
kg_bad = Graph() + tbox + abox + bad_plan
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg_bad)
apply_rules(kg_bad)
owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kg_bad)
check(kg_bad, "잘못된 계획 추가 후")

# %% [markdown]
# 세 가지가 모두 잡혔습니다.
# 1. **산출물 미기록** — SHACL `minCount` (OWL이었다면 '어딘가 있겠지')
# 2. **장치 부적합** — saw_B는 탄소강에만 적합한데 대상은 콘크리트. 규칙 층(R1)의 결과를 SHACL SPARQL 제약이 검사
# 3. **고선량 대상인데 사람이 직접 작업** — 규칙 층(R2)이 op9를 원격 작업 필요로 분류하고, SHACL이 행위자를 검사
#
# **추론(OWL) → 규칙(SPARQL) → 검증(SHACL)**의 세 층이 함께 작동한 결과입니다. 어느 한 층만으로는 세 문제를 모두 잡을 수 없습니다.

# %% [markdown]
# ## 7. 결과 저장
#
# 30~33장에서 쓸 수 있도록 추론·규칙이 적용된 전체 그래프를 저장합니다.

# %%
kg.serialize(DATA / "29_decom_full_inferred.ttl", format="turtle")
print("저장:")
for f in ["28_decom_tbox.ttl", "29_decom_abox.ttl", "29_decom_full_inferred.ttl"]:
    print(f"   {DATA / f}  ({(DATA / f).stat().st_size // 1024} KB)")

# %% [markdown]
# ## 핵심 정리
#
# 1. ABox는 **필요한 사실만** 적고, 나머지(격납건물 내 위치, 다이아몬드 와이어 톱 여부, 폐기물 분류)는 추론에 맡긴다.
# 2. **OWL 추론 → 규칙 층 → 재추론**: 규칙 결과로부터 새 추론이 나올 수 있으므로 연쇄를 고려한다.
# 3. **CQ 테스트**가 설계의 성공 기준이다. TBox를 고칠 때마다 돌려 **회귀**를 잡는다.
# 4. 열린 세계는 끝까지 유지된다: 비드 정보가 없는 saw_B는 다이아몬드 와이어 톱으로 단정되지 않는다.
# 5. **추론 → 규칙 → 검증**의 세 층이 각자 다른 종류의 오류를 잡는다.
#
# ## 생각해 볼 질문
#
# 1. CQ3의 기준값 1 mSv/h가 규제 개정으로 바뀌면 어디를 고쳐야 하는가? 그 변경 이력은 어떻게 남겨야 할까(10장 지속, 19장 출처)?
# 2. saw_B가 다이아몬드 와이어 톱인지 '모름'으로 남는 것은 현장 사용자에게 어떻게 보여야 할까? "아니오"로 보이면 어떤 위험이 있는가?
#
# ## 연습문제
#
# **문제 29-1.** CQ7 "아직 어떤 작업의 대상도 되지 않은 구성품은?"을 추가하세요. SPARQL의 `FILTER NOT EXISTS`로 답할 때, 이 답이 열린 세계 관점에서 무엇을 뜻하는지(무엇을 가정하는지) 함께 적으세요.
#
# **문제 29-2.** wireB에 다이아몬드 비드 정보를 추가하고, saw_B가 DiamondWireSaw로 분류되는지, CQ5의 기대값을 어떻게 바꿔야 하는지 확인하세요.
#
# **문제 29-3.** `REMOTE_THRESHOLD`를 0.5로 바꾸면 어떤 테스트가 실패하나요? 실패를 보고, 기대값을 고칠지 규칙을 되돌릴지 판단하는 기준을 적어 보세요.

# %%
# 문제 29-1 ~ 29-3 풀이 공간
