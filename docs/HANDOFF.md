# 새 세션 인수인계 (2026-12-04)
## 시작 순서
CLAUDE.md → docs/STATUS.md → 이 문서 → docs/project_plan.md → docs/eda_report.md → docs/decision_log.md

## 지금 위치
- v3 생성, Step 0(자료 준비)·Step 1(EDA E1~E9) 완료. 모형 학습 없음, 2026 결과 열지 않음.
- git init만 함, **커밋 없음**(사용자 결정 대기). v2는 95a9a41로 커밋·보존(읽기 전용).
- 대표 신작: 레이디 두아(tmdb 273977, 2026 Q1), 결과 보기 전 확정.

## 사용자 결정 대기
1. Codex Step 0~1 검토: docs/review_step0_1_prompt.md (결과를 받으면 꼭 고칠 것만 반영)
2. Step 2 변수 설계 초안(eda_report 3절)의 네 가지
   - 비율 표현: 결정일 평균 대비 상대값(권장) / 그대로 / 작품 안 순위
   - 언어 이력·제작국 이력: 둘 다(권장) / 하나만
   - 회차: 제외(권장) / 유지
   - k=15, m=1, 이웃 단순 평균(실행 전 규칙이 고른 값)
   - lang_reach는 근거 약함(E7b 0.14), 빼는 대안 있음
3. v3 첫 로컬 커밋 여부(권장)

## 승인 뒤 할 일
Step 2: scripts/s2_features.py(변수 생성, 결정일 이력, 상대값), s2_check.py(미래 결과 변경 시 특성 불변, 가짜 결과 검사, 손계산 대조), data_dictionary에 변수별 설명, omitted_variables 확인 → Step 3.

## 실행
`../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s0_prepare.py` → `s1_eda.py` → `s1_similar.py` (프로젝트 루트에서)
