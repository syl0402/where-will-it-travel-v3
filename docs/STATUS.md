# 현재 상태 (여기부터 읽기)
- 2026-12-04: v3 생성, Step 0(자료 준비)·Step 1(EDA) 완료. **Step 2 변수 설계 초안(docs/eda_report.md 3절) 사용자 승인 대기.** 모형 학습 없음, 2026 결과 열지 않음.

| 단계 | 상태 |
|---|---|
| 0 자료 준비·표본·봉인 | ✅ |
| 1 EDA (E1~E9) | ✅ |
| 2 Feature Engineering | ⏸ 설계 초안 승인 대기 |
| 3 정보 × 알고리즘 비교 | ⬜ |
| 4 선정·최종 재학습 | ⬜ |
| 5 2026 평가·레이디 두아 | ⬜ |
| 6 최종 그림·슬라이드 | ⬜ |

| 무엇 | 어디 |
|---|---|
| 규칙 | ../CLAUDE.md |
| 기획서 | project_plan.md |
| EDA 결과·변수 설계 초안 | eda_report.md |
| 결정 / 방법 이유 / 메모 | decision_log.md / method_rationale.md / insights_log.md |
| 데이터 / 출처 | data_dictionary.md / PROVENANCE.md |
| 수업 | course_guidelines.md, course_topics.md |

실행: `../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s0_prepare.py` → `s1_eda.py` → `s1_similar.py` (프로젝트 루트에서).
