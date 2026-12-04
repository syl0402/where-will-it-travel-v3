# CLAUDE.md — Where Will It Travel? (v3, final submission project)

Read this, `docs/STATUS.md`, `docs/project_plan.md` and `docs/course_guidelines.md` before any work. `project_plan.md` is the reference when documents differ.
The user and teammates are Korean undergraduates. **Reply in Korean**; code, comments, file names in English; docs in Korean; slides and final figures in English at the end.

## 1. Scope
- Team project for 데이터사이언스입문 (Data Science for E-Business). Deliverable: **slides**, 15–20 min, 12–14 slides (supporting report optional).
- Aim: for a new Netflix original, suggest the overseas markets to review first (Top 10 entry within 8 weeks). Not revenue, audience size, marketing effect or causal genre effects.
- Analysis structure (fixed): 1 EDA designed as evidence for feature design → 2 Feature engineering, information sets I1–I4 + baseline → 3 Information set × algorithm comparison (LR, RF, XGBoost, ANN, 4 × 4) → 4 Selection (highest pooled validation Precision@10 among the 16 cells; tie order in the plan) and one 2026 evaluation against B1 (main) and B0 → 5 Business application. Lead case throughout: **Lady Dua (레이디 두아, 2026 Q1)**.
- v3 is a fresh pipeline built from the plan. Reused: data assets, embeddings, posters, literature, figure style. **Not reused: earlier analysis code, feature caches, results, talk scripts.** Earlier exploration is disclosed in `project_plan.md` 5절, never used for numbers.
- Read-only: `where-will-it-travel` (preliminary), `where-will-it-travel-v2`, `born-local`, `beyond-borders`, `how-local`, `kdrama-netflix` under `c:\Users\abovq\projects`. Never edit them or their Git history.
- Fixed parts of the plan (business aim, RQs, 4 × 4 comparison, rolling validation, selection rule, evaluation, lead case) change only with explicit user approval, logged with date, reason and whether results were seen. EDA and feature design are drafted after Step 1 and approved by the user before Step 2.

## 2. Working rules
1. Check leakage, selection bias, sample size and class balance before coding. Say plainly when something is wrong.
2. Explain problem / why this / alternatives / limits in plain Korean in `docs/method_rationale.md`, written before the result exists. Never invent a reason after the result.
3. Judge as a Netflix content or marketing analyst: which decision changes, when is it known, what would a practitioner object to?
4. Core only: "will this be on a slide?" Unclear details get the simplest choice, logged in `decision_log.md` before results. Prefer methods in `docs/course_topics.md`; no extra techniques.
5. **Stage end report:** roadmap (✅ ▶ ⬜) with a one-line 🟢/🟡/🔴, results, self-check table (clean re-run; numbers agree across outputs/results.json/docs; no leakage; no overclaiming; continuity; counter-evidence), short insight section (also appended to `insights_log.md`), self-evaluation 목적 적합성, 방법 선택, 실행 정확성, 해석, 산출물, 연결 (5 each, /30), then a Codex prompt from `docs/review_prompt.md`.
6. One external review per stage plus at most one check of fixes. Must-fix = leakage, selection bias, code or number error, analysis not matching the question, false claim. Others optional (max 5).
7. Before any model: confirm `docs/omitted_variables.md`.
8. Keep `STATUS.md`, `decision_log.md`, `data_dictionary.md`, `insights_log.md` and `results/results.json` current. Final numbers come only from results.json.
9. Commit locally only when asked; **never push**. Never open or print `.env`.

## 3. Analysis and code
- Say "associated with", never "effect" or "cause". Intervals and practical size first. The independent unit is the **title**, not the title × market row.
- **Leakage:** any history, comparable or rate used for a title uses only titles with `closed <= first day of the target's release quarter` (`core.history`), for training rows too. A title's rows never split across sets. Never use votes, popularity, ranks, hours, number of markets entered, `charted`, or number of tags or translations as inputs. `data/processed/titles_dev.parquet` holds no outcome columns.
- In an additive logit, title-level variables cannot change the market order within a title; never present them as improving the ranking there.
- **Development data = 2021H2–2025** (2021H2 is history only; rolling-origin validation 2023, 2024, 2025). **Holdout = 2026 Q1–Q3 releases** (`data/holdout_2026/`), outcomes read only by the final evaluation script through `core.load_holdout()`, once, after every choice is written to results.json and committed. The lead case may read its own pre-release metadata and embedding only.
- Embeddings: `all-MiniLM-L6-v2`, stored values, never recomputed or fine-tuned. No random row split anywhere (no `early_stopping=True` in MLP).
- Windows. Python: `../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/x.py`, run from this project root (do not create a new venv; Smart App Control). DLL load error: retry up to 3 times. Over 2 minutes: background with progress. `n_jobs=8`.

## 4. Visualization
- Keep the established style (`scripts/viz_style.py`). One message per chart; the title states the actual result; show uncertainty; readable from the back row.
- Analysis → `figures/analysis`, slides → `figures/final` (PNG+SVG), numbers → `figures/data`. Describe each final figure in `figures/README.md`. Required: one model-explanation figure (Lady Dua's market order as information is added).
