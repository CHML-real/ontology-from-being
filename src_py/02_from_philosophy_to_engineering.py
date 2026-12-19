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
# # 02. 철학에서 공학으로 — 개념화와 명세
#
# **학습 목표**
# - 'ontology'라는 단어가 철학에서 정보과학으로 옮겨 온 과정을 설명할 수 있다.
# - Gruber의 정의 "개념화의 명시적 명세"를 개념화 / 명시적 / 형식적 / 공유된 으로 나눠 설명할 수 있다.
# - 용어 목록 → 용어집 → 시소러스 → 분류 체계 → 형식 온톨로지로 이어지는 **온톨로지 스펙트럼**을 이해하고, 단계마다 새로 가능해지는 일을 코드로 확인한다.
# - Guarino의 '의도된 모형' 개념으로, 공리가 왜 필요한지(해석을 좁혀 준다)를 체감한다.
#
# ---
#
# ## 들어가며
#
# 01장에서 본 것처럼 철학의 존재론은 "세계에 무엇이 있는가"를 묻습니다.
# 그런데 오늘날 'ontology'를 검색하면 철학 논문보다 OWL 파일, 지식그래프, 의료 용어 체계가 더 많이 나옵니다.
# 같은 단어가 어떻게 이렇게 다른 곳에서 쓰이게 되었을까요? 그리고 둘은 정말 다른 것일까요?
#
# 이 장의 결론을 미리 말하면 이렇습니다.
# **공학의 온톨로지는 "특정 공동체가 특정 영역을 어떻게 개념화하는지"를 기계가 읽을 수 있게 적어 둔 인공물이다.**
# 철학의 존재론은 그 인공물을 설계할 때 "무엇을 어떤 종류로 나눌 것인가"에 대한 원칙을 제공합니다.

# %% [markdown]
# ## 1. 단어의 여행
#
# **17세기: 단어의 탄생.**
# 아리스토텔레스는 'ontology'라는 단어를 쓴 적이 없습니다. 그가 쓴 말은 '제1철학' 또는 '존재로서의 존재에 대한 학문'이었습니다.
# 라틴어 *ontologia*는 1606년 로르하르트(Lorhard)의 책과 1613년 고클레니우스(Goclenius)의 철학 사전에 처음 등장합니다.
# 18세기 볼프(Wolff)가 형이상학을 '일반 형이상학(=존재론)'과 '특수 형이상학(신학·우주론·심리학)'으로 나누면서 학문 이름으로 자리 잡았습니다.
#
# **20세기 초: 형식 존재론.**
# 후설(Husserl)은 **형식 존재론(formal ontology)**과 **영역 존재론(material/regional ontology)**을 구분했습니다.
# - 형식 존재론: 모든 영역에 공통인 구조. 대상, 성질, 관계, 부분과 전체, 수, 의존.
# - 영역 존재론: 특정 영역의 본질 구조. 물리적 자연, 생명, 정신, 사회.
#
# 이 구분은 오늘날 **상위 온톨로지(upper ontology)**와 **도메인 온톨로지(domain ontology)**의 구분과 정확히 대응합니다(17장).
#
# **1980~90년대: 인공지능으로.**
# 인공지능 연구자들은 전문가 시스템, 지식 기반 시스템을 만들면서 지식을 **재사용하고 공유하는** 문제에 부딪혔습니다.
# 1991년 미국 DARPA의 지식 공유 프로젝트(Knowledge Sharing Effort)는 시스템들이 같은 어휘를 같은 뜻으로 쓰게 하려면 그 어휘의 의미를 명시적으로 적은 문서가 필요하다고 보았고, 여기에 철학의 단어를 빌려 'ontology'라는 이름을 붙였습니다.
#
# **1993년: Gruber의 정의.**
#
# > An ontology is an explicit specification of a conceptualization.
# > (온톨로지는 개념화의 명시적 명세이다.)
#
# 이후 Borst(1997)가 "공유된(shared)"을, Studer 등(1998)이 "형식적(formal)"을 더해 흔히 이렇게 인용됩니다.
#
# > 온톨로지는 **공유된 개념화**에 대한 **형식적이고 명시적인 명세**이다.
#
# 영어에서는 이 둘을 구분해 씁니다. 대문자 단수 **Ontology**는 철학 분과, **an ontology / ontologies**는 셀 수 있는 인공물입니다.

# %% [markdown]
# ## 2. 정의를 한 단어씩 뜯어보기
#
# ### (1) 개념화 (conceptualization)
#
# 어떤 영역을 바라볼 때 **무엇을 대상으로 보고, 어떤 성질과 관계에 주목하는지**의 추상적 틀입니다.
# 개념화는 머릿속(또는 공동체의 관행 속)에 있으며, 아직 글로 적히지 않았을 수 있습니다.
#
# 중요한 것은 **같은 세계에 여러 개념화가 가능하다**는 점입니다.
# 요리사는 부엌을 '재료와 도구'로, 위생 점검관은 '오염원과 청결 표면'으로, 물리학자는 '유기물과 금속'으로 봅니다.
# 어느 것도 틀리지 않았습니다. 목적이 다를 뿐입니다.
#
# ### (2) 명시적 (explicit)
#
# 개념과 그 제약이 **글로 적혀 있다**는 뜻입니다.
# 숙련자의 암묵지("이 정도 선량이면 원격 작업이지")는 개념화이지만 아직 명시적이지 않습니다.
#
# ### (3) 형식적 (formal)
#
# **기계가 처리할 수 있는 형식**으로 적혀 있다는 뜻입니다.
# 자연어 용어집은 명시적이지만 형식적이지 않습니다. OWL 공리는 명시적이고 형식적입니다.
# 형식성이 있어야 **추론**(적힌 것에서 적히지 않은 것을 끌어냄)과 **검증**(모순 찾기)이 가능해집니다.
#
# ### (4) 공유된 (shared)
#
# 한 사람이 아니라 **공동체가 합의한** 것이라는 뜻입니다.
# 나 혼자만 쓰는 분류 체계는 개인 메모이지 온톨로지라고 부르기 어렵습니다.
# 온톨로지의 존재 이유가 '서로 다른 시스템·사람 사이의 의미 공유'이기 때문입니다.

# %% [markdown]
# ### 실습 1: 두 개념화와 그것을 잇는 명세
#
# 부엌 식탁 위에 빨간 사과 하나와 칼 하나가 있는 장면을, 두 사람이 다르게 개념화합니다.

# %%
# 관찰 가능한 사실 — 세계 그 자체에는 직접 접근할 수 없으니 관찰 목록으로 흉내 낸다
world_observations = [
    "obj1 is round", "obj1 is red", "obj1 is edible",
    "obj2 is long", "obj2 is metal", "obj2 is sharp",
    "obj1 is on table1", "obj2 is on table1",
]

conceptualization_cook = {          # 요리사
    "categories": {"Ingredient": ["obj1"], "Utensil": ["obj2"], "Furniture": ["table1"]},
    "relations":  {"to_be_cut_by": [("obj1", "obj2")]},
}
conceptualization_physicist = {     # 물리학자
    "categories": {"OrganicBody": ["obj1"], "MetalBody": ["obj2"], "RigidSupport": ["table1"]},
    "relations":  {"supported_by": [("obj1", "table1"), ("obj2", "table1")]},
}

for name, c in [("요리사", conceptualization_cook), ("물리학자", conceptualization_physicist)]:
    print(f"== {name}의 개념화 ==")
    for cat, members in c["categories"].items():
        print(f"   {cat:13s} ← {members}")
    for rel, pairs in c["relations"].items():
        print(f"   관계 {rel}: {pairs}")

# %% [markdown]
# 두 개념화는 같은 obj1을 각각 `Ingredient`, `OrganicBody`라고 부릅니다.
# 요리사 시스템이 "obj1은 재료"라고 보내도 물리학자 시스템은 그것이 자기 쪽의 무엇인지 알 수 없습니다.
# 이제 **명세(specification)**를 적어 봅시다. 용어마다 정의와 상위 개념, 그리고 두 개념화를 잇는 **정렬 공리**를 적습니다.

# %%
spec = {
    "PhysicalObject": {"subclass_of": None,             "definition": "공간을 차지하는 물체"},
    "Ingredient":     {"subclass_of": "PhysicalObject", "definition": "요리에 쓰이는 먹을 수 있는 물체"},
    "Utensil":        {"subclass_of": "PhysicalObject", "definition": "요리에 쓰이는 도구"},
    "OrganicBody":    {"subclass_of": "PhysicalObject", "definition": "유기물로 이루어진 물체"},
    "MetalBody":      {"subclass_of": "PhysicalObject", "definition": "금속으로 이루어진 물체"},
}
alignments = [("Ingredient", "subclass_of", "OrganicBody")]   # 이 영역에서는 모든 재료가 유기물

def superclasses(term):
    """정의와 정렬 공리를 따라 올라가며 상위 개념을 모은다 — 가장 단순한 추론."""
    found, frontier = set(), [term]
    while frontier:
        t = frontier.pop()
        parents = [spec[t]["subclass_of"]] if spec.get(t, {}).get("subclass_of") else []
        parents += [o for (s, p, o) in alignments if s == t and p == "subclass_of"]
        for p in parents:
            if p not in found:
                found.add(p); frontier.append(p)
    return found

print("Ingredient의 상위 개념:", superclasses("Ingredient"))

# %% [markdown]
# 정렬 공리 한 줄 덕분에, 요리사 시스템이 "obj1은 Ingredient"라고 하면 물리학자 시스템은 "obj1은 OrganicBody"임을 **스스로 끌어낼 수 있습니다.**
# 명시성(적어 둠)과 형식성(기계가 따라갈 수 있게 적음)이 합쳐져 **추론**이 생긴 것입니다.
#
# 그런데 이 정렬 공리는 소금 앞에서 무너집니다. 소금은 재료지만 유기물이 아닙니다.
# 정렬은 언제나 **특정 범위 안에서만** 참입니다. 온톨로지 설계자는 이렇게 "이 공리가 어디까지 참인가"를 늘 따져야 합니다.

# %% [markdown]
# ## 3. 온톨로지 스펙트럼: 가벼운 것에서 무거운 것까지
#
# 실무에서 'ontology'라는 말은 아주 넓게 쓰입니다. Lassila & McGuinness(2001)는 이것을 하나의 스펙트럼으로 정리했습니다.
#
# | 단계 | 무엇이 추가되는가 | 예 |
# |---|---|---|
# | 용어 목록 (controlled vocabulary) | 쓸 수 있는 말의 목록 | 장비 코드표 |
# | 용어집 (glossary) | 각 말의 자연어 정의 | 사내 용어 사전 |
# | 시소러스 (thesaurus) | 넓은말/좁은말/관련어, 동의어 | 도서관 주제어, SKOS |
# | 비형식 분류 (informal is-a) | 대략적인 상하 관계 | 쇼핑몰 카테고리 |
# | 형식 분류 (formal is-a) | 엄밀한 포함: 하위의 모든 인스턴스는 상위의 인스턴스 | 생물 분류 |
# | 속성·값 제약 | 클래스가 가지는 속성과 그 값의 종류 | "모든 펌프는 정격 유량을 가진다" |
# | 일반 논리 제약 | 불연접, 정의, 수 제약, 관계 성질 | OWL 온톨로지 |
#
# 오른쪽(아래)으로 갈수록 만들기는 어렵지만 **기계가 할 수 있는 일**이 늘어납니다.
# 아래 실습에서 같은 영역을 단계별로 키워 가며 무엇이 새로 가능해지는지 확인합니다.

# %% [markdown]
# ### 실습 2: 단계별로 키우는 해체 장비 어휘

# %%
# (1) 용어 목록: 철자 통일만 가능하다
vocabulary = {"와이어 톱", "다이아몬드 와이어 톱", "플라즈마 토치", "절단 장비", "와이어", "다이아몬드 비드"}

def is_valid_term(t): return t in vocabulary
print("[용어 목록] '와이어톱'은 허용 용어인가?", is_valid_term("와이어톱"))

# (2) 용어집: 사람이 읽을 정의가 붙는다
glossary = {
    "와이어 톱": "와이어를 고속 회전시켜 대상을 절단하는 장비",
    "다이아몬드 와이어 톱": "다이아몬드 비드가 달린 와이어를 쓰는 와이어 톱",
    "플라즈마 토치": "플라즈마 아크로 금속을 녹여 절단하는 장비",
}
print("[용어집]", "다이아몬드 와이어 톱 =", glossary["다이아몬드 와이어 톱"])

# %% [markdown]
# 용어집까지는 **사람**에게만 유용합니다. 기계는 "다이아몬드 와이어 톱이 와이어 톱의 한 종류"라는 것을 정의 문장에서 읽어 내지 못합니다.
# 시소러스부터 기계가 쓸 수 있는 **구조**가 생깁니다.

# %%
# (3) 시소러스: 넓은말(broader) / 관련어(related) / 동의어(altLabel)
thesaurus = {
    "다이아몬드 와이어 톱": {"broader": ["와이어 톱"], "related": ["다이아몬드 비드"], "alt": ["DWS", "다이아 와이어쏘"]},
    "와이어 톱":           {"broader": ["절단 장비"], "related": ["와이어"], "alt": ["wire saw"]},
    "플라즈마 토치":       {"broader": ["절단 장비"], "related": [], "alt": ["plasma cutter"]},
}

def search_expand(query):
    """검색어를 동의어로 정규화하고, 좁은말까지 넓혀 검색한다 (시소러스의 대표적 쓰임)."""
    canonical = next((k for k, v in thesaurus.items() if query == k or query in v["alt"]), query)
    narrower = [k for k, v in thesaurus.items() if canonical in v["broader"]]
    return canonical, narrower

print("[시소러스] 'DWS' 검색 →", search_expand("DWS"))
print("[시소러스] '절단 장비' 검색 →", search_expand("절단 장비"))

# %% [markdown]
# 시소러스로는 동의어 검색과 "넓혀 찾기"가 가능해졌습니다.
# 그러나 `broader`는 뜻이 느슨합니다. "와이어 톱의 broader가 절단 장비"는 is-a일 수도 있고, "다이아몬드 비드의 broader가 와이어"처럼 부분-전체일 수도 있습니다.
# 그래서 시소러스에서는 "모든 다이아몬드 와이어 톱은 절단 장비이다"를 **보장된 추론**으로 쓸 수 없습니다.
#
# 형식 분류와 제약을 더하면 이 보장이 생깁니다.

# %%
# (4)~(6) 형식 온톨로지: 엄밀한 is-a + 속성 제약 + 정의
taxonomy = {"DiamondWireSaw": "WireSaw", "WireSaw": "CuttingDevice", "PlasmaTorch": "CuttingDevice"}
part_of = {"DiamondBead": "Wire", "Wire": "WireSaw"}          # is-a와 분리된 부분 관계
definitions = {
    # 다이아몬드 와이어 톱 ≡ 와이어 톱이면서, 다이아몬드 비드가 달린 와이어를 가진 것
    "DiamondWireSaw": lambda thing: thing["type"] == "WireSaw" and any(
        p["type"] == "Wire" and any(b["type"] == "DiamondBead" for b in p.get("parts", []))
        for p in thing.get("parts", [])),
}

def all_types(t):
    out = [t]
    while t in taxonomy:
        t = taxonomy[t]; out.append(t)
    return out

# 기록에는 '와이어 톱'이라고만 적혀 있는 실제 장비
saw7 = {"name": "saw7", "type": "WireSaw",
        "parts": [{"type": "Wire", "parts": [{"type": "DiamondBead"}, {"type": "DiamondBead"}]}]}

inferred = [c for c, test in definitions.items() if test(saw7)]
print("[형식 온톨로지] saw7에 적힌 유형:", saw7["type"])
print("[형식 온톨로지] 정의로 추론된 유형:", inferred)
print("[형식 온톨로지] 모든 상위 유형:", sorted(set(sum((all_types(t) for t in [saw7['type']] + inferred), []))))

# %% [markdown]
# 기록에는 "와이어 톱"이라고만 적었지만, **정의(필요충분조건)** 덕분에 기계가 saw7이 다이아몬드 와이어 톱임을 알아냈습니다.
# 또 is-a(`taxonomy`)와 부분 관계(`part_of`)를 분리했기 때문에, "다이아몬드 비드는 절단 장비의 한 종류"라는 잘못된 결론이 나오지 않습니다.
# 시소러스의 느슨한 `broader`에서는 이 구분이 불가능했습니다.
#
# 이 '정의된 클래스'를 진짜 논리로 다루는 방법이 13~15장의 서술논리입니다.

# %% [markdown]
# ## 4. Guarino: 온톨로지는 '의도된 모형'을 근사한다
#
# Guarino(1998)는 개념화와 온톨로지의 관계를 이렇게 설명합니다.
#
# - 어휘(예: `Saw`, `Wire`, `hasPart`)만 정해 두면, 그 어휘를 세계에 대응시키는 **해석(모형)**은 엄청나게 많이 가능합니다.
#   `hasPart`를 "부분이다"로 읽을 수도, "소유한다"로 읽을 수도, 아무 쌍이나 연결하는 관계로 읽을 수도 있습니다.
# - 그중 우리가 **의도한** 해석들(의도된 모형, intended models)이 개념화에 해당합니다.
# - 온톨로지의 공리는 가능한 해석을 **걸러 내서**, 남는 해석이 의도된 모형에 최대한 가깝도록 만드는 장치입니다.
#
# 공리가 적으면 의도하지 않은 해석이 많이 살아남습니다. 그러면 상대 시스템이 내 어휘를 엉뚱하게 이해해도 막을 방법이 없습니다.
# 이것을 아주 작은 영역에서 직접 세어 봅시다.

# %% [markdown]
# ### 실습 3: 공리를 추가할수록 줄어드는 해석의 수
#
# 대상이 3개(a, b, c)인 세계에서 관계 `partOf`를 해석하는 방법은 3×3=9개의 쌍 각각을 넣거나 빼는 것이므로 2⁹ = 512가지입니다.
# 여기에 03·09장에서 배울 부분 관계의 공리를 하나씩 추가하면서, 살아남는 해석이 몇 개인지 셉니다.

# %%
from itertools import product

D = ["a", "b", "c"]
pairs = [(x, y) for x in D for y in D]
all_relations = [frozenset(p for p, keep in zip(pairs, bits) if keep)
                 for bits in product([0, 1], repeat=len(pairs))]

axioms = {
    "반사성 (모든 것은 자기의 부분)":
        lambda R: all((x, x) in R for x in D),
    "반대칭성 (서로의 부분이면 같은 것)":
        lambda R: all(not ((x, y) in R and (y, x) in R) or x == y for x in D for y in D),
    "추이성 (부분의 부분은 부분)":
        lambda R: all(not ((x, y) in R and (y, z) in R) or (x, z) in R for x in D for y in D for z in D),
}

surviving = all_relations
print(f"공리 없음: {len(surviving)}개의 해석")
for name, ax in axioms.items():
    surviving = [R for R in surviving if ax(R)]
    print(f"+ {name}: {len(surviving)}개")

# %% [markdown]
# **결과 읽기.** 공리 세 개로 512개의 해석이 19개로 줄었습니다.
# 남은 19개는 모두 "a, b, c 사이의 **부분 순서**(partial order)"이고, 우리가 '부분'이라는 말로 의도한 구조와 같은 모양입니다.
# "소유한다"나 "옆에 있다" 같은 해석은 반사성·추이성 공리에 걸려 대부분 제거되었습니다.
#
# 이것이 공리의 역할입니다. **공리는 새로운 사실을 추가하는 것이 아니라, 어휘의 가능한 의미를 좁힌다.**
# 이름(`partOf`)만으로는 의미가 전달되지 않습니다. 기계에게 이름은 그냥 문자열입니다.

# %%
# 남은 해석 몇 개를 들여다보자 (반사 쌍은 생략하고 '진부분' 쌍만 표시)
for R in surviving[:6]:
    proper = sorted((x, y) for (x, y) in R if x != y)
    print("진부분 관계:", proper if proper else "(없음 — 모두 서로 겹치지 않는 원자)")

# %% [markdown]
# ## 핵심 정리
#
# 1. 'ontology'는 17세기 철학 용어로 태어나, 1990년대 AI의 지식 공유 문제를 해결하려고 공학으로 옮겨 왔다.
# 2. Gruber/Studer 정의: 온톨로지는 **공유된 개념화의 형식적·명시적 명세**다. 네 단어 각각이 다른 요구를 담는다.
# 3. 같은 세계에 여러 개념화가 가능하다. 개념화를 잇는 것은 **정렬 공리**이며, 정렬은 범위가 있다.
# 4. 용어 목록부터 형식 온톨로지까지 **스펙트럼**이 있고, 오른쪽으로 갈수록 기계가 할 수 있는 일(검색 확장 → 보장된 추론 → 정의에 따른 분류)이 늘어난다.
# 5. 공리는 어휘의 해석을 좁혀 **의도된 모형**에 다가가게 한다. 이름은 의미를 전달하지 않는다.
#
# ## 생각해 볼 질문
#
# 1. 사내 업무 시스템의 "코드표"는 스펙트럼의 어디쯤인가? 한 단계 오른쪽으로 옮기면 어떤 업무가 자동화될 수 있을까?
# 2. 공리를 무한히 추가하면 의도된 모형 **하나만** 남게 만들 수 있을까? 남는 모형이 여럿인 것이 오히려 장점일 때도 있을까?
#
# ## 연습문제
#
# **문제 2-1.** 실습 3에 "약한 보충: x가 y의 진부분이면, y에는 x와 겹치지 않는 다른 부분이 있다"(09장)를 공리로 추가해 해석 수가 어떻게 바뀌는지 확인하세요.
#
# **문제 2-2.** 관심 있는 영역 하나(예: 국어 문법 용어, 화학 반응 유형)를 골라 용어 목록 → 시소러스 → 형식 분류 + 정의 하나까지 실습 2처럼 만들어 보세요. 시소러스 단계에서 `broader`로 뭉뚱그려졌던 관계 중 is-a가 아닌 것을 찾아 표시하세요.

# %%
# 문제 2-1, 2-2 풀이 공간
