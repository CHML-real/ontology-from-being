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
# # 11. 의존, 성질, 사건 — 사물이 아닌 것들의 존재론
#
# **학습 목표**
# - **존재론적 의존**의 종류(특정 의존 / 일반 의존)를 구분하고, 의존 관계 그래프로 '고아' 데이터를 찾을 수 있다.
# - 성질을 성질(quality), 성향(disposition), 기능(function), 역할(role)로 나누는 기준을 이해한다.
# - 데이비슨의 **사건 의미론**이 왜 강력한지, 수식어 생략 추론으로 직접 확인한다.
# - 사물(연속체)과 사건(발생체)의 관계인 **참여(participation)**를 모델링한다.
#
# ---
#
# ## 들어가며
#
# 지금까지 주로 '사물'(톱, 배관, 사람)을 다뤘습니다. 하지만 현실 데이터의 대부분은 사물이 아닌 것들에 관한 것입니다.
# - 톱의 **무게**, 배관의 **방사화 준위** — 성질
# - 비드의 **절삭 기능**, 강철의 **방사화되는 경향** — 성향과 기능
# - 김 기사의 **작업 감독자 역할** — 역할
# - 12월 1일의 **절단 작업**, 정기 **점검** — 사건
#
# 이것들은 모두 **다른 무언가에 기대어** 존재합니다. 무게는 톱 없이 없고, 절단 작업은 자르는 장비와 잘리는 대상 없이 없습니다.
# 03장에서 아리스토텔레스의 '안에 있음'으로 이 의존을 처음 봤습니다. 이 장에서는 의존을 정밀하게 나누고, 사건이라는 특별한 존재자를 다룹니다.
# 이 장은 Part I의 마지막이며, 17장 BFO의 범주 대부분이 여기서 미리 등장합니다.

# %% [markdown]
# ## 1. 존재론적 의존
#
# **x가 y에 존재론적으로 의존한다** = y가 없으면 x도 있을 수 없다.
#
# 이 정의를 조금 더 나누면 두 종류가 나옵니다.
#
# - **특정 의존 (specific / rigid dependence)**: x는 **바로 그 y**가 있어야 존재한다.
#   이 톱의 이 무게는 **이 톱**이 있어야 존재합니다. 다른 톱으로 옮겨 갈 수 없습니다.
#   → 17장 BFO의 **특정 의존 연속체(specifically dependent continuant)**: quality, disposition, function, role
#
# - **일반 의존 (generic dependence)**: x는 **어떤 Y 종류의 것이든 하나**가 있으면 존재한다.
#   절단 절차서 PRO-CUT-012의 **내용**은 어떤 매체(종이, PDF, 서버)든 하나에 담겨 있으면 존재합니다. 한 부를 태워도 다른 사본이 있으면 내용은 그대로입니다.
#   → BFO의 **일반 의존 연속체(generically dependent continuant)**: 정보 내용, 설계, 절차
#
# 후설은 『논리 연구』에서 이런 의존을 '기초 지음(foundation, Fundierung)'이라 부르며 형식 존재론의 핵심 개념으로 다뤘습니다.

# %% [markdown]
# ### 실습 1: 의존 그래프와 연쇄 삭제
#
# 데이터베이스의 '외래 키 연쇄 삭제(cascade delete)'는 사실 특정 의존을 구현한 것입니다.
# 일반 의존은 연쇄 삭제로는 표현이 안 됩니다. 마지막 사본이 사라질 때만 사라져야 하기 때문입니다.

# %%
entities = {
    "saw1": "object", "pipe7": "object", "kim": "object",
    "paper_copy_1": "object", "pdf_copy_2": "object",
    "saw1_mass": "quality", "pipe7_activation": "quality",
    "kim_supervisor_role": "role",
    "PRO-CUT-012_content": "information",
}
specific_dep = {             # 종속자 → 바로 그 담지자
    "saw1_mass": "saw1",
    "pipe7_activation": "pipe7",
    "kim_supervisor_role": "kim",
}
generic_dep = {              # 종속자 → 담지자 후보들(하나라도 있으면 됨)
    "PRO-CUT-012_content": {"paper_copy_1", "pdf_copy_2"},
}

def remove(entities, gone):
    alive = {e for e in entities if e not in gone}
    changed = True
    while changed:
        changed = False
        for dep, bearer in specific_dep.items():
            if dep in alive and bearer not in alive:
                alive.discard(dep); changed = True
        for dep, bearers in generic_dep.items():
            if dep in alive and not (bearers & alive):
                alive.discard(dep); changed = True
    return alive

for gone in [{"saw1"}, {"paper_copy_1"}, {"paper_copy_1", "pdf_copy_2"}, {"kim"}]:
    alive = remove(entities, gone)
    lost = sorted(set(entities) - alive - gone)
    print(f"{str(sorted(gone)):35s} 제거 → 함께 사라진 것: {lost if lost else '없음'}")

# %% [markdown]
# **결과 읽기.**
# - saw1을 폐기하면 saw1의 무게(quality)도 사라집니다 — 특정 의존.
# - 종이 사본 하나를 없애도 절차서 내용은 남습니다. 두 사본을 모두 없애야 내용이 사라집니다 — 일반 의존.
# - 김 기사가 퇴직하면 그의 감독자 역할도 사라집니다. 그러나 **'감독자'라는 직위**(조직도의 자리)는 남아서 다른 사람이 맡을 수 있습니다. 개별 역할(role)과 조직의 직위(position)를 구분해야 하는 이유입니다.

# %% [markdown]
# ## 2. 성질의 네 종류: 성질 · 성향 · 기능 · 역할
#
# 특정 의존 연속체는 다시 나뉩니다. 이 구분은 17장(BFO)과 18장(OntoClean)의 핵심이므로 여기서 충분히 익혀 둡시다.
#
# **성질 (quality)** — 항상 '드러나 있는' 특징. 실현될 필요가 없습니다.
# 예: 톱의 무게, 배관의 온도, 벽의 두께.
#
# **실현 가능자 (realizable)** — 어떤 **과정** 속에서 '실현'되는 특징. 실현되지 않아도 가지고 있습니다.
#
# - **성향 (disposition)**: 담지자의 **물리적 구성** 때문에 가지는 경향. 구성이 바뀌어야 사라집니다.
#   예: 유리의 깨지기 쉬움(깨지는 과정에서 실현), 강철의 방사화되는 경향(중성자 조사 과정에서 실현).
# - **기능 (function)**: **설계나 진화된 목적**이 있는 성향.
#   예: 다이아몬드 비드의 절삭 기능, 심장의 혈액 순환 기능. 비드가 지금 아무것도 자르지 않아도, 망가져서 자를 수 없게 되어도(기능 장애) 기능은 '비드가 하라고 만들어진 것'으로 남습니다.
# - **역할 (role)**: 담지자의 구성이 아니라 **외부 상황(사회적·제도적 맥락)** 때문에 가지는 것. 담지자가 물리적으로 전혀 바뀌지 않고도 얻거나 잃을 수 있습니다.
#   예: 김 기사의 감독자 역할(발령), 강관의 '방사성 폐기물' 지위(규제 판정), 로봇의 '예비 장비' 역할.
#
# 판정 질문을 순서대로 정리하면 이렇습니다.

# %%
def classify_dependent(q):
    """q: 판정 질문에 대한 답(예/아니오) 사전."""
    if not q.get("realized_in_process"):
        return "성질 (quality)"
    if q.get("from_external_context"):
        return "역할 (role)"
    if q.get("has_design_purpose"):
        return "기능 (function)"
    return "성향 (disposition)"

cases = {
    "톱의 무게":                    {},
    "배관의 표면 오염 준위":          {},
    "강철의 방사화되는 경향":         {"realized_in_process": True},
    "콘크리트의 균열 가능성":         {"realized_in_process": True},
    "다이아몬드 비드의 절삭 기능":    {"realized_in_process": True, "has_design_purpose": True},
    "집진기의 분진 포집 기능":        {"realized_in_process": True, "has_design_purpose": True},
    "김 기사의 작업 감독자 역할":     {"realized_in_process": True, "from_external_context": True},
    "강관의 방사성 폐기물 지위":      {"realized_in_process": True, "from_external_context": True},
}
for name, q in cases.items():
    print(f"{name:20s} → {classify_dependent(q)}")

# %% [markdown]
# **왜 이렇게까지 나눠야 할까요?** 데이터의 **변화 패턴**이 다르기 때문입니다.
#
# | 종류 | 언제 바뀌나 | 데이터에서의 의미 |
# |---|---|---|
# | 성질 | 측정할 때마다 (값이 변함) | 측정 이력이 필요 (03장) |
# | 성향 | 물리적 구성이 바뀔 때 | 재료 정보에서 추론 가능 |
# | 기능 | 거의 안 바뀜 (설계로 고정) | 장비 종류 정의의 일부 |
# | 역할 | 행정 결정으로 언제든 | 시작·종료 시점, 결정 근거 문서가 필요 |
#
# 특히 '방사성 폐기물'을 강관의 **종류**(클래스)로 두면, 규제 기준이 바뀌어 폐기물에서 해제될 때 강관이 '다른 종류의 것'이 되는 이상한 일이 생깁니다.
# **역할**로 두면, 강관은 그대로이고 역할만 끝납니다. 28장 캡스톤의 핵심 설계 결정이 여기서 나옵니다.

# %% [markdown]
# ## 3. 사건: 데이비슨의 사건 의미론
#
# 다음 문장들을 봅시다.
#
# 1. 김 기사가 벽을 잘랐다.
# 2. 김 기사가 벽을 톱으로 잘랐다.
# 3. 김 기사가 벽을 톱으로 격납건물에서 잘랐다.
# 4. 김 기사가 벽을 톱으로 격납건물에서 어제 잘랐다.
#
# 4가 참이면 3, 2, 1이 모두 참입니다(수식어를 빼도 참). 그런데 이 추론을 논리로 어떻게 보장할까요?
#
# **방법 A: 다항 술어.** 각 문장을 다른 개수의 인자를 가진 술어로 씁니다.
# Cut₂(kim, wall), Cut₃(kim, wall, saw), Cut₄(kim, wall, saw, containment), Cut₅(kim, wall, saw, containment, yesterday)
# → 이 술어들은 **서로 다른 술어**라서, Cut₅에서 Cut₂가 따라 나온다는 것을 논리가 알 방법이 없습니다. 규칙을 일일이 추가해야 합니다.
#
# **방법 B: 데이비슨 (1967).** 문장이 **사건 e의 존재**를 말한다고 봅니다.
# 4 = ∃e (Cutting(e) ∧ agent(e, kim) ∧ patient(e, wall) ∧ instrument(e, saw) ∧ location(e, containment) ∧ time(e, yesterday))
# → 1~3은 이 연언에서 **항목을 뺀 것**이므로, 연언 소거 규칙만으로 자동으로 따라 나옵니다.
#
# 08장 콰인의 기준으로 보면, 방법 B는 **사건의 존재에 개입**하는 대가로 이 추론력을 얻습니다.

# %% [markdown]
# ### 실습 2: 두 방법의 추론 비교

# %%
# 방법 A: 다항 술어 — 사실을 튜플로 저장
facts_A = {("Cut5", "kim", "wall3", "saw1", "containment", "2026-12-18")}

def ask_A(query):
    return query in facts_A

print("[방법 A] Cut5(...) 질의:", ask_A(("Cut5", "kim", "wall3", "saw1", "containment", "2026-12-18")))
print("[방법 A] '김 기사가 벽을 잘랐다' Cut2(kim, wall3):", ask_A(("Cut2", "kim", "wall3")), "← 규칙 없이는 모른다")

# %%
# 방법 B: 사건을 개체로 — 사실은 (사건, 역할, 값)의 집합
facts_B = {
    ("e1", "type", "Cutting"), ("e1", "agent", "kim"), ("e1", "patient", "wall3"),
    ("e1", "instrument", "saw1"), ("e1", "location", "containment"), ("e1", "time", "2026-12-18"),
}

def ask_B(event_type, **roles):
    """'이런 조건을 만족하는 사건이 있는가?' — 조건은 연언이므로 일부만 물어도 된다."""
    events = {e for (e, p, v) in facts_B if p == "type" and v == event_type}
    for e in events:
        if all((e, r, v) in facts_B for r, v in roles.items()):
            return True, e
    return False, None

print("[방법 B] 김 기사가 벽을 잘랐다:", ask_B("Cutting", agent="kim", patient="wall3"))
print("[방법 B] 톱으로 잘랐다:", ask_B("Cutting", agent="kim", patient="wall3", instrument="saw1"))
print("[방법 B] 격납건물에서 잘랐다:", ask_B("Cutting", location="containment"))
print("[방법 B] 플라즈마 토치로 잘랐다:", ask_B("Cutting", instrument="torch1"))

# %% [markdown]
# 방법 B에서는 **어떤 조합의 수식어로 물어도** 별도 규칙 없이 답이 나옵니다.
# 그리고 나중에 "절단 면적 2.5m²", "작업 허가 번호 WP-331" 같은 정보를 추가해도 기존 질의가 깨지지 않습니다. 사건에 속성 하나를 더 매달 뿐입니다.
#
# 이것이 19~21장(RDF)에서 n항 관계를 표현할 때 **사건(또는 관계 자체)을 노드로 세우는** 이유입니다.
# RDF는 이항 관계(트리플)만 허용하므로, 5항 관계 Cut₅는 표현할 수 없지만, 사건 노드 + 트리플 6개로는 표현할 수 있습니다.

# %% [markdown]
# ## 4. 사물과 사건의 관계: 참여
#
# 사건(발생체)과 사물(연속체)은 **참여(participation)**로 연결됩니다.
# 위의 agent, patient, instrument는 모두 '참여'의 세부 유형입니다. 언어학에서는 이것을 **의미역(thematic role)**이라고 부릅니다.
#
# | 의미역 | 뜻 | 예 |
# |---|---|---|
# | 행위자 (agent) | 의도를 가지고 사건을 일으킴 | 김 기사 |
# | 피동자 (patient) | 사건으로 변화를 겪음 | 벽 |
# | 도구 (instrument) | 사건에 쓰임 | 톱 |
# | 산출물 (product/result) | 사건으로 생겨남 | 폐기물 조각 |
# | 장소 (location) | 사건이 일어난 곳 | 격납건물 |
#
# 사건을 중심으로 데이터를 모으면 "saw1이 참여한 모든 사건"처럼 **사물의 이력**을 자연스럽게 조회할 수 있습니다.

# %%
events = [
    {"id": "e1", "type": "Cutting",    "agent": "kim", "patient": "wall3", "instrument": "saw1", "product": ["wp1", "wp2"]},
    {"id": "e2", "type": "Inspection", "agent": "lee", "patient": "saw1"},
    {"id": "e3", "type": "Cutting",    "agent": "kim", "patient": "pipe7", "instrument": "saw1", "product": ["wp3"]},
    {"id": "e4", "type": "WireChange", "agent": "park", "patient": "saw1", "instrument": "wrench2"},
]

def history_of(thing):
    out = []
    for e in events:
        for role in ["agent", "patient", "instrument"]:
            if e.get(role) == thing:
                out.append((e["id"], e["type"], role))
        if thing in e.get("product", []):
            out.append((e["id"], e["type"], "product"))
    return out

for thing in ["saw1", "kim", "wp1"]:
    print(f"{thing}의 이력:")
    for eid, etype, role in history_of(thing):
        print(f"   {eid} {etype:10s} 에서 {role}")

# %% [markdown]
# saw1은 두 번은 도구로, 두 번은 피동자(점검 대상, 와이어 교체 대상)로 참여했습니다.
# wp1(폐기물 조각)은 e1의 산출물로 **생겨났습니다**. 폐기물 추적에서 "이 조각은 어느 작업에서, 어느 구성품을 잘라서 나왔나"를 묻는 것이 이 참여 관계를 따라가는 것입니다.

# %% [markdown]
# ## 5. 사건의 동일성
#
# 10장의 교훈("동일성 없이는 존재자도 없다")을 사건에 적용하면 어려운 질문이 생깁니다.
# "브루투스가 카이사르를 찔렀다"와 "브루투스가 카이사르를 죽였다"는 같은 사건인가?
#
# - **데이비슨**: 사건은 **같은 원인과 결과**를 가지면 같다(나중에는 같은 시공간 영역이면 같다고 수정).
# - **김재권**: 사건은 (대상, 속성, 시간)의 삼중체다. 속성이 다르면(찌름 ≠ 죽임) 다른 사건이다. 사건이 아주 많아진다.
#
# 실무에서는 **업무상 동일성 기준**을 정해야 합니다. 예: "작업 허가 번호 하나 = 작업 사건 하나", "절단 대상이 바뀌면 새 작업 사건".
# 이것을 정하지 않으면 같은 작업이 두 번 기록되거나, 다른 작업이 하나로 합쳐집니다.

# %% [markdown]
# ## Part I 마무리
#
# 01~11장에서 다룬 철학적 구분을 한 장으로 정리합니다. 이 구분들이 Part II~IV의 모든 설계 판단의 근거가 됩니다.
#
# | 장 | 구분 | 이후의 모습 |
# |---|---|---|
# | 01 | 존재는 성질이 아니라 양화 | ABox에 넣느냐 마느냐 (14장) |
# | 02 | 개념화 vs 명세, 공리가 해석을 좁힌다 | 온톨로지의 정의 자체 |
# | 03 | 실체 vs 속성, 개별 vs 보편 | 개체/클래스, quality (17장) |
# | 04 | 범주와 배타성·망라성 | 분류 체계 점검, 불연접 공리 (23장) |
# | 05 | 유 + 종차, 원초적 용어 | 정의된 클래스 `equivalentClass` (15, 23장) |
# | 06 | 보편자의 지위 | 실재론 상위 온톨로지 (17장), 모든 모형 의미론 (13장) |
# | 07 | instance-of vs subclass-of | `rdf:type` vs `rdfs:subClassOf` (22장) |
# | 08 | 존재론적 개입 | 존재 제약 ∃r.C (13장), 이름 = 영역의 대상 (19장) |
# | 09 | 메레올로지 | 추이적 속성, 속성 사슬 (24장) |
# | 10 | 동일성 기준, 3D/4D | `owl:sameAs`, 함수적 속성 (24장), 연속체/발생체 (17장) |
# | 11 | 의존, 성질·역할, 사건 | BFO 범주 (17장), OntoClean 강성 (18장), 사건 노드 (21장) |
#
# ## 핵심 정리
#
# 1. **특정 의존**(바로 그 담지자 필요: 무게, 역할)과 **일반 의존**(어떤 담지자든 하나: 정보 내용)을 구분하라.
# 2. 실현 가능자는 근거에 따라 나뉜다: 물리적 구성 → **성향**, 설계 목적 → **기능**, 외부 맥락 → **역할**.
# 3. 역할을 종류(클래스)로 모델링하면 지위가 바뀔 때 대상의 종류가 바뀌는 오류가 생긴다.
# 4. **데이비슨의 사건 의미론**: 사건을 개체로 세우면 수식어 생략 추론이 자동으로 되고, 정보를 자유롭게 추가할 수 있다.
# 5. 사물과 사건은 **참여**(행위자, 피동자, 도구, 산출물)로 연결된다. 사물의 이력 = 참여한 사건들.
#
# ## 생각해 볼 질문
#
# 1. "점검 결과: 이상 없음"이라는 기록은 무엇에 대한 것인가? 점검 사건의 속성인가, 장비의 성질인가, 별도의 정보 개체(보고서)인가?
# 2. 강관의 '방사성 폐기물 지위'는 정말 역할인가? 방사화(성향의 실현 결과로 생긴 성질)에 근거를 두므로 성질에 가깝지 않은가? 두 측면을 어떻게 함께 표현할 수 있을까?
#
# ## 연습문제
#
# **문제 11-1.** `entities`에 "격납건물 안의 빈 공간(void_1)"을 추가하세요. 빈 공간은 무엇에 의존하는가? 특정 의존인가 일반 의존인가? `remove`가 올바르게 동작하도록 의존 관계를 추가하세요.
#
# **문제 11-2.** `facts_B`에 사건 e2("이 기사가 어제 격납건물에서 saw1을 점검했다")를 추가하고, "어제 격납건물에서 일어난 모든 사건"을 찾는 함수를 만드세요.
#
# **문제 11-3.** `history_of`를 확장해, 폐기물 조각 wp3이 **어느 구성품을 자른 결과인지**까지 거슬러 올라가는 함수 `origin_of(waste_piece)`를 만드세요.

# %%
# 문제 11-1 ~ 11-3 풀이 공간
