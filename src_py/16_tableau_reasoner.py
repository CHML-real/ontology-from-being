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
# # 16. 타블로 추론기 직접 구현하기 — 모형을 만들어 보며 증명하기
#
# **학습 목표**
# - 타블로(tableau) 알고리즘의 발상, 즉 **"만족시키는 모형을 실제로 만들어 보고, 실패하면 불가능"**을 이해한다.
# - ALC의 확장 규칙(⊓, ⊔, ∃, ∀)과 **충돌(clash)**, **분기와 되추적(backtracking)**을 구현한다.
# - TBox 공리를 다룰 때 무한히 커지는 문제를 **차단(blocking)**으로 해결하는 원리를 안다.
# - 포섭 검사를 만족 불가능성 검사로 바꿔 수행하고(C ⊑ D ⟺ C ⊓ ¬D 불가능), 완성된 타블로에서 **모형을 꺼내** 13장의 해석기로 검증한다.
#
# ---
#
# ## 들어가며
#
# 15장의 EL 분류기는 사실을 더하기만 했습니다. EL에는 "이것 **또는** 저것"(⊔)과 부정이 없어서 가능했습니다.
# 그런데 ALC에서는 "A ⊔ B인 것이 있다"면 A일 수도 B일 수도 있습니다. 어느 쪽인지 모르니 **경우를 나눠** 따져야 합니다.
#
# 타블로 알고리즘은 이렇게 생각합니다.
# > 개념 C가 만족 가능한지 알고 싶다. 그러면 C의 인스턴스 x를 하나 가정하고, C가 요구하는 것을 하나씩 **만들어 나가 보자**.
# > 끝까지 모순 없이 만들어지면 그것이 모형이고, C는 만족 가능하다.
# > 어떤 경우를 택해도 모순에 부딪히면 C는 만족 불가능하다.
#
# 12장에서 "Γ ⊨ φ ⟺ Γ ∪ {¬φ}가 만족 불가능"이라고 했습니다. 타블로는 이 오른쪽을 **반례 모형을 만들려는 시도**로 검사합니다. 반례를 만들 수 없으면 함축이 증명됩니다.
# HermiT, Pellet, FaCT++ 같은 OWL DL 추론기가 모두 이 방식의 정교한 변형입니다(24장에서 HermiT를 써 봅니다).

# %% [markdown]
# ## 1. 준비: 개념 표현과 NNF
#
# 13장의 개념 표현을 튜플로 간단히 다시 정의합니다. 타블로는 **부정 정규형(NNF)**에서 동작하므로 변환 함수도 함께 둡니다.

# %%
def atom(n): return ("atom", n)
def neg(c):  return ("not", c)
def conj(*cs):
    out = cs[0]
    for c in cs[1:]: out = ("and", out, c)
    return out
def disj(*cs):
    out = cs[0]
    for c in cs[1:]: out = ("or", out, c)
    return out
def some(r, c): return ("some", r, c)
def only(r, c): return ("only", r, c)
TOP, BOT = ("top",), ("bot",)

def nnf(C):
    k = C[0]
    if k in ("atom", "top", "bot"): return C
    if k in ("and", "or"): return (k, nnf(C[1]), nnf(C[2]))
    if k in ("some", "only"): return (k, C[1], nnf(C[2]))
    inner = C[1]; ik = inner[0]                    # k == "not"
    if ik == "atom": return C
    if ik == "top":  return BOT
    if ik == "bot":  return TOP
    if ik == "not":  return nnf(inner[1])
    if ik == "and":  return ("or", nnf(neg(inner[1])), nnf(neg(inner[2])))
    if ik == "or":   return ("and", nnf(neg(inner[1])), nnf(neg(inner[2])))
    if ik == "some": return ("only", inner[1], nnf(neg(inner[2])))
    if ik == "only": return ("some", inner[1], nnf(neg(inner[2])))

def show(C):
    k = C[0]
    if k == "atom": return C[1]
    if k == "top":  return "⊤"
    if k == "bot":  return "⊥"
    if k == "not":  return "¬" + show(C[1])
    if k == "and":  return f"({show(C[1])} ⊓ {show(C[2])})"
    if k == "or":   return f"({show(C[1])} ⊔ {show(C[2])})"
    if k == "some": return f"∃{C[1]}.{show(C[2])}"
    if k == "only": return f"∀{C[1]}.{show(C[2])}"

# %% [markdown]
# ## 2. 타블로의 구성 요소
#
# **완성 그래프(completion graph)**: 노드는 모형의 '대상', 간선은 역할 관계입니다.
# 각 노드 x는 **라벨 L(x)**(x가 속해야 하는 개념들의 집합)을 가집니다.
#
# 처음에는 노드 x₀ 하나, L(x₀) = {C}에서 시작해 다음 **확장 규칙**을 적용합니다.
#
# | 규칙 | 조건 | 동작 |
# |---|---|---|
# | ⊓-규칙 | C₁ ⊓ C₂ ∈ L(x) | C₁, C₂를 L(x)에 추가 |
# | ⊔-규칙 | C₁ ⊔ C₂ ∈ L(x), 둘 다 아직 없음 | **분기**: C₁을 넣은 세계와 C₂를 넣은 세계를 따로 시도 |
# | ∃-규칙 | ∃r.C ∈ L(x), x에 C인 r-후계가 없음 | 새 노드 y를 만들고 x →r→ y, L(y) = {C} |
# | ∀-규칙 | ∀r.C ∈ L(x), x →r→ y | C를 L(y)에 추가 |
# | TBox 규칙 | 공리 C ⊑ D가 있음 | 모든 노드에 ¬C ⊔ D를 추가 (내재화) |
#
# **충돌(clash)**: 어떤 노드에 A와 ¬A가 함께 있거나, ⊥가 있으면 그 시도는 실패입니다.
#
# 모든 분기가 충돌로 끝나면 → **만족 불가능**. 충돌 없이 더 적용할 규칙이 없는 상태에 도달하면 → **만족 가능**(그 그래프가 모형).

# %% [markdown]
# ## 3. 차단(blocking): 무한 루프 막기
#
# TBox에 "모든 사람은 사람인 부모가 있다"(Human ⊑ ∃hasParent.Human)가 있다고 합시다.
# x₀가 Human이면 ∃-규칙으로 부모 x₁을 만들고, x₁도 Human이니 x₂를 만들고 … **끝없이** 노드가 생깁니다.
#
# 해결책: 새 노드 y의 라벨이 **조상 노드 z의 라벨에 포함**되면(L(y) ⊆ L(z)), y는 z와 '같은 처지'이므로 더 확장하지 않습니다. 이것을 **차단**이라고 합니다.
# 모형을 만들 때는 y에서 나가야 할 간선을 z에서 나가는 간선으로 대신하면 됩니다(무한 사슬을 순환으로 접음).
# ALC에서는 이 **부분집합 차단**만으로 알고리즘이 반드시 끝나고, 결과도 올바르다는 것이 증명되어 있습니다.

# %% [markdown]
# ## 4. 실습 1: ALC 타블로 구현

# %%
import copy

class Tableau:
    def __init__(self, tbox=(), trace=False):
        # TBox 공리 C ⊑ D 를 ¬C ⊔ D 로 바꿔 둔다 (모든 노드가 만족해야 함)
        self.tbox_concepts = [nnf(disj(neg(c), d)) for (c, d) in tbox]
        self.trace = trace
        self.steps = 0

    def log(self, depth, msg):
        if self.trace:
            print("  " * depth + msg)

    def satisfiable(self, C):
        state = {
            "labels": {0: {nnf(C)} | set(self.tbox_concepts)},
            "edges": [],          # (부모, 역할, 자식)
            "parent": {0: None},
            "next": 1,
        }
        self.log(0, f"시작: x0 : {show(nnf(C))}")
        result = self._expand(state, 0)
        self.model_state = result
        return result is not None

    # -------- 보조 함수 --------
    @staticmethod
    def clash(labels):
        for x, L in labels.items():
            if BOT in L: return x, "⊥"
            for c in L:
                if c[0] == "atom" and neg(c) in L:
                    return x, f"{c[1]} 와 ¬{c[1]}"
        return None

    @staticmethod
    def ancestors(state, x):
        out, p = [], state["parent"][x]
        while p is not None:
            out.append(p); p = state["parent"][p]
        return out

    def blocked(self, state, x):
        if not self.tbox_concepts:
            return False          # TBox가 없으면 ALC 타블로는 차단 없이도 끝난다 (8-1절 참고)
        for a in [x] + self.ancestors(state, x):        # x 자신이나 조상이 차단되었으면 차단
            for z in self.ancestors(state, a):
                if state["labels"][a] <= state["labels"][z]:
                    return True
        return False

    # -------- 확장 --------
    def _expand(self, state, depth):
        self.steps += 1
        c = self.clash(state["labels"])
        if c:
            self.log(depth, f"✘ 충돌: x{c[0]} 에 {c[1]}")
            return None
        L = state["labels"]

        # ⊓-규칙
        for x in list(L):
            for C in list(L[x]):
                if C[0] == "and" and not (C[1] in L[x] and C[2] in L[x]):
                    L[x] |= {C[1], C[2]}
                    self.log(depth, f"⊓: x{x} 에 {show(C[1])}, {show(C[2])} 추가")
                    return self._expand(state, depth)

        # ∀-규칙
        for (p, r, ch) in state["edges"]:
            for C in list(L[p]):
                if C[0] == "only" and C[1] == r and C[2] not in L[ch]:
                    L[ch].add(C[2])
                    self.log(depth, f"∀: x{p} 의 {show(C)} → x{ch} 에 {show(C[2])} 추가")
                    return self._expand(state, depth)

        # ⊔-규칙 (분기)
        for x in list(L):
            for C in list(L[x]):
                if C[0] == "or" and C[1] not in L[x] and C[2] not in L[x]:
                    for choice in (C[1], C[2]):
                        self.log(depth, f"⊔: x{x} 의 {show(C)} → {show(choice)} 를 시도")
                        branch = copy.deepcopy(state)
                        branch["labels"][x].add(choice)
                        res = self._expand(branch, depth + 1)
                        if res is not None:
                            return res
                    self.log(depth, f"   두 선택 모두 실패 → 되추적")
                    return None

        # ∃-규칙 (차단되지 않은 노드에서만)
        for x in sorted(L):
            if self.blocked(state, x):
                continue
            for C in sorted(L[x], key=show):
                if C[0] == "some":
                    r, filler = C[1], C[2]
                    if any(p == x and rr == r and filler in L[ch] for (p, rr, ch) in state["edges"]):
                        continue
                    y = state["next"]; state["next"] += 1
                    L[y] = {filler} | set(self.tbox_concepts)
                    state["parent"][y] = x
                    state["edges"].append((x, r, y))
                    self.log(depth, f"∃: x{x} 의 {show(C)} → 새 노드 x{y} : {show(filler)}")
                    return self._expand(state, depth)

        self.log(depth, "✔ 더 적용할 규칙 없음 → 모형 완성")
        return state

    # -------- 포섭: C ⊑ D ⟺ C ⊓ ¬D 만족 불가능 --------
    def subsumes(self, C, D):
        return not self.satisfiable(conj(C, neg(D)))

# %% [markdown]
# ## 5. 실습 2: 만족 가능성 — 추론 과정 따라가기
#
# `trace=True`로 두면 각 규칙 적용이 출력됩니다. 첫 예는 만족 가능한 개념입니다.
# "와이어를 부분으로 가지고, 부분은 모두 금속인 것"

# %%
Wire, Metal, Diamond = atom("Wire"), atom("Metal"), atom("Diamond")
T = Tableau(trace=True)
C1 = conj(some("hasPart", Wire), only("hasPart", Metal))
print("만족 가능?", T.satisfiable(C1))

# %% [markdown]
# x0에서 ∃hasPart.Wire 때문에 x1이 생기고, ∀hasPart.Metal 때문에 x1에 Metal이 추가됐습니다. 충돌 없이 끝났으므로 모형이 있습니다: "금속 와이어를 부분으로 가진 것".
#
# 이번에는 만족 불가능한 개념입니다. "다이아몬드 부분이 있는데, 모든 부분은 다이아몬드가 아니다."

# %%
T = Tableau(trace=True)
C2 = conj(some("hasPart", Diamond), only("hasPart", neg(Diamond)))
print("만족 가능?", T.satisfiable(C2))

# %% [markdown]
# x1에 Diamond와 ¬Diamond가 함께 생겨 충돌했고, 다른 선택지가 없으므로 만족 불가능입니다.
#
# 세 번째는 **분기**가 필요한 경우입니다. "와이어이거나 풀리인 부분이 있고, 부분은 모두 와이어가 아니다."

# %%
T = Tableau(trace=True)
Pulley = atom("Pulley")
C3 = conj(some("hasPart", disj(Wire, Pulley)), only("hasPart", neg(Wire)))
print("만족 가능?", T.satisfiable(C3))

# %% [markdown]
# x1에서 ⊔-규칙이 Wire를 먼저 시도했다가 ¬Wire와 충돌하자 **되추적**해서 Pulley를 시도했고, 그쪽은 성공했습니다. "풀리 부분을 가진 것"이 모형입니다.
# EL에는 이런 분기가 없어서 다항 시간이 가능했고, ALC에서는 분기가 지수적으로 늘어날 수 있어 어려워집니다(PSPACE-완전).

# %% [markdown]
# ## 6. 실습 3: 포섭 검사
#
# C ⊑ D인지 알려면 C ⊓ ¬D가 만족 불가능한지 봅니다. 13장에서 무작위 해석으로 '추측'했던 법칙들을 이제 **증명**할 수 있습니다.

# %%
A, B = atom("A"), atom("B")
T = Tableau()
checks = {
    "∃r.(A ⊓ B) ⊑ ∃r.A ⊓ ∃r.B": (some("r", conj(A, B)), conj(some("r", A), some("r", B))),
    "∃r.A ⊓ ∃r.B ⊑ ∃r.(A ⊓ B)": (conj(some("r", A), some("r", B)), some("r", conj(A, B))),
    "∀r.A ⊓ ∃r.B ⊑ ∃r.(A ⊓ B)": (conj(only("r", A), some("r", B)), some("r", conj(A, B))),
    "∀r.A ⊔ ∀r.B ⊑ ∀r.(A ⊔ B)": (disj(only("r", A), only("r", B)), only("r", disj(A, B))),
    "∀r.(A ⊔ B) ⊑ ∀r.A ⊔ ∀r.B": (only("r", disj(A, B)), disj(only("r", A), only("r", B))),
}
for name, (C, D) in checks.items():
    print(f"{name:28s} → {'참 (증명됨)' if T.subsumes(C, D) else '거짓 (반례 모형 있음)'}")

# %% [markdown]
# 세 번째 줄이 흥미롭습니다. "부분이 모두 A이고 B인 부분이 있으면, A이면서 B인 부분이 있다" — ∀와 ∃가 만나 같은 후계에 A와 B가 모두 붙기 때문에 참입니다.
# 13장에서는 무작위 해석 2000개로 '반례 없음'을 확인했을 뿐이지만, 타블로는 모든 가능성을 체계적으로 따져 **확정**합니다.

# %% [markdown]
# ## 7. 실습 4: TBox와 차단
#
# 이제 TBox 공리를 넣고 추론합니다. 첫 예는 차단이 꼭 필요한 순환 공리입니다.

# %%
Human = atom("Human")
T = Tableau(tbox=[(Human, some("hasParent", Human))], trace=False)
print("TBox: Human ⊑ ∃hasParent.Human")
print("Human은 만족 가능?", T.satisfiable(Human), f"(규칙 적용 {T.steps}회, 노드 {len(T.model_state['labels'])}개)")
print("부모-자식 간선:", [(f"x{p}", r, f"x{c}") for p, r, c in T.model_state["edges"]])

# %% [markdown]
# x0이 Human이라 부모 x1을 만들었고, x1의 라벨이 x0의 라벨과 같아서 x1은 **차단**되었습니다. 그래서 노드 두 개로 끝났습니다.
# 모형은 "x1의 부모는 다시 x1(또는 x0와 같은 처지의 누군가)"로 순환을 접어서 만듭니다. 무한한 조상 사슬을 유한하게 표현한 것입니다.
#
# 다음은 해체 영역의 TBox로 포섭을 추론하는 예입니다.

# %%
WireSaw, CuttingDevice, Device = atom("WireSaw"), atom("CuttingDevice"), atom("Device")
Concrete, Steel, PlasmaTorch = atom("Concrete"), atom("Steel"), atom("PlasmaTorch")
tbox = [
    (WireSaw, CuttingDevice),
    (CuttingDevice, Device),
    (PlasmaTorch, CuttingDevice),
    (PlasmaTorch, only("canCut", Steel)),          # 플라즈마 토치는 금속(강철)만 자른다
    (Concrete, neg(Steel)),                        # 콘크리트는 강철이 아니다 (서로소)
]
T = Tableau(tbox=tbox)
qs = {
    "WireSaw ⊑ Device": (WireSaw, Device),
    "PlasmaTorch ⊓ ∃canCut.Concrete 는 가능한가?": None,
    "PlasmaTorch ⊑ ¬∃canCut.Concrete": (PlasmaTorch, neg(some("canCut", Concrete))),
    "WireSaw ⊑ ¬∃canCut.Concrete": (WireSaw, neg(some("canCut", Concrete))),
}
for q, pair in qs.items():
    if pair is None:
        print(f"{q:42s} → {'예' if T.satisfiable(conj(PlasmaTorch, some('canCut', Concrete))) else '아니오 (만족 불가능)'}")
    else:
        print(f"{q:42s} → {'참' if T.subsumes(*pair) else '거짓 (따라 나오지 않음)'}")

# %% [markdown]
# - "콘크리트를 자르는 플라즈마 토치"는 **만족 불가능**합니다. 플라즈마 토치는 강철만 자르고, 콘크리트는 강철이 아니기 때문입니다. 추론기가 설계 모순을 잡아낸 셈입니다.
# - "와이어 톱은 콘크리트를 자르지 않는다"는 따라 나오지 **않습니다**. 와이어 톱에 대해서는 그런 제약이 없기 때문입니다(열린 세계, 14장).

# %% [markdown]
# ## 8. 실습 5: 완성된 타블로에서 모형 꺼내기
#
# 타블로가 성공하면 그 그래프가 곧 모형입니다. 그래프를 13장 형식의 해석으로 바꾸고, **해석기로 원래 개념이 정말 참인지** 검증해 봅시다.
# 추론기 두 개(타블로, 해석기)가 서로를 확인하는 것입니다.

# %%
def ext(C, I):
    D = I["domain"]; k = C[0]
    if k == "top": return set(D)
    if k == "bot": return set()
    if k == "atom": return set(I["concepts"].get(C[1], set()))
    if k == "not": return set(D) - ext(C[1], I)
    if k == "and": return ext(C[1], I) & ext(C[2], I)
    if k == "or":  return ext(C[1], I) | ext(C[2], I)
    R = I["roles"].get(C[1], set()); F = ext(C[2], I)
    if k == "some": return {x for x in D if any((x, y) in R and y in F for y in D)}
    if k == "only": return {x for x in D if all((x, y) not in R or y in F for y in D)}

def extract_model(T):
    st = T.model_state
    I = {"domain": {f"x{n}" for n in st["labels"]}, "concepts": {}, "roles": {}}
    for n, L in st["labels"].items():
        for c in L:
            if c[0] == "atom":
                I["concepts"].setdefault(c[1], set()).add(f"x{n}")
    for (p, r, ch) in st["edges"]:
        I["roles"].setdefault(r, set()).add((f"x{p}", f"x{ch}"))
    return I

T = Tableau()
C = conj(some("hasPart", disj(Wire, Pulley)), only("hasPart", neg(Wire)), some("hasPart", Metal))
print("개념:", show(C))
print("만족 가능?", T.satisfiable(C))
I = extract_model(T)
print("꺼낸 모형:", I)
print("x0 ∈ Cᴵ ? (해석기로 검증)", "x0" in ext(nnf(C), I))

# %% [markdown]
# 타블로가 만든 모형에서 해석기가 x0이 개념 C를 만족함을 독립적으로 확인했습니다.
# (차단이 일어난 경우에는 차단된 노드의 간선을 조상 쪽으로 접는 처리가 더 필요합니다. 이 단순 구현에서는 생략했습니다.)

# %% [markdown]
# ## 8-1. 이 추론기는 맞는가? — 자동 교차 검증
#
# 추론기를 직접 만들었다면 "맞게 동작한다"는 것을 몇 가지 예로만 보여서는 안 됩니다. 두 방향으로 **자동 검사**를 해 봅시다.
#
# 1. **만족 가능 판정 검증**: TBox가 없으면 차단이 필요 없으므로(아래에서 이 점이 중요해집니다), 타블로가 "만족 가능"이라고 할 때마다 **꺼낸 모형으로 해석기가 직접 확인**할 수 있습니다. 하나라도 실패하면 버그입니다.
# 2. **만족 불가능 판정 검증**: 타블로가 "만족 불가능"이라고 한 개념에 대해, 작은 영역(원소 1~2개)의 **모든 해석**과 원소 3개짜리 무작위 해석 수천 개에서 모형을 찾아봅니다. 하나라도 찾으면 버그입니다.
#
# 두 번째 검사는 완전한 증명이 아닙니다. 원소가 많아야만 모형이 생기는 개념이라면 놓칠 수 있습니다. 그래서 "반례를 찾지 못했다"고만 말할 수 있습니다.
# 더 강한 확인이 필요하면 HermiT 같은 **독립 추론기**와 결과를 비교합니다(24, 29장).

# %%
import random
from itertools import product

def random_concept(rng, depth):
    atoms = [atom("A"), atom("B")]
    if depth == 0 or rng.random() < 0.3:
        a = rng.choice(atoms)
        return neg(a) if rng.random() < 0.4 else a
    k = rng.choice(["and", "or", "some", "only", "not"])
    if k == "and":  return conj(random_concept(rng, depth - 1), random_concept(rng, depth - 1))
    if k == "or":   return disj(random_concept(rng, depth - 1), random_concept(rng, depth - 1))
    if k == "some": return some("r", random_concept(rng, depth - 1))
    if k == "only": return only("r", random_concept(rng, depth - 1))
    return neg(random_concept(rng, depth - 1))

def all_interps(n):
    D = [f"d{i}" for i in range(n)]
    pairs = [(a, b) for a in D for b in D]
    for abits in product([0, 1], repeat=n):
        for bbits in product([0, 1], repeat=n):
            for rbits in product([0, 1], repeat=len(pairs)):
                yield {"domain": set(D),
                       "concepts": {"A": {d for d, b in zip(D, abits) if b}, "B": {d for d, b in zip(D, bbits) if b}},
                       "roles": {"r": {p for p, b in zip(pairs, rbits) if b}}}

def random_interp(rng, n=3):
    D = [f"d{i}" for i in range(n)]
    return {"domain": set(D),
            "concepts": {"A": {d for d in D if rng.random() < .5}, "B": {d for d in D if rng.random() < .5}},
            "roles": {"r": {(a, b) for a in D for b in D if rng.random() < .4}}}

small_interps = list(all_interps(1)) + list(all_interps(2))
rng = random.Random(0)
stats = {"sat_verified": 0, "sat_failed": 0, "unsat_no_counterexample": 0, "unsat_counterexample": 0}
for trial in range(300):
    C = random_concept(rng, 3)
    T = Tableau()
    if T.satisfiable(C):
        I = extract_model(T)
        ok = "x0" in ext(nnf(C), I)
        stats["sat_verified" if ok else "sat_failed"] += 1
        if not ok: print("✘ 모형 검증 실패:", show(C))
    else:
        found = any(ext(nnf(C), I) for I in small_interps) or \
                any(ext(nnf(C), random_interp(rng)) for _ in range(500))
        stats["unsat_counterexample" if found else "unsat_no_counterexample"] += 1
        if found: print("✘ 만족 불가능이라 했는데 모형이 있음:", show(C))
print("무작위 개념 300개 교차 검증:", stats)

# %% [markdown]
# **이 검사가 실제로 잡아낸 것.** 이 장을 쓰면서 이 검사를 처음 돌렸을 때, 300개 중 **1개가 실패**했습니다: `∃r.∃r.A ⊓ ∃r.A`.
# 원인은 차단이었습니다. 처음 구현은 TBox가 없어도 차단 검사를 했고, 새 노드 x1의 라벨 {∃r.A}가 x0의 라벨에 포함되어 **차단**되었습니다.
# 차단 자체는 논리적으로 문제가 없습니다(x1의 후계는 x0의 후계를 빌려 쓰면 되므로 "만족 가능"이라는 답은 맞음). 그러나 `extract_model`은 차단된 노드를 접어 주지 않으므로, **꺼낸 모형이 불완전**했습니다.
# TBox가 없는 ALC 타블로는 개념의 깊이가 유한해 차단 없이도 반드시 끝나므로, 지금 구현은 **TBox가 없으면 차단하지 않도록** 고쳤습니다. 고친 뒤의 결과가 위 출력입니다.
#
# 작은 예 몇 개로는 드러나지 않던 결함을 무작위 교차 검증이 찾아낸 것입니다. 이것이 자동 검사의 가치입니다.
#
# **결과 읽기.**
# - 만족 가능 판정은 모두 **꺼낸 모형으로 검증**되었습니다(실패 0).
# - 만족 불가능 판정에 대해서는 작은 해석들에서 **반례를 찾지 못했습니다.**
#
# 이것은 "이 구현이 옳다는 증명"이 아니라 **"버그를 찾으려 했지만 찾지 못했다"는 증거**입니다. 
# 특히 TBox와 차단이 들어간 경우(7절)는 이 검사에 포함되지 않았습니다. 차단된 노드의 모형 추출을 구현하는 연습문제 16-3을 풀면, 그 경우도 같은 방식으로 검사할 수 있습니다.
# 직접 만든 추론기의 결과를 실무에 쓸 때는 이런 자동 검사와 독립 추론기 비교를 반드시 거쳐야 합니다.

# %% [markdown]
# ## 9. 실제 추론기는 무엇이 더 있나
#
# 우리가 만든 것은 교과서의 기본 알고리즘입니다. HermiT, Pellet 같은 실제 추론기는 다음을 더합니다.
# - **표현력**: 역역할, 수 제한, 명목, 자료형, 역할 사슬(SROIQ) — 차단 조건이 훨씬 복잡해짐(쌍 차단 등)
# - **최적화**: 흡수(absorption, TBox 공리를 ¬C ⊔ D로 모든 노드에 넣지 않고 필요한 곳에만), 의미 분기, 의존성 지향 되추적, 캐싱
# - **분류 최적화**: 모든 개념 쌍을 검사하지 않고 계층을 따라가며 검사 횟수를 줄임
# - HermiT는 타블로 대신 **하이퍼타블로**를 써서 비결정성(분기)을 줄입니다.
#
# 그래도 핵심 발상은 같습니다. **"반례 모형을 만들어 보고, 만들 수 없으면 증명된 것이다."**

# %% [markdown]
# ## 핵심 정리
#
# 1. 타블로 = **모형을 실제로 만들어 보는** 증명 방법. 성공하면 만족 가능, 모든 시도가 충돌하면 불가능.
# 2. 확장 규칙: ⊓(추가), ⊔(**분기**), ∃(새 노드), ∀(후계에 전파). 충돌: A와 ¬A, 또는 ⊥.
# 3. 분기와 되추적 때문에 ALC 추론은 EL보다 어렵다(PSPACE-완전 vs 다항).
# 4. TBox 공리 C ⊑ D는 모든 노드의 ¬C ⊔ D로 **내재화**한다. 순환 공리의 무한 확장은 **차단**으로 막는다.
# 5. **포섭 C ⊑ D ⟺ C ⊓ ¬D 만족 불가능.** 13장의 '추측'을 '증명'으로 바꿀 수 있다.
# 6. 완성된 타블로는 모형이므로, 해석기로 독립 검증할 수 있다.
#
# ## 생각해 볼 질문
#
# 1. ⊔-규칙에서 어느 쪽을 먼저 시도하느냐에 따라 속도가 크게 달라질 수 있다. 어떤 휴리스틱이 좋을까?
# 2. 타블로가 "만족 가능"이라고 답하며 돌려준 모형은 유일한가? 다른 모형이 있다면, 그것은 14장의 '모름'과 어떤 관계가 있는가?
#
# ## 연습문제
#
# **문제 16-1.** `trace=True`로 `Tableau().subsumes(conj(only("r", A), some("r", B)), some("r", conj(A, B)))`를 실행하고, 충돌이 어디서 왜 생기는지 설명하세요.
#
# **문제 16-2.** 실습 4의 TBox에 `(WireSaw, neg(PlasmaTorch))`를 추가했을 때 `WireSaw ⊓ PlasmaTorch`가 만족 불가능해지는지 확인하세요. 서로소 공리 없이도 만족 불가능해지는 경우가 있을까요?
#
# **문제 16-3.** `extract_model`을 고쳐 차단된 노드를 처리하세요: 차단된 노드 y가 있으면, y의 라벨을 포함하는 조상 z를 찾아 y로 들어오는 간선을 z로 돌리세요. `Human ⊑ ∃hasParent.Human` 예에서 만든 모형을 해석기로 검증하세요.

# %%
# 문제 16-1 ~ 16-3 풀이 공간
