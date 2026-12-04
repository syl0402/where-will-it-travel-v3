# 새 세션 인수인계 (2026-12-04)
## 시작 순서
CLAUDE.md → docs/STATUS.md → 이 문서 → docs/project_plan.md → docs/decision_log.md → docs/eda_report.md

## 지금 위치
- Step 0·1 완료, Step 2 설계와 마지막 설계 보완까지 승인·반영. 실제 결과로 학습한 모형 없음(가짜 결과로만 검사 학습), 2026 결과 봉인.
- 이번이 마지막 설계 보완(사용자). 중대한 오류가 없는 한 설계를 바꾸지 않는다.
- 레이디 두아(tmdb 273977, 2026 Q1) 유지. 결과 노출 2편 포함 여부는 확인 불가(기록됨).

## Step 2 (완료, Codex 검토 대기: docs/review_step2_prompt.md)
1. scripts/s2_features.py: 결정일 이력, 상대값, 시장 수준·작품 수준 변수(project_plan 7절), B0·B1 점수
2. scripts/s2_check.py: ① 미래 불변(엄격) ② 결과 섞기(I4 × 4 알고리즘, 가장 단순한 설정, B0 + 1%p 초과 = 이상 징후 → 원인 조사) ③ 손계산 대조
3. data_dictionary 변수별 설명, omitted_variables 재확인
4. Codex 검토 프롬프트(중대 방법론 오류·구현 정확성·누수·기획서–코드 일치만) → 중대한 오류 수정 → 최종 설계 동결 커밋 → Step 3
