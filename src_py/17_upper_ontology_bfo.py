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
# # 17. 상위 온톨로지 BFO — 모든 영역에 공통인 범주
#
# **학습 목표**
# - 상위(upper, top-level) 온톨로지가 왜 필요한지, 도메인 온톨로지와 어떤 관계인지 설명할 수 있다.
# - **BFO(Basic Formal Ontology)**의 범주 계층(연속체/발생체, 독립/특정 의존/일반 의존)을 Part I의 철학과 연결해 설명할 수 있다.
# - BFO의 핵심 관계(참여, 담지, 실현, 부분)의 **도메인·레인지 제약**을 이해하고, 이를 어긴 트리플을 찾는 검사기를 만든다.
# - 도메인 용어를 BFO 범주에 정렬하는 **결정 절차**를 구현하고 적용한다.
# - DOLCE와의 철학적 차이를 안다.
#
# ---
#
# ## 들어가며
#
# 02장에서 공학 온톨로지는 "공유된 개념화의 명세"라고 했습니다. 그런데 부서마다, 회사마다 온톨로지를 따로 만들면 다시 00장의 문제로 돌아갑니다.
# A 회사의 `Equipment`와 B 회사의 `Asset`은 같은가? A의 `Event`와 B의 `Activity`는?
#
# 이를 막는 방법은, **모든 영역에 공통인 가장 일반적인 범주**를 먼저 합의하고 각 도메인 온톨로지가 그 아래에 매달리게 하는 것입니다.
# 02장에서 본 후설의 **형식 존재론** vs **영역 존재론** 구분이 바로 이것이고, 아리스토텔레스의 10범주가 하려던 일을 현대 논리로 다시 하는 셈입니다.
#
# 이 장은 가장 널리 쓰이는 상위 온톨로지 **BFO**를 다룹니다. BFO는 배리 스미스(Barry Smith) 등이 2000년대 초부터 개발했고, 2021년 **ISO/IEC 21838-2**로 국제표준이 되었습니다.
# 생의학 온톨로지 모음인 OBO Foundry의 수백 개 온톨로지, 미국 국방부와 산업 온톨로지(IOF, Industrial Ontologies Foundry)가 BFO를 기반으로 합니다.

# %% [markdown]
# ## 1. BFO의 철학적 입장
#
# BFO는 몇 가지 분명한 철학적 선택 위에 서 있습니다.
#
# 1. **실재론 (06장)**: 온톨로지의 클래스는 세계에 실제로 있는 **보편자**(과학이 연구하는 종류)를 반영해야 한다. 우리의 개념이나 데이터 구조가 아니라.
# 2. **3D와 4D의 공존 (10장)**: 사물은 시간을 관통해 지속하고(연속체), 과정은 시간 속에서 펼쳐진다(발생체). 둘 다 실재한다.
# 3. **의존의 구분 (03, 11장)**: 스스로 있는 것, 특정 담지자에 기대는 것, 어떤 담지자든 하나에 기대는 것을 나눈다.
# 4. **최소주의**: 영역 특수적인 범주(사람, 장비, 화학 물질)는 넣지 않는다. 그건 도메인 온톨로지의 몫이다.
#
# BFO 자체는 약 35개의 클래스만 가집니다. 작지만, 그 아래에 무엇을 둘지에 대해 강한 규율을 줍니다.

# %% [markdown]
# ## 2. BFO의 범주 계층
#
# 아래 트리는 BFO 2020의 주요 클래스입니다. 괄호 안은 BFO의 공식 식별자(IRI의 끝부분)이며, 28장 캡스톤에서 실제로 이 IRI를 씁니다.

# %%
BFO = {
    "entity (BFO_0000001)": ["continuant (BFO_0000002)", "occurrent (BFO_0000003)"],
    "continuant (BFO_0000002)": ["independent continuant (BFO_0000004)",
                                 "specifically dependent continuant (BFO_0000020)",
                                 "generically dependent continuant (BFO_0000031)"],
    "independent continuant (BFO_0000004)": ["material entity (BFO_0000040)", "immaterial entity (BFO_0000141)"],
    "material entity (BFO_0000040)": ["object (BFO_0000030)", "object aggregate (BFO_0000027)", "fiat object part (BFO_0000024)"],
    "immaterial entity (BFO_0000141)": ["site (BFO_0000029)", "spatial region (BFO_0000006)", "continuant fiat boundary (BFO_0000140)"],
    "specifically dependent continuant (BFO_0000020)": ["quality (BFO_0000019)", "realizable entity (BFO_0000017)"],
    "realizable entity (BFO_0000017)": ["role (BFO_0000023)", "disposition (BFO_0000016)"],
    "disposition (BFO_0000016)": ["function (BFO_0000034)"],
    "occurrent (BFO_0000003)": ["process (BFO_0000015)", "process boundary (BFO_0000035)",
                                "temporal region (BFO_0000008)", "spatiotemporal region (BFO_0000011)"],
}

def print_tree(node, depth=0):
    print("    " * depth + ("└─ " if depth else "") + node)
    for child in BFO.get(node, []):
        print_tree(child, depth + 1)

print_tree("entity (BFO_0000001)")

# %% [markdown]
# ### 각 범주를 Part I과 연결해 읽기
#
# **연속체 (continuant)** — 시간을 관통해 지속하며, 존재하는 매 순간 온전히 존재한다. 시간적 부분이 없다. (10장의 3D)
#
# - **독립 연속체 (independent continuant)**: 다른 것에 기대지 않고 존재 (03장의 제1실체)
#   - **물질적 개체 (material entity)**: 물질을 부분으로 가짐
#     - **object**: 인과적으로 통일된 하나의 온전한 물체. 와이어 톱, 사람, 압력용기
#     - **object aggregate**: object들의 모임. 폐기물 드럼 더미, 작업팀(사람들의 모임)
#     - **fiat object part**: 물리적 경계 없이 '그어서' 정한 부분. 압력용기의 상부 1/3, 벽의 절단 구간
#   - **비물질적 개체 (immaterial entity)**: 물질을 부분으로 갖지 않음
#     - **site**: 물질적 개체가 둘러싸 만든 공간. 격납건물 내부 공간, 배관 속 공동
#     - spatial region, boundary: 공간 자체와 경계
# - **특정 의존 연속체 (SDC)**: 바로 그 담지자에 기대어 존재 (03장의 개별 속성, 11장의 특정 의존)
#   - **quality**: 무게, 온도, 두께, 방사화 준위
#   - **realizable entity**: 과정에서 실현되는 것
#     - **role**: 외부 맥락에서 오는 것. 감독자 역할, 폐기물 지위
#     - **disposition**: 물리적 구성에서 오는 경향. 깨지기 쉬움, 방사화되는 경향
#       - **function**: 설계·진화된 목적이 있는 성향. 비드의 절삭 기능
# - **일반 의존 연속체 (GDC)**: 어떤 담지자든 하나에 기대어 존재, 복사 가능 (11장의 일반 의존)
#   - 대표적으로 **정보 내용 개체** (IAO 온톨로지의 information content entity): 절차서의 내용, 설계도, 데이터셋
#
# **발생체 (occurrent)** — 시간 속에서 펼쳐지며 시간적 부분을 가진다. (10장의 4D, 11장의 사건)
# - **process**: 절단 작업, 점검, 장비의 생애
# - **process boundary**: 과정의 순간적 경계. 절단의 시작 시점
# - temporal region / spatiotemporal region: 시간 구간, 시공간 영역 자체

# %% [markdown]
# ## 3. BFO의 핵심 관계
#
# 범주만큼 중요한 것이 범주 사이의 **관계**입니다. BFO(와 OBO 관계 온톨로지 RO)는 관계마다 어떤 범주 사이에서 성립하는지를 정해 둡니다.
#
# | 관계 | 주어 (도메인) | 목적어 (레인지) | 예 | Part I |
# |---|---|---|---|---|
# | **participates in** | 연속체 | 과정 | saw1이 op1에 참여 | 11장 참여 |
# | **has participant** | 과정 | 연속체 | (위의 역) | |
# | **bearer of** | 독립 연속체 | 특정 의존 연속체 | saw1이 무게 q1의 담지자 | 03장 '안에 있음' |
# | **inheres in** | 특정 의존 연속체 | 독립 연속체 | (위의 역) | |
# | **realizes** | 과정 | 실현 가능자 | 절단 과정이 비드의 절삭 기능을 실현 | 11장 |
# | **is concretized as** | 일반 의존 연속체 | 특정 의존 연속체 | 절차서 내용이 이 인쇄본의 패턴으로 구체화 | 11장 일반 의존 |
# | **continuant part of** | 연속체 | 연속체 | 와이어가 톱의 부분 | 09장 |
# | **occurrent part of** | 발생체 | 발생체 | 절단 단계가 해체 작업의 부분 | 09장 |
# | **located in** | 독립 연속체 | 독립 연속체 | 톱이 격납건물에 위치 | |
#
# 이 표의 핵심은 **연속체와 발생체 사이의 관계가 엄격히 구분**된다는 것입니다. 사물은 과정의 '부분'이 아니라 과정에 '참여'합니다. 과정은 사물에 '위치'하지 않고 공간 영역을 '점유'합니다.

# %% [markdown]
# ## 4. 실습 1: 관계의 범주 제약 검사기
#
# 지식 그래프의 트리플이 위 관계의 도메인·레인지 제약을 지키는지 검사해 봅시다. 실무 온톨로지 리뷰에서 가장 자주 쓰는 점검 중 하나입니다.

# %%
PARENT = {}
for parent, children in BFO.items():
    for c in children:
        PARENT[c.split(" (")[0]] = parent.split(" (")[0]

def is_a(cat, target):
    while cat:
        if cat == target: return True
        cat = PARENT.get(cat)
    return False

RELATIONS = {
    "participates_in":   ("continuant", "process"),
    "bearer_of":         ("independent continuant", "specifically dependent continuant"),
    "realizes":          ("process", "realizable entity"),
    "continuant_part_of": ("continuant", "continuant"),
    "occurrent_part_of": ("occurrent", "occurrent"),
    "located_in":        ("independent continuant", "independent continuant"),
    "is_concretized_as": ("generically dependent continuant", "specifically dependent continuant"),
}

category_of = {
    "saw1": "object", "kim": "object", "pipe7": "object", "containment": "site",
    "op1": "process", "decommissioning_project": "process",
    "saw1_mass": "quality", "bead_cutting_function": "function", "kim_supervisor_role": "role",
    "procedure_PRO-CUT-012": "generically dependent continuant",
    "printout_pattern_1": "quality",
}

triples = [
    ("saw1", "participates_in", "op1"),
    ("op1", "occurrent_part_of", "decommissioning_project"),
    ("saw1", "bearer_of", "saw1_mass"),
    ("op1", "realizes", "bead_cutting_function"),
    ("procedure_PRO-CUT-012", "is_concretized_as", "printout_pattern_1"),
    ("saw1", "located_in", "containment"),
    # 흔한 모델링 오류들
    ("saw1", "occurrent_part_of", "op1"),          # 사물이 과정의 '부분'?
    ("op1", "located_in", "containment"),           # 과정이 장소에 '위치'?
    ("kim_supervisor_role", "participates_in", "op1"),  # 형식상 통과하지만 의도와 어긋나는 표현
    ("saw1_mass", "bearer_of", "saw1"),             # 방향이 거꾸로
]

for s, p, o in triples:
    dom, rng = RELATIONS[p]
    ok_s, ok_o = is_a(category_of[s], dom), is_a(category_of[o], rng)
    if ok_s and ok_o:
        print(f"✔ {s} {p} {o}")
    else:
        why = []
        if not ok_s: why.append(f"주어 {s}({category_of[s]})는 {dom}이 아님")
        if not ok_o: why.append(f"목적어 {o}({category_of[o]})는 {rng}이 아님")
        print(f"✘ {s} {p} {o}   ← {'; '.join(why)}")

# %% [markdown]
# **결과 해석.**
# - `saw1 occurrent_part_of op1`: 톱은 작업의 부분이 아니라 작업에 **참여**합니다. 일상어 "작업에 톱이 들어간다"를 그대로 옮기면 생기는 오류입니다.
# - `op1 located_in containment`: 과정은 BFO에서 `occurs_in`(일어난다) 관계로 장소와 연결합니다. located_in은 독립 연속체끼리의 관계입니다.
# - `kim_supervisor_role participates_in op1`: 검사기는 **통과**시켰습니다. BFO 2020은 특정 의존 연속체도 과정에 참여할 수 있게 허용하기 때문입니다.
#   그러나 의도한 뜻이 "김 기사가 감독자로서 작업에 참여했다"라면 더 정확한 표현은 `kim participates_in op1` + `op1 realizes kim_supervisor_role`입니다.
#   **범주 제약 검사는 명백한 오류만 잡아 줄 뿐, 의도에 맞는 표현인지는 사람이 판단해야 합니다.**
# - `saw1_mass bearer_of saw1`: 방향이 거꾸로입니다. 담지자는 톱입니다.

# %% [markdown]
# ## 5. 실습 2: 도메인 용어를 BFO에 정렬하는 결정 절차
#
# 새 용어를 BFO 어디에 둘지 정하는 질문들을 BFO 교재(Arp, Smith & Spear, 2015)의 권고에 따라 결정 트리로 만듭니다.
# 질문 순서가 중요합니다. 가장 큰 갈림길(연속체/발생체)부터 묻습니다.

# %%
def align_to_bfo(a: dict) -> str:
    """
    질문 (예=True):
      unfolds_in_time    : 시간 속에서 펼쳐지며 시간적 부분이 있는가? (시작·중간·끝이 있는가)
      is_instantaneous   : (발생체라면) 길이가 없는 순간적 경계인가?
      depends_on_bearer  : 다른 무언가에 기대어서만 존재하는가?
      copyable           : (의존적이라면) 같은 것이 여러 담지자에 복사될 수 있는가?
      realized_in_process: (특정 의존적이라면) 어떤 과정 속에서 '실현'되는가?
      from_context       : (실현 가능자라면) 담지자의 물리적 구성이 아니라 외부 맥락 때문인가?
      designed_purpose   : (성향이라면) 설계·진화된 목적이 있는가?
      has_matter         : (독립적이라면) 물질을 부분으로 갖는가?
      single_unity       : (물질적이라면) 인과적으로 통일된 하나의 온전한 것인가?
      fiat_boundary      : (물질적이라면) 물리적 경계 없이 그어서 정한 부분인가?
    """
    if a.get("unfolds_in_time"):
        return "process boundary" if a.get("is_instantaneous") else "process"
    if a.get("depends_on_bearer"):
        if a.get("copyable"):
            return "generically dependent continuant (정보 내용 등)"
        if a.get("realized_in_process"):
            if a.get("from_context"):
                return "role"
            return "function" if a.get("designed_purpose") else "disposition"
        return "quality"
    if a.get("has_matter"):
        if a.get("fiat_boundary"):
            return "fiat object part"
        return "object" if a.get("single_unity") else "object aggregate"
    return "immaterial entity (site 등)"

terms = {
    "다이아몬드 와이어 톱 1호기":  dict(has_matter=True, single_unity=True),
    "콘크리트 블록 절단 작업":      dict(unfolds_in_time=True),
    "절단 작업의 시작 순간":        dict(unfolds_in_time=True, is_instantaneous=True),
    "와이어의 장력":                dict(depends_on_bearer=True),
    "비드의 절삭 기능":             dict(depends_on_bearer=True, realized_in_process=True, designed_purpose=True),
    "강철의 방사화되는 경향":       dict(depends_on_bearer=True, realized_in_process=True),
    "작업자의 감독자 역할":         dict(depends_on_bearer=True, realized_in_process=True, from_context=True),
    "강관의 방사성 폐기물 지위":    dict(depends_on_bearer=True, realized_in_process=True, from_context=True),
    "절단 절차서의 내용":           dict(depends_on_bearer=True, copyable=True),
    "해체 폐기물 드럼 더미":        dict(has_matter=True, single_unity=False),
    "압력용기의 상부 절단 구간":    dict(has_matter=True, fiat_boundary=True),
    "격납건물 내부 공간":           dict(),
    "작업팀 A":                     dict(has_matter=True, single_unity=False),
}
for t, ans in terms.items():
    print(f"{t:18s} → {align_to_bfo(ans)}")

# %% [markdown]
# 몇 가지 판단을 짚어 봅시다.
# - **"절단 절차서"**: 종이 문서 한 부는 object지만, 그 **내용**은 일반 의존 연속체입니다. 같은 내용이 PDF, 종이, 서버에 있어도 하나의 내용입니다. 데이터 모델에서 '문서'와 '문서 사본'을 분리하는 근거입니다.
# - **"작업팀 A"**: 사람들의 모임이므로 object aggregate입니다. 그러나 팀은 구성원이 바뀌어도 같은 팀으로 남습니다. 이 동일성을 중시한다면 팀을 사회적 실체(조직)로 따로 다루기도 합니다. BFO 자체는 사회적 실체를 직접 다루지 않아, 상위 온톨로지 사이의 차이가 드러나는 지점입니다.
# - **"폐기물 지위"**: 역할로 분류되었습니다. 11장에서 본 대로, 폐기물을 종류(클래스)가 아니라 역할로 두면 규제 판정이 바뀌어도 대상의 종류는 그대로 유지됩니다. 18장 OntoClean이 이 판단을 형식적으로 뒷받침합니다.

# %% [markdown]
# ## 6. 실습 3: 정렬 결과를 서술논리로 확인하기
#
# 정렬된 범주가 서로 겹치지 않는다는 BFO의 공리(예: 연속체와 발생체는 서로소)를 넣으면, 잘못된 다중 분류를 추론기로 잡아낼 수 있습니다.
# 16장의 타블로 추론기를 간단히 다시 써서 확인해 봅시다. 여기서는 개념 수준 만족 가능성만 확인하면 되므로 핵심만 옮깁니다.

# %%
def sat(concepts, tbox):
    """원자 개념들의 집합이 TBox(서로소·포함만 있는 단순 TBox)와 함께 만족 가능한지 검사."""
    label = set(concepts)
    changed = True
    while changed:
        changed = False
        for (kind, a, b) in tbox:
            if kind == "sub" and a in label and b not in label:
                label.add(b); changed = True
    for (kind, a, b) in tbox:
        if kind == "disjoint" and a in label and b in label:
            return False, (a, b), label
    return True, None, label

BFO_TBOX = [
    ("sub", "object", "material entity"), ("sub", "material entity", "independent continuant"),
    ("sub", "independent continuant", "continuant"), ("sub", "role", "realizable entity"),
    ("sub", "realizable entity", "specifically dependent continuant"),
    ("sub", "specifically dependent continuant", "continuant"),
    ("sub", "process", "occurrent"),
    ("disjoint", "continuant", "occurrent"),
    ("disjoint", "independent continuant", "specifically dependent continuant"),
]
# 도메인 클래스의 정렬
DOMAIN = [("sub", "WireSaw", "object"), ("sub", "CuttingOperation", "process"),
          ("sub", "WasteStatus", "role"), ("sub", "SteelPipe", "object")]

for combo in [{"WireSaw"}, {"WireSaw", "CuttingOperation"}, {"SteelPipe", "WasteStatus"}]:
    ok, clash, _ = sat(combo, BFO_TBOX + DOMAIN)
    print(f"{str(sorted(combo)):35s} → {'가능' if ok else f'불가능: {clash[0]} 와 {clash[1]} 는 서로소'}")

# %% [markdown]
# "강관이면서 폐기물 지위인 것"은 만족 불가능합니다. 물체(독립 연속체)와 역할(특정 의존 연속체)은 서로소이기 때문입니다.
# 즉 BFO에 정렬해 두면, "pipe7은 SteelPipe이고 WasteStatus다"라는 데이터가 들어왔을 때 **추론기가 모순으로 알려 줍니다.** 올바른 표현은 "pipe7은 SteelPipe이고, 어떤 WasteStatus의 담지자다"입니다(24장, 28장에서 OWL로 실제로 확인).

# %% [markdown]
# ## 7. BFO와 DOLCE
#
# 또 하나의 대표적 상위 온톨로지 DOLCE(Descriptive Ontology for Linguistic and Cognitive Engineering, Guarino·Masolo 등)와 비교하면 BFO의 성격이 더 분명해집니다.
#
# | | BFO | DOLCE |
# |---|---|---|
# | 철학적 입장 | 실재론: 과학이 발견하는 실제 종류 | 기술적(descriptive): 언어와 인지가 드러내는 범주 |
# | 최상위 구분 | 연속체 / 발생체 | 지속자(endurant) / 영속자(perdurant) / 성질 / 추상 |
# | 성질 | 담지자에 의존하는 quality | quality + 그 값이 놓이는 **성질 공간(quale)** 구분 |
# | 사회적 실체 | 직접 다루지 않음 | 사회적 대상, 역할 등을 확장 모듈로 |
# | 추상적 대상 | 다루지 않음 (수, 집합 없음) | 추상(abstract) 범주 있음 |
# | 주 사용처 | 생의학(OBO), 국방, 산업(IOF) | 언어 자원, 지식 공학, 일부 산업 |
#
# 04장의 칸트 논쟁(범주는 세계의 구조인가, 인식의 틀인가)이 두 온톨로지의 차이로 이어진 셈입니다.
# 어느 쪽을 쓰든, **같은 프로젝트 안에서는 하나를 일관되게** 쓰는 것이 중요합니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. 상위 온톨로지는 **모든 영역에 공통인 범주**를 미리 합의해 도메인 온톨로지들을 연결한다. (후설의 형식 존재론)
# 2. BFO: 실재론, **연속체/발생체** 공존, **독립/특정 의존/일반 의존** 구분, 최소주의. ISO/IEC 21838-2 국제표준.
# 3. 독립 연속체(object, aggregate, fiat part, site), 특정 의존(quality, role, disposition, function), 일반 의존(정보 내용), 발생체(process, boundary).
# 4. 관계는 범주 제약을 가진다. **사물은 과정에 참여**하고, **과정이 실현 가능자를 실현**하며, **담지자가 성질을 지닌다.**
# 5. 정렬 결정 절차: 시간적 부분? → 의존? → 복사 가능? → 실현? → 외부 맥락? → 목적? → 물질? → 통일성?
# 6. BFO의 서로소 공리 덕분에 잘못된 다중 분류(물체이면서 역할)를 추론기가 잡아낸다.
#
# ## 생각해 볼 질문
#
# 1. "원자력 발전소"는 BFO에서 무엇인가? 건물들의 모임(object aggregate)? 하나의 object? 또는 조직(사회적 실체)? 목적에 따라 답이 달라지는가?
# 2. BFO에는 수(number)나 집합이 없다. 측정값 "500 kg"의 '500'은 BFO 체계에서 어떻게 다뤄야 할까? (힌트: 측정 데이터는 정보 내용 개체, IAO의 measurement datum)
#
# ## 연습문제
#
# **문제 17-1.** 해체 영역의 용어 10개(예: 제염 작업, 방사선 작업 허가서, 차폐 기능, 작업자 피폭선량, 절단 경로 계획, 원격 조작 콘솔)를 골라 `align_to_bfo`로 정렬하고, 직관과 다른 결과가 나온 항목의 이유를 적으세요.
#
# **문제 17-2.** `RELATIONS`에 `occurs_in`(과정 → site/독립 연속체)을 추가하고, 4절의 잘못된 트리플 `op1 located_in containment`를 올바르게 고쳐 검사를 통과시키세요.
#
# **문제 17-3.** `BFO_TBOX`에 `("disjoint", "object", "object aggregate")`를 추가했을 때, "작업팀 A"를 object로도 aggregate로도 정렬한 데이터가 모순으로 잡히는지 확인하세요.

# %%
# 문제 17-1 ~ 17-3 풀이 공간
