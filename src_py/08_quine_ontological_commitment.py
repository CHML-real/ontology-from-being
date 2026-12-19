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
# # 08. 콰인과 존재론적 개입 — "존재한다는 것은 변항의 값이 되는 것이다"
#
# **학습 목표**
# - 콰인의 논문 "무엇이 있는가에 관하여(On What There Is, 1948)"의 문제의식(플라톤의 수염)을 설명할 수 있다.
# - **존재론적 개입(ontological commitment)**의 기준을 이해하고, 작은 1차 논리 평가기로 직접 적용해 본다.
# - 러셀의 **기술 이론**으로 "현재 프랑스 왕은 대머리가 아니다"의 두 가지 읽기(범위의 중의성)를 구분하고, 진릿값이 갈리는 것을 확인한다.
# - 온톨로지와 데이터 스키마가 **무엇에 개입하는지** 읽어 내는 법을 익힌다.
#
# ---
#
# ## 들어가며
#
# 01장에서 "존재는 성질이 아니라 양화(∃)다"라는 칸트·프레게의 생각을 봤습니다.
# 콰인은 이 생각을 한 걸음 더 밀고 나가, **존재 논쟁을 판정하는 방법**을 제시합니다.
#
# > 어떤 이론이 무엇이 있다고 말하는지 알고 싶은가? 그 이론을 1차 논리로 번역하라. 그리고 그 이론이 참이 되려면 **양화사의 변항이 무엇을 값으로 가져야 하는지** 보라. 그것이 그 이론이 개입하는 존재자들이다.
#
# 이 기준은 철학에서 논쟁적이지만, 공학에는 거의 그대로 들어맞습니다.
# **온톨로지 = 시스템이 가정하는 대상 영역(domain of discourse)의 명세.**
# 즉 공학 온톨로지는 시스템의 존재론적 개입을 명시적으로 적은 문서입니다.

# %% [markdown]
# ## 1. 플라톤의 수염
#
# 콰인은 논문을 이런 수수께끼로 시작합니다.
#
# 맥스(McX)라는 철학자가 말합니다. "페가수스는 **있다**. 왜냐하면 당신이 '페가수스는 없다'고 말할 때, 당신은 무언가에 대해 말하고 있기 때문이다. 아무것도 없다면 당신의 말은 아무것에 대한 것도 아니고 무의미할 것이다."
#
# 이것이 01장의 파르메니데스 문제의 현대판입니다. 콰인은 이 논증을 **'플라톤의 수염'**이라고 불렀습니다.
# 너무 질겨서 오컴의 면도날을 무디게 만드는 수염이라는 뜻입니다. 이 수염을 그대로 두면 존재하지 않는 모든 것(황금산, 둥근 사각형, 내일의 사건)이 어떤 의미로든 '있게' 됩니다.
#
# 와이먼(Wyman)이라는 다른 철학자는 한발 물러섭니다. "페가수스는 **존재(exist)**하지는 않지만, **실현되지 않은 가능자(possible)**로서 **있다(be)**." (마이농의 입장에 가깝습니다.)
# 콰인은 이것을 "무성한 우주", "가능자들의 빈민가"라고 비판합니다. 문 앞에 서 있는 가능한 뚱뚱한 남자와 가능한 대머리 남자는 같은 가능자인가, 다른 가능자인가? 가능자에게는 **동일성 기준**이 없습니다(10장).
#
# 콰인의 해법은 러셀의 기술 이론을 쓰는 것입니다. 그 전에 콰인의 기준부터 정확히 봅시다.

# %% [markdown]
# ## 2. 콰인의 기준
#
# 1. 이론의 문장들을 **1차 논리(정규 표기, canonical notation)**로 옮긴다.
# 2. 이름(고유명사)은 모두 **술어로 바꿔서 제거**한다. ("페가수스" → "페가수스화한다(Pegasizes)")
# 3. 남은 것은 술어, 연결사, 양화사, 변항뿐이다.
# 4. 이론이 참이려면 **존재 양화사 ∃x의 변항이 어떤 대상을 값으로 가져야 하는가?** 그 대상들이 이론의 **존재론적 개입**이다.
#
# 주의할 점: 이 기준은 "무엇이 **실제로** 있는가"를 알려 주지 않습니다. "이 이론이 무엇이 있다고 **말하는가**"를 알려 줍니다.
# 무엇이 실제로 있는지는 어느 이론을 받아들일지에 달려 있고, 콰인은 그것을 과학 전체의 단순성·설명력으로 판단해야 한다고 보았습니다.

# %% [markdown]
# ## 3. 실습 1: 1차 논리 평가기와 개입 추적
#
# 작은 모형(영역 + 술어의 외연)과, 그 위에서 공식을 평가하는 함수를 만듭니다.
# 평가하면서 **∃가 참이 되는 데 쓰인 값(목격자, witness)**을 모아, 그것을 개입 목록으로 돌려줍니다.
# (12장에서 1차 논리를 본격적으로 다룹니다. 여기서는 필요한 만큼만 만듭니다.)

# %%
model = {
    "domain": {"socrates", "plato", "bucephalus", "athens"},
    "Human":  {"socrates", "plato"},
    "Horse":  {"bucephalus"},
    "City":   {"athens"},
    "Bald":   {"socrates"},
    "LivesIn": {("socrates", "athens"), ("plato", "athens")},
    "Pegasizes": set(),            # 페가수스화하는 것은 아무것도 없다
    "KingOfFrance": set(),         # 현재 프랑스 왕은 없다
}

# 공식 표현: ("pred", P, 항...), ("not", A), ("and", A, B), ("or", A, B), ("implies", A, B),
#            ("exists", x, A), ("forall", x, A), ("eq", 항1, 항2)
def evaluate(f, m, env=None, witnesses=None):
    env = env or {}
    op = f[0]
    if op == "pred":
        _, P, *args = f
        vals = tuple(env.get(a, a) for a in args)
        return (vals[0] if len(vals) == 1 else vals) in m[P]
    if op == "eq":
        return env.get(f[1], f[1]) == env.get(f[2], f[2])
    if op == "not":
        return not evaluate(f[1], m, env, witnesses)
    if op == "and":
        return evaluate(f[1], m, env, witnesses) and evaluate(f[2], m, env, witnesses)
    if op == "or":
        return evaluate(f[1], m, env, witnesses) or evaluate(f[2], m, env, witnesses)
    if op == "implies":
        return (not evaluate(f[1], m, env, witnesses)) or evaluate(f[2], m, env, witnesses)
    if op == "exists":
        _, var, body = f
        for d in sorted(m["domain"]):
            if evaluate(body, m, {**env, var: d}, witnesses):
                if witnesses is not None:
                    witnesses.add(d)
                return True
        return False
    if op == "forall":
        _, var, body = f
        return all(evaluate(body, m, {**env, var: d}, witnesses) for d in m["domain"])
    raise ValueError(op)

def commitments(f, m):
    w = set()
    return evaluate(f, m, witnesses=w), w

s1 = ("exists", "x", ("and", ("pred", "Human", "x"), ("pred", "LivesIn", "x", "athens")))
s2 = ("exists", "x", ("pred", "Horse", "x"))
s3 = ("forall", "x", ("implies", ("pred", "Human", "x"), ("pred", "LivesIn", "x", "athens")))

for label, f in [("아테네에 사는 사람이 있다", s1), ("말이 있다", s2), ("모든 사람은 아테네에 산다", s3)]:
    truth, w = commitments(f, model)
    print(f"{label:16s} → 참? {truth},  ∃의 목격자: {w if w else '없음'}")

# %% [markdown]
# **결과 읽기.**
# - "아테네에 사는 사람이 있다"가 참이려면 영역에 아테네에 사는 사람(여기서는 plato가 첫 목격자)이 **있어야** 합니다. 이 문장은 그런 사람의 존재에 개입합니다.
# - "모든 사람은 아테네에 산다"(∀)는 목격자를 요구하지 않습니다. 사람이 하나도 없어도 참입니다(공허한 참). **보편 문장은 존재에 개입하지 않습니다.** 이것은 13장에서 `∀r.C`의 공허한 참 문제로 다시 나옵니다.

# %% [markdown]
# ## 4. 실습 2: 페가수스 — 이름을 술어로 바꾸기
#
# "페가수스는 존재하지 않는다"를 두 가지로 써 봅시다.

# %%
naive   = ("not", ("pred", "Pegasizes", "pegasus"))                # 이름 'pegasus'를 그대로 씀
russell = ("not", ("exists", "x", ("pred", "Pegasizes", "x")))     # ¬∃x Pegasizes(x)

print("러셀·콰인식: 참?", evaluate(russell, model), "/ 개입:", commitments(russell, model)[1] or "없음")
print("이름식: 'pegasus'가 영역에 있는가?", "pegasus" in model["domain"])

# %% [markdown]
# 이름식 표현 `¬Pegasizes(pegasus)`는 상수 `pegasus`를 씁니다. 1차 논리에서 상수는 **영역의 어떤 대상을 반드시 가리켜야** 합니다.
# 그러니 이 문장을 쓰는 순간 페가수스라는 대상을 가정하게 됩니다. 맥스의 함정에 빠진 것입니다.
#
# 러셀·콰인식 표현 `¬∃x Pegasizes(x)`는 **아무 대상도 가리키지 않습니다.** "페가수스화하는 것은 아무것도 없다"는 영역 전체를 훑어서 그런 것이 없음을 말할 뿐입니다.
# 수염이 깎였습니다.
#
# **공학적 함의**: 데이터베이스나 지식그래프에 `pegasus`라는 **노드를 만드는 것** 자체가 그것을 영역 안의 대상으로 다루겠다는 개입입니다.
# 01장의 교훈("계획된 톱이 아니라 톱에 관한 계획을 대상으로 세워라")이 여기서 논리적 근거를 얻습니다.

# %% [markdown]
# ## 5. 실습 3: 러셀의 기술 이론과 범위의 중의성
#
# 러셀(1905)은 "현재 프랑스 왕은 대머리다"처럼 **한정 기술(the F)**을 포함한 문장을 이렇게 분석했습니다.
#
# > ∃x ( KingOfFrance(x) ∧ ∀y (KingOfFrance(y) → y = x) ∧ Bald(x) )
# > "현재 프랑스 왕인 것이 **적어도 하나** 있고, **많아야 하나**이며, 그것은 대머리다."
#
# 현재 프랑스 왕은 없으므로 첫 조건이 거짓이고, 문장 전체는 **거짓**입니다. 무의미하지도 않고, 존재하지 않는 왕을 가정하지도 않습니다.
#
# 더 흥미로운 것은 부정문입니다. "현재 프랑스 왕은 대머리가 **아니다**"에는 두 가지 읽기가 있습니다.
#
# - **좁은 범위의 부정**: 프랑스 왕이 있고, 그는 대머리가 아니다. → ∃x (K(x) ∧ 유일 ∧ ¬Bald(x)) → **거짓** (왕이 없으므로)
# - **넓은 범위의 부정**: "현재 프랑스 왕은 대머리다"는 사실이 아니다. → ¬∃x (K(x) ∧ 유일 ∧ Bald(x)) → **참**

# %%
def the(F, G):
    """러셀식 한정 기술: 'the F is G' = ∃x (F(x) ∧ ∀y (F(y) → y=x) ∧ G(x))"""
    return ("exists", "x", ("and", ("pred", F, "x"),
                    ("and", ("forall", "y", ("implies", ("pred", F, "y"), ("eq", "y", "x"))),
                            G("x"))))

king_is_bald         = the("KingOfFrance", lambda v: ("pred", "Bald", v))
narrow_not_bald      = the("KingOfFrance", lambda v: ("not", ("pred", "Bald", v)))
wide_not_bald        = ("not", king_is_bald)

print("현재 프랑스 왕은 대머리다              :", evaluate(king_is_bald, model))
print("[좁은 범위] 왕이 있고 대머리가 아니다  :", evaluate(narrow_not_bald, model))
print("[넓은 범위] '왕은 대머리다'는 거짓이다 :", evaluate(wide_not_bald, model))

# 비교: 실제로 존재하는 사람에 대한 한정 기술
model["TeacherOfAristotle"] = {"plato"}
print("\n아리스토텔레스의 스승은 대머리다 :", evaluate(the("TeacherOfAristotle", lambda v: ("pred", "Bald", v)), model))
print("(유일성 실패 예) 그 사람은 대머리다 :",
      evaluate(the("Human", lambda v: ("pred", "Bald", v)), model), "← 사람이 둘이라 '그 사람'이 성립하지 않음")

# %% [markdown]
# **결과 읽기.** 같은 한국어 문장이 범위에 따라 거짓도, 참도 됩니다.
# 자연어의 부정은 범위가 모호하고, 논리 형식으로 옮겨야 비로소 무엇을 주장하는지 분명해집니다.
#
# 마지막 예도 중요합니다. "그 사람"은 영역에 사람이 **둘**(socrates, plato)이라 유일성 조건이 깨져 거짓이 됩니다.
# 데이터 질의에서도 "그 담당자", "그 장비"처럼 유일성을 가정하는 질의가 실제로는 여러 결과를 돌려주는 일이 흔합니다.
# 24장 OWL의 `FunctionalProperty`(값이 많아야 하나)는 이 유일성 조건을 명시하는 장치입니다.

# %% [markdown]
# ## 6. 실습 4: 스키마와 온톨로지의 개입 읽기
#
# 콰인의 기준을 공학 산출물에 적용해 봅시다. 데이터 스키마나 온톨로지 공리가 **무엇의 존재를 요구하는지**를 읽어 냅니다.
#
# 원칙은 간단합니다.
# - **테이블/클래스를 둔다** = 그 종류의 대상이 영역에 있을 수 있다고 가정한다.
# - **존재 제약**(`Pump ⊑ ∃hasMotor.Motor`, "모든 펌프는 모터를 가진다")을 둔다 = 펌프가 하나라도 있으면 모터도 **반드시** 있다고 개입한다.
# - **보편 제약**(`Pump ⊑ ∀hasMotor.ElectricMotor`, "펌프의 모터는 모두 전동기")은 존재를 요구하지 않는다.

# %%
ontology_axioms = [
    # (주어 클래스, 종류, 속성, 대상 클래스)
    ("CuttingOperation", "exists", "usesDevice", "CuttingDevice"),
    ("CuttingOperation", "exists", "hasAgent",   "Person"),
    ("CuttingOperation", "exists", "produces",   "WastePiece"),
    ("CuttingDevice",    "forall", "poweredBy",  "ElectricSource"),
    ("WastePiece",       "exists", "hasActivity", "ActivityMeasurement"),
]

def committed_kinds(axioms, seed_classes):
    """seed 클래스의 인스턴스가 하나 있다고 할 때, 존재 제약을 따라 반드시 있어야 하는 종류들."""
    required, frontier = set(seed_classes), list(seed_classes)
    trail = []
    while frontier:
        c = frontier.pop()
        for (s, kind, p, o) in axioms:
            if s == c and kind == "exists" and o not in required:
                required.add(o); frontier.append(o); trail.append(f"{s} ⊑ ∃{p}.{o}")
    return required, trail

req, trail = committed_kinds(ontology_axioms, {"CuttingOperation"})
print("절단 작업이 하나 기록되면 반드시 존재해야 하는 종류:", sorted(req))
print("근거 공리:"); [print("   ", t) for t in trail]
print("※ ElectricSource는 ∀ 제약에만 나오므로 존재를 요구하지 않는다.")

# %% [markdown]
# **결과 읽기.** 이 온톨로지는 절단 작업 하나를 기록하는 순간 장치, 사람, 폐기물 조각, 그리고 **방사능 측정**까지 존재한다고 가정합니다.
# 이것이 설계 의도와 맞는지 점검해야 합니다. 예를 들어 시험 절단처럼 폐기물이 나오지 않는 작업이 있다면 `∃produces.WastePiece`는 지나친 개입입니다.
#
# 반대로 개입이 너무 적으면 추론할 거리가 없어집니다. **개입의 양은 설계의 선택**이며, 콰인의 기준은 그 선택을 눈에 보이게 해 줍니다.

# %% [markdown]
# ## 7. 콰인 이후: 불가결성 논증과 그 너머
#
# 콰인의 기준을 받아들이면 곤란한 결론도 따라옵니다.
# 물리학 이론은 "∃x (x는 실수이고, 전자의 질량이 x kg이다)"처럼 **수(number)에 대한 양화**를 피할 수 없습니다.
# 물리학을 받아들인다면 수의 존재에도 개입하게 됩니다. 이것이 **콰인-퍼트넘 불가결성 논증**이고, 유명론자들에게 큰 도전이 되었습니다(필드는 수 없이 물리학을 다시 쓰려는 시도를 했습니다).
#
# 01장의 카르나프는 다르게 봅니다. "수가 있는가?"는 수 언어를 쓰기로 한 **틀 안에서는** 사소한 질문이고, 틀을 채택할지는 **실용적 선택**이라는 것입니다.
#
# 공학 온톨로지 설계자는 대개 카르나프 쪽에 서게 됩니다. "측정값을 독립 대상으로 둘까?"는 진리 문제가 아니라 **어떤 질문에 답해야 하는가**의 문제입니다.
# 그러나 일단 선택했다면, 콰인의 기준대로 **그 선택이 무엇에 개입하는지 정확히 알고** 있어야 합니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. **플라톤의 수염**: "없는 것에 대해 말한다면 그것은 어떻게든 있어야 한다"는 혼동.
# 2. **콰인의 기준**: 이론을 1차 논리로 옮겼을 때, 참이 되려면 ∃의 변항이 값으로 가져야 하는 것 = 존재론적 개입.
# 3. 이름(상수)은 영역의 대상을 반드시 가리킨다. 이름을 **술어로 바꾸면** 개입 없이 비존재를 말할 수 있다.
# 4. **러셀의 기술 이론**: "the F is G" = 적어도 하나 + 많아야 하나 + G. 부정의 범위에 따라 진릿값이 갈린다.
# 5. 보편 문장(∀)은 존재에 개입하지 않는다. **존재 제약(∃)**이 개입을 만든다.
# 6. 스키마·온톨로지의 개입을 읽어 내면, 지나친 가정과 부족한 가정을 점검할 수 있다.
#
# ## 생각해 볼 질문
#
# 1. 지식그래프에서 "취소된 작업 op9" 노드는 무엇에 대한 것인가? 취소된 작업은 '있는' 작업인가? 어떻게 모델링해야 콰인의 기준에서 깔끔한가?
# 2. LLM이 "현재 프랑스 왕은 대머리가 아니다"를 들었을 때 어떤 읽기를 택할까? 이런 중의성이 LLM 출력 검증(32장)에 어떤 문제를 일으킬까?
#
# ## 연습문제
#
# **문제 8-1.** "셜록 홈스는 베이커가 221B에 산다"를 (a) 이름을 그대로 쓰는 방식과 (b) 기술 이론 방식으로 공식화하고 `commitments()`로 비교하세요. 이야기 속에서의 참을 다루려면 어떤 장치가 더 필요할까요? (힌트: 소설이라는 정보 개체, "이야기에 따르면" 연산자)
#
# **문제 8-2.** `ontology_axioms`에서 시험 절단(`TestCut ⊑ CuttingOperation`)은 폐기물을 만들지 않는다고 하자. 존재 제약을 어떻게 고쳐야 하는지 제안하고, `committed_kinds`로 결과를 확인하세요.

# %%
# 문제 8-1, 8-2 풀이 공간
