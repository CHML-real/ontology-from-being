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
# # 05. 정의의 이론 — 포르피리오스의 나무와 다섯 술어
#
# **학습 목표**
# - 포르피리오스가 정리한 **다섯 술어(유, 종, 종차, 고유성, 우유성)**를 구분할 수 있다.
# - "유 + 종차" 정의 방식을 이해하고, 좋은 정의의 규칙(너무 넓지도 좁지도 않게, 순환하지 않게, 본질적으로)을 코드로 검사할 수 있다.
# - 포르피리오스의 나무를 구현하고, 다중 상속 앞에서 나무가 그래프(DAG)로 바뀌어야 하는 이유를 확인한다.
# - 이 정의 방식이 OWL의 `equivalentClass` 정의와 어떻게 이어지는지 미리 본다.
#
# ---
#
# ## 들어가며
#
# 온톨로지의 클래스마다 우리는 **정의**를 적어야 합니다. 그런데 좋은 정의란 무엇일까요?
# "와이어 톱: 와이어 톱 장비" 같은 정의는 쓸모가 없습니다(순환). "와이어 톱: 무언가를 자르는 장비"는 너무 넓습니다(플라즈마 토치도 포함).
# "와이어 톱: 이건 주식회사 OO가 만든 다이아몬드 비드 와이어 톱"은 너무 좁습니다.
#
# 서양 논리학은 2000년 가까이 "정의는 **최근류(가장 가까운 유) + 종차**로 하라"는 원칙을 가르쳐 왔습니다.
# 이 원칙의 직접적인 출처가 3세기 신플라톤주의자 포르피리오스의 『이사고게(입문)』입니다.
# 이 책은 아리스토텔레스 『범주론』의 입문서로 쓰였고, 중세 내내 논리학 교과서의 첫 권이었습니다.

# %% [markdown]
# ## 1. 다섯 술어 (Predicables)
#
# 포르피리오스는 어떤 것이 다른 것에 대해 **어떤 방식으로** 말해지는지를 다섯 가지로 정리했습니다.
# 03~04장의 범주가 "무엇에 대해 말하는가"였다면, 다섯 술어는 "**어떤 관계로** 말하는가"입니다.
#
# **① 종 (species, eidos).** 개별자에 대해 그것이 무엇인지 말해 주는 가장 가까운 보편자.
# 소크라테스 → "사람이다".
#
# **② 유 (genus, genos).** 종이 다른 여러 것에 대해 그것이 무엇인지 말해 주는 더 넓은 보편자.
# 사람, 말, 소 → "동물이다". 유는 여러 종을 포함합니다.
#
# **③ 종차 (differentia, diaphora).** 같은 유 안에서 한 종을 다른 종과 구별해 주는 본질적 특징.
# 동물 중에서 사람을 구별하는 '이성적'.
#
# **④ 고유성 (proprium, idion).** 본질은 아니지만 그 종에 **반드시 그리고 오직** 속하는 특징.
# 사람만이, 그리고 모든 사람이 '웃을 수 있다'(포르피리오스의 예). 고유성은 종과 외연이 같지만, 그 종이 **무엇인지**를 말해 주지는 않습니다. 본질(이성적임)로부터 따라 나오는 것입니다.
#
# **⑤ 우유성 (accident, symbebekos).** 있어도 되고 없어도 되는 특징. 소크라테스가 '앉아 있다', '희다'.
#
# 이 구분이 왜 중요할까요?
# **정의에는 유와 종차만 들어가야 합니다.** 고유성으로 정의하면 외연은 맞지만 본질을 놓치고, 우유성으로 정의하면 외연부터 틀립니다.
#
# | 술어 | 외연이 종과 같은가 | 본질을 말하는가 | 정의에 쓰는가 |
# |---|---|---|---|
# | 유 | 아니오 (더 넓음) | 예 (일부) | 예 |
# | 종차 | 대체로 예 | 예 | 예 |
# | 고유성 | 예 | 아니오 | 아니오 |
# | 우유성 | 아니오 | 아니오 | 아니오 |

# %% [markdown]
# ### 실습 1: 다섯 술어 판별하기
#
# 어떤 특징이 다섯 술어 중 무엇인지 판정하려면 세 가지를 물으면 됩니다.
# (a) 그 종의 **모든** 개체에 속하는가? (b) 그 종의 개체에**만** 속하는가? (c) 그 종이 **무엇인지**를 말하는가(본질적인가)?
# 세 번째 질문은 사람의 판단이 필요하므로 입력으로 받습니다.

# %%
def predicable(feature, species, world, essential):
    members = {x for x, kinds in world["kinds"].items() if species in kinds}
    has = {x for x, feats in world["features"].items() if feature in feats}
    all_members = members <= has          # (a)
    only_members = has <= members         # (b)
    if feature in world["genera"].get(species, []):
        return "유"
    if all_members and only_members:
        return "종차" if essential else "고유성"
    if all_members and essential:
        return "유에 속하는 본질적 특징 (더 넓은 범위)"
    return "우유성"

world = {
    "kinds": {"saw1": {"WireSaw"}, "saw2": {"WireSaw"}, "torch1": {"PlasmaTorch"}, "grinder1": {"Grinder"}},
    "genera": {"WireSaw": ["CuttingDevice"]},
    "features": {
        "saw1":   {"CuttingDevice", "cuts_with_moving_wire", "can_cut_concrete", "painted_yellow", "makes_noise"},
        "saw2":   {"CuttingDevice", "cuts_with_moving_wire", "can_cut_concrete", "makes_noise"},
        "torch1": {"CuttingDevice", "makes_noise"},
        "grinder1": {"CuttingDevice", "makes_noise"},
    },
}

for feat, ess in [("CuttingDevice", True), ("cuts_with_moving_wire", True),
                  ("can_cut_concrete", False), ("painted_yellow", False), ("makes_noise", False)]:
    print(f"{feat:22s} → {predicable(feat, 'WireSaw', world, ess)}")

# %% [markdown]
# **결과 읽기.**
# - `cuts_with_moving_wire`(움직이는 와이어로 자른다)는 모든 와이어 톱에, 와이어 톱에만 있고, 와이어 톱이 **무엇인지**를 말합니다 → 종차.
# - `can_cut_concrete`(콘크리트를 자를 수 있다)는 이 작은 세계에서 외연이 와이어 톱과 같지만, 와이어 톱이 무엇인지를 말하지 않습니다. 와이어로 자르는 방식 때문에 **따라 나오는** 능력입니다 → 고유성.
#   (실제 세계에서는 워터젯도 콘크리트를 자르므로 고유성조차 아니게 됩니다. 고유성 판정은 세계의 범위에 따라 달라집니다.)
# - `painted_yellow`는 우유성. 이것으로 정의하면 saw2가 와이어 톱이 아니게 됩니다.
# - `makes_noise`는 모든 와이어 톱에 있지만 다른 장비에도 있습니다 → 우유성(이 기준표에서는). 엄밀히는 '절단 장비'라는 유 수준의 공통 특징에 가깝습니다.

# %% [markdown]
# ## 2. 좋은 정의의 규칙
#
# 전통 논리학이 가르쳐 온 정의의 규칙은 대략 다음과 같습니다.
#
# 1. **외연이 일치해야 한다**: 정의항은 피정의항과 정확히 같은 대상들에 적용되어야 한다. 너무 넓어도(broad), 너무 좁아도(narrow) 안 된다.
# 2. **순환하지 않아야 한다**: 정의하려는 말을 정의 안에서 (직접이든 간접이든) 쓰지 않는다.
# 3. **부정적이지 않아야 한다**: 가능하면 "~이 아닌 것"으로 정의하지 않는다. ("식물은 동물이 아닌 생물" — 균류는?)
# 4. **본질을 말해야 한다**: 고유성이나 우유성이 아니라 유와 종차로.
# 5. **더 잘 알려진 말로 해야 한다**: 정의항이 피정의항보다 더 어려우면 안 된다.
#
# 1번과 2번은 기계로 검사할 수 있습니다.

# %% [markdown]
# ### 실습 2: 외연 검사 — 너무 넓은 정의, 너무 좁은 정의

# %%
devices = {
    "saw1":    {"type": "WireSaw",     "cuts": True, "wire": True,  "diamond": True,  "maker": "A사"},
    "saw2":    {"type": "WireSaw",     "cuts": True, "wire": True,  "diamond": False, "maker": "B사"},
    "torch1":  {"type": "PlasmaTorch", "cuts": True, "wire": False, "diamond": False, "maker": "C사"},
    "winch1":  {"type": "Winch",       "cuts": False, "wire": True, "diamond": False, "maker": "A사"},
}
true_extension = {n for n, d in devices.items() if d["type"] == "WireSaw"}

candidate_definitions = {
    "자르는 장비":                     lambda d: d["cuts"],
    "와이어를 가진 장비":               lambda d: d["wire"],
    "A사가 만든 다이아몬드 와이어 장비": lambda d: d["wire"] and d["diamond"] and d["maker"] == "A사",
    "와이어로 자르는 장비 (유+종차)":   lambda d: d["cuts"] and d["wire"],
}

def check_extension(defn):
    ext = {n for n, d in devices.items() if defn(d)}
    too_broad = ext - true_extension
    too_narrow = true_extension - ext
    verdict = "✔ 외연 일치" if not too_broad and not too_narrow else \
              (f"너무 넓음 {sorted(too_broad)}" if too_broad else "") + \
              (f" 너무 좁음 {sorted(too_narrow)}" if too_narrow else "")
    return verdict

for name, defn in candidate_definitions.items():
    print(f"{name:30s} → {check_extension(defn)}")

# %% [markdown]
# "자르는 장비"는 유만 있고 종차가 없어서 너무 넓습니다. "와이어를 가진 장비"는 종차 후보만 있고 유가 빠져 윈치를 끌어들입니다.
# **유가 범위를 잡고, 종차가 그 안에서 좁힌다**는 구조가 왜 필요한지 보여 줍니다.
#
# 다만 외연 검사는 **우리가 가진 데이터 안에서만** 유효합니다. 데이터에 없는 '와이어로 자르는 다른 장비'(예: 와이어 방전가공기)가 나타나면 "와이어로 자르는 장비" 정의도 너무 넓어질 수 있습니다.
# 정의는 데이터가 아니라 **영역 전체**에 대한 주장이라는 것을 기억하세요.

# %% [markdown]
# ### 실습 3: 순환 정의 찾기
#
# 용어집에서 각 용어의 정의가 다른 용어를 참조하는 관계를 그래프로 만들고, **순환(cycle)**을 찾습니다.
# 사내 용어집을 점검할 때 실제로 쓸 수 있는 방법입니다.

# %%
import networkx as nx

glossary = {
    "절단 장비":   "대상을 둘 이상으로 분리하는 장비",
    "와이어 톱":   "와이어로 자르는 절단 장비",
    "와이어":      "와이어 톱에 쓰이는 강선",                # ← 와이어 톱을 참조
    "다이아몬드 비드": "와이어에 끼우는 다이아몬드 절삭 구슬",
    "장비":        "작업에 쓰이는 기계나 도구",
    "기계":        "동력으로 작동하는 장비",                 # ← 장비를 참조
}

G = nx.DiGraph()
for term, definition in glossary.items():
    for other in glossary:
        if other != term and other in definition:
            G.add_edge(term, other)

cycles = list(nx.simple_cycles(G))
print("정의 참조 관계:", sorted(G.edges()))
print("순환 정의:", cycles if cycles else "없음")

# %% [markdown]
# 두 개의 순환이 나옵니다.
# - **와이어 ↔ 와이어 톱**: 와이어 톱은 와이어로 정의되고, 와이어는 와이어 톱으로 정의됩니다. 와이어를 "고강도 강선"처럼 와이어 톱과 독립적으로 정의해야 합니다.
# - **장비 ↔ 기계**: 이런 순환은 실제 사전에서 아주 흔합니다. 결국 어딘가에서는 **정의하지 않고 받아들이는 원초적 용어(primitive)**가 필요합니다.
#
# 원초적 용어의 존재는 온톨로지에서 **원시 클래스(primitive class, 필요조건만 있음)**와 **정의된 클래스(defined class, 필요충분조건)**의 구분으로 나타납니다(13~15장).
# 모든 것을 정의할 수는 없습니다. 무엇을 원초적으로 둘지는 설계자의 선택입니다.

# %% [markdown]
# ## 3. 포르피리오스의 나무
#
# 포르피리오스는 실체 범주를 종차로 계속 이분하며 내려가는 구조를 제시했고, 중세에 이것이 나무 그림으로 그려졌습니다.
#
# ```
# 실체 ─물체적─▶ 물체 ─생명 있는─▶ 생물 ─감각 있는─▶ 동물 ─이성적─▶ 사람 ─▶ 소크라테스, 플라톤
#   └비물체적       └생명 없는          └감각 없는         └비이성적
# ```
#
# 몇 가지 용어:
# - **최고류 (summum genus)**: 더 위의 유가 없는 것. 여기서는 '실체'. 정의할 수 없습니다(위의 유가 없으므로). → 범주 자체가 최고류입니다.
# - **최하종 (infima species)**: 더 아래의 종이 없는 것. 여기서는 '사람'. 그 아래는 개별자뿐입니다.
# - **중간 유/종**: 위에 대해서는 종, 아래에 대해서는 유. '동물'은 생물의 종이자 사람의 유입니다.
#
# 이 나무에서 정의가 **자동으로** 나옵니다. 어떤 노드의 정의 = 부모 노드(최근류) + 그 노드로 내려올 때 쓴 종차.

# %%
class TreeNode:
    def __init__(self, name, differentia=None, parent=None):
        self.name, self.differentia, self.parent = name, differentia, parent
        self.children = []
        if parent:
            parent.children.append(self)

    def ancestors(self):
        node, out = self.parent, []
        while node:
            out.append(node); node = node.parent
        return out

    def definition(self):
        if not self.parent:
            return f"{self.name}: 최고류 — 더 위의 유가 없어 정의할 수 없음"
        return f"{self.name} = {self.differentia} {self.parent.name}"

    def full_definition(self):
        chain = [self] + self.ancestors()
        diffs = [n.differentia for n in chain if n.differentia]
        return f"{self.name} = " + ", ".join(reversed(diffs)) + f" {chain[-1].name}"

    def role(self):
        if not self.parent: return "최고류"
        if not self.children: return "최하종"
        return "중간 유/종"

substance = TreeNode("실체")
body      = TreeNode("물체", "물체적인", substance)
spirit    = TreeNode("비물체적 실체", "비물체적인", substance)
living    = TreeNode("생물", "생명 있는", body)
mineral   = TreeNode("무생물", "생명 없는", body)
animal    = TreeNode("동물", "감각 있는", living)
plant     = TreeNode("식물", "감각 없는", living)
human     = TreeNode("사람", "이성적인", animal)
beast     = TreeNode("짐승", "비이성적인", animal)

for n in [substance, body, living, animal, human, plant]:
    print(f"[{n.role():6s}] {n.definition()}")
print()
print("풀어 쓴 정의:", human.full_definition())

# %% [markdown]
# ### 나무 그리기
# (그림 라벨은 한글 글꼴 문제를 피하려고 영어로 표기합니다.)

# %%
import matplotlib.pyplot as plt

EN = {"실체": "Substance", "물체": "Body", "비물체적 실체": "Incorporeal", "생물": "Living",
      "무생물": "Inanimate", "동물": "Animal", "식물": "Plant", "사람": "Human", "짐승": "Beast"}
individuals = {"Socrates": "사람", "Plato": "사람", "Bucephalus": "짐승"}

T = nx.DiGraph()
def add_edges(node):
    for c in node.children:
        T.add_edge(EN[node.name], EN[c.name]); add_edges(c)
add_edges(substance)
for ind, cls in individuals.items():
    T.add_edge(EN[cls], ind)

def tree_layout(G, root):
    pos, next_x = {}, [0]
    def place(n, depth):
        kids = list(G.successors(n))
        if not kids:
            pos[n] = (next_x[0], -depth); next_x[0] += 1
        else:
            for k in kids: place(k, depth + 1)
            pos[n] = (sum(pos[k][0] for k in kids) / len(kids), -depth)
    place(root, 0)
    return pos

plt.figure(figsize=(10, 6))
nx.draw(T, tree_layout(T, "Substance"), with_labels=True, node_size=1800, font_size=8,
        node_color=["#f4c7a1" if n in individuals else "#a7d3e8" for n in T.nodes])
plt.title("Tree of Porphyry (blue: genera/species, orange: individuals)")
plt.show()

# %% [markdown]
# ## 4. 나무의 한계: 다중 상속
#
# 포르피리오스의 나무는 아름답지만, 실제 영역에 적용하면 곧바로 문제가 생깁니다.
#
# 1. **다중 상속**: 박쥐는 포유류이면서 '날 수 있는 것'입니다. 나무에서는 부모가 하나뿐이라 둘 다 표현할 수 없습니다.
# 2. **종차 선택의 자의성**: 사람을 '이성적 동물'이 아니라 '털 없는 두 발 동물'(플라톤의 정의로 전해지는 것)로 나눌 수도 있습니다. 어느 쪽이 본질적인지 누가 정하는가?
# 3. **이분법의 강제**: 모든 유를 꼭 둘로 나눠야 하는가?
#
# 공학 온톨로지에서 1번은 결정적입니다. 장비는 "재질 기준으로는 금속 장비"이면서 "기능 기준으로는 절단 장비"입니다(04장의 패싯).
# 그래서 현대 온톨로지는 나무가 아니라 **방향성 비순환 그래프(DAG)**를 씁니다.

# %%
taxonomy = nx.DiGraph()   # 간선 방향: 하위 → 상위
taxonomy.add_edges_from([
    ("Mammal", "Animal"), ("Animal", "PhysicalObject"), ("FlyingThing", "PhysicalObject"),
    ("Bat", "Mammal"), ("Bat", "FlyingThing"), ("Sparrow", "FlyingThing"), ("Human", "Mammal"),
    # 장비 영역의 다중 상속
    ("DiamondWireSaw", "CuttingDevice"), ("DiamondWireSaw", "RemoteOperableDevice"),
    ("CuttingDevice", "PhysicalObject"), ("RemoteOperableDevice", "PhysicalObject"),
])
print("Bat의 모든 상위 개념:", sorted(nx.descendants(taxonomy, "Bat")))
print("DiamondWireSaw의 모든 상위 개념:", sorted(nx.descendants(taxonomy, "DiamondWireSaw")))
print("나무인가?", nx.is_tree(taxonomy.to_undirected()), "/ 비순환 그래프인가?", nx.is_directed_acyclic_graph(taxonomy))

# %% [markdown]
# **순환은 왜 금지인가?** A ⊑ B이고 B ⊑ A이면 A와 B는 같은 클래스입니다(반대칭성, 09장).
# 분류 체계에 순환이 생겼다면 실수로 같은 개념을 두 이름으로 만들었거나, is-a가 아닌 관계를 is-a로 잘못 적은 것입니다.
# 아래처럼 순환 검사를 분류 체계 점검에 넣을 수 있습니다.

# %%
broken = taxonomy.copy()
broken.add_edge("PhysicalObject", "DiamondWireSaw")   # 실수로 거꾸로 적음
try:
    cycle = nx.find_cycle(broken)
    print("분류 체계에 순환 발견:", cycle)
except nx.NetworkXNoCycle:
    print("순환 없음")

# %% [markdown]
# ## 5. 미리 보기: OWL에서의 유 + 종차
#
# 포르피리오스의 정의 "사람 = 이성적인 동물"은 23장에서 배울 OWL로 이렇게 씁니다.
#
# ```turtle
# ex:Human owl:equivalentClass [
#     owl:intersectionOf ( ex:Animal                                   # 유
#                          [ a owl:Restriction ;                        # 종차
#                            owl:onProperty ex:hasCapacity ;
#                            owl:someValuesFrom ex:Reason ] ) ] .
# ```
#
# `equivalentClass`는 **필요충분조건**입니다. "모든 사람은 이성적 동물이다"(필요)와 "모든 이성적 동물은 사람이다"(충분)를 동시에 말합니다.
# 그래서 추론기는 이성적 능력을 가진 동물을 발견하면 **스스로** 그것을 사람으로 분류합니다. 정의가 분류기가 되는 것입니다(15장에서 직접 구현).

# %% [markdown]
# ## 핵심 정리
#
# 1. 다섯 술어: **유, 종, 종차, 고유성, 우유성**. 정의에는 유와 종차만 쓴다.
# 2. 고유성은 외연이 같아도 본질이 아니다. 우유성은 외연조차 맞지 않는다.
# 3. 좋은 정의: 외연 일치(너무 넓지도 좁지도 않게), 비순환, 본질적, 긍정적, 더 잘 알려진 말로.
# 4. 외연 검사와 순환 검사는 코드로 자동화할 수 있다. 단 외연 검사는 데이터 범위 안에서만 유효하다.
# 5. 모든 것을 정의할 수는 없다. **원초적 용어**가 필요하다 → 원시 클래스 vs 정의된 클래스.
# 6. 포르피리오스의 나무는 다중 상속을 표현하지 못한다. 현대 온톨로지는 **DAG**를 쓰고, 순환은 오류의 신호다.
#
# ## 생각해 볼 질문
#
# 1. "사람 = 이성적 동물"과 "사람 = 웃을 수 있는 동물"은 외연이 같다고 해 보자. 기계(추론기)에게 둘은 차이가 있는가? 차이가 없다면 '본질'이라는 개념은 온톨로지 공학에서 어떤 쓸모가 있는가?
# 2. 국어 문법 용어(품사, 문장 성분 등)로 포르피리오스의 나무를 만든다면 어디에서 다중 상속이 필요해지는가?
#
# ## 연습문제
#
# **문제 5-1.** `devices`에 와이어 방전가공기(`type: "WireEDM"`, 와이어로 금속을 자름)를 추가하고, "와이어로 자르는 장비" 정의가 너무 넓어지는 것을 확인한 뒤 종차를 고쳐 다시 외연을 일치시키세요.
#
# **문제 5-2.** 순환 정의 실습의 용어집에서 '와이어'와 '기계'의 정의를 고쳐 순환을 없애고, 어떤 용어를 원초적 용어로 남겼는지 표시하세요.
#
# **문제 5-3.** 관심 있는 영역으로 포르피리오스식 나무를 3단계 이상 만들고, 모든 노드의 `full_definition()`을 출력하세요. 그중 다중 상속이 필요한 개념을 하나 찾아 `taxonomy` 그래프로 옮기세요.

# %%
# 문제 5-1 ~ 5-3 풀이 공간
