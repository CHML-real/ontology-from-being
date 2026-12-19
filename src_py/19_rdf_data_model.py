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
# # 19. RDF 데이터 모델 — 세계를 트리플로 쓰기
#
# **학습 목표**
# - RDF의 기본 단위인 **트리플(주어, 술어, 목적어)**과 그래프 개념을 이해한다.
# - **IRI, 리터럴, 빈 노드**의 차이를 Part I의 철학(이름, 값, 존재 양화)과 연결해 설명할 수 있다.
# - `rdflib`로 그래프를 만들고, 패턴으로 조회하고, 여러 형식(Turtle, N-Triples, JSON-LD)으로 직렬화한다.
# - 서로 다른 출처의 그래프를 **스키마 조정 없이 합치는** 것을 체험하고, 그 장점과 위험(빈 노드, IRI 충돌)을 안다.
# - 이름 있는 그래프(named graph)로 **출처(provenance)**를 기록한다.
#
# ---
#
# ## 들어가며
#
# Part II에서는 지식을 파이썬 튜플과 딕셔너리로 표현했습니다. 실습에는 충분했지만, 다른 시스템과 지식을 주고받으려면 **표준 형식**이 필요합니다.
# 웹에서 그 표준이 **RDF(Resource Description Framework)**입니다. 1999년 W3C 권고안으로 시작해 2014년 RDF 1.1로 정리되었습니다.
#
# RDF의 발상은 놀라울 정도로 단순합니다. **모든 지식을 "주어 – 술어 – 목적어" 세 칸짜리 문장으로 쓴다.**
# 04장에서 아리스토텔레스가 모든 판단을 "S는 P이다"로 보았고, 12장에서 프레게 이후의 논리가 그것을 관계 R(a, b)로 일반화했습니다. RDF는 바로 이 **이항 관계**를 웹 위에서 쓰는 형식입니다.
#
# ```
# <saw1>    <hasPart>    <wire1> .
#  주어        술어         목적어
# ```

# %% [markdown]
# ## 1. 세 종류의 노드
#
# 트리플의 각 자리에는 세 종류의 것이 올 수 있습니다.
#
# ### (1) IRI — 전 세계에서 유일한 이름
# `http://example.org/decom#saw1`처럼 웹 주소 형식의 이름입니다.
# - **철학적 의미**: 08장에서 "이름(상수)은 영역의 대상을 반드시 가리킨다"고 했습니다. IRI를 쓰는 순간 그 대상이 영역에 있다고 개입하는 것입니다.
# - **전역성**: IRI는 전 세계에서 하나의 대상만 가리키도록 의도됩니다. 그래서 다른 회사의 데이터에서 같은 IRI를 보면 같은 대상이라고 볼 수 있습니다. (반대로 같은 대상에 다른 IRI가 붙을 수도 있습니다. UNA가 없다는 14장의 내용 그대로입니다.)
# - **접두사(prefix)**: 매번 긴 IRI를 쓰기 번거로우므로 `ex:` = `http://example.org/decom#`처럼 줄여 씁니다. `ex:saw1`.
#
# ### (2) 리터럴 — 값
# 문자열, 숫자, 날짜 같은 **값**입니다. 목적어 자리에만 올 수 있습니다.
# - 자료형: `"35.0"^^xsd:decimal`, `"2026-12-01T09:00:00"^^xsd:dateTime`
# - 언어 태그: `"격납건물"@ko`, `"Containment building"@en`
# - **철학적 의미**: 03장의 '양'과 '질'의 값, 17장의 quality가 가지는 값. 리터럴 자체는 대상이 아니라 값이므로 리터럴에 다시 속성을 붙일 수 없습니다. 값에 정보를 붙이고 싶다면(측정 시각, 불확도) 03장 4절처럼 측정을 개체로 세워야 합니다.
#
# ### (3) 빈 노드(blank node) — 이름 없는 대상
# `_:b1`처럼 그래프 안에서만 쓰는 임시 이름입니다. "무언가가 있다"를 이름 없이 말합니다.
# - **철학적 의미**: 08장 콰인의 **존재 양화 ∃x** 그 자체입니다. "saw1에는 **어떤** 모터가 있고, 그 출력은 30kW다" = ∃x (hasPart(saw1, x) ∧ Motor(x) ∧ power(x, 30)).

# %% [markdown]
# ## 2. 실습 1: rdflib로 첫 그래프 만들기

# %%
from pathlib import Path
from rdflib import Graph, Namespace, Literal, BNode, URIRef
from rdflib.namespace import RDF, RDFS, XSD

DATA = Path("../data"); DATA.mkdir(exist_ok=True)
EX = Namespace("http://example.org/decom#")

g = Graph()
g.bind("ex", EX)            # 직렬화할 때 ex: 접두사를 쓰도록 등록

# 트리플 추가: (주어, 술어, 목적어)
g.add((EX.saw1, RDF.type, EX.WireSaw))
g.add((EX.saw1, RDFS.label, Literal("다이아몬드 와이어 톱 1호기", lang="ko")))
g.add((EX.saw1, RDFS.label, Literal("Diamond wire saw #1", lang="en")))
g.add((EX.saw1, EX.hasPart, EX.wire1))
g.add((EX.wire1, RDF.type, EX.Wire))
g.add((EX.wire1, EX.lengthMeter, Literal("35.0", datatype=XSD.decimal)))

# 빈 노드: 이름 모를 모터
motor = BNode()
g.add((EX.saw1, EX.hasPart, motor))
g.add((motor, RDF.type, EX.Motor))
g.add((motor, EX.powerKW, Literal(30, datatype=XSD.integer)))

print(f"트리플 수: {len(g)}")
for s, p, o in g:
    print("  ", s.n3(g.namespace_manager), p.n3(g.namespace_manager), o.n3(g.namespace_manager))

# %% [markdown]
# `RDF.type`은 `rdf:type`이고, 07장의 **instance-of**입니다. Turtle에서는 줄여서 `a`라고 씁니다.
# 그래프는 트리플의 **집합**이라 순서가 없습니다. 출력 순서가 실행할 때마다 다를 수 있습니다.

# %% [markdown]
# ## 3. Turtle 문법
#
# Turtle은 사람이 읽고 쓰기 좋은 RDF 형식입니다. 세 가지 줄임 규칙만 알면 대부분 읽을 수 있습니다.
#
# | 기호 | 뜻 | 예 |
# |---|---|---|
# | `.` | 트리플 끝 | `ex:saw1 a ex:WireSaw .` |
# | `;` | 같은 주어, 다른 술어 | `ex:saw1 a ex:WireSaw ; ex:hasPart ex:wire1 .` |
# | `,` | 같은 주어·술어, 다른 목적어 | `ex:wire1 ex:hasPart ex:bead1 , ex:bead2 .` |
# | `[ ... ]` | 빈 노드 | `ex:saw1 ex:hasPart [ a ex:Motor ] .` |
# | `a` | `rdf:type` | |

# %%
print(g.serialize(format="turtle"))

# %% [markdown]
# 빈 노드가 `[ a ex:Motor ; ex:powerKW 30 ]`처럼 대괄호로 안겨 표시된 것을 보세요. 이름 없이 "그런 것이 있다"를 말하는 형태입니다.
#
# 같은 그래프를 다른 형식으로도 직렬화할 수 있습니다. 형식은 달라도 **같은 트리플 집합**입니다.

# %%
print("=== N-Triples (한 줄에 트리플 하나, 접두사 없음) ===")
print(g.serialize(format="nt")[:500], "...")
print("\n=== JSON-LD (웹 개발자에게 익숙한 JSON 형식) ===")
print(g.serialize(format="json-ld", indent=2)[:600], "...")

# %% [markdown]
# - **N-Triples**: 가장 단순해서 대용량 처리·줄 단위 도구(grep, sort)에 좋습니다.
# - **JSON-LD**: 웹 API와 검색 엔진(schema.org)에서 널리 씁니다.
# - **Turtle**: 사람이 쓰고 읽기에 가장 좋습니다. 이 레포는 주로 Turtle을 씁니다.

# %% [markdown]
# ## 4. 실습 2: 파일 읽기와 패턴 조회
#
# 레포의 `data/decom_sample.ttl`에는 19~21장에서 함께 쓸 가상 해체 현장 데이터가 있습니다. 읽어서 살펴봅시다.

# %%
kg = Graph()
kg.parse(DATA / "decom_sample.ttl", format="turtle")
kg.bind("ex", EX)
print("트리플 수:", len(kg))

# 주어·술어·목적어 중 일부를 None(아무거나)으로 두면 패턴 조회가 된다
print("\n[saw1에 대한 모든 사실]")
for p, o in kg.predicate_objects(EX.saw1):
    print("  ", p.n3(kg.namespace_manager), o.n3(kg.namespace_manager))

print("\n[와이어 톱의 인스턴스]  (?, rdf:type, ex:WireSaw)")
for s in kg.subjects(RDF.type, EX.WireSaw):
    print("  ", s.n3(kg.namespace_manager), "-", kg.value(s, RDFS.label))

print("\n[saw1의 한국어 이름만]")
print("  ", [str(l) for l in kg.objects(EX.saw1, RDFS.label) if l.language == "ko"])

# %% [markdown]
# `triples((s, p, o))`, `subjects(p, o)`, `objects(s, p)`, `value(s, p)`는 rdflib의 기본 조회 함수입니다.
# 간단한 조회에는 충분하지만, "와이어 톱 중 격납건물에 있고 다이아몬드 비드가 3개 이상인 것"처럼 복잡해지면 20장의 **SPARQL**이 필요합니다.

# %% [markdown]
# ## 5. 실습 3: 그래프 합치기 — RDF의 가장 큰 장점
#
# 관계형 데이터베이스 두 개를 합치려면 테이블 구조부터 맞춰야 합니다. RDF는 **그냥 합집합**입니다.
# 같은 IRI가 접점이 되어 자연스럽게 연결됩니다.

# %%
# 출처 1: 정비팀이 관리하는 데이터 (Turtle 텍스트)
maintenance_ttl = """
@prefix ex: <http://example.org/decom#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:saw1 ex:lastMaintenance "2026-11-20"^^xsd:date ; ex:operatingHours 1240 .
ex:saw2 ex:lastMaintenance "2026-10-02"^^xsd:date ; ex:operatingHours 860 .
"""
# 출처 2: 방사선 관리팀 데이터
rad_ttl = """
@prefix ex: <http://example.org/decom#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
ex:saw1 ex:surfaceContamination "12.5"^^xsd:decimal .
ex:roomA ex:areaDoseRate "2.1"^^xsd:decimal .
"""
merged = Graph()
for src in [kg, Graph().parse(data=maintenance_ttl, format="turtle"), Graph().parse(data=rad_ttl, format="turtle")]:
    merged += src
merged.bind("ex", EX)
print(f"합친 그래프: {len(merged)} 트리플 (= {len(kg)} + 정비 4 + 방사선 2)")
print("\n[합친 뒤 saw1에 대한 정비·방사선 정보]")
for p in [EX.lastMaintenance, EX.operatingHours, EX.surfaceContamination, EX.locatedIn]:
    print(f"   {p.n3(merged.namespace_manager):24s} {merged.value(EX.saw1, p)}")

# %% [markdown]
# 세 부서의 데이터가 스키마 회의 없이 하나로 합쳐졌고, saw1에 대해 위치(현장 데이터), 정비 이력(정비팀), 오염도(방사선팀)를 한 번에 볼 수 있습니다.
#
# ### 합치기의 위험 1: 빈 노드
# 두 그래프에 각각 "saw1에는 어떤 모터가 있다"(빈 노드)가 있으면, 합친 뒤에는 **모터가 두 개**인 것처럼 보입니다. 빈 노드에는 이름이 없어서 같은 것인지 알 수 없기 때문입니다(10장 동일성 문제).

# %%
g_a = Graph().parse(data='@prefix ex: <http://example.org/decom#> . ex:saw1 ex:hasPart [ a ex:Motor ] .', format="turtle")
g_b = Graph().parse(data='@prefix ex: <http://example.org/decom#> . ex:saw1 ex:hasPart [ a ex:Motor ] .', format="turtle")
both = g_a + g_b
motors = [o for o in both.objects(EX.saw1, EX.hasPart) if (o, RDF.type, EX.Motor) in both]
print("합친 뒤 saw1의 모터 수:", len(motors), "← 같은 모터일 수도, 다른 모터일 수도 있다")

# %% [markdown]
# 그래서 공유될 데이터에서는 중요한 대상에 **IRI를 부여**하는 것이 좋습니다(모터에 일련번호 기반 IRI).
#
# ### 합치기의 위험 2: IRI 충돌
# 반대로 두 회사가 `http://example.org/decom#saw1`을 **서로 다른 톱**에 쓰면, 합치는 순간 두 톱이 하나로 섞입니다.
# 이것을 막는 웹의 관례가 **자기가 소유한 도메인 아래에서만 IRI를 만드는 것**입니다(`https://my-company.example/id/equipment/DWS-2021-0007` 같은 식).
# `example.org`는 예시 전용 도메인이라 이 레포에서만 씁니다.

# %% [markdown]
# ## 6. 실습 4: 이름 있는 그래프로 출처 기록하기
#
# 합친 뒤에는 "이 사실은 누가 말했나?"를 알기 어려워집니다. RDF 1.1의 **데이터셋(Dataset)**은 트리플을 **이름 있는 그래프**에 나눠 담아 출처를 보존합니다.
# 트리플이 네 번째 칸(그래프 이름)을 갖는 셈이라 **쿼드(quad)**라고 부릅니다.

# %%
from rdflib import Dataset

ds = Dataset()
ds.bind("ex", EX)
g_maint = ds.graph(URIRef("http://example.org/graph/maintenance"))
g_rad   = ds.graph(URIRef("http://example.org/graph/radiation"))
g_maint.parse(data=maintenance_ttl, format="turtle")
g_rad.parse(data=rad_ttl, format="turtle")
# 서로 다른 출처가 같은 사실에 대해 다른 값을 말하는 경우
g_rad.add((EX.saw1, EX.operatingHours, Literal(1300)))

print("saw1의 운전 시간을 누가 뭐라고 말하나?")
for s, p, o, ctx in ds.quads((EX.saw1, EX.operatingHours, None, None)):
    print(f"   {o}  ← 출처: {ctx}")

# %% [markdown]
# 정비팀은 1240시간, 방사선팀은 1300시간이라고 말합니다. 이름 있는 그래프가 없었다면 saw1에 운전 시간이 두 개 있다는 것만 알고 어느 쪽을 믿을지 판단할 근거가 없었을 것입니다.
# 32장에서 LLM이 추출한 주장을 검증할 때도, "이 주장은 어느 문서에서 나왔나"를 이런 방식으로 기록합니다.

# %% [markdown]
# ## 7. n항 관계 다시 보기
#
# 11장에서 "김 기사가 톱으로 벽을 어제 격납건물에서 잘랐다"(5항 관계)를 사건 노드로 표현했습니다.
# RDF는 이항 관계만 허용하므로 이 방식이 **필수**입니다. `data/decom_sample.ttl`의 `ex:op1`이 바로 그 사건 노드입니다.

# %%
print("[사건 op1 — 데이비슨식 표현]")
for p, o in sorted(kg.predicate_objects(EX.op1)):
    print(f"   {p.n3(kg.namespace_manager):16s} {o.n3(kg.namespace_manager)}")

# %% [markdown]
# 사건을 노드로 세웠기 때문에 "작업 허가 번호", "작업 후 선량" 같은 정보를 나중에 얼마든지 더 붙일 수 있습니다.
# 이것이 RDF로 모델링할 때의 기본 패턴 중 하나이며, 27장 설계 패턴에서 'n항 관계 패턴'으로 다시 정리합니다.

# %%
# 마지막으로, 합친 그래프를 파일로 저장해 둔다
merged.serialize(DATA / "19_merged.ttl", format="turtle")
print("저장:", DATA / "19_merged.ttl")

# %% [markdown]
# ## 핵심 정리
#
# 1. RDF = **(주어, 술어, 목적어) 트리플의 집합**. 아리스토텔레스의 판단, 프레게의 관계를 웹 위에서 쓰는 형식.
# 2. **IRI**(전역 이름, 존재 개입), **리터럴**(값, 자료형·언어 태그), **빈 노드**(이름 없는 대상, ∃x).
# 3. Turtle의 줄임: `;`(같은 주어), `,`(같은 주어·술어), `[ ]`(빈 노드), `a`(rdf:type). 형식이 달라도 같은 트리플 집합이다.
# 4. RDF 그래프는 **합집합으로 합쳐진다.** 같은 IRI가 접점. 단, 빈 노드는 동일성이 불명확하고 IRI 충돌은 위험하다.
# 5. **이름 있는 그래프(쿼드)**로 출처를 기록한다.
# 6. n항 관계는 **사건(관계) 노드**를 세워 표현한다.
#
# ## 생각해 볼 질문
#
# 1. 사내 장비 데이터를 RDF로 공개한다면 IRI 체계를 어떻게 설계하겠는가? (예: 일련번호 기반 / 자산 번호 기반 / 무작위 UUID) 10장의 동일성 기준과 어떻게 연결되는가?
# 2. 리터럴 `"500"^^xsd:decimal`에 단위(kg)는 어디에 적어야 할까? 술어 이름(massKg)에? 별도 트리플에? 측정 개체에?
#
# ## 연습문제
#
# **문제 19-1.** `kg`에서 다이아몬드 비드를 가진 와이어를 찾고, 그 와이어를 가진 톱과 비드 수를 출력하세요(SPARQL 없이 `subjects`, `objects`만 사용).
#
# **문제 19-2.** 6절의 데이터셋에 "현장 로그" 그래프를 추가해 saw1의 운전 시간을 1250으로 기록하고, 세 출처의 값을 평균 내는 코드를 작성하세요. 평균을 내는 것이 항상 옳은지도 생각해 보세요.
#
# **문제 19-3.** 빈 노드 모터 문제를 해결하도록, 모터에 `ex:motor_SN-4411` 같은 IRI를 부여해 두 그래프를 다시 만들고 합친 뒤 모터 수를 세어 보세요.

# %%
# 문제 19-1 ~ 19-3 풀이 공간
