# 데이터와 변수
| 파일 | 내용 | 만드는 곳 |
|---|---|---|
| data/processed/titles_dev.parquet | 2021H2–2025 공개 1,267편(장르 있음). tmdb_id, name, original_name, lang, origin, genres, s1_episodes, release, w1, overview, closed, qs, avail. **결과 열 없음** | s0_prepare |
| data/processed/entries_dev.parquet | (tmdb_id, country_iso2): 공개 주부터 8주 안 Top 10 진입, 93개 시장. 31,724쌍 | s0_prepare |
| data/processed/markets.json | 93개 시장(2021H2와 마지막 주 모두 차트 있음, 러시아 제외) | s0_prepare |
| data/processed/lead_2026.json, lead_2026_embedding.npy | 레이디 두아의 공개 전 메타데이터·저장된 임베딩(결과 없음) | s0_prepare |
| data/holdout_2026/ | 2026 평가 자료, 봉인. 결과는 core.load_holdout()만 | 복사 |

| 파생 | 뜻 |
|---|---|
| w1 | 공개일이 속한 주의 일요일(차트 주 끝) |
| closed | w1 + 56일. 이 날부터 그 작품의 결과를 이력으로 사용 |
| qs | 공개 분기 첫날 = 결정일 |
| O | 해외 칸(작품 제작국 제외) |
| avail | 전 세계 제공 Yes / No / NA(시청 보고서, 공개 뒤 값). 민감도 표본 조건에만 |

표본 조건: 넷플릭스 단독 TV 시즌 1(원 매칭표의 조건) → 2021-07-01~2025-12-31 공개 → 장르 있음(7편 제외). 보고서에 날짜 없이만 실린 55편은 표본 조건으로 쓰지 않아 남아 있다(project_plan 3절).

## 변수 (Step 2, scripts/features.py)
파일: `data/processed/features_dev.parquet` (개발 2022–25 1,118편 × 해외 시장 = 102,827행, tmdb_id·market + 12개 변수, **결과 열 없음**), `features_lead.parquet` (레이디 두아 92행, 결정일 2026-01-01, 개발 이력만). 계산 세부는 method_rationale "Step 2 구현 세부 정의". 모든 값은 대상 작품 결정일(공개 분기 첫날)까지 마감된 작품만으로 계산한다. 비율 변수 ÷ pooled(결정일 이력 전체 해외 진입률), 도달 범위 ÷ S̄(이력 작품 해외 진입 비율 평균). 당김 m=1, 이웃 k=15.

| 변수 | 수준 | 묶음 | 측정하는 것 | 왜 필요한가 | 한계 |
|---|---|---|---|---|---|
| market_pop | 시장 | A | 과거 해외 작품의 시장 c 진입률(상대값). B0 점수 | 시장마다 열린 정도가 다르고 순서가 해마다 이어짐(E2) | 모든 작품에 같은 순서. 작은 시장일수록 높음(차트 경쟁이 적음) |
| same_lang | 시장 | B | 시장 c의 주 언어 = 원어 (0/1) | 같은 언어 시장 1.46배(E3), 이력이 얇을 때 보완 | 한국어·일본어는 해외에 같은 언어 시장 없음. 언어 표는 일반 지식 |
| same_region | 시장 | B | 시장 c가 제작국과 같은 지역 (0/1, 8개 지역) | 같은 지역 1.74배(E3) | 지역 구분은 연구자 판단 |
| lang_hist | 시장 | B | 같은 원어 과거 작품의 시장 c 진입률(당김, 상대값). B1 점수 | 언어가 시장 순서를 바꿈(E3) | 홍보·더빙·제공 차이가 섞임 |
| country_hist | 시장 | B | 제작국이 겹치는 과거 작품의 시장 c 진입률 | 같은 언어 안에서도 제작국별 차이(E4) | 언어 이력과 0.94 겹침, 계수 해석 안 함 |
| lang_reach | 작품 | B | 같은 원어 과거 작품의 평균 해외 진입 비율(당김, 상대값) | 도달 범위에 따라 시장 순서가 다름(E6) | LR에서는 작품 안 순서를 못 바꿈. 대상 도달 범위와 약한 관련(E7b 0.14) |
| genre_hist | 시장 | C | 같은 장르 태그 과거 작품의 시장 c 진입률, 태그 평균 | 장르 정보의 시장 수준 표현(단일 AUC 0.72) | 시장 인기와 0.80 겹침 |
| genre_reach | 작품 | C | 같은 장르 태그 과거 작품의 평균 진입 비율, 태그 평균 | 장르는 도달 범위와 강하게 관련(E5) | LR에서는 순서를 못 바꿈 |
| nnLG_rate | 시장 | D′ | 언어·제작국·장르로 가장 닮은 과거 15편의 시장 c 진입률(당김) | 유사작의 시장(E7) | 언어 이력과 겹침 |
| nnLG_reach | 작품 | D′ | 그 15편의 평균 진입 비율 | 유사작이 도달 범위를 알려 줌(E7b 0.46) | 사후 비교 근거 |
| nnLGT_rate | 시장 | D | 줄거리까지 포함해 닮은 15편의 시장 c 진입률 | 줄거리 추가 효과 비교(I4 − I3) | 줄거리는 현재 TMDB 값, 없는 7편은 줄거리 제외 |
| nnLGT_reach | 작품 | D | 그 15편의 평균 진입 비율 | E7b 0.51 | 같음 |

정보 조합: I1 = market_pop, same_lang, same_region, lang_hist, country_hist, lang_reach (6) / I2 = I1 + genre_hist, genre_reach (8) / I3 = I2 + nnLG_rate, nnLG_reach (10) / I4 = I2 + nnLGT_rate, nnLGT_reach (10). 기준선(학습 없음): B0 = market_pop 순위, B1 = lang_hist 순위. 동점: 점수 → market_pop → 시장 코드.

## 알려진 오류: 잔망루피 제작국 (수정하지 않음)
tmdb 306662 Zanmang Loopy, 2025-11-25 공개. TMDB 제작국이 KP이나 한국어·한국 캐릭터라 KR의 오류로 판단(공식 문서 대조 안 함). 해외 진입 0곳이라 개발 성과에는 영향이 없고, 마감(2026-01-25)이 마지막 개발 결정일보다 늦어 개발 이력에도 들어가지 않는다. 2026년 2·3분기 결정의 이력에는 들어간다(영향 미미, 평가 보고에 적음).

## Step 3·4 산출물
- `data/processed/s3_runs/{I1..I4}_{LR,RF,XGB,ANN}.parquet`: 설정(setting = models.GRID 순번) × 폴드(검증 연도) × part(train/valid) × 작품별 지표. hits(상위 10곳 적중, 정수), p10, auc(작품 안, 0 < 진입 < 해외 시장 수인 작품만), ndcg(진입 1곳 이상만), n_pos(해외 진입 수). `baselines.parquet`: B0·B1의 같은 지표(valid만).
- `data/processed/final_model.joblib`: Step 4 최종 모델(I3-LR, C=0.1, 1,083편 학습). dict(info, alg, setting, features, model). SHA-256은 results.json `selection.model_sha256`.
- results.json `s3`(16칸·B0·B1 표, 설정별 적중 합계, 고정 비교와 95% 구간, 연도별 달성률, 언어권), `selection`(선정 칸·순위·최종 학습·해시, holdout_read=false).

## Step 5 산출물
- results.json `s5`: 평가(세 방법 P@10·구간·AUC·NDCG·달성률, 최종 − B1·B0와 판정 문구, 분기별, 미진입 비율), 언어권, 제공 No 민감도, 레이디 두아 카드(상위 10곳 × B0·B1·I1~I4, 적중, 유사작 3편, 백분위), 보조 사례 3편 카드, 누수 검사 2개.
- `data/processed/s5_titles.parquet`: 2026 229편 × 세 방법의 작품별 hits·p10·auc·ndcg·n_pos. `s5_lead_scores.parquet`: 레이디 두아 92개 시장의 B0·B1·ML·I1~I4 점수와 실제 진입.

## 설명용 사례 산출물 (s6, 2026 결과를 본 뒤)
- results.json `illustrative_cases`: note(설명용, s5 불변, I1~I4 229편 집계 없음), cases(tmdb_id별 role·basis(사전 고정 / 결과 후 선택), 메타데이터, 결정일, 진입 수, 상한, B0·B1·I1~I4 적중, 최종 백분위, 유사작 nnLG·nnLGT 상위 5편과 해외 진입 수, 방법별 상위 10곳·지역·적중, 진입 시장 목록).
- `data/processed/s6_case_screen.parquet`: 229편 × B0·B1·I1~I4 적중, 진입 수, 최종 백분위(후보 검토용 개별 값). `s6_case_lists.json`: 작품별 방법별 상위 10곳. `s6_case_ranks.parquet`: 사례 6편 × 방법 × 시장 순위·진입.

## 발표 자료 (s7)
- `figures/data/s7_case_features.csv`: 맨 끝줄 소년 × 6개 시장의 공개 전 입력값(시장 수준: market_pop, lang_hist, country_hist, genre_hist, nnLG_rate, same_lang, same_region / 작품 수준: lang_reach, genre_reach, nnLG_reach), 최종 모델 점수, B0·B1·최종 순위. 비율 변수는 결정일 기준 전체 해외 진입률 대비 값(1 = 평균). 7장 예시 표용.
