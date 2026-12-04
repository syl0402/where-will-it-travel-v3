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
