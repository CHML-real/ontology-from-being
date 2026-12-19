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
# # 30. 지식그래프 분석 — 보고, 재고, 설명하기
#
# **학습 목표**
# - RDF 그래프를 일반 그래프 라이브러리(networkx)로 옮겨 **시각화**하고, 명시된 사실과 추론된 사실을 구분해 보여 준다.
# - **중심성**으로 그래프의 핵심 개체를 찾고, 그 의미를 영역 언어로 해석한다.
# - 두 개체 사이의 **경로**로 추론 결과를 사람이 확인할 수 있는 '설명'으로 바꾼다.
# - **영향 분석**(이 장치가 고장 나면 무엇이 영향을 받는가)을 그래프 탐색으로 수행한다.
# - 온톨로지(의미가 있는 그래프)와 단순 그래프 분석의 차이를 이해한다.
#
# ---
#
# ## 들어가며
#
# 29장까지 만든 것은 **지식그래프(knowledge graph)**입니다. 개체가 노드, 관계가 간선이고, 그 의미는 온톨로지(TBox)가 정합니다.
# '지식그래프'라는 말은 2012년 구글이 검색에 도입하며 널리 퍼졌지만, 본질은 이 레포에서 만든 것과 같습니다. **스키마(온톨로지) + 데이터(사실) + 추론**.
#
# 이 장에서는 지식그래프를 '그래프'로서 분석합니다. 그림으로 보고, 중요한 노드를 찾고, 경로를 따라 설명합니다.

# %%
from pathlib import Path
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL
import networkx as nx
import matplotlib.pyplot as plt

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
full_path, abox_path, tbox_path = DATA / "29_decom_full_inferred.ttl", DATA / "29_decom_abox.ttl", DATA / "28_decom_tbox.ttl"
assert full_path.exists(), "먼저 28, 29장 노트북을 실행하세요."

kg = Graph().parse(full_path)
asserted = Graph().parse(abox_path) + Graph().parse(tbox_path)
local = lambda x: str(x).split("#")[-1]
print(f"추론된 전체 그래프 {len(kg)} 트리플 / 명시된 사실 {len(asserted)} 트리플")

# %% [markdown]
# ## 1. RDF에서 networkx로
#
# RDF 그래프에는 스키마 트리플(클래스 정의, 공리)과 자잘한 추론 결과(모든 것은 owl:Thing이다 등)가 섞여 있습니다.
# 분석에는 **개체 사이의 의미 있는 관계**만 골라서 씁니다. 어떤 관계를 고를지가 곧 분석의 관점입니다.

# %%
RELATIONS = {
    EX.partOf: "partOf", EX.locatedIn: "locatedIn", EX.madeOf: "madeOf", EX.usesDevice: "usesDevice",
    EX.targets: "targets", EX.produced: "produced", EX.hasAgent: "hasAgent", EX.canCut: "canCut",
    EX.suitableFor: "suitableFor", EX.hasPart: "hasPart", EX.bearerOf: "bearerOf",
}
INDIVIDUALS = {s for s in kg.subjects(RDF.type, None)
               if isinstance(s, URIRef) and str(s).startswith(str(EX))
               and (s, RDF.type, OWL.Class) not in kg and (s, RDF.type, OWL.ObjectProperty) not in kg
               and (s, RDF.type, OWL.DatatypeProperty) not in kg}

def to_networkx(graph, relations, nodes):
    G = nx.MultiDiGraph()
    for s, p, o in graph:
        if p in relations and s in nodes and o in nodes and s != o:
            G.add_edge(local(s), local(o), rel=relations[p], inferred=(s, p, o) not in asserted)
    return G

G = to_networkx(kg, RELATIONS, INDIVIDUALS)
n_inf = sum(1 for *_, d in G.edges(data=True) if d["inferred"])
print(f"노드 {G.number_of_nodes()}개, 간선 {G.number_of_edges()}개 (그중 추론된 간선 {n_inf}개)")

# %% [markdown]
# ## 2. 시각화: 명시된 것과 추론된 것
#
# 개체 유형별로 색을 칠하고, 추론된 간선은 붉은 점선으로 그립니다. 역관계(hasPart)는 partOf와 중복이라 그림에서 뺍니다.

# %%
def kind_color(n):
    types = {local(t) for t in kg.objects(EX[n], RDF.type)}
    if "Component" in types: return "#e8a87c"
    if "CuttingDevice" in types: return "#85c1e9"
    if "CuttingOperation" in types: return "#a3d9a5"
    if "Material" in types: return "#d7bde2"
    if "WastePiece" in types: return "#f7dc6f"
    if types & {"Person", "Robot"}: return "#f5b7b1"
    return "#e5e7e9"

SHOW = {"rv1", "sg1", "pipe7", "bioshield", "containment", "room_RV", "room_SG", "aux_bldg",
        "saw_A", "saw_B", "torch1", "op1", "op2", "op3", "ss_mat", "steel_mat", "concrete_mat",
        "kim", "robot1", "wp1", "wp4"}
V = nx.MultiDiGraph()
for u, v, d in G.edges(data=True):
    if u in SHOW and v in SHOW and d["rel"] not in ("hasPart",):
        V.add_edge(u, v, **d)

plt.figure(figsize=(14, 10))
pos = nx.kamada_kawai_layout(nx.Graph(V))
nx.draw_networkx_nodes(V, pos, node_color=[kind_color(n) for n in V.nodes], node_size=1500)
nx.draw_networkx_labels(V, pos, font_size=8)
solid = [(u, v) for u, v, d in V.edges(data=True) if not d["inferred"]]
dashed = [(u, v) for u, v, d in V.edges(data=True) if d["inferred"]]
nx.draw_networkx_edges(V, pos, edgelist=solid, arrows=True, arrowsize=12, node_size=1500, alpha=0.7)
nx.draw_networkx_edges(V, pos, edgelist=dashed, arrows=True, arrowsize=9, node_size=1500, style="dashed",
                       edge_color="#c0392b", alpha=0.45, connectionstyle="arc3,rad=0.12")
nx.draw_networkx_edge_labels(V, pos, edge_labels={(u, v): d["rel"] for u, v, d in V.edges(data=True) if not d["inferred"]},
                             font_size=6)
plt.title("Decommissioning KG (solid: asserted, red dashed: inferred)\n"
          "orange=component, blue=device, green=operation, purple=material, yellow=waste, pink=agent")
plt.axis("off"); plt.show()
print(f"그림 속 명시 간선 {len(solid)}개, 추론 간선 {len(dashed)}개")

# %% [markdown]
# 붉은 점선은 사람이 적지 않았지만 추론기와 규칙이 만들어 낸 관계입니다(위치 사슬, 자를 수 있음 등).
# **추론된 것을 구분해 보여 주는 것**은 중요합니다. 사용자는 "이건 누가 입력했지?"를 궁금해하고, 추론된 사실은 근거(공리)를 따라가 확인할 수 있어야 하기 때문입니다.

# %% [markdown]
# ## 3. 중심성: 그래프의 핵심 개체
#
# 그래프 이론의 중심성 지표는 "어떤 노드가 중요한가"를 여러 관점에서 수치로 보여 줍니다.
# - **연결 중심성(degree)**: 연결이 많은 노드
# - **매개 중심성(betweenness)**: 다른 노드들 사이의 최단 경로에 자주 끼는 노드 = '다리' 역할
#
# 단, 숫자 자체는 의미가 없습니다. **영역 언어로 해석**해야 합니다.

# %%
UG = nx.Graph()
for u, v, d in G.edges(data=True):
    if d["rel"] != "hasPart":
        UG.add_edge(u, v)
deg = nx.degree_centrality(UG)
btw = nx.betweenness_centrality(UG)
print(f"{'개체':14s} {'연결 중심성':>10s} {'매개 중심성':>10s}")
for n in sorted(UG.nodes, key=lambda x: -btw[x])[:8]:
    print(f"{n:14s} {deg[n]:10.3f} {btw[n]:10.3f}")

# %% [markdown]
# **해석.**
# - **saw_A**의 매개 중심성이 압도적으로 높습니다. 여러 작업(op1, op3)과 여러 구성품·재료를 잇는 '다리'입니다. saw_A가 고장 나거나 saw_A의 정보가 틀리면 그래프의 많은 부분이 영향을 받습니다(5절에서 확인).
# - 작업 노드(op1~op3)도 높습니다. 사건 노드가 장치·대상·행위자·산출물을 한데 묶는 허브이기 때문입니다(11장 사건 의미론의 구조적 효과).
# - **sg1**이 구성품 중 가장 높은 것은, 세 장치 모두가 자를 수 있다는 추론(canCut) 간선을 많이 받았기 때문입니다.
# - 즉 매개 중심성이 높은 개체는 **데이터 품질 관리와 위험 관리의 우선순위**가 됩니다.
#
# 다만 이 숫자는 우리가 고른 관계(1절의 RELATIONS)에 따라 완전히 달라집니다. 관계 선택이 곧 분석 관점이라는 점을 잊지 마세요.

# %% [markdown]
# ## 4. 경로로 설명하기
#
# "왜 saw_A는 rv1을 자를 수 있는가?"에 대한 답은 그래프 위의 **경로**입니다.
# 추론된 간선(canCut)을 **명시된 사실의 경로**로 풀어 보여 주면, 15장에서 본 '근거 추적'을 지식그래프 수준에서 하는 셈입니다.

# %%
AG = nx.Graph()      # 명시된 사실만으로 이루어진 무방향 그래프
for s, p, o in asserted:
    if p in RELATIONS and isinstance(o, URIRef) and str(s).startswith(str(EX)) and str(o).startswith(str(EX)):
        AG.add_edge(local(s), local(o), rel=RELATIONS[p], s=local(s), o=local(o))

def explain(a, b, max_len=4):
    """명시된 사실만으로 a와 b를 잇는 짧은 경로들을 사람이 읽을 문장으로."""
    paths = list(nx.all_simple_paths(AG, a, b, cutoff=max_len))
    if not paths:
        return [f"{a}와 {b}를 잇는 명시된 사실의 경로가 없습니다 (모순이 아니라 '근거 없음')."]
    out = []
    for path in sorted(paths, key=len)[:3]:
        steps = []
        for x, y in zip(path, path[1:]):
            d = AG[x][y]
            steps.append(f"{d['s']} --{d['rel']}--> {d['o']}")
        out.append(" ; ".join(steps))
    return out

print("[왜 saw_A는 rv1을 자를 수 있나?]")
for e in explain("saw_A", "rv1"): print("  ", e)
print("\n[왜 rv1은 격납건물 안에 있나?]")
for e in explain("rv1", "containment"): print("  ", e)
print("\n[wp4는 어디서 나왔나?]")
for e in explain("wp4", "rv1"): print("  ", e)

# %% [markdown]
# 첫 질문의 경로 중 "saw_A --suitableFor--> ss_mat ; rv1 --madeOf--> ss_mat"가 규칙 R1의 근거입니다.
# 경로가 여러 개 나오면(예: 작업 op3을 거치는 경로) 그것은 **또 다른 근거**입니다. "실제로 op3에서 saw_A가 rv1을 잘랐으니 자를 수 있다"는 경험적 근거인 셈입니다.
#
# 반면 세 번째 경로(saw_A → 콘크리트 → 차폐체 → 같은 원자로실 → rv1)는 **근거가 아닙니다.** 같은 방에 있다는 것은 자를 수 있는 이유와 무관합니다.
# 그래프 경로는 의미를 모르기 때문에 이런 우연한 연결도 찾아냅니다. 그래서 실무에서는 **경로 길이를 제한**하거나, **허용하는 관계 조합**(예: suitableFor+madeOf, usesDevice+targets)만 근거로 인정합니다(연습문제 30-3).
#
# 이렇게 경로 설명은 **LLM의 답변과 지식그래프의 답변의 결정적 차이**를 보여 줍니다. 지식그래프는 "왜?"에 대해 확인 가능한 근거를 댈 수 있습니다(32장).

# %% [markdown]
# ## 5. 영향 분석
#
# "saw_A가 고장 나면 무엇이 영향을 받는가?"
# 그래프에서 saw_A로부터 **특정 관계를 따라** 도달할 수 있는 개체를 찾으면 됩니다. 여기서도 어떤 관계를 따라갈지가 핵심입니다.

# %%
def impact_of_device(dev):
    ops = [local(o) for o in kg.subjects(EX.usesDevice, EX[dev])]
    comps = sorted({local(c) for op in ops for c in kg.objects(EX[op], EX.targets)})
    alternatives = {}
    for c in comps:
        alts = sorted(local(d) for d in kg.subjects(EX.canCut, EX[c]) if local(d) != dev)
        alternatives[c] = alts
    return ops, comps, alternatives

ops, comps, alts = impact_of_device("saw_A")
print("saw_A 고장 시")
print("   영향받는 작업:", ops)
print("   영향받는 구성품:", comps)
for c, a in alts.items():
    flag = "  ← 대체 장치 없음!" if not a else ""
    print(f"   {c}의 대체 가능 장치: {a}{flag}")

# %% [markdown]
# **생체 차폐체(bioshield)**는 콘크리트라서 saw_A 외에 자를 수 있는 장치가 없습니다. 장비 계획에서 가장 먼저 확인해야 할 위험입니다.
# 이 분석은 추론된 `canCut`(규칙 R1) 위에서만 가능합니다. 단순 데이터베이스였다면 재료 적합성 조인을 매번 손으로 짜야 했을 것입니다.

# %% [markdown]
# ## 6. 자아 그래프: 한 개체 주변 보기
#
# 특정 개체의 **이웃**만 잘라 보면, 그 개체에 대한 '모든 것'을 한눈에 볼 수 있습니다. 33장의 GraphRAG가 LLM에게 줄 맥락을 고르는 방식이 이것입니다.

# %%
ego = nx.ego_graph(UG, "rv1", radius=2)
print(f"rv1의 2-홉 이웃: {ego.number_of_nodes()}개 노드")
plt.figure(figsize=(8, 6))
pos = nx.spring_layout(ego, seed=2)
nx.draw(ego, pos, with_labels=True, node_color=[kind_color(n) for n in ego.nodes], node_size=1300, font_size=8)
plt.title("Ego graph of rv1 (radius 2)")
plt.show()

# %% [markdown]
# ## 7. 그래프 분석과 온톨로지의 차이
#
# networkx는 노드와 간선만 압니다. "partOf는 추이적이다", "WireSaw와 PlasmaTorch는 서로소다" 같은 **의미는 모릅니다.**
# 그래서 이 장의 분석은 모두 **추론을 먼저 마친 그래프** 위에서 했습니다.
#
# | | 그래프 분석 (networkx) | 온톨로지 추론 (OWL) |
# |---|---|---|
# | 아는 것 | 연결 구조 | 관계의 의미, 클래스, 공리 |
# | 강점 | 중심성, 경로, 군집, 시각화 | 분류, 모순 탐지, 새 사실 |
# | 약점 | 의미 없는 연결도 똑같이 셈 | 대규모 구조 분석에는 부적합 |
#
# 두 가지를 순서대로 쓰는 것이 일반적입니다. **추론으로 그래프를 완성하고, 그래프 알고리즘으로 분석한다.**

# %% [markdown]
# ## 핵심 정리
#
# 1. 지식그래프 = **스키마(온톨로지) + 데이터 + 추론**. 분석 전에 **어떤 관계를 볼지** 고르는 것이 관점이다.
# 2. 시각화에서는 **명시된 사실과 추론된 사실을 구분**해 보여 준다.
# 3. 중심성 같은 수치는 **영역 언어로 해석**해야 의미가 있다(매개 중심성 = 품질 관리 우선순위).
# 4. **경로 설명**으로 추론 결과의 근거를 보여 줄 수 있다. 이것이 LLM 답변과의 결정적 차이다.
# 5. **영향 분석**은 추론된 관계 위에서 할 때 강력하다(대체 장치 없는 구성품 발견).
# 6. 그래프 알고리즘은 의미를 모른다 → **추론으로 완성한 뒤 분석**한다.
#
# ## 생각해 볼 질문
#
# 1. 중심성이 높은 개체가 데이터 입력 실수 때문에 생긴 것이라면(잘못된 연결) 어떻게 구별할 수 있을까?
# 2. 경로 설명이 여러 개일 때, 사용자에게 어떤 순서로 보여 주는 것이 좋을까? (짧은 경로? 명시된 사실이 많은 경로? 규칙 기반 경로?)
#
# ## 연습문제
#
# **문제 30-1.** `impact_of_device`를 확장해, 장치 고장 시 **대체 장치로 다시 계획할 수 있는 작업**과 **계획이 불가능한 작업**을 나눠 출력하세요.
#
# **문제 30-2.** RELATIONS에서 `canCut`과 `suitableFor`를 빼고 중심성을 다시 계산하세요. 순위가 어떻게 바뀌며, 그것은 무엇을 뜻하나요?
#
# **문제 30-3.** `explain`이 돌려주는 경로마다 '규칙 근거'(suitableFor+madeOf), '경험 근거'(usesDevice+targets) 같은 라벨을 붙이는 함수를 만드세요.

# %%
# 문제 30-1 ~ 30-3 풀이 공간
