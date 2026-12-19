# Ontology from Being — 존재론에서 지식그래프까지

> "무엇이 있는가?"(What is there?)라는 철학의 가장 오래된 질문이
> 어떻게 컴퓨터가 읽는 **온톨로지(Ontology)**가 되었는지,
> 파이썬으로 직접 만들어 보며 따라가는 실습형 학습 레포입니다.

정보과학에서 온톨로지는 Gruber(1993)의 "개념화의 명시적 명세(explicit specification of a conceptualization)"로 처음 정의되었고,
이후 Borst(1997)가 "공유된", Studer 등(1998)이 "형식적"을 더해 오늘날 흔히 "공유된 개념화의 형식적·명시적 명세"로 인용됩니다(02장).

그 단어는 철학에서 빌려 왔습니다. 아리스토텔레스의 범주론, 중세의 보편자 논쟁, 콰인의 존재론적 개입, 20세기 형식 존재론에는
오늘날 온톨로지 설계에 그대로 쓰이는 구분들이 들어 있습니다.
다만 이 레포는 철학에서 OWL로 이어지는 길을 **역사적 필연**으로 그리지 않습니다. 실제 역사는 훨씬 우연적이고 여러 갈래였습니다.
이 레포가 하는 일은 그 철학적 구분들을 **현대 지식 표현의 언어로 다시 읽는 것(재해석)**입니다.
철학의 구분이 클래스·인스턴스·관계·공리·추론으로 옮겨질 때 무엇이 보존되고 무엇이 잘려 나가는지를 코드로 확인하고,
마지막에는 그 온톨로지로 LLM의 출력을 검증합니다.

모든 장은 **학습 목표 → 들어가며 → 개념 설명 → 단계별 실습 → 핵심 정리 → 생각해 볼 질문 → 연습문제** 순서입니다.
코드 셀 앞에는 "무엇을 왜 하는가", 뒤에는 "결과를 어떻게 읽는가"를 붙였습니다.

---

## 학습 목차 (34장)

| # | 노트북 | 내용 |
|---|---|---|
| 00 | `00_orientation` | 학습 지도, 학습 경로, 표기법, 환경 확인 |

### Part I. 철학적 존재론 — "무엇이 있는가"

Part I은 라이브러리 없이 순수 파이썬으로, 개념을 손으로 만져 보는 실습을 합니다.

| # | 노트북 | 핵심 질문 | 실습 |
|---|---|---|---|
| 01 | `01_question_of_being` | 존재론은 무엇을 묻는가 | '있다/이다'의 여러 뜻 분류, 존재를 속성으로 둘 때의 문제, 입장별 존재 목록 |
| 02 | `02_from_philosophy_to_engineering` | 철학의 존재론이 어떻게 공학의 온톨로지가 되었나 | 개념화와 정렬 공리, 온톨로지 스펙트럼, 공리가 해석을 줄이는 것 세어 보기 |
| 03 | `03_substance_and_attributes` | 실체와 속성, 개별과 보편 | 존재자의 사각형, 의존성 실험, 로우의 4범주 존재론 |
| 04 | `04_ten_categories` | 존재를 말하는 열 가지 방식 | 술어 범주 분류기, 배타성·망라성 검사, 범주 → OWL 모델링 대응 |
| 05 | `05_definition_porphyry` | 좋은 정의란 무엇인가 | 다섯 술어 판별, 외연·순환 검사, 포르피리오스의 나무, 다중 상속과 DAG |
| 06 | `06_problem_of_universals` | 클래스는 실재하는가 | 실재론 vs 유사성 유명론, 트로프, 외연이 같은 다른 속성 |
| 07 | `07_class_instance_metaclass` | instance-of와 subclass-of | 메타클래스, 층위 오류 검사기, 펀닝 |
| 08 | `08_quine_ontological_commitment` | 이론은 무엇의 존재에 개입하는가 | 1차 논리 평가기, 페가수스, 러셀의 기술 이론, 스키마의 개입 읽기 |
| 09 | `09_mereology` | 부분과 전체의 논리 | 공리·보충 원리 검증, 합, 부분 관계의 종류, 직접/추이적 부분 |
| 10 | `10_identity_and_persistence` | '같은 것'이란 무엇인가 | 라이프니츠 법칙과 데이터 통합, 테세우스의 배, 3D/4D 모델 |
| 11 | `11_dependence_quality_event` | 사물이 아닌 것들 | 의존 그래프, 성질·성향·기능·역할, 데이비슨의 사건 의미론 |

### Part II. 논리와 형식 온톨로지 — 철학을 계산 가능한 형식으로

| # | 노트북 | 핵심 질문 | 실습 |
|---|---|---|---|
| 12 | `12_first_order_logic_models` | '따라 나온다'는 무슨 뜻인가 | 모든 해석 열거로 만족 가능성·함축 계산 |
| 13 | `13_description_logic_alc` | 개념을 집합으로 계산하기 | ALC 해석기, ∀의 공허한 참, 동치 검증, NNF |
| 14 | `14_tbox_abox_open_world` | 데이터베이스와 무엇이 다른가 | 지식 베이스 모형 열거, OWA vs CWA, UNA |
| 15 | `15_el_classifier` | 정의가 분류를 만든다 | **EL 분류기 직접 구현** (근거 추적 포함) |
| 16 | `16_tableau_reasoner` | 반례를 만들어 보며 증명하기 | **ALC 타블로 추론기 직접 구현** (분기·차단·모형 추출) |
| 17 | `17_upper_ontology_bfo` | 모든 영역에 공통인 범주 | BFO 범주와 관계 제약 검사, 정렬 결정 절차 |
| 18 | `18_ontoclean` | 형이상학으로 분류 체계 검사하기 | OntoClean 검사기, 속성 종류 판정, 뼈대 추출 |

### Part III. 시맨틱 웹 표준 — RDF, SPARQL, RDFS, OWL, SHACL

| # | 노트북 | 핵심 질문 | 실습 |
|---|---|---|---|
| 19 | `19_rdf_data_model` | 세계를 트리플로 쓰기 | rdflib, 직렬화, 그래프 합치기, 이름 있는 그래프 |
| 20 | `20_sparql_basics` | 그래프에 패턴으로 묻기 | SELECT, FILTER, OPTIONAL, UNION, 닫힌 세계식 부정 |
| 21 | `21_sparql_advanced` | 경로, 집계, 갱신 | 속성 경로, GROUP BY, CONSTRUCT, UPDATE, GRAPH |
| 22 | `22_rdfs` | 어휘에 의미를 넣는 첫걸음 | RDFS 추론기 직접 구현 vs owlrl, domain의 함정 |
| 23 | `23_owl_class_axioms` | 정의, 제약, 서로소 | 정의된 클래스, 모순 탐지, 수 제한과 UNA |
| 24 | `24_owl_properties_identity_reasoners` | 속성 성질과 동일성, 추론기 | 추이·사슬·함수성, 엔티티 해결, RL vs DL(HermiT) 비교 |
| 25 | `25_shacl_basics` | 데이터가 규칙을 지키는가 | pySHACL 기본 제약, 닫힌 형상, 검증 보고서 |
| 26 | `26_shacl_advanced_vs_owl` | OWL과 SHACL의 분업 | 경로·SPARQL 제약, 추론 후 검증, SHACL 규칙, 설계 판단 기준 |

### Part IV. 설계와 응용

| # | 노트북 | 핵심 질문 | 실습 |
|---|---|---|---|
| 27 | `27_design_methodology_patterns` | 빈 파일 앞에서 어디서부터? | 역량 질문, 설계 패턴 함수, **온톨로지 린터** |
| 28 | `28_capstone_modeling` | 캡스톤 I: 원전 해체 공정 TBox | 범위·CQ·용어집·OntoClean·OWL·일관성 검사 |
| 29 | `29_capstone_reasoning_testing` | 캡스톤 II: 데이터·추론·테스트·검증 | 규칙 층, **CQ 자동 테스트와 회귀**, SHACL |
| 30 | `30_knowledge_graph_analysis` | 지식그래프를 보고, 재고, 설명하기 | 시각화, 중심성, 경로 설명, 영향 분석 |
| 31 | `31_llm_triple_extraction` | LLM으로 텍스트 → 트리플 | 스키마 유도 프롬프트, 형식 검증, 개체 연결 |
| 32 | `32_llm_claim_verification` | 온톨로지로 LLM 주장 검증하기 | **6가지 판정**(지지/모순/제약 위반/근거 없음/미지의 어휘/형식 오류), 수치·단위·허용 오차, **주장 집합 일관성과 최소 충돌 집합**, 출처 기록 |
| 33 | `33_graphrag_loop_evaluation` | GraphRAG 검증 루프와 평가 | 번호 붙은 그래프 근거, **답변 자동 분해**, **인용 적합성**, 수정·**재검증** 고리, 정답 라벨 평가(혼동 행렬·잘못된 모순 판정률), 실험 설계 A~F |

### 학습 경로 제안

- **처음부터 끝까지 (권장)**: 00 → 33
- **철학 중심**: Part I 전체 + 17, 18, 27장
- **실무 중심**: 02, 07, 09, 14장 → Part III → Part IV
- **LLM 연구 중심**: 02, 08, 14장 → 19~24장 → 28~33장

**실행 순서 주의**: 29장은 28장이, 30~33장은 29장이, 32장은 31장이 만든 파일(`data/`)을 읽습니다.
31~33장은 공통 검증기 모듈 `lib/ontoverify.py`를 씁니다.
노트북은 실행 결과가 저장된 상태로 들어 있어, 실행하지 않고 읽기만 해도 됩니다.

---

## 시작하기 (시스템에 설치 없이, 프로젝트 폴더 안에서만)

```bash
# 1) 레포 폴더로 이동
cd ontology-from-being

# 2) 이 폴더 안에 가상환경 만들기
python -m venv .venv

# 3) 가상환경 켜기
#    Windows:      .venv\Scripts\activate
#    macOS/Linux:  source .venv/bin/activate

# 4) 필요한 패키지 설치 (가상환경 안에만 설치됨)
pip install -r requirements.txt

# 5) 주피터 실행
jupyter lab
```

- Java가 필요 없습니다. 추론은 순수 파이썬 OWL-RL 추론기(`owlrl`)로 합니다. 24·29장의 HermiT(OWL-DL) 교차 검증 셀만 Java가 있을 때 실행됩니다(없으면 건너뜀).
- 31~33장의 LLM 셀은 API 키 없이 예시 출력으로 돌아갑니다. 실제 LLM을 쓰려면 가상환경에 `pip install anthropic`을 하고 환경변수 `ANTHROPIC_API_KEY`를 설정하세요(모델은 `LLM_MODEL`로 지정).
- 폴더를 지우면 모든 설치가 함께 사라집니다.

---

## 폴더 구조

```
ontology-from-being/
├── README.md
├── requirements.txt
├── notebooks/        # 실습 노트북 00~33 (실행 결과 포함)
├── lib/
│   └── ontoverify.py # 31~33장 공통 LLM 주장 검증기
├── src_py/           # 노트북 원본 (jupytext percent 형식 .py) — git diff·리뷰용
└── data/
    ├── decom_sample.ttl            # 19~21장 공통 예제 데이터
    └── (실습 중 생성되는 .ttl/.json)
```

`src_py/`의 `.py` 파일은 노트북과 같은 내용입니다. `jupytext --to notebook src_py/*.py`로 노트북을 다시 만들 수 있습니다.

> 캡스톤과 예제의 원전 해체 데이터·수치·기준값은 모두 **학습용 가상 값**이며 실제 설비·규제와 관계없습니다.

---

## 더 읽을거리

**철학**
- Aristotle, *Categories*, *Metaphysics* / Porphyry, *Isagoge*
- W. V. O. Quine, "On What There Is" (1948)
- B. Russell, "On Denoting" (1905)
- D. Davidson, "The Logical Form of Action Sentences" (1967)
- E. J. Lowe, *The Four-Category Ontology* (2006)

**형식 온톨로지와 논리**
- T. R. Gruber, "A Translation Approach to Portable Ontology Specifications" (1993)
- N. Guarino, "Formal Ontology in Information Systems" (1998)
- N. Guarino & C. Welty, "An Overview of OntoClean" (2004)
- R. Arp, B. Smith, A. Spear, *Building Ontologies with Basic Formal Ontology* (MIT Press, 2015)
- F. Baader et al., *An Introduction to Description Logic* (Cambridge, 2017)

**표준과 실무**
- W3C: RDF 1.1 Primer, SPARQL 1.1 Query Language, OWL 2 Primer, OWL 2 Profiles, SHACL
- N. Noy & D. McGuinness, "Ontology Development 101" (2001)
- ISO/IEC 21838-2:2021 (BFO)

---

## 라이선스

MIT 라이선스에 추가 제한 조항(제작자 이채문을 제외한 대한민국 국적자 사용 금지)이 붙어 있습니다. 자세한 내용은 [LICENSE](LICENSE)를 보세요.
