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
# # 10. 동일성과 지속 — '같은 것'이란 무엇인가
#
# **학습 목표**
# - **수적 동일성**과 **질적 동일성(유사성)**을 구분할 수 있다.
# - 라이프니츠 법칙(동일자 식별 불가능성, 식별 불가능자 동일성)의 두 방향을 구분하고, 어느 쪽이 논쟁적인지 설명할 수 있다.
# - 테세우스의 배를 시뮬레이션하며 **동일성 기준(identity criteria)**이 왜 영역마다 명시되어야 하는지 체감한다.
# - 지속(persistence)에 대한 두 이론, **3차원주의(지속주의)**와 **4차원주의(영속주의)**를 비교하고, 시간적 부분 모델을 구현한다.
# - 이것이 데이터 통합(같은 대상의 다른 기록 합치기)과 OWL의 `owl:sameAs`로 이어지는 것을 미리 본다.
#
# ---
#
# ## 들어가며
#
# 자산 관리 시스템에는 "DWS-2021-0007"이라는 톱이 있고, 현장 작업 로그에는 "와이어 톱 1호기"가 있습니다. 둘은 같은 기계일까요?
# 그 톱은 3년 동안 모터를 두 번, 와이어를 수십 번 교체했습니다. 지금의 톱은 3년 전의 그 톱과 같은 톱일까요?
# 이 톱을 절단해 폐기물로 만들면, 폐기물 드럼 안의 강철은 '그 톱'일까요?
#
# 이것이 **동일성(identity)**의 문제입니다.
# 데이터 통합(엔티티 해결, entity resolution), 자산 이력 관리, 폐기물 추적이 모두 이 문제 위에 서 있습니다.
# 그리고 철학자들은 이 문제를 2500년 동안 다뤄 왔습니다.

# %% [markdown]
# ## 1. 두 종류의 '같음'
#
# - **질적 동일성 (qualitative identity)**: 성질이 같음. "두 톱은 같은 모델이다", "두 사람이 같은 옷을 입었다."
# - **수적 동일성 (numerical identity)**: 하나이고 같은 것임. "샛별과 개밥바라기는 같은 별(금성)이다."
#
# 일상 언어 "같은"은 두 뜻을 섞어 씁니다. 그러나 온톨로지와 데이터에서는 엄격히 구분해야 합니다.
# 두 기록을 합칠지(같은 대상) 말지(닮은 다른 대상)가 여기에 달려 있기 때문입니다.
#
# 수적 동일성은 논리적으로 다음 성질을 가집니다.
# - 반사적: a = a
# - 대칭적: a = b → b = a
# - 추이적: a = b, b = c → a = c
#
# 질적 유사성은 추이적이지 **않을** 수 있습니다(06장의 '불완전한 공동체'). 비슷하고, 비슷하고, 비슷하다 보면 전혀 다른 것에 이릅니다.

# %% [markdown]
# ## 2. 라이프니츠 법칙의 두 방향
#
# **(1) 동일자 식별 불가능성 (Indiscernibility of Identicals)**: a = b이면, a와 b는 모든 성질을 공유한다.
# - 이것은 거의 논란이 없습니다. 같은 것이라면 당연히 성질이 같아야 합니다.
# - 이 원리는 **추론**에 쓰입니다. a = b를 알면 a의 정보를 b에도 붙일 수 있습니다. OWL 추론기가 `sameAs`를 발견하면 두 기록의 속성을 합치는 근거가 이것입니다(24장).
# - 다만 '시간에 따라 변하는 성질'을 생각하면 미묘해집니다. 3년 전의 톱은 녹슬지 않았고 지금 톱은 녹슬었습니다. 그러면 둘은 같은 것이 아닌가? (4절의 지속 문제)
#
# **(2) 식별 불가능자 동일성 (Identity of Indiscernibles)**: a와 b가 모든 성질을 공유하면, a = b이다.
# - 이것은 **논쟁적**입니다. 블랙(M. Black)은 "완전히 비어 있는 우주에 정확히 똑같은 쇠공 두 개만 있다"는 사고 실험을 제시했습니다. 두 공은 모든 성질이 같지만 둘입니다.
# - 공학에서도 문제가 됩니다. 같은 로트에서 나온 비드 두 개는 측정 가능한 모든 성질이 같지만 다른 비드입니다.
# - OWL 추론기는 이 방향을 **쓰지 않습니다.** 속성이 다 같다고 sameAs를 추론하지 않습니다. 동일성은 명시적 근거(같은 일련번호 등)가 있을 때만 추론합니다.

# %% [markdown]
# ### 실습 1: 두 방향의 차이를 데이터 통합으로 보기

# %%
records = {
    "asset_DB_0042":  {"serial": "DWS-2021-0007", "model": "DWS3000", "location": "roomA", "last_inspection": "2026-11-02"},
    "field_log_saw1": {"serial": "DWS-2021-0007", "model": "DWS3000", "location": "roomA", "operating_hours": 1240},
    "bead_A":         {"model": "BEAD-11", "lot": "L2026-05", "diameter_mm": 11.0},
    "bead_B":         {"model": "BEAD-11", "lot": "L2026-05", "diameter_mm": 11.0},
}

# (1) 근거 기반: 동일성 기준(일련번호)이 같으면 같은 대상 → 정보 병합 (동일자 식별 불가능성 적용)
def merge_by_key(recs, key):
    groups = {}
    for rid, r in recs.items():
        if key in r:
            groups.setdefault(r[key], []).append(rid)
    return {k: v for k, v in groups.items() if len(v) > 1}

same = merge_by_key(records, "serial")
print("[일련번호 기준] 같은 대상:", same)
for ids in same.values():
    merged = {}
    for i in ids: merged.update(records[i])
    print("   병합된 정보:", merged)

# (2) 식별 불가능자 동일성을 적용하면?
def merge_if_indiscernible(recs):
    ids = list(recs)
    return [(a, b) for i, a in enumerate(ids) for b in ids[i+1:] if recs[a] == recs[b]]

print("\n[속성이 모두 같으면 같다고 보면] 합쳐질 쌍:", merge_if_indiscernible(records))
print("   → bead_A와 bead_B는 다른 비드인데 하나로 합쳐진다. 식별 불가능자 동일성은 위험하다.")

# %% [markdown]
# **교훈**: 동일성은 "성질이 다 같다"가 아니라 **그 종류에 맞는 동일성 기준**으로 판단해야 합니다.
# 톱은 일련번호로, 비드는 (개별 추적이 필요하다면) 개별 식별자를 부여해야 하고, 그럴 필요가 없다면 비드는 개체가 아니라 **수량**으로 다루는 편이 낫습니다(「비드 BEAD-11 × 40개」).

# %% [markdown]
# ## 3. 테세우스의 배
#
# 플루타르코스의 이야기입니다. 아테네 사람들은 테세우스가 타고 돌아온 배를 기념으로 보존하면서, 썩은 판자를 하나씩 새것으로 바꿨습니다.
# 모든 판자를 바꾼 뒤에도 그것은 테세우스의 배인가?
#
# 홉스는 여기에 한 가지를 더했습니다. 누군가 떼어 낸 옛 판자들을 모두 모아 원래대로 다시 조립했다면, **어느 쪽이** 테세우스의 배인가?

# %%
N = 10
ship_A = {"name": "ship_A", "planks": [f"old{i}" for i in range(N)]}
discarded = []
history = []
for t in range(N):
    old = ship_A["planks"][t]
    ship_A["planks"][t] = f"new{t}"
    discarded.append(old)
    history.append((t, old, f"new{t}"))

ship_B = {"name": "ship_B", "planks": discarded[:]}     # t=10에 옛 판자로 재조립
original = {f"old{i}" for i in range(N)}

criteria = {
    "재료 기준 (원래 판자의 비율)":  lambda s: f"{len(set(s['planks']) & original) / N:.0%}",
    "연속성 기준 (끊김 없는 교체 사슬)": lambda s: "예" if s["name"] == "ship_A" else "아니오",
    "기능·위치 기준 (항구에서 계속 쓰임)": lambda s: "예" if s["name"] == "ship_A" else "아니오",
    "설계·형상 기준 (원래 설계와 일치)": lambda s: "예",
}
print(f"{'기준':28s} {'ship_A':>8s} {'ship_B':>8s}")
for name, f in criteria.items():
    print(f"{name:28s} {f(ship_A):>8s} {f(ship_B):>8s}")

# %% [markdown]
# 기준마다 답이 다릅니다.
# - **재료 기준**은 B를 원래 배로 봅니다. 그러나 "판자 몇 %를 바꾸면 다른 배인가?"라는 경계 문제(무더기 역설, sorites)가 생깁니다.
# - **연속성 기준**은 A를 원래 배로 봅니다. 한 번에 하나씩, 끊김 없이 이어진 변화의 사슬이 있기 때문입니다.
# - **설계 기준**은 둘 다 원래 배라고 해서 동일성의 추이성을 깨뜨립니다(A = 원래, B = 원래, 그러나 A ≠ B).
#
# 핵심은 "정답"이 아니라 이것입니다. **어느 기준을 쓸지 정하지 않으면 '같은 배'라는 말은 의미가 확정되지 않는다.**

# %%
import matplotlib.pyplot as plt

steps = list(range(N + 1))
plt.figure(figsize=(6, 3))
plt.plot(steps, [(N - t) / N for t in steps], marker="o", label="ship_A: share of original planks")
plt.plot(steps, [0] * N + [1.0], marker="s", label="ship_B: share (exists only at t=10)")
plt.axhline(0.5, ls="--", c="gray", label="arbitrary 50% threshold?")
plt.xlabel("replacement step"); plt.ylabel("share"); plt.legend(fontsize=7); plt.title("Ship of Theseus")
plt.show()

# %% [markdown]
# ### 실무의 동일성 기준
#
# 해체 현장에서는 같은 '물건'에도 목적에 따라 다른 동일성 기준이 쓰입니다.
#
# | 목적 | 동일성 기준 | 예 |
# |---|---|---|
# | 설비 자산 관리 | 자산 번호(연속성) | 모터를 바꿔도 같은 펌프 P-101 |
# | 방사성 폐기물 추적 | **물질의 출처**(재료) | 같은 철판이 어느 구역에서 나왔는가 |
# | 인허가 | 설계 사양(형상) | 승인된 설계와 같은 사양인가 |
# | 정비 이력 | 부품 일련번호 | 이 모터가 어느 펌프에 달려 있었나 |
#
# 같은 '펌프'를 다루는 두 시스템이 서로 다른 기준을 쓰면, 데이터를 합칠 때 "같은 펌프"의 의미가 어긋납니다.
# 18장 OntoClean은 이것을 **"이 클래스는 동일성 기준을 제공하는가(+I)"**라는 메타속성으로 형식화하고, 24장 OWL은 `InverseFunctionalProperty`(값이 같으면 같은 대상)로 동일성 기준을 선언하게 해 줍니다.

# %% [markdown]
# ## 4. 지속: 변화 속에서 같은 것으로 남는다는 것
#
# 테세우스의 배 밑에는 더 일반적인 문제가 있습니다. 사물은 시간에 따라 성질이 바뀝니다.
# 어제의 톱은 녹슬지 않았고 오늘의 톱은 녹슬었습니다. 라이프니츠 법칙(1)에 따르면 성질이 다른 것은 같은 것이 아닌데, 어떻게 어제의 톱과 오늘의 톱이 같을 수 있을까요?
# 이것을 **일시적 내재성의 문제(problem of temporary intrinsics)**라고 합니다. 두 가지 대표적 해법이 있습니다.
#
# ### 3차원주의 (지속주의, endurantism)
# 사물은 매 순간 **온전히(wholly)** 존재하며 시간을 관통해 지속한다.
# 성질은 시간에 상대적이다: 톱은 "t₁에 녹슬지 않음", "t₂에 녹슮"을 가진다. 성질이 사실은 시간과의 관계다.
# - 상식에 가깝다. "이 톱"은 지금 여기에 통째로 있다.
#
# ### 4차원주의 (영속주의, perdurantism)
# 사물은 공간적 부분을 가지듯 **시간적 부분(temporal part)**을 가진다. 톱은 3차원 물체가 아니라 시간에 걸쳐 뻗은 **시공간 벌레(spacetime worm)**다.
# 녹슨 것은 '톱의 t₂ 시간 조각'이고, 녹슬지 않은 것은 '톱의 t₁ 시간 조각'이다. 서로 다른 조각이니 모순이 없다.
# - 물리학(상대성 이론)과 잘 맞고, 테세우스 문제를 우아하게 푼다.
#
# 17장의 BFO는 두 관점을 **모두** 받아들입니다. 사물은 **연속체(continuant, 3D)**로, 과정·사건은 **발생체(occurrent, 4D)**로 나눕니다.
# 톱은 연속체이고, '톱의 생애'나 '절단 작업'은 발생체입니다.

# %% [markdown]
# ### 실습 2: 두 관점으로 같은 이력을 모델링하기

# %%
# 3D 모델: 대상 하나 + 시간에 상대적인 성질
saw_3d = {
    "id": "saw1",
    "properties": [  # (속성, 값, 시작, 끝)
        ("rusted", False, 2023, 2025),
        ("rusted", True, 2025, 2027),
        ("motor", "motorA", 2023, 2024),
        ("motor", "motorB", 2024, 2027),
    ],
}

def value_at_3d(obj, prop, year):
    for p, v, s, e in obj["properties"]:
        if p == prop and s <= year < e:
            return v

# 4D 모델: 대상 = 시간 조각들의 합. 각 조각이 성질을 '그냥' 가진다
saw_4d = {
    "worm": "saw1",
    "temporal_parts": [
        {"id": "saw1@2023", "span": (2023, 2024), "rusted": False, "motor": "motorA"},
        {"id": "saw1@2024", "span": (2024, 2025), "rusted": False, "motor": "motorB"},
        {"id": "saw1@2025", "span": (2025, 2027), "rusted": True,  "motor": "motorB"},
    ],
}

def value_at_4d(worm, prop, year):
    for tp in worm["temporal_parts"]:
        if tp["span"][0] <= year < tp["span"][1]:
            return tp[prop], tp["id"]

for y in [2023, 2024, 2026]:
    print(f"{y}년: [3D] saw1이 {y}년에 rusted={value_at_3d(saw_3d, 'rusted', y)}, motor={value_at_3d(saw_3d, 'motor', y)}   "
          f"[4D] 조각 {value_at_4d(saw_4d, 'rusted', y)[1]}이 rusted={value_at_4d(saw_4d, 'rusted', y)[0]}")

# %% [markdown]
# 두 모델은 같은 정보를 담지만 **누가 성질을 가지는가**가 다릅니다.
# - 3D: saw1이라는 하나의 대상이 "어느 시점에" 성질을 가진다. → 데이터베이스의 **유효 기간(valid time) 칼럼**
# - 4D: saw1의 시간 조각이 성질을 무조건 가진다. → 데이터 웨어하우스의 **스냅숏/버전 레코드**
#
# 실무에서는 3D가 더 흔하지만, "2024년의 그 톱에 대해" 따로 정보를 매달아야 할 때(예: 그 시기의 인허가 상태, 그 시기의 소유자) 4D가 편합니다.

# %%
# 4D로 테세우스 문제 다시 보기: 두 '벌레'가 판자라는 다른 벌레들을 공유할 뿐
def worm_A():
    planks, parts = [f"old{i}" for i in range(N)], []
    for t in range(N + 1):
        parts.append((t, frozenset(planks)))
        if t < N:
            planks = planks[:]; planks[t] = f"new{t}"
    return parts

def worm_B():
    return [(N, frozenset(f"old{i}" for i in range(N)))]

A4, B4 = worm_A(), worm_B()
print("ship_A 벌레의 시간 조각 수:", len(A4), "/ ship_B 벌레의 시간 조각 수:", len(B4))
print("A의 t=0 조각과 B의 t=10 조각이 공유하는 판자 수:", len(A4[0][1] & B4[0][1]))
print("→ A와 B는 서로 다른 벌레다. 둘은 '판자 old0~old9'라는 또 다른 벌레들(각 판자의 생애)을 서로 다른 시간에 공유한다.")

# %% [markdown]
# 4D 관점에서는 모순이 사라집니다. "테세우스의 배"라는 말이 A 벌레를 가리키는지, "원래 판자들의 배 모양 배열"을 가리키는지가 모호했을 뿐입니다.
# 동일성 문제의 상당수는 이렇게 **말이 무엇을 가리키는지가 모호한 것**으로 드러납니다. 그래서 온톨로지는 동일성 기준을 명시하라고 요구합니다.

# %% [markdown]
# ## 5. 동일성 기준이 없는 것들
#
# 콰인은 "동일성 없이는 존재자도 없다(No entity without identity)"고 말했습니다.
# 어떤 종류의 대상을 영역에 넣으려면, 그 종류의 두 대상이 **언제 같고 언제 다른지** 말할 수 있어야 한다는 뜻입니다.
#
# 08장에서 와이먼의 '가능한 뚱뚱한 남자'를 콰인이 거부한 이유가 이것입니다. 문 앞의 가능한 뚱뚱한 남자와 가능한 대머리 남자는 같은 가능자인가? 답할 방법이 없습니다.
#
# 실무에서도 동일성 기준이 없는 것을 개체로 만들면 문제가 생깁니다.
# - "오염(contamination)"을 개체로 만들면, 두 오염 기록이 같은 오염인지 판단할 수 없습니다. → 오염은 **표면이 가진 성질(quality)**로 두는 편이 낫습니다.
# - "물 100리터"를 개체로 만들고 그중 50리터를 덜어 내면, 남은 50리터는 원래 개체인가? → 물질(mass)은 **양(quantity)**으로 다루거나, 특정 용기의 내용물로 둡니다.

# %% [markdown]
# ## 핵심 정리
#
# 1. **수적 동일성**(하나이고 같은 것)과 **질적 동일성**(성질이 같음)을 구분하라.
# 2. 라이프니츠 법칙: '동일자 식별 불가능성'은 안전한 추론 원리, '식별 불가능자 동일성'은 위험하다. OWL은 앞의 것만 쓴다.
# 3. 테세우스의 배: 재료·연속성·설계 기준이 서로 다른 답을 낸다. **동일성 기준을 명시하지 않으면 '같다'의 의미가 확정되지 않는다.**
# 4. 지속: **3D**(사물이 시간을 관통, 성질이 시간에 상대적)와 **4D**(사물 = 시간적 부분의 합). BFO는 연속체/발생체로 둘 다 받아들인다.
# 5. "동일성 없이는 존재자도 없다." 동일성 기준이 없는 것은 개체로 만들지 말고 성질이나 양으로 다뤄라.
#
# ## 생각해 볼 질문
#
# 1. 원자로 압력용기를 절단해 30개 조각으로 만들었다. 압력용기는 사라졌는가, 30조각으로 흩어져 계속 존재하는가? 폐기물 관리 시스템은 어느 쪽 답을 전제해야 하는가?
# 2. 소프트웨어 버전(v1.0 → v2.0)은 같은 프로그램인가? 문서의 개정판은? 정보 개체의 동일성 기준은 물체와 어떻게 다른가?
#
# ## 연습문제
#
# **문제 10-1.** 실습 1에서 `serial`을 동일성 기준으로 쓰는데, 수리하면서 명판(일련번호판)을 다른 톱으로 옮겨 단 기록이 있다고 하자. 이 기록을 데이터에 넣고 `merge_by_key`가 어떤 잘못된 결과를 내는지 확인한 뒤, 동일성 기준을 어떻게 보완할지 제안하세요.
#
# **문제 10-2.** `saw_3d`에 "소유자" 속성을 추가하고, 2025년에 회사가 바뀌었다고 하자. 3D 모델과 4D 모델 각각에서 "2024년 소유자는?"을 묻는 함수를 만드세요.

# %%
# 문제 10-1, 10-2 풀이 공간
