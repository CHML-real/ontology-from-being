# ontology-from-being

철학의 존재론에서 시작해 OWL, SHACL, 지식그래프, LLM 검증까지 가는 온톨로지 공부용 주피터 노트북 모음입니다.

온톨로지 입문서는 대개 OWL 문법부터 시작합니다. 그러면 `subClassOf`와 `type`이 왜 다른지, 추론기가 왜 엉뚱한 결론을 내는지를 외워서 넘어가게 됩니다. 여기서는 그 "왜"를 철학 쪽에서 먼저 보고, 같은 구분이 코드에서 어떻게 나타나는지 확인하는 순서로 갑니다. 철학에서 OWL로 이어진 게 역사적 필연이라는 뜻은 아닙니다. 오래된 구분들을 지금의 지식 표현 언어로 다시 읽어 보면 쓸 만한 설계 도구가 된다는 정도의 이야기입니다.

참고로 정보과학에서 말하는 온톨로지의 정의는 Gruber(1993)의 "개념화의 명시적 명세"가 처음이고, "공유된"(Borst, 1997)과 "형식적"(Studer 외, 1998)은 나중에 붙었습니다.

## 목차

00 `orientation`: 레포 사용법, 학습 경로

**Part I. 철학적 존재론** (01–11, 라이브러리 없이 순수 파이썬)

| # | 노트북 | 다루는 것 |
|---|---|---|
| 01 | `question_of_being` | '있다'의 여러 뜻, 존재는 속성인가 |
| 02 | `from_philosophy_to_engineering` | 철학의 존재론에서 공학의 온톨로지로, Gruber 정의 |
| 03 | `substance_and_attributes` | 실체와 속성, 로우의 4범주 |
| 04 | `ten_categories` | 아리스토텔레스의 범주, 범주와 OWL 모델링 |
| 05 | `definition_porphyry` | 정의, 다섯 술어, 포르피리오스의 나무 |
| 06 | `problem_of_universals` | 보편자 논쟁, 트로프 |
| 07 | `class_instance_metaclass` | instance-of / subclass-of, 메타클래스, 펀닝 |
| 08 | `quine_ontological_commitment` | 콰인의 존재론적 개입, 러셀의 기술 이론 |
| 09 | `mereology` | 부분과 전체 |
| 10 | `identity_and_persistence` | 동일성, 테세우스의 배, 3D/4D |
| 11 | `dependence_quality_event` | 의존, 성질·성향·기능·역할, 사건 |

**Part II. 논리와 형식 온톨로지** (12–18)

| # | 노트북 | 다루는 것 |
|---|---|---|
| 12 | `first_order_logic_models` | 1차 논리의 모형, 함축 |
| 13 | `description_logic_alc` | 서술논리 ALC |
| 14 | `tbox_abox_open_world` | TBox/ABox, 열린 세계 가정 |
| 15 | `el_classifier` | EL 분류기 직접 구현 |
| 16 | `tableau_reasoner` | ALC 타블로 추론기 직접 구현, 무작위 교차 검증 |
| 17 | `upper_ontology_bfo` | 상위 온톨로지 BFO |
| 18 | `ontoclean` | OntoClean |

**Part III. 시맨틱 웹 표준** (19–26)

| # | 노트북 | 다루는 것 |
|---|---|---|
| 19 | `rdf_data_model` | RDF, rdflib |
| 20 | `sparql_basics` | SPARQL 기초 |
| 21 | `sparql_advanced` | 속성 경로, 집계, UPDATE |
| 22 | `rdfs` | RDFS 추론 |
| 23 | `owl_class_axioms` | OWL 클래스 공리, 프로파일 |
| 24 | `owl_properties_identity_reasoners` | OWL 속성, 동일성, owlrl vs HermiT |
| 25 | `shacl_basics` | SHACL 기초 |
| 26 | `shacl_advanced_vs_owl` | SHACL 심화, OWL과의 분업 |

**Part IV. 설계와 응용** (27–33)

| # | 노트북 | 다루는 것 |
|---|---|---|
| 27 | `design_methodology_patterns` | 설계 방법론, 패턴, 린터 |
| 28 | `capstone_modeling` | 캡스톤: 원전 해체 공정 온톨로지 |
| 29 | `capstone_reasoning_testing` | 캡스톤: 추론, 테스트, HermiT 교차 검증 |
| 30 | `knowledge_graph_analysis` | 지식그래프 시각화와 분석 |
| 31 | `llm_triple_extraction` | LLM으로 텍스트에서 트리플 뽑기 |
| 32 | `llm_claim_verification` | 온톨로지로 LLM 주장 검증 (6가지 판정, 수치, 주장 집합 충돌) |
| 33 | `graphrag_loop_evaluation` | GraphRAG 검증 루프, 인용 검사, 재검증, 판정기 평가 |

뒤쪽은 앞 장이 만든 파일을 읽으니 순서대로 실행하세요(28 → 29 → 30–33, 31 → 32). 31–33장은 `lib/ontoverify.py`를 같이 씁니다. 노트북에 실행 결과가 저장돼 있어서 읽기만 해도 됩니다.

## 실행

```bash
cd ontology-from-being
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter lab
```

- 추론은 순수 파이썬(`owlrl`)으로 돌아가서 Java가 없어도 됩니다. HermiT 비교 셀(24, 29장)만 Java가 있으면 실행되고 없으면 건너뜁니다.
- 31–33장의 LLM 셀은 API 키 없이 예시 출력으로 돌아갑니다. 실제 모델을 쓰려면 `pip install anthropic` 후 `ANTHROPIC_API_KEY`를 설정하세요. 모델은 `LLM_MODEL`로 바꿀 수 있습니다.
- `src_py/`는 노트북의 jupytext 원본입니다. diff 보기 편하라고 같이 둡니다.

예제와 캡스톤에 나오는 원전 해체 데이터와 수치는 전부 학습용으로 지어낸 값입니다.

## 더 읽을거리

- Aristotle, *Categories* / Porphyry, *Isagoge*
- W. V. O. Quine, "On What There Is" (1948)
- B. Russell, "On Denoting" (1905)
- D. Davidson, "The Logical Form of Action Sentences" (1967)
- E. J. Lowe, *The Four-Category Ontology* (2006)
- T. R. Gruber, "A Translation Approach to Portable Ontology Specifications" (1993)
- N. Guarino & C. Welty, "An Overview of OntoClean" (2004)
- R. Arp, B. Smith, A. Spear, *Building Ontologies with Basic Formal Ontology* (2015)
- F. Baader et al., *An Introduction to Description Logic* (2017)
- W3C RDF 1.1 Primer, SPARQL 1.1, OWL 2 Primer / Profiles, SHACL
- N. Noy & D. McGuinness, "Ontology Development 101" (2001)

## 라이선스

[MIT](LICENSE)
