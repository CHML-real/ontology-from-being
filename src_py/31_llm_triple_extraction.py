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
# # 31. LLM으로 트리플 추출하기 — 텍스트에서 지식그래프로
#
# **학습 목표**
# - 텍스트에서 지식그래프를 만드는 단계(개체 인식 → **개체 연결** → 관계 추출 → **스키마 대응**)를 이해한다.
# - 온톨로지 어휘를 프롬프트에 넣어 출력 공간을 제한하는 **스키마 유도 추출(schema-guided extraction)** 프롬프트를 만든다.
# - 규칙 기반 추출기와 LLM 추출의 차이를 비교하고, 각각의 전형적인 오류를 안다.
# - 추출 결과를 **정규화**(이름 → IRI, 표현 → 속성)하고, 형식 검증을 거쳐 32장의 의미 검증으로 넘긴다.
#
# > 이 노트북은 API 키 없이 전부 실행됩니다. LLM 출력은 예시 데이터로 대신하고, 실제 LLM을 붙이는 선택 셀을 둡니다.
#
# ---
#
# ## 들어가며
#
# 지식그래프를 만드는 데 가장 비싼 일은 **데이터 입력**입니다. 현장 보고서, 작업 일지, 점검 기록은 대부분 자연어 문서로 남습니다.
# 이것을 트리플로 옮기는 일을 사람이 하면 느리고, 예전의 규칙 기반 자동화는 문장이 조금만 달라져도 실패했습니다.
#
# LLM은 이 작업을 훨씬 유연하게 해냅니다. 그러나 LLM은 **온톨로지가 무엇을 가정하는지 모릅니다.**
# 없는 클래스를 만들어 내고, 구성품을 작업이라고 부르고, 기록과 충돌하는 사실을 그럴듯하게 써 냅니다.
# 이 장은 LLM으로 **추출**하는 법을, 32장은 그 결과를 온톨로지로 **검증**하는 법을 다룹니다.

# %%
from pathlib import Path
import json, os, re, difflib
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL

DATA = Path("../data")
EX = Namespace("http://example.org/decom#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
tbox = Graph().parse(DATA / "28_decom_tbox.ttl")
kg = Graph().parse(DATA / "29_decom_full_inferred.ttl")
local = lambda x: str(x).split("#")[-1]

# %% [markdown]
# ## 1. 텍스트 → 트리플의 네 단계
#
# | 단계 | 하는 일 | 예 | 어려운 점 |
# |---|---|---|---|
# | ① 개체 인식 (NER) | 문장에서 대상을 가리키는 표현을 찾음 | "원자로 압력용기", "와이어 톱 A" | 줄임말, 대명사("그것") |
# | ② **개체 연결** (entity linking) | 표현을 지식그래프의 IRI에 연결 | "압력용기" → `ex:rv1` | 같은 이름 다른 대상, 다른 이름 같은 대상 (10장) |
# | ③ 관계 추출 | 표현 사이의 관계를 찾음 | "~로 절단했다" → 장치·대상 | n항 관계(11장), 부정·추측 표현 |
# | ④ **스키마 대응** | 관계를 온톨로지 속성으로 | "로 절단" → `usesDevice` + `targets` | 어휘 밖의 개념 |
#
# ②와 ④가 온톨로지와 맞닿는 단계입니다. 여기서 실수하면 그래프가 오염됩니다.

# %% [markdown]
# ## 2. 입력 텍스트
#
# 가상의 작업 보고서입니다. 일부 문장은 일부러 애매하거나 틀리게 썼습니다.

# %%
report_text = """\
[작업 보고서 2026-12-11]
원자로 압력용기는 원자로실에 있으며 스테인리스강으로 제작되었다.
작업 op3에서 원격 절단 로봇이 와이어 톱 A로 압력용기를 절단하였다.
생체 차폐체 해체는 이번 주 가장 어려운 절단 작업이었다.
작업 op2에서는 와이어 톱 B를 사용하였다.
플라즈마 토치 1은 생체 차폐체도 절단할 수 있을 것으로 보인다.
와이어 톱 A는 레이저 절단기로 분류된다.
증기발생기 1은 보조건물에 보관 중이다.
압력용기 표면 선량률은 약 95 mSv/h로 측정되었다.
op3에서 나온 폐기물 조각 wp4는 3 t이었다.
"""
print(report_text)

# %% [markdown]
# ## 3. 기준선: 규칙 기반 추출기
#
# LLM 이전의 방식입니다. **어휘 사전**(rdfs:label에서 만듦)으로 개체를 찾고, **정규식 패턴**으로 관계를 찾습니다.

# %%
# (1) 어휘 사전: 지식그래프의 rdfs:label과 별칭으로 '표현 → IRI' 사전을 만든다
lexicon = {}
for s, lab in kg.subject_objects(RDFS.label):
    if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg:
        lexicon[str(lab)] = local(s)
ALIASES = {"압력용기": "rv1", "원자로 압력용기": "rv1", "차폐체": "bioshield", "생체 차폐체": "bioshield",
           "와이어 톱 A": "saw_A", "와이어 톱 B": "saw_B", "플라즈마 토치 1": "torch1",
           "증기발생기 1": "sg1", "원격 절단 로봇": "robot1", "스테인리스강": "ss_mat",
           "원자로실": "room_RV", "보조건물": "aux_bldg"}
lexicon.update(ALIASES)

def find_entities(sentence):
    """긴 표현부터 찾아 겹침을 피한다."""
    found, used = [], [False] * len(sentence)
    for expr in sorted(lexicon, key=len, reverse=True):
        for m in re.finditer(re.escape(expr), sentence):
            if not any(used[m.start():m.end()]):
                found.append((m.start(), expr, lexicon[expr]))
                for i in range(m.start(), m.end()): used[i] = True
    return [(e, iri) for _, e, iri in sorted(found)]

# (2) 관계 패턴
PATTERNS = [
    (r"(?P<a>.+?)[은는] (?P<b>.+?)에 (있|보관)", "locatedIn"),
    (r"(?P<a>.+?)[은는].*?(?P<b>스테인리스강|탄소강|콘크리트)으로 제작", "madeOf"),
    (r"작업 (?P<op>op\d+)에서.*?(?P<dev>와이어 톱 [AB]|플라즈마 토치 1)[로을를]", "usesDevice"),
]

def rule_extract(text):
    triples = []
    for sent in [s.strip() for s in text.splitlines() if s.strip() and not s.startswith("[")]:
        ents = dict(find_entities(sent))
        for pat, prop in PATTERNS:
            m = re.search(pat, sent)
            if not m: continue
            if prop == "usesDevice":
                triples.append((m["op"], prop, ents.get(m["dev"], m["dev"])))
            else:
                a = next((iri for e, iri in ents.items() if e in m["a"]), None)
                b = next((iri for e, iri in ents.items() if e in m["b"]), None)
                if a and b: triples.append((a, prop, b))
    return triples

rule_triples = rule_extract(report_text)
for t in rule_triples: print("  ", t)

# %% [markdown]
# **규칙 기반의 특징.**
# - 뽑은 것은 **텍스트에 쓰인 그대로** 정확합니다. 패턴이 정확히 맞을 때만 뽑기 때문입니다. (텍스트 자체가 기존 기록과 충돌하는지는 별개의 문제이고, 32장에서 다룹니다. op2와 sg1에 대한 문장이 그런 예입니다.)
# - 그러나 **많이 놓칩니다.** "원격 절단 로봇이 와이어 톱 A로 압력용기를 절단하였다"에서 행위자와 대상을 놓쳤습니다(패턴이 없으므로). 표현이 조금만 달라도 실패합니다.
# - 정밀도(precision)는 높고 재현율(recall)은 낮은 전형적인 모습입니다.

# %% [markdown]
# ## 4. 스키마 유도 프롬프트
#
# LLM에게 추출을 맡길 때 가장 중요한 원칙은 **"어휘를 주고, 그 어휘만 쓰게 하라"**입니다.
# 온톨로지(TBox)에서 클래스·속성·개체 목록을 뽑아 프롬프트에 넣습니다. 정의(skos:definition)와 domain/range를 함께 주면 LLM이 의미를 더 잘 맞춥니다.

# %%
def ontology_vocabulary(tbox, kg):
    classes = []
    for c in sorted(tbox.subjects(RDF.type, OWL.Class), key=str):
        if isinstance(c, URIRef) and str(c).startswith(str(EX)):
            classes.append(f"- {local(c)}: {tbox.value(c, RDFS.label)} — {tbox.value(c, SKOS.definition) or ''}")
    props = []
    for p in sorted(tbox.subjects(RDF.type, OWL.ObjectProperty), key=str):
        if (p, RDFS.label, None) in tbox:
            dom = tbox.value(p, RDFS.domain); rng = tbox.value(p, RDFS.range)
            sig = ", ".join(x for x in [f"주어: {local(dom)}" if dom else "", f"목적어: {local(rng)}" if rng else ""] if x)
            props.append(f"- {local(p)} ({tbox.value(p, RDFS.label)})" + (f" [{sig}]" if sig else ""))
    for p in sorted(tbox.subjects(RDF.type, OWL.DatatypeProperty), key=str):
        props.append(f"- {local(p)} ({tbox.value(p, RDFS.label)}) [값 속성: 목적어는 숫자나 문자열, 단위를 함께 써도 됨]")
    inds = sorted({f"{local(s)}={kg.value(s, RDFS.label)}" for s in kg.subjects(RDFS.label, None)
                   if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg and kg.value(s, RDFS.label)})
    return classes, props, inds

def build_prompt(text):
    classes, props, inds = ontology_vocabulary(tbox, kg)
    return f"""당신은 원전 해체 작업 보고서에서 사실을 추출하는 도우미입니다.
아래 온톨로지 어휘만 사용해 보고서의 사실을 [주어, 술어, 목적어] 트리플로 추출하세요.

규칙:
1. 개체는 '알려진 개체' 목록의 ID를 쓰세요. 목록에 없는 개체는 새 ID를 만들되 이름 앞에 "NEW_"를 붙이세요.
2. 술어는 '속성' 목록의 이름 또는 "type"만 쓰세요. "type"의 목적어는 '클래스' 목록의 이름이어야 합니다.
3. 추측 표현("~것으로 보인다", "~할 수 있을 것")은 추출하지 말고 "uncertain" 목록에 넣으세요.
4. 출력은 JSON 하나: {{"triples": [[s, p, o], ...], "uncertain": [문장, ...]}}

[클래스]
{chr(10).join(classes)}

[속성]
{chr(10).join(props)}

[알려진 개체]
{", ".join(inds)}

[보고서]
{text}"""

prompt = build_prompt(report_text)
print(prompt[:2500], "\n...\n(총", len(prompt), "자)")

# %% [markdown]
# 프롬프트의 설계 포인트:
# - **어휘 제한**: 클래스·속성·개체 목록을 줍니다. 02장의 '공유된 개념화'를 LLM과 공유하는 셈입니다.
# - **정의 제공**: 이름만으로는 의미가 전달되지 않는다는 02장의 교훈. "WasteStatus — 규제 판정에 따라 물체가 방사성 폐기물로 취급되는 역할"을 보면 LLM이 폐기물을 종류로 오해할 가능성이 줄어듭니다.
# - **새 개체 표시(NEW_)**: 개체 연결에 실패한 것을 숨기지 않고 드러내게 합니다.
# - **추측 분리**: "~할 수 있을 것으로 보인다"를 사실로 넣지 않게 합니다. 08장 러셀의 교훈처럼, 문장의 표면 형식과 실제 주장을 구분하는 것입니다.

# %% [markdown]
# ## 5. LLM 출력 (예시)
#
# 아래는 위 프롬프트에 대해 LLM이 낼 법한 출력을 예시로 만든 것입니다. 실제 LLM에서 자주 보이는 오류를 일부러 섞었습니다.

# %%
llm_output_example = {
    "triples": [
        ["rv1", "locatedIn", "room_RV"],
        ["rv1", "madeOf", "ss_mat"],
        ["op3", "usesDevice", "saw_A"],
        ["op3", "targets", "rv1"],
        ["op3", "hasAgent", "robot1"],
        ["bioshield", "type", "CuttingOperation"],      # 환유를 글자 그대로: '차폐체 해체'를 작업으로
        ["op2", "usesDevice", "saw_B"],                 # 기록(torch1)과 충돌
        ["saw_A", "type", "LaserCutter"],               # 어휘 밖 클래스
        ["sg1", "locatedIn", "aux_bldg"],               # 기록(room_SG)과 충돌
        ["torch1", "canCut", "bioshield"],              # 규칙 3 위반: 추측을 사실로
        ["rv1", "fabricatedFrom", "ss_mat"],            # 어휘 밖 속성 (madeOf의 다른 표현)
        ["rv1", "doseRate", "95 mSv/h"],                # 수치 주장 (단위 포함) — 기록값과 비교 필요
        ["wp4", "massKg", "3 t"],                       # 수치 주장 (톤 단위) — 기록값과 비교 필요
    ],
    "uncertain": [],
}

# %% [markdown]
# ### (선택) 실제 LLM으로 추출하기
#
# 환경변수 `ANTHROPIC_API_KEY`가 있고 `anthropic` 패키지를 가상환경에 설치했을 때만 실행됩니다(`pip install anthropic`).
# 모델 이름은 환경변수 `LLM_MODEL`로 바꿀 수 있습니다.

# %%
llm_output = llm_output_example
if os.environ.get("ANTHROPIC_API_KEY"):
    try:
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(model=os.environ.get("LLM_MODEL", "claude-sonnet-5-5"), max_tokens=2000,
                                     messages=[{"role": "user", "content": prompt}])
        text = msg.content[0].text
        llm_output = json.loads(text[text.find("{"): text.rfind("}") + 1])
        print("실제 LLM 출력 사용:", json.dumps(llm_output, ensure_ascii=False)[:500])
    except Exception as e:
        print("LLM 호출 실패 — 예시 출력을 씁니다:", e)
else:
    print("API 키가 없어 예시 출력을 사용합니다.")

# %% [markdown]
# ## 6. 후처리 1: 형식 검증과 차단(gating)
#
# 실제 LLM은 약속한 형식을 자주 어깁니다. 칸이 두 개뿐인 트리플, 숫자가 그대로 들어간 목적어, JSON이 아닌 문장, 아예 빈 출력.
# 이런 출력을 그대로 다음 단계에 넘기면 정규화 함수가 `ValueError`, `AttributeError`로 멈춥니다.
#
# 그래서 형식 검사는 **보고만 하는 것이 아니라 차단해야** 합니다. 원칙은 다음과 같습니다.
# 1. **구조 검사**(세 칸인가, 주어·술어가 문자열인가, 목적어가 개체 ID 또는 값인가)를 통과하지 못한 항목은 **거부 목록**으로 빼고, 이후 단계에 넘기지 않는다.
# 2. **어휘 검사**(술어·클래스가 온톨로지에 있는가)에 걸린 항목은 정규화로 고칠 수 있으면 고치고, 고칠 수 없으면 **표시만 하고** 32장 판정으로 넘긴다('미지의 어휘'로 판정되도록).
# 3. 술어 목록에는 객체 속성뿐 아니라 **데이터 속성**(doseRate, massKg, serialNumber)도 넣는다. 공학 데이터의 핵심은 수치이기 때문이다.
#
# 구조 검사는 32~33장과 같은 기준을 쓰도록 공용 검증 모듈 `lib/ontoverify.py`의 `parse_claims`를 씁니다.

# %%
import sys
sys.path.insert(0, str(Path("..").resolve() / "lib"))
from ontoverify import parse_claims, Claim

known_classes = {local(c) for c in tbox.subjects(RDF.type, OWL.Class) if str(c).startswith(str(EX))}
obj_props = {local(p) for p in tbox.subjects(RDF.type, OWL.ObjectProperty)}
data_props = {local(p) for p in tbox.subjects(RDF.type, OWL.DatatypeProperty)}
known_inds = {local(s) for s in kg.subjects(RDF.type, None)
              if str(s).startswith(str(EX)) and (s, RDF.type, OWL.Class) not in kg}

def format_gate(raw):
    """(통과한 주장, 거부된 항목) — 거부된 항목은 이후 단계로 가지 않는다. 통과한 주장에는 어휘 경고를 붙인다."""
    valid, rejected = parse_claims(raw)
    checked = []
    for c in valid:
        warn = []
        if c.p == "type":
            if c.o not in known_classes: warn.append(f"어휘 밖 클래스 '{c.o}'")
        elif c.p not in obj_props and c.p not in data_props:
            warn.append(f"어휘 밖 속성 '{c.p}'")
        if c.s not in known_inds and not c.s.startswith("NEW_"): warn.append(f"미확인 개체 '{c.s}'")
        if c.p in obj_props and isinstance(c.o, str) and c.o not in known_inds and not c.o.startswith("NEW_"):
            warn.append(f"미확인 개체 '{c.o}'")
        checked.append((c, warn))
    return checked, rejected

checked, rejected = format_gate(llm_output)
for c, warn in checked:
    print(f"{'✔' if not warn else '⚠'} {str(c):42s} {'; '.join(warn) if warn else '형식 통과'}")
print("거부:", rejected or "없음")

# %% [markdown]
# ### 망가진 출력으로 시험하기
#
# 실제로 LLM이 낼 수 있는 망가진 출력들을 넣어, 차단기가 **멈추지 않고** 거부 목록으로 걸러 내는지 확인합니다.

# %%
broken_outputs = [
    {"triples": [["rv1", "madeOf"]]},                      # 칸 부족
    {"triples": [["rv1", "doseRate", 120]]},               # 숫자 목적어 (데이터 속성이면 정상)
    {"triples": [["rv1", "madeOf", 3.14]]},                # 객체 속성인데 숫자 목적어 → 32장에서 형식 오류
    {"triples": "rv1은 원자로실에 있다"},                   # 목록이 아님
    {"triples": [[None, "locatedIn", "room_RV"], ["", "type", "Pipe"]]},   # 빈 주어
    {"triples": [["rv1", "locatedIn", ["room_RV", "containment"]]]},       # 목적어가 리스트
    [],                                                     # 빈 출력
]
for raw in broken_outputs:
    ok, bad = format_gate(raw)
    print(f"입력 {str(raw)[:55]:57s} → 통과 {len(ok)}개, 거부 {[why for _, why in bad]}")

# %% [markdown]
# 어떤 입력에서도 예외 없이 통과/거부로 나뉩니다. `["rv1", "madeOf", 3.14]`는 구조로는 통과하지만(목적어가 값일 수 있으므로), 32장 판정기가 "객체 속성의 목적어는 개체여야 한다"며 **형식 오류**로 판정합니다. 구조 검사와 의미 검사의 경계입니다.

# %% [markdown]
# ## 7. 후처리 2: 정규화 — 속성 대응과 개체 연결
#
# 형식 검사를 **통과한 주장만** 정규화합니다. 어휘 경고가 붙은 것 중 일부는 **고칠 수 있습니다.**
# - `fabricatedFrom`은 어휘에 없지만 의미상 `madeOf`입니다. **속성 대응표**(동의어 사전)로 바꿉니다. 이 대응표 자체가 02장의 '정렬 공리'입니다.
# - 개체 이름이 조금 다를 때(예: "rv-1", "saw A")는 **유사 문자열 매칭**으로 후보를 찾습니다.
# - 수치 값(`"95 mSv/h"`, `"3 t"`)은 여기서 바꾸지 않고 그대로 둡니다. 단위 환산과 허용 오차 비교는 32장 판정기가 속성별 규칙으로 합니다.
#
# 고칠 수 없는 것(LaserCutter)은 고치지 않고 32장 판정으로 넘깁니다. 억지로 가장 비슷한 클래스에 붙이면 오히려 그래프를 오염시킵니다.

# %%
PROPERTY_ALIGNMENT = {"fabricatedFrom": "madeOf", "madeFrom": "madeOf", "isIn": "locatedIn",
                      "usedTool": "usesDevice", "cut": "targets"}

def link_entity(name, cutoff=0.75):
    if name in known_inds or name.startswith("NEW_"):
        return name, "그대로"
    cand = difflib.get_close_matches(name, sorted(known_inds), n=1, cutoff=cutoff)
    return (cand[0], f"유사 매칭 '{name}'→'{cand[0]}'") if cand else (name, "연결 실패")

def normalize(checked):
    """format_gate를 통과한 (Claim, 경고) 목록만 받는다."""
    normalized, log = [], []
    for c, _warn in checked:
        s, p, o = c.s, c.p, c.o
        notes = []
        if p in PROPERTY_ALIGNMENT:
            notes.append(f"속성 정렬 {p}→{PROPERTY_ALIGNMENT[p]}"); p = PROPERTY_ALIGNMENT[p]
        s, ns = link_entity(s)
        if ns != "그대로": notes.append(ns)
        if p in obj_props and isinstance(o, str):
            o, no = link_entity(o)
            if no != "그대로": notes.append(no)
        normalized.append((s, p, o))
        log.append(notes)
    return normalized, log

# 이름이 조금 틀린 예를 하나 섞어 개체 연결을 시험해 본다
test_checked, _ = format_gate({"triples": llm_output["triples"] + [["saw-A", "usesDevice", "torch1"]]})
normalized, log = normalize(test_checked)
for t, notes in zip(normalized, log):
    if notes: print(f"  {str(t):40s} ← {', '.join(notes)}")

# 실제 저장할 결과: 원래 출력만, 중복 제거
extracted = sorted(set(normalize(checked)[0]), key=str)
print(f"\n정규화 후 트리플 {len(extracted)}개")

# %% [markdown]
# 마지막 예 "saw-A usesDevice torch1"은 일부러 이상하게 만든 것입니다. 유사 매칭은 "saw-A"를 saw_A로 연결했지만, 트리플 자체는 의미가 맞지 않습니다(장치가 장치를 씀).
# 이런 **의미 오류**는 형식 검사나 정규화로는 잡히지 않습니다. 32장의 온톨로지 판정이 필요한 이유입니다.

# %% [markdown]
# ## 8. 규칙 기반 vs LLM 비교

# %%
def as_set(ts): return {tuple(map(str, t)) for t in ts}
rule_set, llm_set = as_set(rule_triples), as_set(extracted)
print("규칙만 찾은 것:", sorted(rule_set - llm_set))
print("LLM만 찾은 것:", len(llm_set - rule_set), "개 — 예:", sorted(llm_set - rule_set)[:4])
print("둘 다 찾은 것:", sorted(rule_set & llm_set))

# %% [markdown]
# | | 규칙 기반 | LLM |
# |---|---|---|
# | 재현율 (많이 찾나) | 낮음 | 높음 |
# | 정밀도 (맞게 찾나) | 높음 | 불확실 (환각, 범주 착오) |
# | 새 표현에 대한 적응 | 패턴 추가 필요 | 유연함 |
# | 오류의 종류 | 놓침 | **그럴듯한 틀린 사실** |
# | 설명 가능성 | 어떤 패턴이 맞았는지 명확 | 불투명 |
#
# LLM의 오류는 **그럴듯하다**는 점에서 위험합니다. "생체 차폐체는 절단 작업이다"는 문장의 표면을 보면 이해가 되는 추출입니다.
# 이런 오류를 걸러 내려면 '이 영역에서 무엇이 가능하고 무엇이 불가능한가'를 아는 장치, 즉 **온톨로지**가 필요합니다.

# %%
(DATA / "31_extracted.json").write_text(json.dumps({"source": "작업 보고서 2026-12-11", "triples": [list(t) for t in extracted]},
                                                     ensure_ascii=False, indent=2), encoding="utf-8")
print("저장:", DATA / "31_extracted.json", "→ 32장에서 판정합니다.")

# %% [markdown]
# ## 9. 덧붙임: LLM으로 온톨로지 초안 만들기
#
# 트리플 추출 말고도 LLM은 온톨로지 **설계 보조**에 쓸 수 있습니다. 27장의 역량 질문을 주고 "필요한 클래스와 속성 초안을 BFO 범주와 함께 제안하라"고 요청하는 식입니다.
# 이때도 원칙은 같습니다.
# - LLM의 제안은 **초안**이다. 18장 OntoClean과 27장 린터로 반드시 점검한다.
# - LLM은 '장비', '폐기물' 같은 역할을 종류(클래스)로 제안하는 경향이 있다. 일상 언어가 그렇게 말하기 때문이다(18장).
# - 정의(유+종차)를 함께 요구하면 품질이 올라간다(05장).

# %% [markdown]
# ## 핵심 정리
#
# 1. 텍스트 → 트리플: **개체 인식 → 개체 연결 → 관계 추출 → 스키마 대응**. 연결과 대응이 온톨로지와 맞닿는다.
# 2. **스키마 유도 프롬프트**: 클래스·속성·개체 목록과 정의를 주고, 그 어휘만 쓰게 하고, 새 개체와 추측을 분리하게 한다.
# 3. 규칙 기반은 정밀하지만 놓치고, LLM은 많이 찾지만 **그럴듯한 오류**를 낸다.
# 4. 후처리: **형식 검증과 차단** → **정규화**(속성 정렬 = 정렬 공리, 유사 매칭 개체 연결). 구조가 깨진 출력은 다음 단계로 넘기지 않고, 고칠 수 없는 어휘는 억지로 고치지 않는다.
# 5. 술어 어휘에는 **데이터 속성**도 포함한다. 수치의 단위·오차 판단은 32장 판정기의 몫이다.
# 6. 의미 오류(범주 착오, 기록과 충돌)는 형식 검사로 잡히지 않는다 → 32장의 온톨로지 판정.
#
# ## 생각해 볼 질문
#
# 1. 유사 문자열 매칭으로 개체를 연결하면 "와이어 톱 A"와 "와이어 톱 B"처럼 한 글자 차이인 서로 다른 개체가 잘못 연결될 위험이 있다. 어떻게 막을 수 있을까? (힌트: 10장 동일성 기준, 일련번호)
# 2. 프롬프트에 넣는 어휘가 커지면(클래스 수천 개) 어떻게 해야 할까? 관련 있는 어휘만 고르는 방법은?
#
# ## 연습문제
#
# **문제 31-1.** `PATTERNS`에 "X가 Y로 Z를 절단" 패턴을 추가해, 규칙 기반 추출기가 op3의 행위자와 대상도 뽑도록 만드세요.
#
# **문제 31-2.** 보고서에 "작업 op5에서 이 기사가 플라즈마 토치 1로 증기발생기 1을 절단하였다. 발생한 조각은 약 900kg이었다."를 추가하고, 예시 LLM 출력에 대응하는 트리플을 직접 써 넣은 뒤 형식 검증과 정규화를 돌리세요. 900kg은 어떻게 표현해야 할까요(11장 사건, 27장 측정 패턴)?
#
# **문제 31-3.** `link_entity`의 cutoff를 0.5로 낮추면 어떤 잘못된 연결이 생기는지 실험하세요.

# %%
# 문제 31-1 ~ 31-3 풀이 공간
