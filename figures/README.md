# 그림 설명
analysis/ 분석용, final/ 발표용(PNG+SVG), data/ 그림에 쓰는 숫자. 최종 그림이 생기면 여기에 하나씩 설명한다.

## analysis (Step 1)
| 파일 | 한 줄 메시지 |
|---|---|
| eda_1_outcome | 47%가 10곳 미만 진입, 진입률은 2022 20% → 2025 32% |
| eda_2_market_order_vs_level | 시장 순서는 이어지지만(0.71~0.83) 새 작품은 이력의 1.3~1.7배 진입 |
| eda_3_language_region | 언어가 지도를 나눈다(동아시아 한국어 62% vs 영어 15%) |
| eda_3b_language_reorders | 비영어 작품은 시장 순서를 바꾼다, 같은 언어 시장 1.46배·같은 지역 1.74배 |
| eda_4_language_vs_country | 같은 언어·다른 제작국 0.61(평균), 다른 언어 0.21 |
| eda_5_genre | 시장 순서는 장르보다 언어를 따르고, 장르는 도달 범위와 관련 |
| eda_6_reach_korean | 좁게 간 한국 작품과 넓게 간 한국 작품은 시장 순서가 다르다(0.49) |
| eda_7_similarity_k | 유사작은 같은 언어 작품 전체만큼, 더 낫지는 않다 |
| eda_8_signals | 언어·제작국 이력 0.94 겹침, 단일 신호 AUC 비교 |
| eda_9_lead_comparables | 레이디 두아의 닮은 작품: 장르만 vs 언어+장르+줄거리 |

## analysis (Step 3·4)
| 파일 | 한 줄 메시지 |
|---|---|
| s3_cells | 16칸 Validation P@10과 **각 모델의** 95% 구간(짝지은 차이의 구간 아님, 탐색적): 최고 I3-LR 0.567, 상위 칸들은 구간이 겹치고 모두 B1(0.535) 위·B0(0.382) 훨씬 위 (숫자 data/s3_cells.csv) |
| s3_comparisons | 정보 추가(장르·유사작)는 대체로 +0.01, 줄거리(I4−I3)는 구간이 0 포함; 같은 정보에서 RF는 LR보다 낮고 XGB·ANN은 대부분 0 포함. 빨강 = 하한 > 0, 파랑 = 상한 < 0, 검정 = 0 포함. 탐색적, 다중 비교 미보정. 구간은 정수 적중 재표집이라 0 경계가 정확함 (숫자 data/s3_comparisons.csv) |

슬라이드 메모(Codex 선택 제안): 본편은 s3_cells(B0 0.382 → B1 0.535 → 선정 0.567), s3_comparisons는 질의응답용. 캡션에 "탐색적, 다중 비교 미보정"과 "막대 = 각 모델의 P@10 구간" 표시.

## final (Step 5)
| 파일 | 한 줄 메시지 |
|---|---|
| s5_eval_2026 | 2026 229편: 최종 모델 5.26/10, B1 5.10, B0 3.55; 최종 − B1 +0.15곳 [0.03, 0.28] 확인, 최종 − B0 +1.71곳. 두 패널 모두 "검토 시장 10곳당 적중 수" 단위 (숫자 data/s5_eval_2026.csv, P@10 단위) |
| s5_lead_rank_change | (필수 모형 설명 그림) 레이디 두아 상위 10곳이 B0 → B1에서 작은 시장 → 아시아로 바뀌고, I1~I4는 순위와 일부 시장(AE→SA, JP, KW)을 바꿈. 64곳 진입이라 B1과 ML 모두 10/10, B0 9/10. 기준선과 ML은 실선, I3·I4 병렬은 점선으로 구분 |
| s5_lead_vs_2026 | 229편의 최종 모델 적중 분포에서 레이디 두아 10/10은 83번째 백분위. 0적중 70편(그중 해외 미진입 69편)과 10적중 77편에 몰림. 평균·상한·B1·B0 함께 표시, 보조 사례 3편은 ML과 B1 적중 병기 |

## final (설명용 사례, 2026 결과를 본 뒤 고름 — 성과 근거 아님, s6_figures.py)
| 파일 | 한 줄 메시지 |
|---|---|
| s6_case_similar | 맨 끝줄 소년의 유사작(같은 언어·장르) 5편은 해외 38~70곳에 진입했고, 이 작품은 20곳 진입 |
| s6_case_rank_change | 맨 끝줄 소년 상위 10곳이 B0 0 → B1 9 → I1 10 → I2 9 → I3·I4 10으로 바뀜. 테두리 = 비교 대상 목록에 없던 새 시장 |
| s6_case_rank_moves | 경계 근처 시장의 순위 이동(일본 14 → 9 → 31 → 10, 방글라데시 18 → 21 → 17 → 9): 장르 추가가 개별 작품에서는 나빠질 수 있음 |
| s6_case_position | 229편 최종 모델 적중 분포에서 주·보조·반례 사례 위치(최종·B1 적중 병기). 주 사례 10/10은 83번째 백분위, 평균 5.26 |
| s6_card_* (4장) | 맨 끝줄 소년·The Final Problem·솔로지옥 리유니언·Made with Love 사례 카드(포스터 자리, 진입 수, 방법별 적중, 유사작, 최종 모델 상위 10곳) |
| s6_support_final_problem_rank_change | The Final Problem: B1 7 → I1 10, 목록이 중남미 → 유럽으로 이동(변수 묶음 전체의 결과) |

## slides (발표 덱, s7_deck_charts.py·s7_deck.py — 확정 결과만 사용, 새 분석 없음)
- `figures/slides/charts/*.png`: 슬라이드용 차트(eda_language_region, eda_genre_reach, s3_grid, s3_info_gain, s3_alg_vs_lr, s5_test, cases_hits, cases_position). 수치는 results.json·figures/data/s7_*.csv.
- `figures/slides/slide_*.png`: 1920×1080 슬라이드 이미지(본 발표 1–16, 12a/12b 공개 전·후, 부록 A1–A10).
- `slides/Where_Will_It_Travel_v3_Slides_with_Script_KO.pdf`: 왼쪽 슬라이드 + 오른쪽 한국어 대본, 27쪽. 대본 원문은 docs/slide_script_ko.md.
- 포스터: TMDB 공개 이미지(figures/posters).
