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
# # 20. SPARQL 기초 — 그래프에 패턴으로 묻기
#
# **학습 목표**
# - SPARQL 질의의 기본 구조(PREFIX, SELECT, WHERE)와 **그래프 패턴 매칭**의 원리를 이해한다.
# - 변수가 08장 콰인의 '변항'과 같은 역할을 한다는 것을 알고, 질의 결과를 "패턴을 참으로 만드는 변항의 값들"로 읽는다.
# - FILTER, OPTIONAL, UNION, ORDER BY, LIMIT, DISTINCT, ASK를 쓸 수 있다.
# - SPARQL의 부정(FILTER NOT EXISTS, MINUS)이 **닫힌 세계** 방식이라는 것을 14장의 OWA와 비교해 이해한다.
#
# ---
#
# ## 들어가며
#
# 19장에서는 `subjects()`, `objects()` 같은 함수로 그래프를 조회했습니다. 조건이 두세 개만 겹쳐도 코드가 복잡해집니다.
# SQL이 관계형 데이터베이스의 질의 언어이듯, **SPARQL**은 RDF 그래프의 질의 언어입니다(2008년 W3C 권고, 2013년 SPARQL 1.1).
#
# SPARQL의 핵심 발상은 **"찾고 싶은 모양의 그래프를 그려라"**입니다. 변수가 들어간 트리플 패턴을 적으면, 그 패턴에 들어맞는 모든 방법을 찾아 줍니다.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal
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

def q(query, graph=kg, show=True):
    """질의를 실행하고 결과를 표로 출력한다."""
    res = graph.query(PREFIX + query)
    if res.type == "ASK":
        print("ASK →", res.askAnswer); return res.askAnswer
    rows = list(res)
    if show:
        names = [str(v) for v in res.vars]
        fmt = lambda x: "" if x is None else (str(x) if isinstance(x, Literal) else x.n3(graph.namespace_manager))
        widths = [max(len(n), *(len(fmt(r[i])) for r in rows)) if rows else len(n) for i, n in enumerate(names)]
        print(" | ".join(n.ljust(w) for n, w in zip(names, widths)))
        print("-+-".join("-" * w for w in widths))
        for r in rows:
            print(" | ".join(fmt(x).ljust(w) for x, w in zip(r, widths)))
        print(f"({len(rows)}행)\n")
    return rows

# %% [markdown]
# ## 1. 기본 구조와 그래프 패턴
#
# ```sparql
# PREFIX ex: <http://example.org/decom#>       # 접두사 선언
# SELECT ?saw ?label                            # 돌려받을 변수
# WHERE {                                       # 그래프 패턴
#   ?saw a ex:WireSaw .                         #   트리플 패턴 1
#   ?saw rdfs:label ?label .                    #   트리플 패턴 2
# }
# ```
#
# - `?saw`, `?label`은 **변수**입니다. 08장의 변항처럼, 패턴이 참이 되도록 그래프의 노드를 값으로 가집니다.
# - WHERE 안의 트리플 패턴들은 **모두 동시에** 만족되어야 합니다(연언, ∧). 같은 변수는 같은 값을 가져야 합니다.
# - 결과의 각 행은 패턴을 만족시키는 **변수 값의 조합 하나**입니다.
#
# 논리로 쓰면 이 질의는 "{(s, l) | WireSaw(s) ∧ label(s, l)}"을 구하는 것입니다.

# %%
q("""
SELECT ?saw ?label WHERE {
  ?saw a ex:WireSaw ;
       rdfs:label ?label .
}""")

# %% [markdown]
# 톱 두 대인데 행이 세 개입니다. saw1에 이름이 두 개(한국어, 영어)라서 **saw1의 조합이 두 가지**이기 때문입니다.
# 패턴 매칭은 "대상을 찾는" 것이 아니라 "**변수 값의 조합**을 찾는" 것입니다. 이 점을 기억하면 결과 행 수가 예상과 다를 때 원인을 쉽게 찾을 수 있습니다.

# %% [markdown]
# ## 2. 여러 패턴 연결하기 (조인)
#
# 같은 변수가 여러 트리플에 나오면 그래프 위의 **경로**가 됩니다. "톱 → 와이어 → 비드"를 따라가 봅시다.

# %%
q("""
SELECT ?saw ?wire ?bead WHERE {
  ?saw  a ex:WireSaw ; ex:hasPart ?wire .
  ?wire a ex:Wire ;    ex:hasPart ?bead .
  ?bead a ex:DiamondBead .
}
ORDER BY ?saw ?bead""")

# %% [markdown]
# 그림으로 그리면 이 질의는 `?saw —hasPart→ ?wire —hasPart→ ?bead` 모양의 그래프 조각이고, SPARQL은 데이터 그래프에서 이 모양이 나타나는 모든 곳을 찾았습니다.
# 이것이 **그래프 패턴 매칭**입니다. SQL에서는 테이블 조인을 여러 번 적어야 하는 질의가, SPARQL에서는 경로를 그리듯 적힙니다.

# %% [markdown]
# ## 3. FILTER — 조건 걸기
#
# 트리플 패턴은 "이런 관계가 있다"만 말합니다. 값의 크기 비교, 문자열 검색, 언어 선택 같은 조건은 FILTER로 겁니다.

# %%
print("[선량률이 1 mSv/h를 넘는 구성품]")
q("""
SELECT ?comp ?label ?dose WHERE {
  ?comp ex:doseRate ?dose ; rdfs:label ?label .
  FILTER (?dose > 1.0)
}""")

print("[한국어 이름에 '톱'이 들어간 것]")
q("""
SELECT ?x ?label WHERE {
  ?x rdfs:label ?label .
  FILTER (lang(?label) = "ko" && CONTAINS(?label, "톱"))
}""")

print("[12월 3일 이후 시작한 작업]")
q("""
SELECT ?op ?t WHERE {
  ?op a ex:CuttingOperation ; ex:startedAt ?t .
  FILTER (?t >= "2026-12-03T00:00:00"^^xsd:dateTime)
}
ORDER BY ?t""")

# %% [markdown]
# 자주 쓰는 FILTER 함수:
# - 비교: `=`, `!=`, `<`, `>`, `<=`, `>=` (숫자, 날짜는 자료형에 맞게 비교됨)
# - 논리: `&&`, `||`, `!`
# - 문자열: `CONTAINS`, `STRSTARTS`, `REGEX(?x, "패턴", "i")`, `STR`, `LCASE`
# - RDF 전용: `lang(?x)`, `datatype(?x)`, `isIRI(?x)`, `isLiteral(?x)`, `BOUND(?x)`

# %% [markdown]
# ## 4. OPTIONAL — 있으면 가져오고, 없어도 괜찮게
#
# 모든 장비에 위치를 붙이되, 점검 기한은 **있는 장비만** 보여 주고 싶다고 합시다.
# 점검 기한 패턴을 그냥 넣으면 점검 기한이 없는 장비(torch1, robot1)는 결과에서 **사라집니다.** OPTIONAL로 감싸면 남습니다.

# %%
print("[OPTIONAL 없이]")
q("""
SELECT ?dev ?room ?until WHERE {
  ?dev ex:locatedIn ?room .
  ?dev ex:inspectionValidUntil ?until .
}""")

print("[OPTIONAL 사용]")
q("""
SELECT ?dev ?room ?until WHERE {
  ?dev ex:locatedIn ?room .
  OPTIONAL { ?dev ex:inspectionValidUntil ?until }
  FILTER (?dev != ex:pipe7 && ?dev != ex:wall3 && ?dev != ex:rvInsul)
}""")

# %% [markdown]
# OPTIONAL은 SQL의 LEFT OUTER JOIN에 해당합니다. 값이 없으면 변수가 **묶이지 않은(unbound)** 채로 남고, 표에서는 빈칸으로 보입니다.
#
# **철학적 주의.** 빈칸은 "점검 기한이 없다"가 아니라 "**이 그래프에 적혀 있지 않다**"입니다. torch1에 점검 기한이 실제로 없는지, 기록이 누락되었는지는 알 수 없습니다.
# 14장의 OWA와 CWA 구분을 기억하세요. 결과를 사람에게 보여 줄 때 "없음"과 "미기록"을 구분해 표시하는 것이 좋습니다.

# %% [markdown]
# ## 5. UNION — 이것이거나 저것
#
# 와이어 톱이든 플라즈마 토치든 **절단 장비**를 모두 찾고 싶은데, 데이터에 `CuttingDevice`라는 상위 클래스가 적혀 있지 않습니다.
# (22장에서 RDFS 추론으로 이 문제를 근본적으로 해결합니다. 여기서는 UNION으로 손수 처리합니다.)

# %%
q("""
SELECT ?dev ?type WHERE {
  { ?dev a ex:WireSaw . BIND(ex:WireSaw AS ?type) }
  UNION
  { ?dev a ex:PlasmaTorch . BIND(ex:PlasmaTorch AS ?type) }
}""")

# %% [markdown]
# UNION은 13장의 ⊔(합집합)에 해당합니다. 그런데 새 절단 장비 종류(워터젯)가 추가될 때마다 질의를 고쳐야 합니다.
# 이것이 "**지식을 질의에 넣지 말고, 어휘(온톨로지)에 넣어라**"는 원칙의 동기입니다. 22장에서 `WireSaw rdfs:subClassOf CuttingDevice`를 선언하고 나면 질의는 `?dev a ex:CuttingDevice` 한 줄이 됩니다.

# %% [markdown]
# ## 6. 정렬, 중복 제거, 개수 제한, ASK

# %%
print("[작업자 목록 — 중복 제거, 이름순]")
q("""
SELECT DISTINCT ?person ?name WHERE {
  ?op ex:hasAgent ?person . ?person rdfs:label ?name .
}
ORDER BY ?name""")

print("[절단 면적이 가장 큰 작업 2개]")
q("""
SELECT ?op ?area WHERE { ?op ex:cutAreaM2 ?area . }
ORDER BY DESC(?area)
LIMIT 2""")

print("[ASK: 플라즈마 토치로 벽을 자른 적이 있는가?]")
q("""
ASK { ?op ex:usesTool ?t . ?t a ex:PlasmaTorch . ?op ex:targets ?w . ?w a ex:ConcreteWall . }""")

# %% [markdown]
# ASK는 결과 행 대신 **예/아니오**만 돌려줍니다. "이런 패턴이 하나라도 있는가?" = 08장의 **∃**입니다.
# 여기서 "아니오"는 "그런 기록이 이 그래프에 없다"는 뜻입니다(다시 한 번, 닫힌 세계 방식의 답).

# %% [markdown]
# ## 7. 부정: FILTER NOT EXISTS와 MINUS
#
# "아직 한 번도 절단 작업에 쓰이지 않은 장비"를 찾아봅시다.

# %%
print("[FILTER NOT EXISTS]")
q("""
SELECT ?dev WHERE {
  ?dev ex:locatedIn ?room .
  { ?dev a ex:WireSaw } UNION { ?dev a ex:PlasmaTorch } UNION { ?dev a ex:CuttingRobot }
  FILTER NOT EXISTS { ?op ex:usesTool ?dev }
}""")

print("[MINUS — 같은 결과]")
q("""
SELECT ?dev WHERE {
  ?dev ex:locatedIn ?room .
  { ?dev a ex:WireSaw } UNION { ?dev a ex:PlasmaTorch } UNION { ?dev a ex:CuttingRobot }
  MINUS { ?op ex:usesTool ?dev }
}""")

# %% [markdown]
# 두 방식 모두 robot1을 돌려줍니다.
#
# **이것은 닫힌 세계의 부정입니다.** SPARQL은 "그래프에서 그런 트리플을 **찾을 수 없으면**" 부정을 참으로 칩니다(실패에 의한 부정, negation as failure).
# 14장의 OWA 추론기라면 "robot1이 작업에 쓰인 적이 없다"는 **따라 나오지 않는다(모름)**고 답했을 것입니다.
#
# | | SPARQL `FILTER NOT EXISTS` | OWL 추론 `¬∃usedIn.Operation` |
# |---|---|---|
# | 의미 | 이 데이터에서 찾을 수 없다 | 모든 모형에서 그런 것이 없다 |
# | 세계 가정 | 닫힌 세계 | 열린 세계 |
# | robot1 질문의 답 | 예 (쓰인 적 없음) | 모름 |
#
# 둘 다 쓸모가 있습니다. 재고 점검에는 SPARQL 방식이 맞고, 지식 통합에서는 OWL 방식이 안전합니다.
# 중요한 것은 **어느 쪽 질문을 하고 있는지 알고 쓰는 것**입니다.

# %% [markdown]
# ## 8. 실습: 업무 질문을 SPARQL로 옮기기
#
# 지금까지 배운 것을 합쳐 실제 업무 질문 몇 가지에 답해 봅시다.

# %%
print("Q1. 김 기사가 사용한 장비와, 그 장비가 지금 있는 곳은?")
q("""
SELECT DISTINCT ?tool ?toolName ?roomName WHERE {
  ?op ex:hasAgent ex:kim ; ex:usesTool ?tool .
  ?tool rdfs:label ?toolName . FILTER (lang(?toolName) = "ko")
  OPTIONAL { ?tool ex:locatedIn ?room . ?room rdfs:label ?roomName }
}""")

print("Q2. 작업 시작일에 이미 점검 유효기간이 지난 장비로 한 작업은?")
q("""
SELECT ?op ?tool ?until ?t WHERE {
  ?op ex:usesTool ?tool ; ex:startedAt ?t .
  ?tool ex:inspectionValidUntil ?until .
  FILTER (SUBSTR(STR(?t), 1, 10) > STR(?until))      # "2026-12-03T13:30:00" → "2026-12-03"
}""")

print("Q3. 같은 대상을 서로 다른 장비로 자른 경우는?")
q("""
SELECT ?target ?tool1 ?tool2 WHERE {
  ?op1 ex:targets ?target ; ex:usesTool ?tool1 .
  ?op2 ex:targets ?target ; ex:usesTool ?tool2 .
  FILTER (STR(?tool1) < STR(?tool2))
}""")

# %% [markdown]
# Q2는 작업 시작 시각(xsd:dateTime) 문자열의 앞 10자리(날짜)를 잘라 점검 기한(xsd:date)과 비교했습니다. 자료형이 다른 두 값을 비교할 때 흔히 쓰는 요령입니다. saw2는 점검 기한이 11월 30일인데 12월 3일에 쓰였습니다.
# Q3의 `STR(?tool1) < STR(?tool2)`는 같은 쌍이 (a, b)와 (b, a)로 두 번 나오지 않게 하는 흔한 요령입니다.
#
# Q2 같은 규칙은 매번 질의로 돌리기보다 **데이터 검증 규칙**으로 등록해 두는 편이 낫습니다. 25~26장 SHACL에서 같은 규칙을 형상(shape)으로 만듭니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. SPARQL = **그래프 패턴 매칭**. 변수가 들어간 트리플 패턴을 적으면, 패턴을 만족시키는 **변수 값의 조합**을 모두 돌려준다.
# 2. 변수는 콰인의 변항, WHERE의 패턴은 연언(∧), UNION은 선언(∨/⊔), ASK는 존재(∃).
# 3. **FILTER**로 값 조건, **OPTIONAL**로 선택적 정보(빈칸 = 미기록 ≠ 없음), **ORDER BY/LIMIT/DISTINCT**로 결과 정리.
# 4. SPARQL의 부정(**FILTER NOT EXISTS, MINUS**)은 **닫힌 세계**(실패에 의한 부정)다. OWL의 부정과 다르다.
# 5. 상위 클래스를 UNION으로 손수 나열해야 하는 불편은 **어휘에 지식을 넣으면**(22장 RDFS) 사라진다.
#
# ## 생각해 볼 질문
#
# 1. OPTIONAL로 비어 나온 칸을 사용자 화면에 "없음"이라고 표시하면 어떤 오해가 생길 수 있을까? 대신 무엇이라고 표시해야 할까?
# 2. SQL로 같은 질의(Q1)를 쓰려면 어떤 테이블과 조인이 필요할까? 어느 쪽이 업무 질문의 구조를 더 잘 드러내는가?
#
# ## 연습문제
#
# **문제 20-1.** 각 작업(op)에 대해 작업자 이름, 장비 이름(한국어), 대상 이름을 한 행에 보여 주는 질의를 작성하세요.
#
# **문제 20-2.** 격납건물(containment)의 **직접** 부분인 방에 있는 모든 것을 찾는 질의를 작성하세요. (부분의 부분까지 찾는 방법은 21장의 속성 경로에서 배웁니다.)
#
# **문제 20-3.** "선량률 정보가 기록되지 않은 구성품"을 FILTER NOT EXISTS로 찾고, 이 질의의 답을 보고서에 어떻게 표현해야 OWA 관점에서 오해가 없을지 문장으로 적으세요.

# %%
# 문제 20-1 ~ 20-3 풀이 공간
