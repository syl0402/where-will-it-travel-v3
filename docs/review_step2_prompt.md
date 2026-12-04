# Step 2 Codex 검토 프롬프트 (2026-12-04)
docs/review_prompt.md 틀을 채운 것. 이 단계의 외부 검토 1회(수정 확인은 1회까지). 검토 뒤 꼭 고칠 것만 반영하고 **최종 설계 동결 커밋** → Step 3. ```text 블록 안쪽을 프로젝트 폴더에서 실행한 Codex에 붙여넣는다.

```text
너는 응용통계·머신러닝 구현 관점의 독립적인 코드·연구 검토자야. 이번 검토는 Step 3(모델 학습) 전에 설계를 동결하기 위한 마지막 점검이다. 범위를 ① 중대한 방법론 오류 ② 구현 정확성 ③ 데이터 누수 ④ 기획서와 코드의 일치 네 가지로 한정해줘. 새로운 분석 아이디어, 변수 추가, 다른 모델·지표 제안, 발표 구성 의견은 하지 마. 고정된 설계(비즈니스 목적, RQ, 4 × 4 비교, 시간순 검증, 선정 규칙(검증 P@10 최고 칸, 정확한 동점 순서), B0·B1, 2026 해석 방식)는 분명한 오류가 있을 때만 다뤄줘.

읽을 것: CLAUDE.md, docs/project_plan.md(특히 4·7·8·9·10절), docs/method_rationale.md("Step 2 구현 세부 정의", "마지막 설계 보완", "선정·평가 규칙 단순화"), docs/decision_log.md, docs/data_dictionary.md, scripts/core.py, scripts/features.py, scripts/models.py, scripts/s2_features.py, scripts/s2_check.py, results/results.json의 features·step2_check. 비교용으로 scripts/s1_similar.py(EDA의 유사도 정의)를 봐도 된다.
파일 수정과 코드 실행은 하지 마. data/holdout_2026/의 entries_2026, engagement_2026, titles_2026의 charted·rep_* 열은 열지 마(2026 결과 봉인). 아직 실제 결과로 학습한 모형은 없다(s2_check의 결과 섞기 검사만 가짜 결과로 학습).

A. 누수
 1. features.py의 모든 변수가 결정일(공개 분기 첫날)까지 마감된 작품만 쓰는가. 대상 작품 자신, 같은 분기 작품, 미래 작품의 결과가 들어갈 경로가 있는가(history(), Context의 YO·share, 유사작 후보, pooled·S̄)
 2. 학습 행의 특성도 각자의 결정일 기준인가. 폴드 경계(c.folds)에서 Train 작품의 마감과 Validation 연도가 겹치지 않는가
 3. 2026 평가와 레이디 두아 경로(build_new)가 결과를 읽지 않는가. 2·3분기 작품의 이력에 이전 마감 2026 작품을 쓰는 설계(기획서 4절 7번)를 나중에 구현할 수 있는 구조인가
B. 구현 정확성
 1. 변수 정의가 method_rationale·data_dictionary와 일치하는가: 상대값 분모(pooled, S̄), 당김 m=1, 장르 태그 평균, 미지의 태그 처리, 제작국 겹침, same_lang·same_region, 유사도 L·G·T와 동점 규칙, k=15, nn_rate 당김, nn_reach
 2. I1~I4 변수 목록과 B0·B1 정의가 기획서 7-2절과 일치하는가. 작품 수준 변수가 작품 안에서 상수인가
 3. models.py: 탐색 범위가 기획서 8절과 같은가, 표준화가 Train에서만 맞춰지는가, ANN 30 epoch 고정·조기 종료 없음·시드 5개 평균이 실제로 그렇게 동작하는가(n_iter_no_change 처리 포함), 무작위 행 분할이 없는가
 4. p_at_10: 동점 규칙(점수 → market_pop → 시장 코드), 해외 시장만, 0곳 진입작 포함이 맞는가
 5. s2_check.py: ① 미래 불변 검사가 실제로 미래 결과를 바꾸고 정확히 비교하는가 ② 결과 섞기가 연도 안 작품 단위 순열이고, 특성을 섞인 결과로 다시 만들고, 판정(가짜 B0 + 0.01 초과 = 이상 징후)이 기획서와 같은가 ③ 손계산이 features.py와 독립적인가
C. 숫자 일치: results.json의 features·step2_check 숫자와 data_dictionary·decision_log·STATUS의 서술이 맞는가

출력
1. 꼭 고칠 것: 누수, 코드·숫자 오류, 기획서와 코드 불일치, 결론을 바꿀 방법론 오류만. 파일·줄 근거. 없으면 "없음"
2. 선택 제안: 최대 3개, 위 네 범위 안에서만. 억지로 채우지 마
3. 종합 판정: 동결 가능 / 꼭 고칠 것 수정 후 동결 / 재검토

사실, 추론, 의견을 구분하고 확인 못 한 것을 확정 오류로 쓰지 마.
```
