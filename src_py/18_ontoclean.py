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
# # 18. OntoClean — 형이상학으로 분류 체계를 검사하기
#
# **학습 목표**
# - OntoClean의 네 메타속성(**강성 R, 동일성 I, 통일성 U, 의존성 D**)을 정의와 예로 설명할 수 있다.
# - 메타속성 사이의 **포섭 제약**을 이해하고, 잘못된 is-a 관계를 자동으로 찾는 검사기를 구현한다.
# - 메타속성 조합으로 속성의 **종류**(유형, 역할, 단계, 혼합 등)를 판정하고, 분류 체계의 **뼈대(backbone)**를 추출한다.
# - 위반을 고치는 표준 전략(역할로 분리, 방향 뒤집기, 다중 상속 해소)을 적용해 본다.
#
# ---
#
# ## 들어가며
#
# 다음 분류 체계를 보세요. 어디가 잘못되었을까요?
#
# ```
# 장비 ─┬─ 와이어 톱
#       └─ 예비 장비 ── 와이어 톱 2호기의 모델
# 사람 ── 작업자 ── 감독자
# 방사성 폐기물 ─┬─ 강관
#               └─ 콘크리트 잔해
# ```
#
# 직관적으로는 그럴듯해 보입니다. 그러나 "강관은 방사성 폐기물의 한 종류"라면, 제염해서 폐기물에서 해제된 강관은 **강관이 아니게** 되는 걸까요?
# "와이어 톱은 장비의 한 종류"라면, 창고에 보관 중인 와이어 톱은?
#
# 2000년대 초 니콜라 구아리노(N. Guarino)와 크리스 웰티(C. Welty)는 이런 오류를 체계적으로 찾는 방법론 **OntoClean**을 제시했습니다.
# 핵심 아이디어: 각 클래스(속성)에 **형이상학적 성질(메타속성)**을 붙이고, is-a 관계가 이 메타속성들 사이의 **제약**을 지키는지 검사한다.
# 03장의 본질/우유성, 10장의 동일성, 09장의 통일성, 11장의 의존성이 모두 여기서 설계 도구가 됩니다.

# %% [markdown]
# ## 1. 강성 (Rigidity, R)
#
# **질문: 이 속성을 가진 것이, 존재하는 한 반드시 이 속성을 가져야 하는가?**
#
# - **+R (강성, rigid)**: 이 속성을 가진 모든 것은 그것을 **본질적으로** 가진다. 잃으면 존재하기를 멈춘다.
#   예: 사람, 와이어 톱, 강관. 소크라테스는 사람이기를 멈추면 소크라테스로서 존재하지 않습니다.
# - **~R (반강성, anti-rigid)**: 이 속성을 가진 모든 것은 그것을 **잃을 수 있다**.
#   예: 학생, 작업자, 감독자, 방사성 폐기물(지위). 모든 학생은 학생이 아니게 될 수 있습니다.
# - **-R (비강성, non-rigid)**: 어떤 것에게는 본질적이고 어떤 것에게는 아니다.
#   예: 단단함(다이아몬드에게는 본질적, 스펀지 케이크에게는 우연적).
#
# 양상 논리로 쓰면(□ = 반드시, ◇ = 가능하다):
# - +R: □∀x (φ(x) → □φ(x))
# - ~R: □∀x (φ(x) → ◇¬φ(x))
#
# 03장의 아리스토텔레스 구분으로 말하면, +R은 **제2실체(종류)**, ~R은 **우유성(지위·역할)**에 해당합니다.

# %% [markdown]
# ## 2. 동일성 (Identity, I)
#
# **질문: 이 속성이, 그 인스턴스들이 같은지 다른지 가리는 기준을 주는가?** (10장)
#
# - **+I**: 동일성 기준을 **가진다(carries)**. 상위 클래스에서 물려받았든 스스로 제공하든.
#   예: 사람(같은 사람인가?를 판단할 수 있음), 와이어 톱(일련번호, 연속성)
# - **+O**: 동일성 기준을 **스스로 제공한다(supplies)**. 상위 클래스에 없던 새 기준을 도입.
#   예: 사람은 +O(생물학적 연속성). 학생은 +I지만 -O(사람의 기준을 물려받을 뿐)
# - **-I**: 동일성 기준이 없다.
#   예: 빨간 것(빨간 사과와 빨간 차를 '빨간 것'으로서 세는 기준이 없음), 물질의 양
#
# 동일성 기준을 가진 클래스를 **분류어(sortal)**라고 합니다. "사과가 몇 개냐"는 셀 수 있지만 "빨간 것이 몇 개냐"는 무엇을 하나로 셀지부터 정해야 합니다.

# %% [markdown]
# ## 3. 통일성 (Unity, U)
#
# **질문: 이 속성의 인스턴스는 하나의 온전한 전체인가?** (09장의 합성 문제)
#
# - **+U**: 모든 인스턴스가 공통된 통일 기준으로 묶인 온전한 전체다. 예: 와이어 톱(기능적 통일), 사람(생물학적 통일)
# - **~U (반통일성)**: 인스턴스가 온전한 전체가 아니다. 예: 물질의 양(물 100리터), 콘크리트 잔해(덩어리일 수도, 가루일 수도)
# - **-U**: 일부는 전체이고 일부는 아니다.

# %% [markdown]
# ## 4. 의존성 (Dependence, D)
#
# **질문: 이 속성의 인스턴스가 존재하려면, 그것의 부분도 구성 요소도 아닌 다른 무언가가 반드시 있어야 하는가?** (11장의 외적 의존)
#
# - **+D**: 그렇다. 예: 학생(학교가 있어야), 작업자(고용주가 있어야), 방사성 폐기물(규제 판정과 발생 과정이 있어야)
# - **-D**: 아니다. 예: 사람, 강관

# %% [markdown]
# ## 5. 포섭 제약
#
# 상위 클래스 q가 하위 클래스 p를 포섭할 때(p ⊑ q, "모든 p는 q"), 다음이 성립해야 합니다.
#
# 1. **q가 ~R이면 p도 ~R이어야 한다.** → 반강성 클래스 아래에 강성 클래스를 둘 수 없다.
#    (모든 p가 본질적으로 p인데 p ⊑ q이고 q는 잃을 수 있다면… p를 잃지 않고 q를 잃는 것이 가능해져 p ⊑ q에 모순)
# 2. **q가 +I이면 p도 +I이어야 한다.** → 동일성 기준은 아래로 상속된다.
# 3. **q가 +U이면 p도 +U, q가 ~U이면 p도 ~U이어야 한다.**
# 4. **q가 +D이면 p도 +D이어야 한다.** → 외적 의존은 아래로 상속된다.
# 5. 서로 다른 동일성 기준을 가진 클래스 둘의 공통 하위 클래스는 있을 수 없다(**동일성 기준 충돌**).
#
# 1번이 가장 자주, 가장 중요하게 걸리는 제약입니다.

# %% [markdown]
# ## 6. 실습 1: OntoClean 검사기

# %%
META = {
    # 클래스: dict(R, I, O, U, D)   (O: 동일성 기준을 스스로 제공하는가)
    "Entity":            dict(R="+R", I="-I", O="-O", U="-U", D="-D"),
    "PhysicalObject":    dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "Person":            dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "Worker":            dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "Supervisor":        dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "Equipment":         dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "SpareEquipment":    dict(R="~R", I="+I", O="-O", U="+U", D="+D"),
    "WireSaw":           dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "SteelPipe":         dict(R="+R", I="+I", O="+O", U="+U", D="-D"),
    "RadioactiveWaste":  dict(R="~R", I="-I", O="-O", U="~U", D="+D"),
    "ConcreteDebris":    dict(R="+R", I="-I", O="-O", U="~U", D="-D"),
    "AmountOfMatter":    dict(R="+R", I="-I", O="-O", U="~U", D="-D"),
    "RedThing":          dict(R="-R", I="-I", O="-O", U="-U", D="-D"),
}

def ontoclean_check(subclass_of, meta=META):
    problems = []
    for p, q in subclass_of:
        mp, mq = meta[p], meta[q]
        if mq["R"] == "~R" and mp["R"] != "~R":
            problems.append(("강성", p, q, f"{p}({mp['R']}) ⊑ {q}({mq['R']}): 반강성 클래스 아래에 강성/비강성 클래스"))
        if mq["I"] == "+I" and mp["I"] != "+I":
            problems.append(("동일성", p, q, f"{p}({mp['I']}) ⊑ {q}({mq['I']}): 상위의 동일성 기준을 하위가 갖지 않음"))
        if (mq["U"] == "+U" and mp["U"] != "+U") or (mq["U"] == "~U" and mp["U"] != "~U"):
            problems.append(("통일성", p, q, f"{p}({mp['U']}) ⊑ {q}({mq['U']}): 통일성 불일치"))
        if mq["D"] == "+D" and mp["D"] != "+D":
            problems.append(("의존성", p, q, f"{p}({mp['D']}) ⊑ {q}({mq['D']}): 상위의 외적 의존성을 하위가 갖지 않음"))
    return problems

naive_hierarchy = [
    ("WireSaw", "Equipment"),
    ("SpareEquipment", "Equipment"),
    ("Supervisor", "Worker"),
    ("Person", "Worker"),                   # '모든 사람은 작업자'?
    ("SteelPipe", "RadioactiveWaste"),
    ("ConcreteDebris", "RadioactiveWaste"),
    ("Equipment", "PhysicalObject"),
]
for kind, p, q, msg in ontoclean_check(naive_hierarchy):
    print(f"[{kind}] {msg}")

# %% [markdown]
# ### 위반 해석
#
# - **WireSaw ⊑ Equipment** (강성, 의존성): 와이어 톱은 창고에 있어도, 아무도 쓰지 않아도 와이어 톱입니다(+R). '장비'는 **쓰임새에 따른 역할**입니다(~R). 역할 아래에 종류를 두면, 장비 역할을 잃는 순간 와이어 톱이 아니게 되는 셈입니다.
# - **Person ⊑ Worker** (강성, 의존성): 방향이 거꾸로입니다. "모든 작업자는 사람"(Worker ⊑ Person)이 맞습니다.
# - **SteelPipe ⊑ RadioactiveWaste** (강성, 통일성, 의존성): 서문의 질문 그대로입니다. 폐기물은 강관이 **가지는 지위**입니다.
# - **ConcreteDebris ⊑ RadioactiveWaste** (강성, 의존성): 콘크리트 잔해는 방사화되지 않은 것도 있습니다. 통일성(~U)은 일치하지만 강성이 걸립니다.
#
# 통과한 것도 보세요. **Supervisor ⊑ Worker**(반강성 아래 반강성), **Equipment ⊑ PhysicalObject**(강성 아래 반강성)는 허용됩니다. 모든 장비는 물체이지만, 물체가 모두 장비는 아니니까요.

# %% [markdown]
# ## 7. 메타속성 조합으로 속성의 종류 판정하기
#
# Guarino & Welty는 메타속성 조합에 따라 속성의 종류를 나눴습니다. 이 분류가 설계에서 각 클래스를 **어디에 둘지** 알려 줍니다.
#
# | 종류 | 메타속성 | 예 | 분류 체계에서의 자리 |
# |---|---|---|---|
# | **유형 (type)** | +O +I +R | 사람, 와이어 톱, 강관 | **뼈대**(backbone)의 핵심 |
# | **준유형 (quasi-type)** | -O +I +R | 무척추동물, 초식동물 | 뼈대 보조 |
# | **물질적 역할 (material role)** | -O +I ~R +D | 학생, 작업자, 장비, 감독자 | 유형 아래, 또는 역할로 분리 |
# | **단계 분류어 (phased sortal)** | -O +I ~R -D | 애벌레/나비, 어린이, 시공 중인 건물 | 유형 아래 (생애 단계) |
# | **혼합 (mixin)** | -I ~R 또는 -R | 고객(사람일 수도 회사일 수도) | 다중 상속으로 연결 |
# | **범주 (category)** | -I +R | 물질적 개체, 추상적 대상 | 최상위 (BFO 등) |
# | **속성 귀속 (attribution)** | -I -R -D | 빨간 것, 큰 것 | 클래스로 두지 말고 성질로 |

# %%
def property_kind(m):
    R, I, O, D = m["R"], m["I"], m["O"], m["D"]
    if I == "+I" and R == "+R":
        return "유형 (type)" if O == "+O" else "준유형 (quasi-type)"
    if I == "+I" and R == "~R":
        return "물질적 역할 (material role)" if D == "+D" else "단계 분류어 (phased sortal)"
    if I == "-I" and R == "+R":
        return "범주 (category)"
    if I == "-I" and R in ("~R", "-R") and D == "-D":
        return "속성 귀속 (attribution)"
    return "혼합 (mixin) / 기타"

for c, m in META.items():
    print(f"{c:17s} → {property_kind(m)}")

# %% [markdown]
# `Entity`, `ConcreteDebris`, `AmountOfMatter`는 '범주'로 나옵니다. 동일성 기준 없이 강성인 것, 즉 최상위 범주나 **물질의 종류**(콘크리트, 물)가 이 칸에 들어갑니다. 물질은 "몇 개"로 세지 않고 "얼마나"로 잽니다.
#
# `RedThing`은 '속성 귀속'으로 판정되었습니다. **빨간 것**을 클래스로 만들어 분류 체계에 넣는 대신, 대상이 가진 **색 성질(quality)**로 표현하라는 뜻입니다(03장 트로프, 17장 BFO quality).
# `RadioactiveWaste`는 혼합/기타로 나왔습니다. 동일성 기준이 없는 반강성 속성 — 강관일 수도, 콘크리트일 수도, 작업복일 수도 있는 것들에 붙는 **지위**입니다. 역할로 분리해야 한다는 신호입니다.

# %% [markdown]
# ## 8. 뼈대(backbone) 분류 체계
#
# OntoClean의 중요한 실천 권고: 분류 체계에서 **강성 분류어(+R +I)만으로 이루어진 뼈대**를 먼저 세우고, 역할·단계·귀속은 그 뼈대에 **곁가지로** 붙여라.
# 뼈대는 대상의 정체성(무엇인가)을 말하고, 곁가지는 대상의 상황(어떤 처지에 있나)을 말합니다.
# 대상은 평생 뼈대의 한 자리에 머물고, 곁가지 사이를 옮겨 다닙니다.

# %%
import networkx as nx
import matplotlib.pyplot as plt

fixed_hierarchy = [
    ("Person", "PhysicalObject"), ("WireSaw", "PhysicalObject"), ("SteelPipe", "PhysicalObject"),
    ("Worker", "Person"), ("Supervisor", "Worker"),
    ("Equipment", "PhysicalObject"), ("SpareEquipment", "Equipment"),
    ("ConcreteDebris", "AmountOfMatter"),
]
print("고친 계층 검사:", ontoclean_check(fixed_hierarchy) or "위반 없음 ✔")

backbone = [c for c in META if META[c]["R"] == "+R" and META[c]["I"] == "+I"]
print("뼈대 클래스(+R +I):", backbone)

G = nx.DiGraph(); G.add_edges_from(fixed_hierarchy)
colors = ["#a7d3e8" if n in backbone else "#f4c7a1" for n in G.nodes]
plt.figure(figsize=(8, 5))
pos = nx.spring_layout(G, seed=4, k=1.2)
nx.draw(G, pos, with_labels=True, node_color=colors, node_size=2400, font_size=8, arrows=True)
plt.title("Fixed hierarchy (blue: backbone rigid sortals, orange: roles/others)")
plt.show()

# %% [markdown]
# 그림에서 파란 노드(뼈대)는 대상이 무엇인지를, 주황 노드(Worker, Equipment 등)는 대상의 처지를 나타냅니다.
# Equipment가 여전히 PhysicalObject의 하위에 있는 것은 허용되지만, **WireSaw는 Equipment의 하위가 아니라 PhysicalObject의 하위**로 옮겨졌습니다.
# "이 와이어 톱은 지금 장비로 쓰인다"는 어떻게 표현할까요? 두 가지 방법이 있습니다.
# 1. 다중 분류: saw1 ∈ WireSaw, saw1 ∈ Equipment (Equipment를 반강성 클래스로 유지)
# 2. 역할 분리: saw1 ∈ WireSaw, saw1 bearer_of equipment_role_1 (BFO 방식, 17장)
#
# 2번이 더 엄격하고, 역할에 시작·종료 시점이나 근거 문서를 매달 수 있다는 장점이 있습니다(11장 2절).

# %% [markdown]
# ## 9. 실습 2: 위반 수정 제안
#
# 위반 종류별로 표준 수정 전략을 제안하는 함수를 만들어 봅시다.
# 강성 위반에는 두 가지 대표 처방이 있습니다. **역할로 분리**하거나, 단순히 **방향이 거꾸로** 적힌 것이면 뒤집습니다.
# 어느 쪽이 맞는지는 의미를 아는 사람이 판단해야 하므로, 함수는 제약을 통과하는 후보를 보여 줄 뿐입니다.

# %%
def suggest_fix(kind, p, q):
    mp, mq = META[p], META[q]
    if kind == "강성":
        reversed_ok = not ontoclean_check([(q, p)])
        msg = (f"역할로 분리: {p}를 {q} 아래에서 빼서 뼈대(예: PhysicalObject) 아래에 두고, "
               f"'{p}의 인스턴스 bearer_of {q}Role' 또는 다중 분류로 표현")
        if reversed_ok:
            msg += f"\n     (또는 방향 뒤집기 {q} ⊑ {p}가 제약을 통과함 — '모든 {q}는 {p}'가 의미상 참인지 확인)"
        return msg
    if kind == "동일성":
        return f"{p}에 동일성 기준이 없다면 {q}의 하위가 될 수 없음: {p}를 물질의 양 등 -I 범주 아래로 옮기기"
    if kind == "의존성":
        return f"{q}가 외적 의존(+D)이면 {q}는 역할일 가능성이 큼: 강성 위반과 함께 해결"
    if kind == "통일성":
        return f"{p}와 {q}의 통일성이 다름: 덩어리(~U)와 개체(+U)를 같은 계층에 섞지 않기"
    return "검토 필요"

seen = set()
for kind, p, q, msg in ontoclean_check(naive_hierarchy):
    if (p, q) in seen: continue
    seen.add((p, q))
    print(f"{p} ⊑ {q}\n   → {suggest_fix(kind, p, q)}")

# %% [markdown]
# ## 10. OntoClean의 한계와 의의
#
# **한계**
# - 메타속성 값을 붙이는 일 자체가 **철학적 판단**입니다. "방사성 폐기물은 정말 반강성인가? 고준위 폐기물은 사실상 영원히 폐기물 아닌가?" 같은 논쟁이 생깁니다.
# - 양상(□, ◇)에 대한 직관이 사람마다 다를 수 있습니다.
# - 대규모 온톨로지의 모든 클래스에 메타속성을 붙이는 것은 비용이 큽니다. 그래서 핵심 계층에만 적용하는 경우가 많습니다.
#
# **의의**
# - 2000년 넘은 형이상학적 구분(본질/우유성, 동일성, 통일성, 의존)이 **실제 설계 오류를 잡는 도구**가 됩니다.
# - 메타속성을 붙이는 과정에서 설계자가 "이 클래스는 정확히 무엇인가?"를 묻게 되어, 그 자체로 모델 품질이 올라갑니다.
# - BFO의 역할/물체 구분(17장), 28장 캡스톤의 '폐기물 지위' 설계가 모두 OntoClean의 결론과 일치합니다.

# %% [markdown]
# ## Part II 마무리
#
# 12~18장에서 철학의 구분을 계산 가능한 형식으로 옮기는 도구들을 갖췄습니다.
#
# - **12장 1차 논리**: 모형, 함축의 정의. 모든 추론의 기준
# - **13장 ALC**: 개념을 집합으로. ∀의 공허한 참
# - **14장 TBox/ABox**: 지식 베이스와 추론 과제. 열린 세계, UNA 없음
# - **15장 EL 분류기**: 정의가 분류를 만든다. 근거 추적
# - **16장 타블로**: 반례 모형을 만들어 보며 증명. 분기와 차단
# - **17장 BFO**: 모든 영역에 공통인 범주와 관계 제약
# - **18장 OntoClean**: 메타속성으로 분류 체계 검사
#
# Part III에서는 같은 일들을 W3C 표준(RDF, OWL, SHACL)과 실제 라이브러리로 합니다. 직접 만들어 본 덕분에, 표준 도구가 속에서 무엇을 하는지 알고 쓰게 될 것입니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. **강성(R)**: 잃으면 존재를 멈추는가(+R 종류) vs 잃을 수 있는가(~R 역할·지위).
# 2. **동일성(I/O)**: 같음의 기준을 가지는가/제공하는가. 분류어(sortal)의 조건.
# 3. **통일성(U)**: 온전한 전체인가. **의존성(D)**: 외부의 무언가가 반드시 있어야 하는가.
# 4. 핵심 제약: **반강성 클래스 아래에 강성 클래스를 둘 수 없다.** 동일성·통일성·의존성은 아래로 상속된다.
# 5. 조합으로 종류 판정: 유형, 준유형, 물질적 역할, 단계, 혼합, 범주, 속성 귀속.
# 6. **뼈대 = 강성 분류어(+R +I)**. 역할·단계·귀속은 곁가지로 붙이거나 역할 개체로 분리한다.
#
# ## 생각해 볼 질문
#
# 1. "학생"은 반강성이지만 "어린이"는 단계 분류어다. 둘 다 잃을 수 있는데 무엇이 다른가? (힌트: 의존성 D)
# 2. "원전 해체 대상 설비"라는 클래스를 만든다면 메타속성은 무엇인가? 이 클래스를 분류 체계의 어디에 두어야 할까?
#
# ## 연습문제
#
# **문제 18-1.** 다음 클래스에 메타속성을 붙이고 `property_kind`로 판정하세요: 고객(Customer), 제염된 강관(DecontaminatedPipe), 원격 조작 가능 장비(RemotelyOperable), 방사선 관리 구역(ControlledArea). 판정이 직관과 다른 것이 있나요?
#
# **문제 18-2.** `META`에 클래스 4개를 추가하고, 일부러 OntoClean 위반이 있는 계층을 만든 다음 검사기로 찾고 `suggest_fix`의 제안대로 고치세요.
#
# **문제 18-3.** 제약 5(서로 다른 동일성 기준을 가진 두 클래스의 공통 하위 클래스 금지)를 검사하는 기능을 추가하세요. 예: `Organization`(+O, 법인 등록번호로 동일성)과 `Person`(+O, 생물학적 연속성)의 공통 하위 클래스 `Customer`를 두면 경고.

# %%
# 문제 18-1 ~ 18-3 풀이 공간
