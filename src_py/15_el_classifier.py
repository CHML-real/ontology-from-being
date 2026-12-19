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
# # 15. EL 분류기 직접 구현하기 — 정의가 분류를 만든다
#
# **학습 목표**
# - 서술논리 EL(⊓, ∃, ⊤)이 왜 대규모 온톨로지에 쓰이는지 설명할 수 있다.
# - 분류(classification) 알고리즘의 두 단계, **정규화**와 **완비 규칙 적용**을 단계별로 이해한다.
# - 추론 결과마다 **근거(왜 그런 결론이 났는가)**를 추적하는 분류기를 직접 구현한다.
# - 정의된 클래스(≡)와 원시 클래스(⊑)의 차이가 분류 결과를 어떻게 바꾸는지 확인한다.
# - 개체를 '명목 개념'으로 바꾸는 기법으로 ABox 추론(실현)까지 같은 알고리즘으로 처리한다.
#
# ---
#
# ## 들어가며
#
# 의료 용어 체계 SNOMED CT에는 35만 개 이상의 개념이 있습니다. 이 개념들의 상하 관계를 사람이 일일이 적는 것은 불가능합니다.
# 대신 각 개념을 **정의**하고(예: "바이러스성 폐렴 ≡ 폐렴 ⊓ ∃원인.바이러스"), 추론기가 정의로부터 계층을 **계산**하게 합니다.
# 이 계산을 몇 초 만에 해내는 추론기(ELK 등)가 바로 이 장에서 만들 **EL 완비 알고리즘**을 씁니다.
#
# 05장에서 "정의가 분류기가 된다"고 했습니다. 이 장은 그 말을 코드로 증명합니다.

# %% [markdown]
# ## 1. 왜 EL인가
#
# EL은 ALC에서 **부정(¬), 합(⊔), 값 제한(∀)을 뺀** 논리입니다. 남는 것은 ⊤, ⊓, ∃r.C뿐입니다.
#
# 표현력이 많이 줄어든 것 같지만, 실제 영역 지식의 상당 부분은 이것으로 충분합니다.
# - "와이어 톱은 절단 장치다": WireSaw ⊑ CuttingDevice
# - "다이아몬드 와이어 톱 ≡ 와이어 톱 ⊓ 다이아몬드 비드 달린 와이어를 가짐": ⊓와 ∃로 충분
# - "비드는 와이어의 부분이다": Bead ⊑ ∃partOf.Wire
#
# 그 대가로 얻는 것이 **다항 시간 추론**입니다. ALC에서는 ⊔ 때문에 "이 경우인가 저 경우인가"를 나눠 탐색해야 하지만(16장), EL에는 경우 나누기가 없습니다.
# 사실을 계속 **더하기만** 하면 되고, 더할 것이 없어지면 끝납니다. 이것을 **포화(saturation)**라고 합니다.
#
# 13장의 표기를 다시 씁니다. 여기서는 정의된 클래스 객체를 그대로 재사용합니다.

# %%
from dataclasses import dataclass
import itertools

class Concept:
    def __and__(self, o): return And(self, o)

@dataclass(frozen=True)
class Atomic(Concept):
    name: str
    def __repr__(self): return self.name

@dataclass(frozen=True)
class TopC(Concept):
    def __repr__(self): return "⊤"

@dataclass(frozen=True)
class And(Concept):
    a: Concept; b: Concept
    def __repr__(self): return f"({self.a} ⊓ {self.b})"

@dataclass(frozen=True)
class Exists(Concept):
    r: str; c: Concept
    def __repr__(self): return f"∃{self.r}.{self.c}"

Top = TopC()
A_ = Atomic

# %% [markdown]
# ## 2. 1단계: 정규화
#
# 완비 규칙은 공리가 아래 **네 가지 정규형** 중 하나일 때만 적용됩니다. 그래서 먼저 모든 공리를 이 형태로 쪼갭니다.
#
# | 정규형 | 예 |
# |---|---|
# | (NF1) A ⊑ B | WireSaw ⊑ CuttingDevice |
# | (NF2) A₁ ⊓ … ⊓ Aₙ ⊑ B | WireSaw ⊓ X₁ ⊑ DiamondWireSaw |
# | (NF3) A ⊑ ∃r.B | Bead ⊑ ∃partOf.Wire |
# | (NF4) ∃r.A ⊑ B | ∃hasCapacity.Reason ⊑ X₂ |
#
# 여기서 A, B는 원자 개념이나 ⊤입니다. 복합 개념이 끼어 있으면 **새 이름(X₀, X₁, …)**을 만들어 쪼갭니다.
#
# 정규화 규칙:
# - C ≡ D → C ⊑ D 와 D ⊑ C
# - C ⊑ D₁ ⊓ D₂ → C ⊑ D₁, C ⊑ D₂
# - (복합) ⊑ (복합) → 복합₁ ⊑ X, X ⊑ 복합₂
# - C ⊑ ∃r.(복합 D) → C ⊑ ∃r.X, X ⊑ D
# - ∃r.(복합 C) ⊑ D → C ⊑ X, ∃r.X ⊑ D
# - (… ⊓ 복합 ⊓ …) ⊑ D → 복합 ⊑ X 로 바꿔 넣음 — **주의**: 왼쪽에서는 X ⊑ 복합이 아니라 복합 ⊑ X 방향이 필요
#
# 새 이름을 만들어도 원래 의미는 그대로 보존됩니다(새 이름에 대해서는 아무것도 주장하지 않으므로, 원래 이름들 사이의 포섭 관계는 바뀌지 않음).

# %% [markdown]
# ## 3. 2단계: 완비 규칙
#
# 각 원자 개념 A에 대해 두 가지를 관리합니다.
# - **S(A)**: A의 상위 개념으로 알려진 것들의 집합. 처음에는 {A, ⊤}
# - **R(r)**: "A의 모든 인스턴스는 B인 r-후계를 가진다"로 알려진 쌍 (A, B)의 집합
#
# 그리고 더 이상 바뀌지 않을 때까지 규칙을 반복 적용합니다.
#
# | 규칙 | 조건 | 결론 | 직관 |
# |---|---|---|---|
# | **CR1** | A' ∈ S(A), A' ⊑ B | B를 S(A)에 추가 | 상위의 상위는 상위 |
# | **CR2** | A₁,…,Aₙ ∈ S(A), A₁⊓…⊓Aₙ ⊑ B | B를 S(A)에 추가 | 정의의 조건을 모두 만족 |
# | **CR3** | A' ∈ S(A), A' ⊑ ∃r.B | (A, B)를 R(r)에 추가 | 상위가 요구하는 후계 |
# | **CR4** | (A, B) ∈ R(r), B' ∈ S(B), ∃r.B' ⊑ C | C를 S(A)에 추가 | 후계의 성질로 분류 |
# | **CR5** | (A, B) ∈ R(r), (B, C) ∈ R(s), r∘s ⊑ t | (A, C)를 R(t)에 추가 | 역할 사슬·추이성 |
# | **CR6** | (A, B) ∈ R(r), r ⊑ s | (A, B)를 R(s)에 추가 | 역할 포함 |
#
# 끝나면 **A ⊑ B가 함축된다 ⟺ B ∈ S(A)**입니다(Baader, Brandt, Lutz 2005가 정확성을 증명).

# %% [markdown]
# ## 4. 실습 1: 근거를 추적하는 EL 분류기
#
# v1의 분류기에 **근거 추적** 기능을 더했습니다. S(A)에 무언가를 추가할 때마다 어떤 규칙으로, 무엇 때문에 추가했는지 기록합니다.
# 이렇게 하면 "왜 철학자가 사람으로 분류되었나요?"라는 질문에 답할 수 있습니다. 실제 추론기의 '설명(justification)' 기능의 단순판입니다.

# %%
class ELReasoner:
    def __init__(self):
        self.axioms = []                 # (lhs, rhs)
        self.role_chains = []            # ((r, s), t) 사슬 / ((r,), t) 포함
        self._fresh = itertools.count()
        self.individuals = set()

    # ---------- 공리 입력 ----------
    def sub(self, C, D):      self.axioms.append((C, D))
    def equiv(self, C, D):    self.sub(C, D); self.sub(D, C)
    def transitive(self, r):  self.role_chains.append(((r, r), r))
    def subrole(self, r, s):  self.role_chains.append(((r,), s))
    def chain(self, r, s, t): self.role_chains.append(((r, s), t))
    def assert_type(self, a, C):
        self.individuals.add(a); self.sub(A_("{" + a + "}"), C)
    def assert_role(self, a, r, b):
        self.individuals |= {a, b}; self.sub(A_("{" + a + "}"), Exists(r, A_("{" + b + "}")))

    # ---------- 정규화 ----------
    def _new(self): return A_(f"X{next(self._fresh)}")
    @staticmethod
    def _basic(C): return isinstance(C, (Atomic, TopC))
    @staticmethod
    def _flatten(C): return ELReasoner._flatten(C.a) + ELReasoner._flatten(C.b) if isinstance(C, And) else [C]

    def normalize(self):
        todo, nf = list(self.axioms), []
        while todo:
            C, D = todo.pop(0)
            if isinstance(D, And):
                todo += [(C, D.a), (C, D.b)]; continue
            if not self._basic(C) and not self._basic(D):
                X = self._new(); todo += [(C, X), (X, D)]; continue
            if isinstance(D, Exists) and not self._basic(D.c):
                X = self._new(); todo += [(C, Exists(D.r, X)), (X, D.c)]; continue
            if isinstance(C, Exists) and not self._basic(C.c):
                X = self._new(); todo += [(C.c, X), (Exists(C.r, X), D)]; continue
            if isinstance(C, And):
                conj = self._flatten(C)
                if all(self._basic(x) for x in conj):
                    nf.append(("NF2", tuple(conj), D)); continue
                new = []
                for x in conj:
                    if self._basic(x): new.append(x)
                    else:
                        X = self._new(); todo.append((x, X)); new.append(X)
                out = new[0]
                for c in new[1:]: out = And(out, c)
                todo.append((out, D)); continue
            if isinstance(D, Exists): nf.append(("NF3", C, (D.r, D.c))); continue
            if isinstance(C, Exists): nf.append(("NF4", (C.r, C.c), D)); continue
            nf.append(("NF1", C, D))
        self.nf = nf
        return nf

    # ---------- 완비 ----------
    def classify(self):
        nf = self.normalize()
        names = {Top}
        for kind, l, r in nf:
            for side in (l, r):
                items = side if isinstance(side, tuple) else (side,)
                for x in items:
                    if isinstance(x, (Atomic, TopC)): names.add(x)
            if kind == "NF3": names.add(r[1])
            if kind == "NF4": names.add(l[1])
        S = {A: {A, Top} for A in names}
        R = {}
        why = {}                                       # (A, B) -> 근거 문자열

        def add_S(A, B, reason, premises):
            if B not in S[A]:
                S[A].add(B); why[(A, B)] = (reason, premises); return True
            return False

        def add_R(role, A, B, reason, premises):
            if (A, B) not in R.setdefault(role, set()):
                R[role].add((A, B)); S.setdefault(B, {B, Top}); why[(role, A, B)] = (reason, premises); return True
            return False

        changed = True
        while changed:
            changed = False
            for A in list(S):
                for kind, l, r in nf:
                    if kind == "NF1" and l in S[A]:
                        changed |= add_S(A, r, f"CR1 + 공리 {l} ⊑ {r}", [(A, l)])
                    elif kind == "NF2" and all(x in S[A] for x in l):
                        changed |= add_S(A, r, f"CR2 + 공리 {' ⊓ '.join(map(str, l))} ⊑ {r}", [(A, x) for x in l])
                    elif kind == "NF3" and l in S[A]:
                        changed |= add_R(r[0], A, r[1], f"CR3 + 공리 {l} ⊑ ∃{r[0]}.{r[1]}", [(A, l)])
            for kind, l, r in nf:
                if kind != "NF4": continue
                role, Bp = l
                for (A, B) in list(R.get(role, ())):
                    if Bp in S[B]:
                        changed |= add_S(A, r, f"CR4 + 공리 ∃{role}.{Bp} ⊑ {r}", [(role, A, B), (B, Bp)])
            for (lhs, t) in self.role_chains:
                if len(lhs) == 1:
                    for (A, B) in list(R.get(lhs[0], ())):
                        changed |= add_R(t, A, B, f"CR6 + 역할 포함 {lhs[0]} ⊑ {t}", [(lhs[0], A, B)])
                else:
                    r1, r2 = lhs
                    for (A, B) in list(R.get(r1, ())):
                        for (B2, C) in list(R.get(r2, ())):
                            if B == B2:
                                changed |= add_R(t, A, C, f"CR5 + 사슬 {r1}∘{r2} ⊑ {t}", [(r1, A, B), (r2, B, C)])
        self.S, self.R, self.why = S, R, why
        return self

    # ---------- 질의 ----------
    @staticmethod
    def _visible(x): return isinstance(x, Atomic) and not x.name.startswith(("X", "{")) or x == Top
    def subsumers(self, A):
        A = A_(A) if isinstance(A, str) else A
        return sorted(str(x) for x in self.S.get(A, set()) if isinstance(x, Atomic)
                      and not x.name.startswith("{") and not (x.name.startswith("X") and x.name[1:].isdigit()) and x != A)
    def is_subsumed(self, A, B): return A_(B) in self.S.get(A_(A), set())
    def types_of(self, a): return self.subsumers(A_("{" + a + "}"))

    def explain(self, A, B):
        """A ⊑ B의 근거(증명 나무)를 출력."""
        A, B = (A_(A) if isinstance(A, str) else A), (A_(B) if isinstance(B, str) else B)
        self._explain((A, B), 0, set())

    def _explain(self, key, depth, seen):
        if len(key) == 2:
            label = f"{key[0]} ⊑ {key[1]}"
        else:
            label = f"{key[1]} ⊑ ∃{key[0]}.{key[2]}"
        entry = self.why.get(key)
        if entry is None:
            print("   " * depth + label + "   (자명: 자기 자신 또는 ⊤)")
            return
        reason, premises = entry
        print("   " * depth + label + f"   ← {reason}")
        if key in seen: return
        seen.add(key)
        for pkey in premises:
            if len(pkey) == 2 and pkey[0] == pkey[1]:
                continue                       # A ⊑ A 는 생략
            self._explain(pkey, depth + 1, seen)

# %% [markdown]
# ## 5. 실습 2: 포르피리오스의 정의로 분류하기
#
# 05장의 정의들을 공리로 넣어 봅시다. 사람이 "철학자는 사람이다"를 적지 않아도 분류기가 알아내는지 확인합니다.

# %%
kb = ELReasoner()
# 유 + 종차 정의 (≡)
kb.equiv(A_("Animal"), A_("LivingThing") & Exists("hasCapacity", A_("Sensation")))
kb.equiv(A_("Human"),  A_("Animal") & Exists("hasCapacity", A_("Reason")))
kb.sub(A_("LivingThing"), A_("Body"))
kb.sub(A_("Body"), A_("Substance"))
# 철학자는 '정의'하지 않고, 필요조건만 적는다 (⊑)
kb.sub(A_("Philosopher"), A_("LivingThing") & Exists("hasCapacity", A_("Reason")) & Exists("hasCapacity", A_("Sensation")))
# 로봇: 이성은 있지만 생물이 아니다
kb.sub(A_("ReasoningRobot"), A_("Body") & Exists("hasCapacity", A_("Reason")))

kb.classify()
print("정규화된 공리 (일부):")
for f in kb.nf[:8]:
    print("  ", f)
print("  ...", len(kb.nf), "개")
print()
for c in ["Philosopher", "Human", "ReasoningRobot"]:
    print(f"{c:15s} 의 상위 개념: {kb.subsumers(c)}")

# %% [markdown]
# **결과 읽기.**
# - **Philosopher ⊑ Human**: 철학자는 생물이고, 감각 능력과 이성 능력을 가지므로, Animal의 정의(≡)를 만족 → Animal, 다시 Human의 정의를 만족 → Human.
# - **ReasoningRobot**은 Human이 **아닙니다**. 이성 능력은 있지만 생물(LivingThing)이 아니어서 Animal의 정의를 만족하지 못합니다. 유(genus)가 범위를 잡아 주는 역할이 그대로 작동했습니다.
#
# 이제 근거를 거꾸로 따라가 봅시다.

# %%
kb.explain("Philosopher", "Human")

# %% [markdown]
# 출력은 '증명 나무'입니다. 맨 위 결론(Philosopher ⊑ Human) 아래로 그 근거가 들여쓰기되어 이어집니다. Human 정의의 조건(Animal, 그리고 ∃hasCapacity.Reason을 대신하는 새 이름 X…)이 모두 Philosopher의 상위 개념으로 확인되었고, 그 각각이 다시 공리와 CR3·CR4 규칙으로부터 왔음을 볼 수 있습니다.
# 사용자에게 추론 결과를 보여 줄 때 이런 근거가 있으면 신뢰를 얻기 훨씬 쉽습니다(30장 '경로로 설명하기', 32장 LLM 검증과 연결).

# %% [markdown]
# ## 6. 실습 3: 정의(≡)와 필요조건(⊑)의 차이
#
# 같은 내용을 ≡로 쓸 때와 ⊑로 쓸 때 분류 결과가 어떻게 달라지는지 직접 비교합니다.

# %%
def build(human_axiom):
    k = ELReasoner()
    k.sub(A_("LivingThing"), A_("Body"))
    k.equiv(A_("Animal"), A_("LivingThing") & Exists("hasCapacity", A_("Sensation")))
    human_axiom(k)
    k.sub(A_("Philosopher"), A_("Animal") & Exists("hasCapacity", A_("Reason")))
    return k.classify()

defined   = build(lambda k: k.equiv(A_("Human"), A_("Animal") & Exists("hasCapacity", A_("Reason"))))
primitive = build(lambda k: k.sub(A_("Human"),   A_("Animal") & Exists("hasCapacity", A_("Reason"))))
print("Human을 ≡로 정의:  Philosopher ⊑ Human ?", defined.is_subsumed("Philosopher", "Human"))
print("Human을 ⊑로만 기술: Philosopher ⊑ Human ?", primitive.is_subsumed("Philosopher", "Human"))
print("두 경우 모두      Human ⊑ Animal ?       ", defined.is_subsumed("Human", "Animal"), primitive.is_subsumed("Human", "Animal"))

# %% [markdown]
# - **≡ (정의된 클래스)**: 조건을 만족하는 것은 무엇이든 Human으로 분류됩니다. "이성적 동물이면 사람이다"(충분조건)가 포함되기 때문입니다.
# - **⊑ (원시 클래스)**: "모든 사람은 이성적 동물이다"(필요조건)만 말하므로, 이성적 동물을 발견해도 사람이라고 결론 내리지 않습니다.
#
# 05장의 '원초적 용어'가 원시 클래스, '정의된 용어'가 정의된 클래스입니다.
# 설계 원칙: **분류기가 자동으로 찾아 주길 원하는 클래스는 ≡로 정의**하고, 원초적인 종류(Substance, Body처럼 더 쪼개 정의할 수 없는 것)는 ⊑로 둡니다.

# %% [markdown]
# ## 7. 실습 4: 메레올로지와 역할 사슬
#
# 09장의 부분 관계를 넣어 봅시다. partOf를 추이적으로, locatedIn ∘ partOf ⊑ locatedIn 사슬도 넣습니다.

# %%
kb2 = ELReasoner()
kb2.transitive("partOf")
kb2.chain("locatedIn", "partOf", "locatedIn")
kb2.equiv(A_("SawComponent"), Exists("partOf", A_("WireSaw")))
kb2.equiv(A_("ContainmentItem"), Exists("locatedIn", A_("Containment")))
kb2.sub(A_("Bead"), Exists("partOf", A_("Wire")))
kb2.sub(A_("Wire"), Exists("partOf", A_("WireSaw")))
kb2.sub(A_("ReactorRoom"), Exists("partOf", A_("Containment")))
kb2.sub(A_("RVInsulation"), Exists("locatedIn", A_("ReactorRoom")))
kb2.classify()

for c in ["Bead", "Wire", "RVInsulation"]:
    print(f"{c:13s} 의 상위 개념: {kb2.subsumers(c)}")
print()
kb2.explain("Bead", "SawComponent")

# %% [markdown]
# "비드는 톱의 부품이다"는 직접 적지 않았지만 partOf의 추이성(CR5)으로 나왔고, "원자로실 보온재는 격납건물 안에 있는 물품이다"는 속성 사슬로 나왔습니다.

# %% [markdown]
# ## 8. 실습 5: ABox까지 — 개체를 명목 개념으로
#
# EL 분류기는 개념만 다룹니다. 개체 a를 다루기 위해 **명목 개념 {a}**("a 하나만으로 이루어진 개념")를 만드는 기법을 씁니다.
# - C(a) → {a} ⊑ C
# - r(a, b) → {a} ⊑ ∃r.{b}
#
# 그러면 "a의 유형"은 "{a}의 상위 개념"이 됩니다. (엄밀한 명목 처리는 더 복잡하지만, 이 정도 질의에는 충분합니다.)

# %%
kb3 = ELReasoner()
kb3.transitive("partOf")
kb3.equiv(A_("SawComponent"), Exists("partOf", A_("WireSaw")))
kb3.equiv(A_("ActivatedMaterial"), A_("Material") & Exists("exposedTo", A_("NeutronFlux")))
kb3.equiv(A_("ActivatedCuttingWaste"),
          A_("Material") & Exists("producedBy", A_("CuttingActivity")) & Exists("exposedTo", A_("NeutronFlux")))

kb3.assert_type("saw1", A_("WireSaw"))
kb3.assert_role("wire1", "partOf", "saw1")
kb3.assert_role("bead7", "partOf", "wire1")
kb3.assert_type("chip42", A_("Material"))
kb3.assert_role("chip42", "exposedTo", "core_flux")
kb3.assert_type("core_flux", A_("NeutronFlux"))
kb3.assert_role("chip42", "producedBy", "cut_op_3")
kb3.assert_type("cut_op_3", A_("CuttingActivity"))
kb3.classify()

for ind in ["bead7", "wire1", "chip42"]:
    print(f"{ind:7s} 의 추론된 유형: {kb3.types_of(ind)}")

# %% [markdown]
# chip42에 대해서는 "Material이고, 중성자속에 노출되었고, 절단 작업으로 생겼다"는 사실만 적었는데, 정의에 따라 **방사화 물질**이자 **방사화 절단 폐기물**로 분류되었습니다.
# 이것이 **실현(realization)**입니다. 28~29장의 캡스톤에서 같은 일을 표준 OWL 도구로 하게 됩니다.

# %% [markdown]
# ## 9. 분류 결과를 계층 그림으로
#
# S(A)에는 **모든** 상위 개념이 들어 있습니다. 그림으로 그리려면 '직접 상위'만 남겨야 합니다(추이적 축약, transitive reduction).

# %%
import networkx as nx
import matplotlib.pyplot as plt

def hierarchy(kb, names):
    G = nx.DiGraph()
    for a in names:
        for b in kb.subsumers(a):
            if b in names and b != a:
                G.add_edge(a, b)
    return nx.transitive_reduction(G) if G.number_of_edges() else G

names = ["Philosopher", "Human", "Animal", "LivingThing", "Body", "Substance", "ReasoningRobot"]
H = hierarchy(kb, names)
H.add_nodes_from(names)
plt.figure(figsize=(7, 5))
pos = nx.spring_layout(H, seed=3)
nx.draw(H, pos, with_labels=True, node_color="#a7d3e8", node_size=2200, font_size=8, arrows=True)
plt.title("Inferred hierarchy (arrow: subclass → superclass)")
plt.show()
print("직접 상위 관계:", sorted(H.edges()))

# %% [markdown]
# ## 핵심 정리
#
# 1. **EL** = ⊤, ⊓, ∃만. 경우 나누기가 없어 **다항 시간**으로 분류할 수 있다 → 대규모 온톨로지(SNOMED CT)의 기반.
# 2. 분류 알고리즘 = **정규화**(네 가지 정규형으로 쪼갬, 새 이름 도입) + **완비 규칙 CR1~CR6**의 포화.
# 3. 끝나면 A ⊑ B ⟺ B ∈ S(A). 각 추가마다 **근거**를 기록하면 추론을 설명할 수 있다.
# 4. **≡(정의된 클래스)**만 자동 분류를 만든다. ⊑(원시 클래스)는 필요조건만 준다.
# 5. 역할 사슬과 추이성(CR5)으로 메레올로지·위치 상속을 처리한다.
# 6. 개체를 **명목 개념 {a}**으로 바꾸면 같은 알고리즘으로 ABox 실현까지 할 수 있다.
#
# ## 생각해 볼 질문
#
# 1. EL에는 부정이 없으므로 "와이어 톱과 플라즈마 토치는 서로소다"를 쓸 수 없다. (OWL 2 EL은 ⊥를 허용해 A ⊓ B ⊑ ⊥로 서로소를 표현한다.) 이 공리를 분류기에 추가하려면 어떤 규칙이 필요할까?
# 2. 정의를 ≡로 쓰는 것은 "이 조건이면 반드시 이것이다"라는 강한 주장이다. 실제 영역에서 이 주장이 틀리는 경우(예외)를 어떻게 다뤄야 할까?
#
# ## 연습문제
#
# **문제 15-1.** `kb`에 `kb.equiv(A_("RationalBeing"), Exists("hasCapacity", A_("Reason")))`를 추가하고, 어떤 새 포섭 관계가 생길지 예상한 뒤 확인하세요. `explain`으로 ReasoningRobot ⊑ RationalBeing의 근거를 출력하세요.
#
# **문제 15-2.** 분류기에 ⊥를 지원하세요: `Bottom`을 추가하고, 공리 `A ⊓ B ⊑ ⊥`를 넣었을 때 S(C)에 ⊥가 들어가면 "C는 만족 불가능"으로 보고하도록 만드세요. 또 (A, B) ∈ R(r)이고 ⊥ ∈ S(B)이면 ⊥ ∈ S(A)라는 규칙이 왜 필요한지 설명하세요.
#
# **문제 15-3.** 실습 5에 "cut_op_3은 saw1을 사용했다"(`usesDevice`)를 추가하고, "다이아몬드 와이어 톱을 사용한 작업"을 정의해 cut_op_3이 분류되도록 만드세요. (saw1의 부품 정보를 어떻게 더 넣어야 하는지 생각해 보세요.)

# %%
# 문제 15-1 ~ 15-3 풀이 공간
