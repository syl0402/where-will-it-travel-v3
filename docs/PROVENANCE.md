# 자료 출처 (내부용, 발표에 쓰지 않음)
2026-12-04 복사. 원본 폴더는 읽기 전용이며 수정하지 않았다. 복사 원본: where-will-it-travel-v2 (커밋 95a9a41). v2의 자료는 예비 분석(where-will-it-travel 98b4d94)과 beyond-borders에서 온 것이다.

| 여기 | 원본(v2) | 비고 |
|---|---|---|
| data/source/charts_tv_country.parquet | data/interim/netflix_tv_country.parquet | 국가별 주간 TV Top 10, 2021-07-04~2026-11-22 (2026 주차 포함 → 분석 코드는 매칭된 진입 표만 읽음) |
| data/source/entries.parquet | data/processed/entries.parquet | 차트 행 ↔ TMDB 작품 매칭(검증 완료) |
| data/source/titles.parquet | data/processed/titles.parquet | 작품 목록·메타데이터. 결과 열 포함 → s0가 결과 열을 뺀 titles_dev를 만듦 |
| data/source/tmdb_details.parquet, embeddings.parquet(+meta), posters.parquet | data/processed/ 같은 이름 | 임베딩 all-MiniLM-L6-v2 revision 1110a243…, 다시 계산하지 않음 |
| data/raw/engagement/ | data/raw/engagement/ | 시청 보고서 2023–25 |
| data/holdout_2026/ | data/holdout_2026/ | 2026 봉인 자료 (원 출처 beyond-borders) |
| figures/posters/ | figures/posters/ | 표시용 |
| docs/literature, omitted_variables, course_guidelines, course_topics, review_prompt, team_guide_rules | docs/ 같은 이름 | omitted_variables는 Step 2 전에 v3 기준으로 다시 확인 |
| scripts/viz_style.py | scripts/viz_style.py | 시각화 스타일 |

수집·매칭 코드는 가져오지 않았다(원본: where-will-it-travel-v2/scripts/data_build, 실행에 필요한 TMDB 원본 캐시는 없음).

## sha256 (scripts/s0_prepare.py가 매번 확인)
    92c009d365d00305b0b9aca39ae8ca576da9852adf536b6464ddab0624c5d7e2 *data/source/charts_tv_country.parquet
    4b47a3ab9e78a29d7692cdb8ff4f25f30aa77f54a4df5157a14451626e4b1f82 *data/source/embeddings.parquet
    a3b1d7c5b5fad32802d3c0388165f427a47dda22a7b0e73881f07bd879f6f507 *data/source/embeddings_meta.json
    de3aaa27513ca4884ca70aeb60515a2bed132c4c749d4499ab98c07b19cecffa *data/source/entries.parquet
    0a1d0766d37d81469a54db87bebefa01ead32025e3bfd52795fc81e0f10b37ac *data/source/posters.parquet
    662385d8813bb3b6b075d5f3daa342e46c091d7bcdd4b7b8f63719b2bc4ffae7 *data/source/titles.parquet
    f4d17db068c7c2901b0855c4656cf6938cf2a09ddbc45d2891c9fc2add880021 *data/source/tmdb_details.parquet
    c6fd33eb4c243e6e18d81a248ad71a28e8ccc3d0dd2b1fbc9f8538c649d28637 *data/raw/engagement/2023Jan-Jun.xlsx
    ea536b6e1f3771ba662e57a72ab847efd0200b3e4adb93a2f7d3e2b133f5b655 *data/raw/engagement/2023Jul-Dec.xlsx
    2803512229889f91b51c214b9494b7a55799767d63e3f5cf2c142b1917a18d62 *data/raw/engagement/2024Jan-Jun.xlsx
    3030e3630fb0ff90d8d84b9cda3c22c83f4e9e356d4f1742bda729bfa2fc738c *data/raw/engagement/2024Jul-Dec.xlsx
    7208fc0207818f961652748d19500221b1d3edce8999b83e0f954f27fb31e8dd *data/raw/engagement/2025Jan-Jun.xlsx
    a06b0f510264336ad31f29a0ed4aaa51247374dcaa8aee780bbecf50227635cb *data/raw/engagement/2025Jul-Dec.xlsx
    ca7e950679e581ba3d395838e9e82ad8921f8c7ff2d7385cfcc404dadc26bb4c *data/holdout_2026/embeddings_2026.parquet
    f3c30d926ee9f479c7cf3fc55c08788f25a64621d42c2ed1a63ee50b8539df0a *data/holdout_2026/embeddings_2026_meta.json
    bcfda87e87d09d923472a1e1b30d5c7c799457aacba41310a9d223e834fe2f5f *data/holdout_2026/engagement_2026Jan-Jun.xlsx
    983a7ac823b9d6e2533bb8f5c303b6487c4c1b0c28b29573f9e2fe39d41d77cc *data/holdout_2026/entries_2026.parquet
    c6bbc1d2ccf1e7c35a8b33096b0df66a6ab97cb05d986de0f1af438ee077bf8e *data/holdout_2026/posters_2026.parquet
    5e1dc69af0cd79a614f407f330f10eaca48d08177a8f69ad054b6081964a76bf *data/holdout_2026/titles_2026.parquet
    4c81187d5b190965795dc3d70b7b572e1637ff5043045d0b3c642a65dbe0a2b7 *data/holdout_2026/tmdb_details_2026.parquet
