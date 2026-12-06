"""Project Brief (기획 요약서, A4 4쪽): WHY, WHAT, HOW and the main results for teammates. No new analysis.
Run: ../where-will-it-travel/.venv/Scripts/python -u -X utf8 scripts/s8_project_brief.py
Writes briefs/Where_Will_It_Travel_v3_Project_Brief.{html,pdf} and briefs/pages/."""
from s8_brief_lib import R, box, build, ci10, d10, fig, flow, h10, h2, pct, table, tiles

S3, E, SEL = R["s3"]["cells"], R["s5"]["evaluation"], R["selection"]
CMP = {f"{c['a']}|{c['b']}": c for g in R["s3"]["comparisons"].values() for c in g}
cm = lambda a, b: f"{d10(CMP[f'{a}|{b}']['diff'])} {ci10(CMP[f'{a}|{b}']['ci'])}"
CASE = R["illustrative_cases"]["cases"]["286360"]
N_DEV, N_VAL, N_FIN, N_TEST = R["data"]["counts"]["development_2022_25"], 799, SEL["final_training"]["titles"], E["titles"]
cells16 = [S3[f"{i}-{a}"]["p10"] for i in ("I1", "I2", "I3", "I4") for a in ("LR", "RF", "XGB", "ANN")]

STRUCT = """<div style="display:flex;gap:10px;align-items:center;margin:6px 0;font-size:11px;line-height:1.35">
<div style="flex:none;width:150px"><div style="font-size:10px;color:#6B7068;font-weight:700;margin-bottom:3px">기준선 (학습 없음)</div>
<div style="background:#F3F1EC;border-radius:5px;padding:4px 7px;margin-bottom:4px"><b>B0</b> 시장 인기순</div>
<div style="background:#F3F1EC;border-radius:5px;padding:4px 7px"><b>B1</b> 같은 언어 작품의 진입률순</div></div>
<div style="flex:1"><div style="font-size:10px;color:#6B7068;font-weight:700;margin-bottom:3px">정보 조합 (ML 입력, 4개 알고리즘에 같은 행렬)</div>
<div style="display:flex;align-items:center;gap:5px">
<div style="background:#E8EDE6;border-radius:5px;padding:4px 7px"><b>I1</b> 언어·제작국·지역 (6)</div><span style="color:#2E5E45">→</span>
<div style="background:#E8EDE6;border-radius:5px;padding:4px 7px"><b>I2</b> + 장르 (8)</div><span style="color:#2E5E45">→</span>
<div style="display:flex;flex-direction:column;gap:4px">
<div style="background:#F6EFD8;border-left:3px solid #C9A23A;border-radius:5px;padding:4px 7px"><b>I3</b> I2 + 유사작(언어·제작국·장르) (10)</div>
<div style="background:#F6EFD8;border-left:3px solid #C9A23A;border-radius:5px;padding:4px 7px"><b>I4</b> I2 + 유사작(+ 줄거리 임베딩) (10)</div></div></div>
<div style="font-size:10.4px;color:#6B7068;margin-top:3px">I3와 I4는 I2에서 갈라진 <b>병렬</b> 조합이다(I4 = I3 + 줄거리가 아님). 괄호 = 변수 수.</div></div></div>"""

p1 = f"""<h1>Where Will It Travel?</h1><div class="lead" style="color:#1F2420;margin-bottom:4px">Ranking overseas markets for a new Netflix Original before release, using public data only</div>
<div class="lead">공개 전 작품 정보만으로, 공개 후 8주 안에 Top 10에 들어갈 가능성이 높은 해외 시장 10곳을 먼저 추천한다.
2026년 새 작품 {N_TEST}편에서 최종 모델은 10곳 중 평균 {h10(E['ML']['p10'])}곳을 맞혀, 언어 이력 규칙({h10(E['B1']['p10'])}곳)보다 작지만 확인된 우위를 보였다.</div>
{tiles([(h10(E['ML']['p10']), f"최종 모델 (I3 + Logistic Regression)<br>2026 Test, 10곳 중 평균 적중"), (h10(E['B1']['p10']), "B1 언어 이력 규칙<br>(학습 없음, 엑셀로도 가능)"),
        (h10(E['B0']['p10']), "B0 시장 인기순<br>(모든 작품에 같은 목록)"), (d10(E['ML_minus_B1']['diff']), f"최종 − B1, 95% CI {ci10(E['ML_minus_B1']['ci'])}<br>229편 합계 {E['ML']['hits_total'] - E['B1']['hits_total']}곳 더 적중")])}
{h2(1, "프로젝트 개요 — WHY")}
<p>넷플릭스 오리지널은 여러 나라에 동시에 공개되지만, 실제로 각 나라의 Top 10에 오르는 곳은 작품마다 다르다. 작품을 만드는 제작사·배급사는 공개 전에
<b>어느 나라의 현지 파트너와 먼저 이야기하고, 어느 나라용 홍보 자료를 먼저 준비할지</b> 정해야 한다. 이 프로젝트의 큰 질문은 <b>“공개 자료만으로, 제작사가 먼저 검토할 해외 시장을 정할 수 있을까?”</b>이고,
머신러닝(ML)이 단순한 규칙보다 나은지도 함께 확인한다. 예측하는 것은 "성공 여부"가 아니라 <b>"어디부터 볼지"</b>다.</p>
{h2(2, "비즈니스 문제와 의사결정")}
{table(["항목", "내용"], [
    ["의사결정자 (가정)", "넷플릭스 오리지널을 공급하는 제작사·배급사의 해외 전략 담당자. 넷플릭스 내부 Analytics 접근이 제한적이라고 가정"],
    ["의사결정 시점", "<b>결정일 = 공개 분기의 첫날</b> (예: 6월 26일 공개작 → 4월 1일). 이때 자기 작품의 언어·제작국·장르·줄거리는 이미 안다"],
    ["결정", "먼저 검토할 해외 시장 10곳: 현지 프로모션 파트너 협의, 현지 홍보 자료·인터뷰 준비의 우선순위 (10곳 = 가정한 검토 여력)"],
    ["쓰는 자료", "넷플릭스는 작품별 <b>전 세계</b> 시청량은 공개하지만 <b>나라별</b> 시청량은 공개하지 않는다 → 공개된 <b>국가별 주간 Top 10</b>을 시장 신호로 사용"],
    ["산출물", "작품별 시장 검토 순위 10곳 + 비교할 만한 유사 과거 작품"],
    ["말하지 않는 것", "시청자 수, 매출, 홍보 효과, 인과관계, 경제적 타당성"]], widths=["22%", "78%"])}
{h2(3, "연구 배경과 연구 질문 — WHAT")}
<p>넷플릭스는 내부 자료로 "어떤 작품과 비교할 수 있나", "어느 지역에서 볼까"를 예측한다고 알려져 있다(Netflix Tech Blog, 2020). 제작사는 그 자료가 없으므로,
같은 아이디어(유사 작품, 국가별 과거 이력)를 <b>공개 자료만으로 어디까지 재현할 수 있는지</b> 시험한다. 이를 세 질문으로 나눴다.</p>
{table(["", "질문", "확인하려는 것", "답하는 단계"], [
    ["RQ1", "어떤 작품 정보가 진입 시장 예측에 도움이 되는가?", "언어·제작국·장르·유사작·줄거리 중 무엇이 순위를 개선하는가", "Step 1 (관련성) + Step 3 (예측 가치)"],
    ["RQ2", "어떤 정보 × 알고리즘 조합이 가장 잘 예측하는가?", "정보 4종 × 알고리즘 4종 = 16개 조합의 Validation 성과", "Step 3 → Step 4"],
    ["RQ3", "고른 모델이 새 기간(2026)에도 단순 규칙보다 나은가?", "최종 모델 − B1(주), 최종 모델 − B0(보조), 실무적 의미", "Step 5"]], widths=["7%", "33%", "38%", "22%"])}
{box("key", "핵심 지표: Precision@10 = “10곳 중 몇 곳 적중”", "추천한 10곳 중 실제로 8주 안에 그 나라 Top 10에 들어간 시장의 비율. 6곳이 맞으면 P@10 = 0.6이고, 이 문서는 이를 <b>“10곳 중 6곳”</b>으로 쓴다. "
    "해외 어디에도 못 들어간 작품도 0곳으로 포함하므로, 진입 시장이 10곳보다 적은 작품이 많아 <b>최대로 맞힐 수 있는 값(상한)</b>은 10보다 낮다(2026: 10곳 중 " + h10(E['ceiling']) + "곳).")}
"""

p2 = f"""{h2(4, "데이터와 연구 설계 — HOW")}
{table(["자료", "출처", "이 프로젝트에서의 쓰임"], [
    ["국가별 주간 TV Top 10", "Netflix 공개 차트 (2021-07 ~ 2026-11, 93개국)", "<b>결과</b>(8주 안 진입 1/0)와 시장별 <b>과거 이력</b>"],
    ["작품 정보", "TMDB", "작품 목록(넷플릭스 단독 TV 시즌 1), 언어·제작국·장르·영어 줄거리 → Feature, 포스터(표시용)"],
    ["시청 보고서", "Netflix Engagement Report", "<b>공개일</b>. 전 세계 제공 여부는 민감도 분석에만. 시청 시간은 입력으로 쓰지 않음"]], widths=["20%", "33%", "47%"])}
<p><b>분석 단위</b>: 작품 하나를 제작국을 뺀 해외 92개 시장으로 펼친 <b>작품 × 시장</b> 행(개발 {N_DEV:,}편 → 102,827행). 모델은 행마다 "8주 안 Top 10 진입?"(1/0)을 맞히는
분류 문제로 학습하고, 작품마다 92개 시장을 점수순으로 줄 세워 상위 10곳을 추천한다. 다만 통계적으로 <b>독립된 단위는 작품</b>이다.</p>
{table(["구분", "공개 시기", "작품 수", "용도"], [
    ["이력 전용", "2021 하반기", "149", "첫 학습 작품의 과거 이력"],
    ["Train / Validation", "2022–25 (시간순 3개 fold)", f"Validation 269 · 246 · 284 = {N_VAL}", "하이퍼파라미터와 16개 조합 중 최종 모델 선택"],
    ["최종 학습", "2022–25, 2026-01-01까지 관찰 끝난 작품", f"{N_FIN:,}", "고른 설정으로 1회 재학습 후 고정"],
    ["Test", "2026년 1~9월", f"{N_TEST}", "<b>봉인했다가 한 번만 열어</b> 최종 판정"]], num=(2,), widths=["17%", "30%", "20%", "33%"])}
{box("warn", "Data Leakage 방지 규칙", "모든 이력·유사작·진입률은 <b>결정일까지 8주 관찰이 끝난 작품</b>만으로 계산한다(Train 행 포함). 한 작품의 행은 한 집합에만 들어가고, 무작위 분할은 쓰지 않는다. "
    "투표·인기도·순위·시청 시간·진입 시장 수처럼 공개 뒤에 생기는 값은 입력으로 쓰지 않는다. 미래 결과를 바꿔도 Feature가 변하지 않는지, 결과를 섞으면 성과가 B0 수준으로 떨어지는지 확인했다.")}
{h2(5, "분석 로드맵: Step 0 ~ 5")}
{table(["단계", "핵심 질문", "수행 내용", "결과"], [
    ["Step 0", "무엇을 예측하나?", "표본·결과 정의, 2026 Test 봉인", f"개발 {N_DEV:,}편, Test {N_TEST}편"],
    ["Step 1 EDA", "어떤 정보가 시장 순위와 관련되나?", "Feature 설계의 근거가 되는 9개 질문(E1~E9)", "“어디로”는 언어, “얼마나 멀리”는 장르·유사작"],
    ["Step 2 Feature", "정보를 어떻게 숫자로 바꾸나?", "B0·B1 기준선, 정보 조합 I1~I4, 누수 검사", "상대 진입률, 유사작 15편, 검사 통과"],
    ["Step 3 비교", "어떤 정보 × 알고리즘이 잘 맞히나?", "LR·RF·XGBoost·ANN × I1~I4, 시간순 Validation", f"16개 조합 {min(cells16) * 10:.2f}~{max(cells16) * 10:.2f}곳"],
    ["Step 4 선정", "어떤 모델을 고르나?", "미리 정한 규칙: Validation 적중 합이 가장 많은 조합", f"I3 + LR (C = {SEL['setting']['C']})"],
    ["Step 5 평가·활용", "새 작품에서도 나은가? 어떻게 쓰나?", "2026 Test 1회, B1·B0와 비교, 사례, 활용 제안", f"최종 − B1 {d10(E['ML_minus_B1']['diff'])}곳 (CI 하한 > 0)"]], widths=["15%", "26%", "33%", "26%"])}
{flow([("EDA", "단서 찾기"), ("Feature Engineering", "단서를 시장별 숫자로"), ("4 × 4 비교", "Validation으로 고르기"), ("선정·고정", "규칙대로 1개"), ("2026 Test", "한 번 판정"), ("활용", "검토 순서 제안")])}
"""

p3 = f"""{h2(6, "비교 구조: 기준선 B0·B1과 정보 조합 I1~I4, 4 × 4 비교")}
<p>ML이 쓸모 있으려면 "그냥 단순한 규칙을 쓰면 되지 않나?"라는 질문을 이겨야 한다. 그래서 학습이 없는 두 규칙을 기준선으로 두었다.
<b>B0</b>는 과거 해외 작품이 많이 들어간 시장 순서(모든 작품에 같은 목록), <b>B1</b>은 <b>같은 언어</b> 과거 작품이 많이 들어간 시장 순서다.
EDA에서 언어가 시장 순서를 크게 바꿨기 때문에, B1은 실무자가 스프레드시트로도 만들 수 있는 <b>강한 기준선</b>이다.</p>
{STRUCT}
<p>정보 조합 4개를 <b>Logistic Regression(LR), Random Forest(RF), XGBoost, ANN</b>에 모두 넣어 16개 조합을 같은 조건(같은 Feature 행렬, 같은 시간순 fold)에서 비교한다.
이렇게 하면 <b>정보를 더한 가치</b>(같은 알고리즘 안 I2 − I1 등)와 <b>알고리즘의 차이</b>(같은 정보 안 RF − LR 등)를 따로 볼 수 있다.</p>
<p class="small"><b>용어</b>: LR = 변수의 가중합, RF = 결정 트리 여러 개의 평균, XGBoost = 앞 트리의 오차를 줄이는 트리를 차례로 추가, ANN = 은닉층 1개 신경망. 유사작 = 언어·제작국·장르(I4는 줄거리 임베딩 포함) 유사도로 고른 과거 작품 15편.</p>
{h2(7, "평가와 모델 선정 방식")}
{table(["단계", "무엇으로", "왜"], [
    ["Hyperparameter Tuning", "알고리즘마다 3~6개 설정(모두 68개)을 Validation P@10으로 비교", "Test를 건드리지 않고 설정을 고르기 위해"],
    ["시간순 Validation", "2022 학습 → 2023 검증, 2022–23 → 2024, 2022–24 → 2025", "실무처럼 과거로 미래를 예측. 무작위로 섞으면 미래 정보가 섞임"],
    ["선정 규칙 (사전 고정)", "16개 조합 중 Validation 799편의 <b>적중 수 합계가 가장 많은 조합</b>. 정확한 동점일 때만 ROC-AUC → NDCG@10 → 단순한 알고리즘 순", "결과를 본 뒤 기준을 바꾸지 않기 위해"],
    ["2026 Test (1회)", "고른 모델을 고정·기록한 뒤 229편으로 B1(주 비교)·B0(보조)와 비교", "16개 중 최고를 고르면 Validation 성과가 낙관적일 수 있어서"],
    ["불확실성", "작품 단위 Bootstrap 2,000회 95% Confidence Interval", "하한 > 0이면 “높음 확인”, 0을 포함하면 “근거 확인 못 함”(같다는 뜻 아님)"]], widths=["20%", "48%", "32%"])}
"""

p4 = f"""{h2(8, "주요 분석 결과")}
<div class="row"><div>{fig("figures/slides/charts/s3_grid.png", "Validation: 16개 조합 모두 B0보다 약 1.5곳 높지만, 서로의 차이는 0.4곳 이내",
    f"칸 = 10곳 중 평균 적중 수(Validation 2023–25, {N_VAL}편). 테두리 = 선정된 I3 + LR. B0 {h10(S3['B0']['p10'])}, B1 {h10(S3['B1']['p10'])}.", h=250)}</div>
<div>{table(["RQ1: 정보를 더한 가치 (LR, Validation)", "차이 [95% CI]"], [
    ["B1 − B0: 언어 이력 (학습 없음)", cm("B1", "B0")], ["I1 − B1: 언어·제작국·지역 + ML", cm("I1-LR", "B1")], ["I2 − I1: + 장르", cm("I2-LR", "I1-LR")],
    ["I3 − I2: + 유사작", cm("I3-LR", "I2-LR")], ["I4 − I3: 줄거리로 찾은 유사작 vs 줄거리 없이", cm("I4-LR", "I3-LR")]], num=(1,))}
<p class="small">단위: 10곳 중 적중 수. 정보 <b>묶음</b>을 더한 가치이며 개별 변수의 중요도가 아니다. 탐색적 비교(다중 비교 보정 없음).</p>
{box("key", "", "<b>RQ2</b>: XGBoost·ANN은 LR과 ±0.06곳 안, RF는 네 정보 조합 모두에서 0.11~0.15곳 낮았다. 복잡한 알고리즘의 <b>일관된 우위는 없었다</b>. <i>가능한 해석(확인하지 않음)</i>: 핵심 신호가 이미 시장별 진입률로 요약되어 있고, 트리·ANN이 쓸 수 있는 ‘도달 범위 × 시장’ 상호작용은 공개 전 도달 범위 추정이 약해 드러나지 않았을 수 있다. 도달 범위를 더 잘 추정할 정보가 생기면 비선형 모델이 유리해질 수도 있다.")}</div></div>

{fig("figures/slides/charts/s5_test.png", f"RQ3 · 2026 Test: 최종 모델은 언어 이력 규칙보다 10곳 중 {d10(E['ML_minus_B1']['diff'])}곳 높았다 (작지만 확인된 차이)",
    f"2026년 1~9월 공개 {N_TEST}편, 막대 = 10곳 중 평균 적중 수와 95% CI, 점선 = 상한 {h10(E['ceiling'])}곳(30%인 69편은 해외 어디에도 진입하지 못함). "
    f"최종 − B1 {d10(E['ML_minus_B1']['diff'])} {ci10(E['ML_minus_B1']['ci'])}, 최종 − B0 {d10(E['ML_minus_B0']['diff'])} {ci10(E['ML_minus_B0']['ci'])}. Validation의 +0.32곳보다 줄었다.", h=216)}
"""

p5 = f"""{fig("figures/final/s6_case_rank_change.png", "사례 · 맨 끝줄 소년(2026-06-26 공개): 언어 이력이 목록을 작은 시장에서 아시아로 바꾸고, 이후 정보는 10위 근처의 1~2곳만 바꾼다",
    "결정일 2026-04-01 기준 방법별 추천 10곳(분홍 = 실제 진입, 해외 92곳 중 20곳 진입). B0 0/10 → B1 9/10 → 최종(I3) 10/10. 장르를 더한 I2는 일본이 빠져 9/10: 평균적으로 도움이 된 정보도 개별 작품에서는 나빠질 수 있다. "
    "설명용 사례이며 대표값이 아니다(229편 중 77편이 10/10, 백분위 83).", h=300)}
{h2(9, "최종 비즈니스 결론")}
<p><b>큰 질문 — 공개 자료만으로 먼저 검토할 해외 시장을 정할 수 있을까? 답: 대체로 그렇다.</b> 언어 이력이라는 공개 정보가 대부분을 하고, 모델은 작지만 확인된 개선을 더한다.</p>
<ul>
<li><b>RQ1</b> — 언어 이력이 대부분의 신호를 준다(B1 − B0 {cm('B1', 'B0')}곳). 장르와 유사작은 각각 약 0.1곳을 더했고, 줄거리 임베딩은 추가 개선 근거를 확인하지 못했다(EDA의 기대와 다름).</li>
<li><b>RQ2</b> — I3 + Logistic Regression이 Validation 적중 합 1위({S3['I3-LR']['hits']:,}곳, 2위 I4 + ANN {S3['I4-ANN']['hits']:,}곳). 복잡한 알고리즘의 일관된 우위는 없었다.</li>
<li><b>RQ3</b> — 2026년 새 작품에서 최종 모델은 B1보다 {d10(E['ML_minus_B1']['diff'])}곳 {ci10(E['ML_minus_B1']['ci'])}, B0보다 {d10(E['ML_minus_B0']['diff'])}곳 높았다. 229편 합계로 B1보다 {E['ML']['hits_total'] - E['B1']['hits_total']}곳을 더 맞혔다.</li>
</ul>
{box("key", "활용 제안 (별도로 검증한 운영 방식은 아님)", "① 결정일에 같은 언어 작품의 진입률로 기본 목록(B1)을 만든다 → ② 최종 모델로 10위 커트라인 근처(9~12위)의 한두 곳을 조정한다 → "
    "③ 닮은 과거 작품 목록을 현지 파트너와의 대화 자료로 쓴다(유사작의 시장별 진입률은 모델의 Feature이기도 하다) → ④ 8주 뒤 결과를 다음 분기 이력에 더한다.")}
{box("warn", "한계", "공개 Top 10만 관측해 나라별 제공 여부·더빙·홍보는 반영하지 못했다. 언어권별로는 한국어·영어 작품에서 B1보다 낫다는 근거를 확인하지 못했다(작품 수가 적은 기술적 참고). "
    "추가 예측 가치는 확인했지만 <b>경제적 타당성(비용 대비 효과)은 검증하지 않았다</b>. 과거 진입 패턴을 따르는 추천이라 새 시장 발굴 도구가 아니다. 모든 시장의 적중을 같은 무게로 세므로 <b>시장 규모는 반영하지 않았다</b>. 진입 확률에 시장 가치를 곱하는 방식은 확장 방향이며 이번에는 하지 않았다.")}
"""

build("Where_Will_It_Travel_v3_Project_Brief", "Project Brief", [("개요 · 문제 · 연구 질문", p1), ("데이터 · 설계 · 로드맵", p2), ("비교 구조 · 평가 방식", p3), ("주요 분석 결과", p4), ("사례 · 결론", p5)])
