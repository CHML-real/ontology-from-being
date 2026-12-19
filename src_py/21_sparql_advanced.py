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
# # 21. SPARQL 심화 — 경로, 집계, 그래프 만들기, 갱신
#
# **학습 목표**
# - **속성 경로**(`+`, `*`, `/`, `^`, `|`)로 메레올로지(09장)와 위치 상속을 질의 시점에 계산한다.
# - **집계**(GROUP BY, COUNT, SUM, HAVING)와 **하위 질의**로 보고서용 숫자를 만든다.
# - BIND, VALUES로 질의 안에서 값을 계산하고 주입한다.
# - **CONSTRUCT**로 질의 결과를 새 그래프로 만들고, 이것이 원시적인 '규칙 기반 추론'임을 이해한다.
# - **SPARQL UPDATE**(INSERT, DELETE)로 그래프를 고치고, 이름 있는 그래프를 GRAPH 키워드로 질의한다.
#
# ---
#
# ## 들어가며
#
# 20장의 기본 질의로는 답하기 어려운 질문들이 있습니다.
# - "로봇 팔의 **부분의 부분의 …** 부분까지 모두"는? → 경로의 길이를 미리 알 수 없음
# - "장비별 누적 절단 면적은?" → 여러 행을 묶어 합산
# - "이 질의 결과를 **새 사실로 저장**하고 싶다" → 결과를 표가 아니라 그래프로
#
# 이 장에서는 이런 질문들을 다루는 SPARQL 1.1의 기능을 익힙니다.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal, URIRef, Dataset
from rdflib.namespace import RDF, RDFS

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
kg = Graph().parse(DATA / "decom_sample.ttl", format="turtle")
kg.bind("ex", EX)

PREFIX = """
PREFIX ex:   <http://example.org/decom#>
PREFIX rdf:  <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX xsd:  <http://www.w3.org/2001/XMLSchema#>
"""

def q(query, graph=kg):
    res = graph.query(PREFIX + query)
    if res.type == "ASK":
        print("ASK →", res.askAnswer); return
    if res.type == "CONSTRUCT":
        return res.graph
    rows = list(res)
    names = [str(v) for v in res.vars]
    fmt = lambda x: "" if x is None else (str(x) if isinstance(x, Literal) else x.n3(graph.namespace_manager))
    widths = [max(len(n), *(len(fmt(r[i])) for r in rows)) if rows else len(n) for i, n in enumerate(names)]
    print(" | ".join(n.ljust(w) for n, w in zip(names, widths)))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(" | ".join(fmt(x).ljust(w) for x, w in zip(r, widths)))
    print(f"({len(rows)}행)\n")

# %% [markdown]
# ## 1. 속성 경로 (property paths)
#
# 정규 표현식처럼 술어를 조합해 **경로**를 적을 수 있습니다.
#
# | 경로 | 뜻 | 예 |
# |---|---|---|
# | `p1/p2` | p1 다음 p2 (연결) | `ex:hasPart/ex:hasPart` (부분의 부분) |
# | `p+` | p를 1번 이상 반복 | `ex:hasPart+` (모든 진부분) |
# | `p*` | p를 0번 이상 반복 | `ex:partOf*` (자기 자신 포함) |
# | `p?` | p를 0번 또는 1번 | |
# | `^p` | p의 역방향 | `^ex:hasPart` = partOf |
# | `p1\|p2` | p1 또는 p2 | `rdfs:label\|ex:name` |
#
# `+`와 `*`가 09장 메레올로지의 **추이성**을 질의 시점에 계산해 줍니다.

# %%
print("[robot1의 모든 부분 — hasPart+]")
q("""
SELECT ?part ?type WHERE {
  ex:robot1 ex:hasPart+ ?part .
  OPTIONAL { ?part a ?type }
}""")

print("[bead1을 포함하는 모든 전체 — 역방향 ^hasPart+]")
q("""
SELECT ?whole WHERE { ex:bead1 ^ex:hasPart+ ?whole . }""")

# %% [markdown]
# 데이터에는 `robot1 hasPart arm1`, `arm1 hasPart saw1`, `saw1 hasPart wire1`, `wire1 hasPart bead1`처럼 **직접 부분**만 적혀 있습니다. `+`가 그 사슬을 끝까지 따라가 줍니다.
# 09장 7절의 "직접 부분(1단계 BOM) vs 전개 BOM" 구분이 `ex:hasPart`와 `ex:hasPart+`의 차이입니다.

# %%
print("[격납건물 안에 있는 모든 것 — locatedIn/partOf*]")
q("""
SELECT ?thing ?room WHERE {
  ?thing ex:locatedIn ?room .
  ?room ex:partOf* ex:containment .
}
ORDER BY ?room ?thing""")

# %% [markdown]
# 이 질의는 09장의 사슬 "locatedIn ∘ partOf → locatedIn"(방 안에 있으면 그 방이 속한 건물 안에도 있다)을 질의로 표현한 것입니다.
# `partOf*`(0번 이상)를 썼기 때문에 격납건물에 **직접** 위치한 것도 포함됩니다.
#
# 다만 이 지식은 **질의 안에** 들어 있습니다. 다른 사람이 "격납건물 안에 있는 것"을 물을 때 이 경로를 모르면 틀린 답을 얻습니다. 24장에서 이 사슬을 OWL 공리(`owl:propertyChainAxiom`)로 선언해 **어휘에 넣는** 방법을 봅니다.

# %% [markdown]
# ## 2. 집계: GROUP BY와 집계 함수
#
# SQL과 거의 같습니다. `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`, `GROUP_CONCAT`, `SAMPLE`.

# %%
print("[장비별 작업 수와 누적 절단 면적]")
q("""
SELECT ?tool (COUNT(?op) AS ?ops) (SUM(?area) AS ?totalArea) WHERE {
  ?op a ex:CuttingOperation ; ex:usesTool ?tool ; ex:cutAreaM2 ?area .
}
GROUP BY ?tool
ORDER BY DESC(?totalArea)""")

print("[대상별로 어떤 장비들이 쓰였나 — GROUP_CONCAT]")
q("""
SELECT ?target (COUNT(?op) AS ?n) (GROUP_CONCAT(DISTINCT STRAFTER(STR(?tool), "#"); separator=", ") AS ?tools) WHERE {
  ?op ex:targets ?target ; ex:usesTool ?tool .
}
GROUP BY ?target""")

print("[다이아몬드 비드를 3개 이상 가진 톱 — HAVING]")
q("""
SELECT ?saw (COUNT(?bead) AS ?beads) WHERE {
  ?saw a ex:WireSaw ; ex:hasPart+ ?bead .
  ?bead a ex:DiamondBead .
}
GROUP BY ?saw
HAVING (COUNT(?bead) >= 3)""")

# %% [markdown]
# `HAVING`은 묶은 **뒤에** 거는 조건입니다(FILTER는 묶기 전).
# 마지막 질의는 속성 경로(`hasPart+`)와 집계를 함께 써서 "톱 → 와이어 → 비드" 구조를 몰라도 비드 수를 셉니다.

# %% [markdown]
# ## 3. 하위 질의
#
# "평균보다 큰 절단 면적의 작업"처럼 집계 결과를 다시 조건으로 쓰려면 하위 질의가 필요합니다.

# %%
q("""
SELECT ?op ?area ?avg WHERE {
  ?op ex:cutAreaM2 ?area .
  { SELECT (AVG(?a) AS ?avg) WHERE { ?x ex:cutAreaM2 ?a } }
  FILTER (?area > ?avg)
}""")

# %% [markdown]
# ## 4. BIND와 VALUES
#
# - **BIND**: 계산한 값을 변수에 묶습니다.
# - **VALUES**: 질의 안에 값 목록을 직접 넣습니다(작은 표를 주입하는 것과 같음).

# %%
print("[BIND: 선량률에 따른 작업 방식 판정 — 기준값은 학습용 가정]")
q("""
SELECT ?comp ?dose ?mode WHERE {
  ?comp ex:doseRate ?dose .
  BIND (IF(?dose > 1.0, "원격 작업", "근접 작업 가능") AS ?mode)
}""")

print("[VALUES: 지정한 장비들의 작업만]")
q("""
SELECT ?tool ?op ?t WHERE {
  VALUES ?tool { ex:saw2 ex:torch1 }
  ?op ex:usesTool ?tool ; ex:startedAt ?t .
}""")

# %% [markdown]
# BIND의 판정 규칙("선량률 > 1이면 원격 작업")은 **업무 규칙**입니다. 28장 캡스톤에서는 이런 수치 규칙을 '규칙 층'으로 따로 관리합니다.
# OWL은 수치 비교 같은 규칙을 표현하기 어렵기 때문에, 실무에서는 OWL(분류) + SPARQL/SHACL(수치 규칙)을 함께 쓰는 경우가 많습니다.

# %% [markdown]
# ## 5. CONSTRUCT — 질의 결과로 새 그래프 만들기
#
# SELECT가 표를 돌려준다면, CONSTRUCT는 **트리플(그래프)**을 돌려줍니다. 질의가 새 사실을 **만드는** 것입니다.
#
# 예 1: 작업 노드를 건너뛰어 "장비가 대상을 잘랐다"를 직접 연결

# %%
derived = q("""
CONSTRUCT { ?tool ex:hasCut ?target }
WHERE     { ?op ex:usesTool ?tool ; ex:targets ?target . }""")
derived.bind("ex", EX)
print(derived.serialize(format="turtle"))

# %% [markdown]
# 예 2: 역방향 관계 만들기 (hasPart → partOf)

# %%
inverse = q("""
CONSTRUCT { ?part ex:partOf ?whole }
WHERE     { ?whole ex:hasPart ?part . }""")
print("만든 partOf 트리플 수:", len(inverse))

before = len(kg)
kg += derived
kg += inverse
print(f"원래 그래프에 합침: {before} → {len(kg)} 트리플")

# %% [markdown]
# CONSTRUCT는 **"IF 패턴 THEN 새 트리플"** 형태의 규칙입니다. 원시적인 형태의 추론이라고 할 수 있습니다.
#
# 하지만 한계가 분명합니다.
# 1. 규칙을 **질의마다 손으로** 적어야 합니다.
# 2. 규칙끼리 연쇄(규칙 A의 결과가 규칙 B의 조건)를 처리하려면 **반복 실행**해야 합니다.
# 3. 규칙이 서로 모순되는지 검사할 방법이 없습니다.
#
# 22~24장의 RDFS/OWL은 규칙을 **어휘의 의미**(예: `owl:inverseOf`)로 선언해 두고, 추론기가 연쇄와 모순 검사까지 알아서 하게 합니다.
# 15장에서 직접 만든 완비 규칙(CR1~CR6)이 바로 이 '자동 연쇄'였습니다.

# %% [markdown]
# ## 6. SPARQL UPDATE — 그래프 고치기
#
# SPARQL 1.1은 데이터 변경 언어도 포함합니다. `INSERT DATA`, `DELETE DATA`, 그리고 패턴 기반의 `DELETE/INSERT ... WHERE`.

# %%
upd = Graph().parse(DATA / "decom_sample.ttl", format="turtle"); upd.bind("ex", EX)

# 1) 새 사실 넣기
upd.update(PREFIX + """
INSERT DATA {
  ex:op5 a ex:CuttingOperation ; ex:usesTool ex:saw2 ; ex:targets ex:rvInsul ;
         ex:hasAgent ex:lee ; ex:startedAt "2026-12-10T09:00:00"^^xsd:dateTime ; ex:cutAreaM2 "0.9"^^xsd:decimal .
}""")

# 2) 패턴 기반 수정: saw2를 보조건물로 옮긴다 (기존 위치 삭제 + 새 위치 추가)
upd.update(PREFIX + """
DELETE { ex:saw2 ex:locatedIn ?old }
INSERT { ex:saw2 ex:locatedIn ex:auxBldg }
WHERE  { ex:saw2 ex:locatedIn ?old }""")

# 3) 점검 기한이 지난 장비에 표시 달기 (2026-12-01 기준)
upd.update(PREFIX + """
INSERT { ?dev ex:status "점검 필요"@ko }
WHERE  { ?dev ex:inspectionValidUntil ?d . FILTER (?d < "2026-12-01"^^xsd:date) }""")

q("""
SELECT ?dev ?room ?status WHERE {
  VALUES ?dev { ex:saw1 ex:saw2 }
  ?dev ex:locatedIn ?room .
  OPTIONAL { ?dev ex:status ?status }
}""", graph=upd)

# %% [markdown]
# 패턴 기반 UPDATE는 강력하지만, **이력을 지웁니다.** saw2가 원래 어디에 있었는지는 사라졌습니다.
# 10장의 지속 문제를 떠올리세요. 위치가 시간에 따라 바뀌는 정보라면, 덮어쓰기보다 "언제부터 언제까지 어디에"를 기록하는 모델(위치 이동 사건, 유효 기간)이 더 낫습니다.

# %% [markdown]
# ## 7. 이름 있는 그래프 질의 — GRAPH
#
# 19장에서 출처별로 그래프를 나눴습니다. SPARQL의 `GRAPH ?g { ... }`로 어느 그래프에서 나온 사실인지 함께 물을 수 있습니다.

# %%
ds = Dataset(); ds.bind("ex", EX)
ds.graph(URIRef("http://example.org/graph/maintenance")).parse(data="""
@prefix ex: <http://example.org/decom#> .
ex:saw1 ex:operatingHours 1240 . ex:saw2 ex:operatingHours 860 .""", format="turtle")
ds.graph(URIRef("http://example.org/graph/fieldlog")).parse(data="""
@prefix ex: <http://example.org/decom#> .
ex:saw1 ex:operatingHours 1300 .""", format="turtle")

for row in ds.query(PREFIX + """
SELECT ?g ?dev ?h WHERE { GRAPH ?g { ?dev ex:operatingHours ?h } }
ORDER BY ?dev ?g"""):
    print(f"  {row.dev.n3(ds.namespace_manager):8s} {row.h:>5}  ← {row.g}")

print("\n[출처마다 값이 다른 장비 찾기]")
for row in ds.query(PREFIX + """
SELECT ?dev ?h1 ?h2 WHERE {
  GRAPH ?g1 { ?dev ex:operatingHours ?h1 }
  GRAPH ?g2 { ?dev ex:operatingHours ?h2 }
  FILTER (STR(?g1) < STR(?g2) && ?h1 != ?h2)
}"""):
    print(f"  {row.dev.n3(ds.namespace_manager)}: {row.h1} vs {row.h2}")

# %% [markdown]
# 출처 간 충돌 탐지는 데이터 품질 관리의 핵심 작업이고, 32장의 LLM 주장 검증에서도 같은 방식이 쓰입니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. **속성 경로** `+`, `*`, `/`, `^`, `|`로 추이적 관계(메레올로지)와 관계 사슬을 질의 시점에 계산한다.
# 2. **GROUP BY + 집계 함수**, **HAVING**(묶은 뒤 조건), **하위 질의**로 보고서용 수치를 만든다.
# 3. **BIND**는 값 계산, **VALUES**는 값 주입. 수치 업무 규칙을 질의로 표현할 수 있다.
# 4. **CONSTRUCT**는 "IF 패턴 THEN 트리플" 규칙이다. 그러나 연쇄·모순 검사가 없다 → RDFS/OWL 추론기가 필요한 이유.
# 5. **SPARQL UPDATE**로 그래프를 고칠 수 있지만 덮어쓰기는 이력을 지운다.
# 6. **GRAPH**로 출처별 질의, 출처 간 충돌 탐지를 한다.
#
# ## 생각해 볼 질문
#
# 1. 지식을 **질의 안에** 두는 것(속성 경로, CONSTRUCT)과 **어휘 안에** 두는 것(OWL 공리)의 장단점은? 누가 유지 보수하기 쉬운가?
# 2. "점검 필요" 표시를 UPDATE로 데이터에 저장하는 것과, 매번 질의로 계산하는 것 중 어느 쪽이 나을까? 기준일이 바뀌면?
#
# ## 연습문제
#
# **문제 21-1.** 작업자별로 참여한 작업 수, 자른 대상들(GROUP_CONCAT), 누적 절단 면적을 구하는 질의를 작성하세요.
#
# **문제 21-2.** CONSTRUCT로 "같은 날 같은 방에서 일한 작업자 쌍"을 `ex:workedWith` 트리플로 만드세요. (작업의 대상이 있는 방을 작업 장소로 봅니다.)
#
# **문제 21-3.** 6절의 위치 이동을 이력이 남도록 다시 하세요: 덮어쓰지 말고 `ex:move1 a ex:Relocation ; ex:moved ex:saw2 ; ex:from ... ; ex:to ... ; ex:at ...` 사건을 INSERT하고, "saw2의 현재 위치"를 가장 최근 이동 사건으로 계산하는 질의를 작성하세요.

# %%
# 문제 21-1 ~ 21-3 풀이 공간
