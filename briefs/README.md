# briefs — 팀원용 Brief 2종

v3 확정 결과(`results/results.json`)만 사용했다. 새 분석이나 모델 학습은 없다. 숫자는 모두 스크립트가 results.json에서 직접 읽어 넣는다(손으로 친 숫자 없음). 단위 "곳"은 추천 10곳 중 실제로 Top 10에 들어간 시장 수(= P@10 × 10)다.

## 결과물

| 파일 | 내용 |
|---|---|
| `Where_Will_It_Travel_v3_Project_Brief.pdf` | 5쪽. WHY / WHAT / HOW 요약 |
| `Where_Will_It_Travel_v3_Project_Explanation_Brief.pdf` | 15쪽. 10개 절, 팀원 학습용 |
| `*.html` | PDF와 같은 내용의 HTML(브라우저로 열어 확인 가능) |
| `pages/*_NN.png` | 쪽별 미리보기(검토용) |
| `build/` | 빌드 중간 파일(넘침 검사용 HTML, 쪽별 HTML). 지워도 다시 생김 |

## 수정하는 법

문장·표·그림 배치는 HTML을 직접 고치지 말고 **스크립트를 고친 뒤 다시 빌드**한다(HTML·PDF·PNG는 매번 덮어씀).

| 스크립트 | 역할 |
|---|---|
| `scripts/s8_brief_lib.py` | 공통 레이아웃(A4 고정 쪽, CSS, 표·상자·그림 함수), PDF 출력, 쪽 넘침 검사 |
| `scripts/s8_project_brief.py` | Project Brief 본문 |
| `scripts/s8_explanation_brief.py` | Explanation Brief 본문 |

실행(프로젝트 루트, Edge 필요):

```
../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s8_project_brief.py
../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s8_explanation_brief.py
```

출력 줄의 `overflow px per page`가 모두 0이어야 한다(0보다 크면 그 쪽 내용이 잘림 → 그림 높이 `h=`를 줄이거나 문장을 줄인다). PDF가 다른 프로그램에서 열려 있으면 `..._MMDD_HHMM.pdf`로 따로 저장되고 경고가 나온다.

## 사용한 그래프와 원본

그래프는 새로 그리지 않고 기존 그림을 그대로 썼다. 그림을 고치려면 오른쪽 스크립트를 고쳐 다시 실행한다.

| 그림 | 쓰인 곳 | 만든 스크립트 | 그림 데이터 |
|---|---|---|---|
| `figures/analysis/eda_1_outcome.png` | Explanation 4절 E1 | `scripts/s1_eda.py` | — |
| `figures/analysis/eda_2_market_order_vs_level.png` | Explanation 4절 E2 | `scripts/s1_eda.py` | — |
| `figures/slides/charts/eda_language_region.png` | Explanation 4절 E3 | `scripts/s7_deck_charts.py` | — |
| `figures/slides/charts/eda_genre_reach.png` | Explanation 4절 E5 | `scripts/s7_deck_charts.py` | — |
| `figures/analysis/eda_6_reach_korean.png` | Explanation 4절 E6 | `scripts/s1_eda.py` | — |
| `figures/analysis/eda_7_similarity_k.png` | Explanation 4절 E7 | `scripts/s1_similar.py` | — |
| `figures/analysis/eda_8_signals.png` | Explanation 4절 E8 | `scripts/s1_similar.py` | — |
| `figures/final/s6_case_similar.png` | Explanation 5절 | `scripts/s6_figures.py` | `figures/data/s6_case_similar.csv` |
| (표) 맨 끝줄 소년 Feature 값 | Explanation 5절 | `scripts/s7_case_features.py` | `figures/data/s7_case_features.csv` |
| `figures/slides/charts/s3_grid.png` | Project Brief 4쪽 | `scripts/s7_deck_charts.py` | `figures/data/s7_s3_grid.csv` |
| `figures/slides/charts/s3_info_gain.png` | Explanation 6절 | `scripts/s7_deck_charts.py` | `figures/data/s7_s3_info_gain.csv` |
| `figures/slides/charts/s3_alg_vs_lr.png` | Explanation 6절 | `scripts/s7_deck_charts.py` | `figures/data/s7_s3_alg_vs_lr.csv` |
| `figures/slides/charts/s5_test.png` | Project Brief 4쪽, Explanation 8절 | `scripts/s7_deck_charts.py` | `figures/data/s7_s5_test.csv` |
| `figures/final/s6_case_rank_change.png` | Project Brief 5쪽, Explanation 1절 | `scripts/s6_figures.py` | `figures/data/s6_case_rank_change.csv` |
| `figures/final/s6_case_rank_moves.png` | Explanation 9절 | `scripts/s6_figures.py` | `figures/data/s6_case_rank_moves.csv` |
| `figures/slides/charts/cases_hits.png` | Explanation 9절 | `scripts/s7_deck_charts.py` | `figures/data/s7_cases_hits.csv` |
| `figures/slides/charts/cases_position.png` | Explanation 9절 | `scripts/s7_deck_charts.py` | `figures/data/s7_cases_position.csv` |

`figures/final/`의 그림은 PNG와 SVG가 함께 있다. 그림별 설명은 `figures/README.md`에 있다.

## 숫자의 출처

| 내용 | results.json 위치 |
|---|---|
| Validation 16개 조합, 비교와 구간 | `s3` (cells, comparisons) |
| 선정 순위, 최종 설정 | `selection` |
| 2026 Test, 언어권별, 제공 여부 민감도, 분기별 | `s5` |
| 사례 4편 | `illustrative_cases` |
| 결과 섞기 검사 | `step2_check.shuffled_outcomes` |

슬라이드와 대본은 `slides/`, 분석 문서는 `docs/`에 있다.
