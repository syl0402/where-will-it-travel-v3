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

## 변수
Step 2 승인 뒤 여기에 변수마다 측정 대상·이유·계산·한계를 적는다. 초안은 docs/eda_report.md 3절.

## 알려진 오류: 잔망루피 제작국 (수정하지 않음)
tmdb 306662 Zanmang Loopy, 2025-11-25 공개. TMDB 제작국이 KP이나 한국어·한국 캐릭터라 KR의 오류로 판단(공식 문서 대조 안 함). 해외 진입 0곳이라 개발 성과에는 영향이 없고, 마감(2026-01-25)이 마지막 개발 결정일보다 늦어 개발 이력에도 들어가지 않는다. 2026년 2·3분기 결정의 이력에는 들어간다(영향 미미, 평가 보고에 적음).
