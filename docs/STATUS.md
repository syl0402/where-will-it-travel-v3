# 현재 상태 (여기부터 읽기)
- 2026-12-04: Step 0·1 완료. Step 2 변수 설계 확정. 외부 검토 종합 → 데이터 점검(꼭 고칠 것 없음) → 설계 보완 승인·반영(B1 기준선, 주 비교 ML − B1, 의사결정자 = 제작사·배급사 해외 전략 담당자, 가짜 자료 검사 기준, 보조 분석) → **선정 규칙 단순화(검증 P@10 최고 칸, 1%p·간결성 점수·도입 판단 규칙 삭제)**. 실제 결과로 학습한 모형 없음(Step 2 결과 섞기 검사에서 가짜 결과로만 학습), 2026 결과 열지 않음. 검증 연도 B0·B1 성과는 SESOI 자료로 봄(decision_log).
- Step 2 구현 완료: features.py·models.py·s2_features.py·s2_check.py. 검사 3개 통과(미래 불변, 결과 섞기 이상 징후 없음, 손계산 일치).
- Codex 검토(판정: 꼭 고칠 것 수정 후 동결, 누수 없음) 반영 → **최종 설계 동결.**
- **Step 3·4 완료 (동결 설계 그대로):** 68개 설정 × 3폴드 학습, 고정 비교·구간, 선정 = **I3-LR (C=0.1)**, 합친 Validation P@10 0.567(B1 0.535, B0 0.382). 최종 모델 1,083편으로 재학습·해시 저장(results.json selection). 2026 결과 열지 않음. Step 3·4 Codex 검토(일부 수정 후 진행, 26/30) 반영 완료: 해석 문구, 정수 적중 부트스트랩(0 경계), 기획서 표기. 
- **Step 5 완료 (2026 1회 평가, 사용자 승인 후):** 최종 − B1 +0.015 [0.003, 0.028] → B1보다 높음 확인, 최종 − B0 +0.171. 레이디 두아 10/10(B1도 10/10). 최종 그림 3개(figures/final/s5_*). Step 5 Codex 검토 반영, 완료 확정.
- **설명용 사례 완료 (2026 결과를 본 뒤, s5 불변):** 주 = 맨 끝줄 소년, 보조 = The Final Problem·솔로지옥 리유니언, 반례 = Made with Love(figures/final/s6_*, results.json illustrative_cases). 레이디 두아·Physical 100: Mexico 자료 보존. 다음: Step 6 슬라이드(사용자 지시 전까지 PDF·슬라이드 제작 안 함).

| 단계 | 상태 |
|---|---|
| 0 자료 준비·표본·봉인 + 데이터 점검 | ✅ |
| 1 EDA (E1~E9) + 설계 확인 2건 + SESOI 자료 | ✅ |
| 2 Feature Engineering (B0·B1, I1~I4, 누수·가짜 자료 검사) | ✅ 구현·검사 통과·Codex 검토 반영, 설계 동결 |
| 3 정보 × 알고리즘 비교 | ✅ |
| 4 선정·최종 재학습 | ✅ I3-LR |
| 5 2026 평가(ML − B1)·레이디 두아 | ✅ |
| 6 최종 그림·슬라이드 | ⬜ |

| 무엇 | 어디 |
|---|---|
| 규칙 | ../CLAUDE.md |
| 기획서(확정 설계) | project_plan.md |
| EDA 결과·변수 설계 근거 | eda_report.md |
| 결정 / 방법 이유 / 메모 | decision_log.md / method_rationale.md / insights_log.md |
| 마지막 보완안(승인 기록) | design_revision_proposal.md |
| 데이터 / 출처 | data_dictionary.md / PROVENANCE.md |
| 수업 | course_guidelines.md, course_topics.md |

실행(프로젝트 루트): `../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s0_prepare.py` → `s1_eda.py` → `s1_similar.py` → `s1_design_check.py` → `s1_data_audit.py` → `s1_sesoi_check.py` → `s2_features.py` → `s2_check.py`(약 2분) → `s3_tune.py`(약 14분, 칸별 저장·이어하기) → `s3_analyze.py` → `s4_select.py` → `s5_evaluate.py`(1회만, 재실행 거부; `--dry 폴더`는 가짜 결과 시험) → `s5_figures.py`
- **발표 자료 (2026-12-04):** slides/Where_Will_It_Travel_v3_Slides_with_Script_KO.pdf (27쪽, 본 발표 16장 + 부록 10장, 배정 19:25, 대본 추정 19:00 @300음절/분; 2026-12-05 2·3·7·10·15·16장 보강; 2026-12-06 부제 "Ranking overseas markets for a new Netflix Original before release, using public data only"·2장 큰 질문·16장 답 추가). 확정 결과(results.json)만 사용, 새 모델·분석 없음. 스크립트 s7_deck_charts.py → s7_deck.py. 미커밋.
- **팀원용 Brief 2종 (2026-12-05):** briefs/Where_Will_It_Travel_v3_Project_Brief.pdf (5쪽), briefs/Where_Will_It_Travel_v3_Project_Explanation_Brief.pdf (15쪽). 확정 결과(results.json)와 기존 그림만 사용, 새 분석·학습 없음. 스크립트 s8_brief_lib.py → s8_project_brief.py, s8_explanation_brief.py. 원본·그림 위치는 briefs/README.md. 미커밋.
