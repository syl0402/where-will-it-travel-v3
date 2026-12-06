"""Mock presentation: slides (English) with the Korean script beside each slide, as one landscape PDF (Step 6, team reference).
Inputs: results.json (s3, selection, s5, illustrative_cases), figures/data, figures/slides/charts (s7_deck_charts.py), figures/final,
figures/posters, docs/slide_script_ko.md. No model, no holdout access.
Outputs: figures/slides/slide_*.png (1920x1080), slides/Where_Will_It_Travel_v3_Slides_with_Script_KO.pdf, slides/pages/ (page previews)."""
import html
import os
import time
import json
import re
import subprocess
from pathlib import Path

import pandas as pd

import core as c

ROOT = c.ROOT
J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
E, SEL, S3 = J["s5"]["evaluation"], J["selection"], pd.read_csv(ROOT / "figures/data/s3_cells.csv").set_index("method")
CS = J["illustrative_cases"]["cases"]
MAIN = CS["286360"]
SLD, CH, POST = ROOT / "figures/slides", ROOT / "figures/slides/charts", ROOT / "figures/posters"
OUTDIR = ROOT / "slides"
BUILD = OUTDIR / "build"
for d in (SLD, OUTDIR, BUILD, OUTDIR / "pages"):
    d.mkdir(parents=True, exist_ok=True)
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
NAME = pd.read_parquet(ROOT / "data/source/charts_tv_country.parquet")[["country_iso2", "country_name"]].drop_duplicates().set_index("country_iso2").country_name.to_dict()
NAME.update({"AE": "UAE", "HK": "Hong Kong", "TW": "Taiwan", "VN": "Vietnam", "SA": "Saudi Arabia", "KR": "South Korea"})
REGION = {"EAsia": "E & SE Asia", "SAsia": "South Asia", "MENA": "Middle East", "Europe": "Europe", "LatAm": "Latin America",
          "NorthAm": "North America", "Oceania": "Oceania", "SSA": "Africa"}
p10 = lambda x: f"{x * 10:.2f}"
uri = lambda p: Path(p).resolve().as_uri()

# ---------------- script ----------------
md = (ROOT / "docs/slide_script_ko.md").read_text(encoding="utf-8")
RAW = {m[1]: m[2].strip() for m in re.finditer(r"^## (\w+)\n(.*?)(?=^## |\Z)", md, re.M | re.S)}
SCRIPT = {k: "\n".join(l for l in v.split("\n") if not l.startswith(">")).strip() for k, v in RAW.items()}
NOTES = {k: [l[1:].strip() for l in v.split("\n") if l.startswith(">")] for k, v in RAW.items()}

TABS = ["Question", "Data", "EDA", "Features", "Models", "2026 Test", "Use"]
CSS = """
*{box-sizing:border-box} body{margin:0}
.slide{width:1920px;height:1080px;background:#F7F4EE;font-family:'Segoe UI','Malgun Gothic',sans-serif;color:#1F2420;display:flex;flex-direction:column;overflow:hidden}
.bar{height:78px;background:#1F2E28;display:flex;align-items:center;padding:0 64px;color:#fff;flex:none}
.brand{font-weight:700;letter-spacing:1.5px;font-size:22px;flex:1}
.tab{font-size:19px;padding:9px 16px;color:#AEB9B1;margin-left:4px;border-radius:4px}
.tab.on{background:#F2D58A;color:#1F2420;font-weight:700}
.head{padding:34px 72px 0 72px;flex:none}
.title{font-size:46px;font-weight:700;line-height:1.16;letter-spacing:-0.3px}
.sub{font-size:25px;color:#2E5E45;margin-top:12px;font-weight:600}
.content{flex:1;padding:26px 72px 0 72px;display:flex;gap:44px;min-height:0}
.foot{flex:none;height:50px;padding:0 72px;display:flex;align-items:center;justify-content:space-between;font-size:16px;color:#6B7068}
.col{display:flex;flex-direction:column;gap:18px;min-width:0}
.box{background:#E8EDE6;border-radius:10px;padding:20px 26px}
.box.y{background:#F6E7BD}.box.w{background:#fff;border:1.5px solid #DCD8CE}.box.r{background:#F3DEDA}
.k{font-size:19px;font-weight:700;letter-spacing:1.2px;color:#2E5E45;text-transform:uppercase;margin-bottom:6px}
.big{font-size:52px;font-weight:700;line-height:1}
.t{font-size:28px;line-height:1.38}.s{font-size:23px;line-height:1.4;color:#3F4540}.m{color:#6B7068}
img.fit{max-width:100%;max-height:100%;object-fit:contain;display:block}
.chip{display:inline-block;background:#fff;border:1.5px solid #CBD3CA;border-radius:999px;padding:6px 16px;font-size:20px;margin:0 8px 8px 0}
.note{font-size:20px;color:#6B7068;line-height:1.35}
b.g{color:#2E5E45}b.r{color:#B4443A}
table.tl{border-collapse:separate;border-spacing:6px;width:100%}
table.tl td{height:62px;border-radius:6px;font-size:19px;text-align:center}
table.tl th{font-size:19px;color:#6B7068;font-weight:600;padding-bottom:4px}
"""


SUBTITLE = "Ranking overseas markets for a new Netflix Original before release, using public data only"


def slide(n, tab, title, sub, body, foot_left="", brand_sub=""):
    tabs = "".join(f'<span class="tab{" on" if t == tab else ""}">{t}</span>' for t in TABS + (["Appendix"] if tab == "Appendix" else []))
    return f"""<div class="slide"><div class="bar"><div class="brand">WHERE WILL IT TRAVEL?{f'<div style="font-size:16px;font-weight:400;letter-spacing:0.2px;color:#C9D3CC;margin-top:3px">{brand_sub}</div>' if brand_sub else ""}</div>{tabs}</div>
<div class="head"><div class="title">{title}</div>{f'<div class="sub">{sub}</div>' if sub else ''}</div>
<div class="content">{body}</div><div class="foot"><span>{foot_left}</span><span>{n}</span></div></div>"""


def poster(tid, h, cap=""):
    return f'<div style="text-align:left"><img src="{uri(POST / f"{tid}.jpg")}" style="height:{h}px;border-radius:6px;display:block">{cap}</div>'


S = []  # (id, stage, time, [html states], script key)

# 1 -------------------------------------------------------------------------
body = f"""<div style="flex:none">{poster(286360, 720, '<div class="note" style="margin-top:8px">Poster: TMDB</div>')}</div>
<div class="col" style="flex:1;padding-top:6px">
<div class="k">Assume it is 1 April 2026 · release 26 June 2026</div>
<div class="t" style="font-size:27px">“A literature professor discovers a student’s talent and offers him writing lessons — but as he sinks into the story, their sessions spiral into chaos.”</div>
<div><span class="chip">Korean</span><span class="chip">South Korea</span><span class="chip">Mystery · Drama</span><span class="chip">Netflix original</span></div>
<div class="box" style="margin-top:14px"><div class="t"><b>1</b>&nbsp; Which 10 of 92 overseas markets should we review first?</div></div>
<div class="box"><div class="t"><b>2</b>&nbsp; Which past titles can we point to?</div></div>
<div class="box"><div class="t"><b>3</b>&nbsp; Does a machine-learning model beat a simple rule?</div></div>
<div class="note">The real outcome is revealed later in the talk.</div></div>"""
S.append(("1", "Opening · business question", "1:00",
          [slide(1, "Question", "Notes from the Last Row is not out yet.<br>Which overseas markets should we review first?", "", body, brand_sub=SUBTITLE)], "1"))

# 2 -------------------------------------------------------------------------
cells = "".join(f'<div style="width:62px;height:62px;border-radius:6px;background:{"#2E5E45" if k < 6 else "#fff"};border:2px solid #2E5E45;'
                f'color:{"#fff" if k < 6 else "#6B7068"};display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:700">{k + 1}</div>' for k in range(10))
body = f"""<div class="col" style="width:520px">
<div class="box" style="flex:1"><div class="k">Decision maker (assumed)</div><div class="t" style="font-size:25px">Overseas strategy lead at a <b>producer or distributor</b> of Netflix originals, assumed to have <b>limited access</b> to Netflix internal analytics</div></div>
<div class="box" style="flex:1"><div class="k">Decision</div><div class="t">Which <b>10 markets</b> to review first: local partners, promo material, overseas response</div></div>
<div class="box" style="flex:1"><div class="k">Data used in our model</div><div class="t" style="font-size:25px">Netflix publishes <b>global</b> viewing hours, not views by country → we use the public weekly <b>Top 10 by country</b> + TMDB title info</div></div></div>
<div class="col" style="flex:1">
<div class="box w" style="padding:28px 30px"><div class="k">Outcome</div><div class="t">Did the title enter that country’s weekly <b>Top 10 within 8 weeks</b> of release? (1 / 0)</div>
<div class="k" style="margin-top:26px">Metric: Precision@10</div><div style="display:flex;gap:10px;margin:10px 0 14px">{cells}</div>
<div class="t">6 of the 10 recommended markets entered → <b>P@10 = 0.6</b><br><span class="m">We report it as “hits out of 10”.</span></div></div>
<div class="note">Not claimed: viewers, revenue, promotion effects or causes.</div></div>
<div class="col" style="width:560px">
<div class="box y" style="flex:1"><div class="k" style="color:#7A5B12">RQ1</div><div class="t">Which title information helps predict where a title enters?</div></div>
<div class="box y" style="flex:1"><div class="k" style="color:#7A5B12">RQ2</div><div class="t">Which information × algorithm combination predicts best?</div></div>
<div class="box y" style="flex:1"><div class="k" style="color:#7A5B12">RQ3</div><div class="t">On new 2026 titles, does it beat simple rules (language history, market popularity)?</div></div></div>"""
S.append(("2", "Business problem · RQ1–RQ3", "1:20",
          [slide(2, "Question", "We turn the question into a ranked list:<br>10 markets to review first, scored by how many were hit", "Our question: can public data alone tell a producer which overseas markets to review first?", body)], "2"))

# 3 -------------------------------------------------------------------------
v = J["s3"]
cols = ["2021 H2", "2022", "2023", "2024", "2025", "2026 Jan–Sep"]
G, D, Y, H_, N = "#CFE0D2", "#2E5E45", "#F2D58A", "#DAD6CC", "#F7F4EE"
rows = [("History only", [H_, N, N, N, N, N], ["149 titles", "", "", "", "", ""]),
        ("Fold 1", [H_, G, D, N, N, N], ["", "Train", "Validation 269", "", "", ""]),
        ("Fold 2", [H_, G, G, D, N, N], ["", "Train", "Train", "Validation 246", "", ""]),
        ("Fold 3", [H_, G, G, G, D, N], ["", "Train", "Train", "Train", "Validation 284", ""]),
        ("Final model", [H_, G, G, G, G, Y], ["", "Train", "Train", "Train", "Train", "<b>Test 229</b> · opened once"])]
tr = "".join(f'<tr><td style="text-align:left;font-weight:700;font-size:20px;width:170px">{r}</td>'
             + "".join(f'<td style="background:{cc};color:{"#fff" if cc == D else "#1F2420"};font-weight:{600 if cc == D else 400}">{t}</td>' for cc, t in zip(cl, tx)) + "</tr>"
             for r, cl, tx in rows)
body = f"""<div class="col" style="flex:1"><table class="tl"><tr><th></th>{''.join(f'<th>{x}</th>' for x in cols)}</tr>{tr}</table>
<div style="display:flex;gap:18px;margin-top:8px">
<div class="box" style="flex:1"><div class="k">Validation 2023–25 · 799 titles</div><div class="t" style="font-size:24px">Choose hyperparameters and the final model</div></div>
<div class="box y" style="flex:1"><div class="k" style="color:#7A5B12">Test 2026 · 229 titles</div><div class="t" style="font-size:24px">Judge the frozen model once against the rules</div></div>
<div class="box w" style="flex:1.2"><div class="k">Leakage rule</div><div class="t" style="font-size:24px">Every feature uses only titles whose 8-week window <b>closed before the decision date</b> (first day of the release quarter)</div></div></div>
<div style="display:flex;gap:14px">
<div class="box w" style="flex:1;padding:14px 20px"><div class="k" style="font-size:17px">Netflix Top 10 by country</div><div class="s" style="font-size:20px">Weekly TV charts, 93 countries, Jul 2021–Nov 2026 → <b>outcome</b> (entered within 8 weeks) and market <b>history</b></div></div>
<div class="box w" style="flex:1;padding:14px 20px"><div class="k" style="font-size:17px">TMDB</div><div class="s" style="font-size:20px">Title list (Netflix-only TV season 1), <b>language, origin, genre, synopsis</b> → features; posters for display</div></div>
<div class="box w" style="flex:1;padding:14px 20px"><div class="k" style="font-size:17px">Netflix Engagement Report</div><div class="s" style="font-size:20px"><b>Release date</b>; global availability only for a sensitivity check. Viewing hours never used as inputs</div></div></div>
<div class="note">Sample: Netflix-only TV first seasons with a genre, released 2022–25 (2021 H2 = history only); titles never charted kept as 0s. 1,118 titles × 92 overseas markets (producing country excluded) = 102,827 title × market rows; the independent unit is the title. Final model retrained on 1,083 titles closed by 1 Jan 2026.</div></div>"""
S.append(("3", "Data · sources, sample, time-ordered validation", "1:25",
          [slide(3, "Data", "Only what was known on the decision date:<br>train on the past, validate forward, test once on 2026", "", body)], "3"))

# 4 -------------------------------------------------------------------------
body = f"""<div style="flex:1.75;min-width:0"><img class="fit" src="{uri(CH / 'eda_language_region.png')}"></div>
<div class="col" style="flex:1;padding-top:30px">
<div class="box"><div class="k">Korean titles</div><div class="t"><b class="g">62%</b> in E & SE Asia vs <b>13%</b> in Europe</div></div>
<div class="box"><div class="k">Spanish titles</div><div class="t"><b class="g">47%</b> in Latin America</div></div>
<div class="box"><div class="k">Hindi titles</div><div class="t"><b class="g">80%</b> in South Asia</div></div>
<div class="note">Share of title × market pairs that entered the Top 10 within 8 weeks. Development titles 2022–25; a description after the fact, not a prediction.</div></div>"""
S.append(("4", "EDA · RQ1 clue 1 (language)", "1:10",
          [slide(4, "EDA", "Clue 1: language tells us where a title travels", "The same region can be hot for one language and cold for another", body)], "4"))

# 5 -------------------------------------------------------------------------
body = f"""<div style="flex:1.1;min-width:0"><img class="fit" src="{uri(CH / 'eda_genre_reach.png')}"></div>
<div class="col" style="flex:1">
<div class="box"><div class="k">Market order is shared by language, not genre</div>
<div style="display:flex;gap:30px;margin-top:8px"><div><div class="big">0.67</div><div class="s">same language,<br>different genre</div></div>
<div><div class="big m">0.07</div><div class="s">same genre,<br>different language</div></div></div><div class="note" style="margin-top:8px">median correlation of market order</div></div>
<div class="box"><div class="k">Similar past titles tell how far</div><div class="t">Reach of the 15 most similar titles vs the title’s own reach: <b>0.51</b><br><span class="s">(all same-language titles: 0.14; synopsis lifted similarity from 0.46 to 0.51)</span></div></div>
<div class="box y"><div class="k" style="color:#7A5B12">Expectation after EDA</div><div class="t">Language builds the list; genre and similar titles refine it; synopsis may add a little</div></div></div>"""
S.append(("5", "EDA · RQ1 clue 2 (genre, similar titles)", "1:10",
          [slide(5, "EDA", "Clue 2: genre and similar titles tell us how far a title travels, not where", "", body)], "5"))

# 6 -------------------------------------------------------------------------
sims = MAIN["similar"]["nnLG"]
cards = "".join(f'<div style="flex:1;min-width:0">{poster(s["tmdb_id"], 470)}<div class="t" style="font-size:22px;margin-top:10px;font-weight:700">{html.escape(s["name"])}</div>'
                f'<div class="s">{s["release"][:4]} · {s["genres"].replace("|", ", ")}</div><div class="big" style="font-size:40px;margin-top:6px;color:#2E5E45">{s["overseas_entries"]}<span class="s"> markets</span></div></div>'
                for s in sims)
lo, hi = min(s["overseas_entries"] for s in sims), max(s["overseas_entries"] for s in sims)
body = f"""<div class="col" style="flex:1"><div style="display:flex;gap:28px">{cards}</div>
<div class="note">Most similar by language/origin + genre among titles whose 8-week window closed before 1 April 2026 (the similar-title set used in I3). Talking points for partners, not a forecast.</div></div>"""
S.append(("6", "EDA · the main case’s comparables", "0:50",
          [slide(6, "EDA", f"Before release, Notes from the Last Row looks like Korean mystery dramas<br>that entered {lo}–{hi} overseas markets", "", body)], "6"))

# 7 -------------------------------------------------------------------------
sets = [("B0", "Market popularity", "rule", "1"), ("B1", "Language history", "rule", "1"),
        ("I1", "+ language, country & region history", "ML", "6"), ("I2", "I1 + genre history", "ML", "8"),
        ("I3", "I2 + similar titles (language, origin, genre)", "ML", "10"), ("I4", "I2 + similar titles (+ synopsis)", "ML", "10")]
st = "".join(f'<tr style="background:{"#E8EDE6" if k > 1 else "#EFECE4"}"><td style="padding:10px 14px;font-weight:700;font-size:23px;width:62px;{"border-left:6px solid #C9A23A" if a in ("I3", "I4") else ""}">{a}</td>'
             f'<td style="padding:10px 6px;font-size:20px">{b}</td><td style="font-size:17px;color:#6B7068">{t_}</td><td style="font-size:19px;text-align:right;padding-right:14px">{n}</td></tr>'
             for k, (a, b, t_, n) in enumerate(sets))
FX = pd.read_csv(ROOT / "figures/data/s7_case_features.csv", index_col=0)   # s7_case_features.py: stored inputs of the main case, final model score
fx_rows = [m for m in ["SG", "JP", "BD", "QA", "MT"]]
th = "".join(f'<th style="font-size:16px;color:#6B7068;font-weight:600;padding:4px 6px;text-align:{al}">{h}</th>' for h, al in
             [("Market", "left"), ("Market<br>popularity", "right"), ("Language<br>history", "right"), ("Genre<br>history", "right"), ("Similar<br>titles", "right"), ("Model<br>score", "right"), ("Rank<br>B1 → final", "right")])
tdr = lambda v, b=False: f'<td style="font-size:20px;text-align:right;padding:6px;{"font-weight:700" if b else ""}">{v}</td>'
tb = "".join(f'<tr style="border-top:1px solid #DCD8CE"><td style="font-size:20px;font-weight:600;padding:6px">{NAME.get(m, m)}</td>' + tdr(f"{FX.loc[m, 'market_pop']:.2f}") + tdr(f"{FX.loc[m, 'lang_hist']:.2f}")
             + tdr(f"{FX.loc[m, 'genre_hist']:.2f}") + tdr(f"{FX.loc[m, 'nnLG_rate']:.2f}") + tdr(f"{FX.loc[m, 'score']:.2f}")
             + tdr(f"{FX.loc[m, 'rank_B1']} → {FX.loc[m, 'rank_final']}", FX.loc[m, 'rank_final'] <= 10) + "</tr>" for m in fx_rows)
fl = lambda s: f'<div class="box w" style="padding:10px 14px;font-size:19px;text-align:center;flex:1">{s}</div>'
ar = '<span style="color:#2E5E45;font-size:28px">→</span>'
body = f"""<div class="col" style="flex:1.3;gap:14px">
<div class="box w" style="padding:16px 22px"><div class="k">Notes from the Last Row × market · inputs on 1 April 2026</div>
<table style="border-collapse:collapse;width:100%"><tr>{th}</tr>{tb}</table>
<div class="note" style="margin-top:8px;font-size:18px">Market-level: entry rate of past titles in that market, × the average rate (1 = average). They differ by market, so they set the order.
Title-level (same on all 92 rows): language reach {FX['lang_reach'].iloc[0]:.2f}, genre reach {FX['genre_reach'].iloc[0]:.2f}, similar-title reach {FX['nnLG_reach'].iloc[0]:.2f} — they move the title's overall level, not its market order.</div></div>
<div style="display:flex;gap:8px;align-items:center">{fl("Title × market<br>92 rows")}{ar}{fl("Binary classifier<br>entered? 1 / 0")}{ar}{fl("Score<br>per market")}{ar}{fl("Rank 92 markets")}{ar}{fl("<b>Top 10</b><br>to review")}</div></div>
<div class="col" style="flex:1;gap:12px"><div class="k">Information sets compared</div><table style="border-collapse:separate;border-spacing:0 6px;width:100%">
<tr><td></td><td></td><td></td><td style="font-size:15px;color:#6B7068;text-align:right;padding-right:14px">features</td></tr>{st}</table>
<div class="box y" style="padding:14px 20px"><div class="s" style="font-size:20px"><b>I3 and I4 are parallel branches from I2</b>, not stacked: same 10-feature size, different way to find similar titles.</div></div>
<div class="box" style="padding:14px 20px"><div class="k" style="font-size:17px">How similar-title features are built</div><div class="s" style="font-size:20px">Find the <b>15 most similar past titles</b> closed before the decision date (I3: language, origin, genre · I4: + synopsis embedding) → share of them that entered each market</div></div></div>"""
S.append(("7", "Feature engineering · B0, B1, I1–I4", "1:40",
          [slide(7, "Features", "Each clue becomes a number per market; the model turns 92 rows<br>into a score, a ranking and a top 10", "", body)], "7"))

# 8 -------------------------------------------------------------------------
rng = S3.loc[[f"{i}-{a}" for i in "I1 I2 I3 I4".split() for a in "LR RF XGB ANN".split()], "p10"] * 10
body = f"""<div style="flex:1.25;min-width:0"><img class="fit" src="{uri(CH / 's3_grid.png')}"></div>
<div class="col" style="flex:1;padding-top:10px">
<div class="k">Hits out of 10 · validation 2023–25 · 799 titles</div>
<div style="display:flex;gap:16px"><div class="box" style="flex:1"><div class="s">B0 market popularity</div><div class="big m">{p10(S3.p10['B0'])}</div></div>
<div class="box" style="flex:1"><div class="s">B1 language history</div><div class="big">{p10(S3.p10['B1'])}</div></div></div>
<div class="box"><div class="s">16 ML combinations</div><div class="big" style="color:#2E5E45">{rng.min():.2f} – {rng.max():.2f}</div></div>
<div class="t" style="font-size:23px">Every combination beats market popularity by about 1.5 hits, but sits within <b>0.3</b> of language history.</div>
<div class="note">68 hyperparameter settings × 3 rolling folds. Outlined cell: highest pooled validation hits.</div></div>"""
S.append(("8", "Models · RQ2 information × algorithm", "1:10",
          [slide(8, "Models", f"All 16 combinations beat market popularity;<br>the spread among them is only {rng.max() - rng.min():.2f} hits out of 10", "", body)], "8"))

# 9 -------------------------------------------------------------------------
body = f"""<div class="col" style="flex:1"><img class="fit" src="{uri(CH / 's3_info_gain.png')}">
<div style="display:flex;gap:18px"><div class="box y" style="flex:1"><div class="t" style="font-size:22px"><b>EDA expected</b> synopsis to help (reach signal 0.46 → 0.51) · <b>validation found</b> no confirmed ranking gain</div></div>
<div class="box w" style="flex:1"><div class="t" style="font-size:22px">Gains of adding an information <b>set</b> with Logistic Regression — not the importance of single variables</div></div></div></div>"""
S.append(("9", "Models · RQ1 which information helped", "1:15",
          [slide(9, "Models", "Language history does the heavy lifting;<br>genre and similar titles add ~0.1 hit each, synopsis no confirmed gain", "", body)], "9"))

# 10 ------------------------------------------------------------------------
body = f"""<div style="flex:1.6;min-width:0"><img class="fit" src="{uri(CH / 's3_alg_vs_lr.png')}"></div>
<div class="col" style="flex:1;padding-top:20px">
<div class="box y"><div class="k" style="color:#7A5B12">EDA hypothesis</div><div class="t">Reach × market interactions might favour trees or ANN</div></div>
<div class="box"><div class="k">Validation result</div><div class="t">XGBoost and ANN within <b>±0.06</b> of LR<br>Random Forest <b class="r">0.11–0.15 lower</b> in all four sets</div></div>
<div class="note">Not supported in this data. A tie in point estimates is not proof of equality.</div></div>"""
S.append(("10", "Models · RQ2 algorithms", "1:10",
          [slide(10, "Models", "More complex algorithms showed no consistent advantage<br>over Logistic Regression", "", body)], "10"))

# 11 ------------------------------------------------------------------------
sel = SEL
cellnames = {"LR": "Logistic Regression", "RF": "Random Forest", "XGB": "XGBoost", "ANN": "ANN"}
top5 = S3.drop(["B0", "B1"]).sort_values("hits", ascending=False).head(5)
TOPBARS = "".join(f'<div style="display:flex;align-items:center;gap:16px;margin-top:8px"><div style="width:330px;font-size:22px;font-weight:{700 if k == 0 else 400}">{m.split("-")[0]} + {cellnames[m.split("-")[1]]}</div>'
                  f'<div style="flex:1;background:#EFECE4;height:30px;border-radius:4px"><div style="width:{(h - 4400) / (4560 - 4400) * 100:.1f}%;height:30px;border-radius:4px;background:{"#2E5E45" if k == 0 else "#B9BDB5"}"></div></div>'
                  f'<div style="width:90px;font-size:22px;text-align:right;font-weight:{700 if k == 0 else 400}">{h:,}</div></div>' for k, (m, h) in enumerate(top5.hits.items()))
TOPBARS += '<div class="note" style="margin-top:8px">Bars start at 4,400 to make the gaps visible.</div>'
step = lambda k, t, b, col="#E8EDE6": f'<div class="box" style="flex:1;background:{col}"><div class="k">{k}</div><div class="t">{t}</div><div class="s" style="margin-top:8px">{b}</div></div>'
arrow = '<div style="font-size:44px;color:#2E5E45;align-self:center">→</div>'
body = f"""<div class="col" style="flex:1"><div style="display:flex;gap:16px">
{step("1 · Pre-set rule", "Highest pooled validation hits among 16 cells", "Exact ties only: AUC → NDCG → simpler")}{arrow}
{step("2 · Winner", "<b>I3 + Logistic Regression</b><br>C = 0.1", "4,530 of 7,990 hits · runner-up I4-ANN 4,529")}{arrow}
{step("3 · Retrain & freeze", "1,083 titles closed by 1 Jan 2026", "Model file hashed and committed")}{arrow}
{step("4 · Open 2026 once", "229 titles", "No re-selection after the test", "#F6E7BD")}</div>
<div style="display:flex;gap:18px;margin-top:10px">
<div class="box w" style="flex:1"><div class="t">A <b>1-hit</b> gap does not show I3-LR is better than I4-ANN. The rule decides, so we did not change it after seeing results.</div></div>
<div class="box w" style="flex:1"><div class="t"><b>Validation</b> picks the model (optimistic). <b>Test</b> judges it once against B1 and B0.</div></div></div>
<div class="box" style="background:#fff;border:1.5px solid #DCD8CE"><div class="k">How close the top was · pooled validation hits (of 7,990)</div>{TOPBARS}</div></div>"""
S.append(("11", "Models · selection and freeze", "0:50",
          [slide(11, "Models", "A pre-set rule picked I3 + Logistic Regression,<br>and we froze it before opening 2026", "", body)], "11"))

# 12 (two states) -------------------------------------------------------------
meths = [("B0", "B0", "Market popularity"), ("B1", "B1", "Language history"), ("I1", "I1", "+ country & region"), ("I2", "I2", "+ genre"),
         ("I3", "I3 · final", "+ similar titles")]
X0, W, GAP, Y0, RH = 0, 244, 86, 90, 58
top = {m: [r["market"] for r in MAIN["top10"][m]] for m, *_ in meths}
hit = set(MAIN["entered_markets"])


def grid(reveal):
    out = []
    for k, (m, lab, sub) in enumerate(meths):
        x = X0 + k * (W + GAP)
        out.append(f'<div style="position:absolute;left:{x}px;top:0;width:{W}px"><div style="font-size:24px;font-weight:700">{lab}</div><div class="s" style="font-size:18px">{sub}{" · all 10 new" if k == 1 else ""}</div></div>')
        prev = set(top[meths[k - 1][0]]) if k else set()
        for r, mk in enumerate(top[m]):
            y = Y0 + r * RH
            h = mk in hit
            bg = ("#2E5E45" if h else "#fff") if reveal else "#E8EDE6"
            fg = ("#fff" if h else "#8A8F87") if reveal else "#1F2420"
            new = k > 1 and mk not in prev
            bd = "3px solid #D9A520" if new else ("1.5px solid #DCD8CE" if reveal and not h else "1.5px solid transparent")
            out.append(f'<div style="position:absolute;left:{x}px;top:{y}px;width:{W}px;height:{RH - 10}px;background:{bg};color:{fg};border:{bd};border-radius:6px;'
                       f'display:flex;align-items:center;padding-left:12px;font-size:21px;font-weight:{700 if new else 400}"><span style="width:34px;opacity:.6;font-size:17px">{r + 1}</span>{NAME.get(mk, mk)}</div>')
    lines = []
    for k in range(1, len(meths)):
        a, b = top[meths[k - 1][0]], top[meths[k][0]]
        for mk in a:
            if mk in b:
                y1, y2 = Y0 + a.index(mk) * RH + (RH - 10) / 2, Y0 + b.index(mk) * RH + (RH - 10) / 2
                x1 = X0 + (k - 1) * (W + GAP) + W
                lines.append(f'<line x1="{x1 + 4}" y1="{y1}" x2="{x1 + GAP - 4}" y2="{y2}" stroke="#8FB39B" stroke-width="2.2"/>')
    svg = f'<svg style="position:absolute;left:0;top:0" width="1800" height="700">{"".join(lines)}</svg>'
    if reveal:
        foot = "".join(f'<div style="position:absolute;left:{X0 + k * (W + GAP)}px;top:{Y0 + 10 * RH + 4}px;width:{W}px;font-size:30px;font-weight:700;color:{"#2E5E45" if MAIN["hits"][m] >= 9 else "#B4443A"}">{MAIN["hits"][m]} / 10</div>' for k, (m, *_) in enumerate(meths))
    else:
        foot = f'<div style="position:absolute;left:0;top:{Y0 + 10 * RH + 8}px;font-size:19px;color:#6B7068">Gold outline = new versus the list to its left · lines = same market, new rank · I4 (+ synopsis) not shown</div>'
    side = (f'<div style="position:absolute;left:{X0 + 5 * (W + GAP) - 30}px;top:90px;width:206px" class="col">'
            + (f'<div class="box" style="padding:16px"><div class="s">entered</div><div class="big">{MAIN["entries"]}</div><div class="s">of 92 overseas markets</div></div>'
               f'<div class="box" style="padding:16px"><div class="s">I4 + synopsis</div><div class="big" style="font-size:40px">{MAIN["hits"]["I4"]} / 10</div></div>'
               f'<div class="note">Dark = entered the Top 10 within 8 weeks</div>' if reveal else
               '<div class="box y" style="padding:16px"><div class="t" style="font-size:22px">Lists as of 1 April 2026. Outcome hidden.</div></div>') + "</div>")
    return f'<div style="position:relative;flex:1">{svg}{"".join(out)}{foot}{side}</div>'


ill = "Illustrative case — not typical (77 of 229 titles hit 10/10)"
S.append(("12", "2026 Test · main case before → after reveal", "1:40",
          [slide("12a", "2026 Test", "Adding information moves the list from small markets to Asia,<br>then swaps only the markets at the edge", "Notes from the Last Row: top 10 by method (before the reveal)", grid(False)),
           slide("12b", "2026 Test", f"Revealed: the final model hit 10 of 10, language history {MAIN['hits']['B1']}, market popularity {MAIN['hits']['B0']}",
                 "Genre alone dropped one hit (9/10): helpful on average, not for every title", grid(True), ill)], "12"))

# 13 ------------------------------------------------------------------------
body = f"""<div class="col" style="flex:1"><img class="fit" src="{uri(CH / 's5_test.png')}">
<div style="display:flex;gap:18px">
<div class="box" style="flex:1"><div class="t" style="font-size:22px"><b>+{E['ML_minus_B1']['diff'] * 10:.2f}</b> of 10 = <b>{E['ML']['hits_total'] - E['B1']['hits_total']}</b> more correct markets over 229 titles (about one per 6–7 titles)</div></div>
<div class="box" style="flex:1"><div class="t" style="font-size:22px">vs market popularity: <b>+{E['ML_minus_B0']['diff'] * 10:.2f}</b> [{E['ML_minus_B0']['ci'][0] * 10:.2f}, {E['ML_minus_B0']['ci'][1] * 10:.2f}]</div></div>
<div class="box w" style="flex:1"><div class="t" style="font-size:22px">{int(round(E['no_entry_share'] * E['titles']))} titles ({E['no_entry_share'] * 100:.0f}%) entered no overseas market → ceiling {p10(E['ceiling'])}</div></div></div></div>"""
S.append(("13", "2026 Test · RQ3 main comparison", "1:20",
          [slide(13, "2026 Test", "On 229 new 2026 titles, the final model beat language history<br>by a small but confirmed margin", "", body)], "13"))

# 14 ------------------------------------------------------------------------
body = f"""<div class="col" style="flex:1"><img class="fit" src="{uri(CH / 'cases_hits.png')}">
<div style="display:flex;gap:22px;align-items:flex-start">
<div style="flex:1.05"><img class="fit" src="{uri(CH / 'cases_position.png')}" style="max-height:300px"></div>
<div class="col" style="flex:1"><div class="box w"><div class="t" style="font-size:21px">Top: hollow = rules (no training), large dot = final model, dashed = ceiling. The Final Problem’s jump at I1 reflects the whole country/region set, not one variable.<br>Left: all 229 titles; coloured bars hold the four cases.</div></div>
<div class="note">Cases explain how the lists change; the evidence is the 229-title comparison on the previous slide.</div></div></div></div>"""
S.append(("14", "2026 Test · cases, including a loss", "1:10",
          [slide(14, "2026 Test", "Title by title, the model can win or lose:<br>Made with Love fell from 6 hits (language history) to 3", "", body)], "14"))

# 15 ------------------------------------------------------------------------
wf = [("1", "Build the base list", "Rank markets by same-language history (B1)", "+1.5 hits vs popularity"),
      ("2", "Let the model re-rank", "Final model adjusts the edge of the list", f"+{E['ML_minus_B1']['diff'] * 10:.2f} hits on average (2026 test)"),
      ("3", "Bring comparables", "The similar-title list as talking points with partners", "in the model: their entry shares are I3 features"),
      ("4", "Record the outcome", "After 8 weeks, add results to next quarter’s history", "keeps history current")]
wfh = "".join(f'<div class="box" style="flex:1"><div class="big" style="font-size:48px;color:#2E5E45">{a}</div><div class="t" style="font-weight:700;margin-top:6px;font-size:30px">{b}</div>'
              f'<div class="s" style="font-size:25px;margin-top:6px">{cc}</div><div class="note" style="margin-top:12px;font-size:23px">{d}</div></div>' for a, b, cc, d in wf)
body = f"""<div class="col" style="flex:1"><div style="display:flex;gap:16px">{wfh}</div>
<div class="box y"><div class="k" style="color:#7A5B12">Example · Notes from the Last Row</div><div class="t" style="font-size:27px">Language-history list: 9 of 10 → the model dropped Qatar and UAE, added Bangladesh and Japan → 10 of 10 (one illustrative title)</div></div>
<div style="display:flex;gap:18px">
<div class="box w" style="flex:1"><div class="k">What it is</div><div class="t" style="font-size:27px">A review order for overseas discussions — where to look first, not whether a title will succeed abroad</div>
<div class="k" style="margin-top:22px">What the model adds over the rule</div><div class="t" style="font-size:27px">{E['ML']['hits_total'] - E['B1']['hits_total']} more correct markets across 229 titles in 2026: predictive value confirmed, <b>economic value not tested</b></div></div>
<div class="box r" style="flex:1.3"><div class="k" style="color:#B4443A">Limits</div><div class="t" style="line-height:1.6;font-size:27px">· Public Top 10 only: availability and promotion unobserved<br>· Korean and English titles: no confirmed gain over B1 in 2026<br>· 30% of 2026 titles entered no overseas market<br>· This 4-step workflow is a proposal, not separately tested</div></div></div></div>"""
S.append(("15", "Business use · limits", "1:10",
          [slide(15, "Use", "Suggested use as a review order: start from language history,<br>let the model fine-tune the edge, check with similar titles", "", body)], "15"))

# 16 ------------------------------------------------------------------------
lst = "".join(f'<div style="display:flex;gap:12px;align-items:center;padding:7px 0;border-bottom:1px solid #DCD8CE"><span style="width:34px;font-size:20px;color:#6B7068">{r["rank"]}</span>'
              f'<span style="font-size:24px;font-weight:600;flex:1">{NAME.get(r["market"], r["market"])}</span><span class="s" style="font-size:17px">{REGION[r["region"]]}</span></div>' for r in MAIN["top10"]["I3"])
ans = [("RQ1", "Language history carries most of the signal; genre and similar titles add a little; synopsis no confirmed gain"),
       ("RQ2", "I3 + Logistic Regression; more complex algorithms showed no consistent advantage"),
       ("RQ3", f"2026: +{E['ML_minus_B1']['diff'] * 10:.2f} of 10 over language history (95% CI {E['ML_minus_B1']['ci'][0] * 10:.2f} to {E['ML_minus_B1']['ci'][1] * 10:.2f}), +{E['ML_minus_B0']['diff'] * 10:.2f} over popularity")]
ah = "".join(f'<div class="box y"><div class="k" style="color:#7A5B12">{a}</div><div class="t" style="font-size:23px">{b}</div></div>' for a, b in ans)
body = f"""<div style="flex:none">{poster(286360, 330)}</div><div class="col" style="width:470px"><div class="k">Review first · as of 1 April 2026</div>{lst}</div>
<div class="col" style="flex:1">{ah}<div class="box" style="background:#1F2E28;color:#fff"><div class="t" style="font-size:24px">Can public data alone tell? <b>Largely, yes</b>: start from the simple rule and let the model fine-tune it. Added predictive value is confirmed; economic value was not tested.</div></div></div>"""
S.append(("16", "Conclusion · back to the question", "1:05",
          [slide(16, "Use", "Back to the question: review these 10 markets first —<br>language history does most of the work, the model adds a small, confirmed edge", "", body)], "16"))

# ---------------- appendix ----------------
yr = lambda m: " · ".join(f"{y} {S3.loc[m, f'p10_{y}'] * 10:.2f}" for y in (2023, 2024, 2025))
tbl = "".join(f'<tr><td style="padding:26px 22px;font-weight:700;font-size:32px">{l}</td>' + "".join(f'<td style="font-size:32px;text-align:center">{S3.loc[m, f"p10_{y}"] * 10:.2f}</td>' for y in (2023, 2024, 2025))
              + f'<td style="font-size:32px;text-align:center">{S3.loc[m, "p10"] * 10:.2f}</td></tr>'
              for m, l in [("B0", "B0 market popularity"), ("B1", "B1 language history"), ("I3-LR", "Final: I3 + LR")])
body = f"""<div class="col" style="flex:1"><table style="border-collapse:collapse;width:100%;background:#fff;border-radius:10px">
<tr style="background:#E8EDE6"><th style="text-align:left;padding:26px 22px;font-size:24px">Hits out of 10 (validation)</th><th style="font-size:24px">2023 (269)</th><th style="font-size:24px">2024 (246)</th><th style="font-size:24px">2025 (284)</th><th style="font-size:24px">Pooled (799)</th></tr>{tbl}</table>
<div style="display:flex;gap:18px"><div class="box" style="flex:1"><div class="t">Share of the ceiling reached: final 83–86%, B1 77–82%, B0 54–60% by year</div></div>
<div class="box w" style="flex:1"><div class="t">Train − Validation P@10 negative in every cell (−0.08 to −0.14): early training years had a lower ceiling. Not used as proof of no overfitting.</div></div></div></div>"""
APP = [("A1", "Validation by year", body)]
APP.append(("A2", "All fixed validation comparisons (exploratory, no multiplicity correction)",
            f'<div style="flex:1;min-width:0"><img class="fit" src="{uri(ROOT / "figures/analysis/s3_comparisons.png")}" style="margin:auto"></div>'))
LG = J["s5"]["language_groups"]
AV = J["s5"]["availability_sensitivity"]
lgr = "".join(f'<tr><td style="padding:24px 22px;font-size:28px;font-weight:700">{n}</td><td style="text-align:center;font-size:28px">{LG[k]["titles"]}</td>'
              f'<td style="text-align:center;font-size:28px">{LG[k]["ML"]["p10"] * 10:.2f}</td><td style="text-align:center;font-size:28px">{LG[k]["B1"]["p10"] * 10:.2f}</td>'
              f'<td style="text-align:center;font-size:28px">{LG[k]["ML_minus_B1"]["diff"] * 10:+.2f} [{LG[k]["ML_minus_B1"]["ci"][0] * 10:+.2f}, {LG[k]["ML_minus_B1"]["ci"][1] * 10:+.2f}]</td></tr>'
              for k, n in [("en", "English"), ("ko", "Korean"), ("es", "Spanish")] if k in LG)
body = f"""<div class="col" style="flex:1"><table style="border-collapse:collapse;width:100%;background:#fff">
<tr style="background:#E8EDE6"><th style="text-align:left;padding:24px 22px;font-size:23px">2026 by language</th><th style="font-size:23px">titles</th><th style="font-size:23px">final</th><th style="font-size:23px">B1</th><th style="font-size:23px">final − B1 (95% CI)</th></tr>{lgr}</table>
<div class="box"><div class="t" style="font-size:28px">Availability check (Q1–Q2 titles with known availability, {AV['with_no']['titles']} titles, {AV['no_titles']} not offered somewhere): final − B1 = {AV['with_no']['ML_minus_B1']['diff'] * 10:+.2f} with them, {AV['without_no']['ML_minus_B1']['diff'] * 10:+.2f} without; both intervals include 0 in this small sample.</div></div>
<div class="note">Descriptive reference; language groups were not a pre-registered test.</div></div>"""
APP.append(("A3", "2026 by language group and availability sensitivity", body))
APP.append(("A4", "Notes from the Last Row: rank moves near the cut-off", f'<div style="flex:1;min-width:0"><img class="fit" src="{uri(ROOT / "figures/final/s6_case_rank_moves.png")}" style="margin:auto"></div>'))
APP.append(("A5", "The Final Problem: the list moves from Latin America to Europe", f'<div style="flex:1;min-width:0"><img class="fit" src="{uri(ROOT / "figures/final/s6_support_final_problem_rank_change.png")}" style="margin:auto"></div>'))
CARD_NOTE = {"main": "Its gain over B1 (+1) is larger than the 2026 average (+0.15).",
             "support": "Differences between B1 and the I1–I4 lists reflect all added variables together, not one variable.",
             "counterexample": "The final model hit fewer markets than the language-history rule (B1): average gains do not hold for every title."}


def case_card(cs):
    hits = "".join(f'<div style="flex:1;text-align:center;padding:16px 0;background:{"#2E5E45" if m == "I3" else "#fff"};color:{"#fff" if m == "I3" else "#1F2420"};border-radius:8px">'
                   f'<div style="font-size:24px">{m}{" final" if m == "I3" else ""}</div><div style="font-size:52px;font-weight:700">{cs["hits"][m]}</div></div>' for m in ("B0", "B1", "I1", "I2", "I3", "I4"))
    top = "".join(f'<div style="width:calc((100% - 40px) / 5);padding:16px 2px;text-align:center;border-radius:6px;font-size:21px;white-space:nowrap;background:{"#D6E4DA" if r["hit"] else "#fff"};border:1px solid #DCD8CE;font-weight:{700 if r["hit"] else 400}">{r["rank"]}. {NAME.get(r["market"], r["market"])}</div>' for r in cs["top10"]["I3"])
    sim = "".join(f'<div style="font-size:26px;padding:8px 0">{html.escape(s["name"])} ({s["release"][:4]}) — {s["overseas_entries"]} market{"" if s["overseas_entries"] == 1 else "s"}</div>' for s in cs["similar"]["nnLG"][:3])
    return f"""<div style="flex:none">{poster(cs["tmdb_id"], 640)}</div><div class="col" style="flex:1;gap:24px">
<div class="t" style="font-size:30px">{html.escape(cs["original_name"])} · {cs["lang"]} / {cs["origin"]} · {cs["genres"].replace("|", ", ")} · released {cs["release"]} · decision date {cs["decision_date"]}</div>
<div class="t" style="font-size:30px">Entered <b>{cs["entries"]}</b> of {cs["overseas_markets"]} overseas markets within 8 weeks (ceiling {cs["ceiling"]}/10) · final model percentile {cs["final_percentile"] * 100:.0f} of 229</div>
<div class="k">Hits in the top 10</div><div style="display:flex;gap:10px">{hits}</div>
<div style="display:flex;gap:24px"><div style="flex:2.2"><div class="k">Final model's top 10 (shaded = entered)</div><div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:12px">{top}</div></div>
<div style="flex:1"><div class="k">Similar past titles (language/origin + genre)</div>{sim}</div></div>
<div class="note" style="font-size:23px">{CARD_NOTE[cs["role"]]} A review order for market discussions, not a demand forecast.</div></div>"""


for k, (tid, t_) in enumerate([("286360", "Case card: Notes from the Last Row (main case)"), ("290720", "Case card: The Final Problem (supporting case)"),
                               ("313995", "Case card: Single’s Inferno Reunion (supporting case)"), ("315595", "Case card: Made with Love (counterexample)")], start=6):
    APP.append((f"A{k}", t_, case_card(CS[tid])))
body = """<div class="col" style="flex:1"><div style="display:flex;gap:18px">
<div class="box" style="flex:1"><div class="k">Future-invariance check</div><div class="t" style="font-size:28px">Randomising every not-yet-closed outcome left all features unchanged</div></div>
<div class="box" style="flex:1"><div class="k">Shuffled-outcome check</div><div class="t" style="font-size:28px">With shuffled outcomes no algorithm beat market popularity (0.370–0.379 vs 0.380)</div></div>
<div class="box" style="flex:1"><div class="k">Sealed test</div><div class="t" style="font-size:28px">2026 outcomes opened once, after the model was frozen, hashed and committed</div></div></div>
<div class="box w"><div class="k">Disclosure</div><div class="t" style="font-size:28px">Cases illustrate the method; they are not evidence. Feature design was informed by EDA on all development years, so validation can be slightly optimistic — the test decides.</div></div></div>"""
APP.append(("A10", "Leakage checks and disclosures", body))
for k, t_, b_ in APP:
    S.append((k, "Appendix · Q&A", "", [slide(k, "Appendix", t_, "", b_)], k))

# ---------------- render slides ----------------
def render(html_, png):
    f = BUILD / (png.stem + ".html")
    f.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{html_}</body></html>', encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--window-size=1920,1080",
                    "--allow-file-access-from-files", f"--screenshot={png}", f.as_uri()], check=True, capture_output=True, timeout=120)


pngs = {}
for sid, stage, t, states, key in S:
    pngs[sid] = []
    for k, h in enumerate(states):
        name = f"slide_{sid.zfill(2) if sid.isdigit() else sid}{'ab'[k] if len(states) > 1 else ''}.png"
        render(h, SLD / name)
        pngs[sid].append(SLD / name)

# ---------------- script pages ----------------
spoken = lambda s: len(re.sub(r"[\s().,·'\"?!\[\]]", "", s.replace("(넘김)", "")))
RATE = 300  # spoken syllables per minute incl. pauses for pointing at charts (typical Korean presentation pace)
sec = lambda t: int(t.split(":")[0]) * 60 + int(t.split(":")[1]) if t else 0
main = [x for x in S if x[0].isdigit()]
tot_alloc = sum(sec(t) for _, _, t, *_ in main)
tot_est = sum(spoken(SCRIPT[k]) / RATE * 60 for *_, k in main)
fmt = lambda s: f"{int(s // 60)}:{int(round(s % 60)):02d}"

PCSS = """@page{size:297mm 210mm;margin:0} *{box-sizing:border-box} body{margin:0;font-family:'Malgun Gothic','Segoe UI',sans-serif;color:#22261F}
.pg{width:297mm;height:210mm;padding:9mm 11mm 7mm 11mm;display:flex;flex-direction:column;page-break-after:always;background:#fff}
.hd{font-size:8pt;color:#6B7068;display:flex;justify-content:space-between;border-bottom:0.6pt solid #DCD8CE;padding-bottom:2mm;margin-bottom:4mm}
.mn{flex:1;display:flex;gap:7mm;min-height:0}
.lf{width:168mm;display:flex;flex-direction:column;gap:3mm;justify-content:flex-start}
.lf img{width:100%;border:0.5pt solid #DCD8CE}
.nt{background:#F4F1EA;border-left:2.2pt solid #2E5E45;padding:2.5mm 3.5mm;font-size:9pt;line-height:1.6;margin-top:1mm}
.nt b{color:#2E5E45}
.rt{flex:1;display:flex;flex-direction:column;min-width:0}
.rt h2{font-size:12.5pt;color:#2E5E45;margin:0 0 3mm 0}
.sc{font-size:10.6pt;line-height:1.75;text-align:left;word-break:keep-all}
.sc p{margin:0 0 2.2mm 0}.flip{display:block;color:#B07A00;font-weight:700;font-size:9pt;margin:2mm 0}
.ft{font-size:8.5pt;color:#6B7068;display:flex;justify-content:space-between;border-top:0.6pt solid #DCD8CE;padding-top:2mm;margin-top:3mm}
.tag{background:#F2D58A;color:#22261F;border-radius:3px;padding:0.5mm 2mm;font-weight:700}
table.run{border-collapse:collapse;width:100%;font-size:7.6pt} table.run td,table.run th{border-bottom:0.5pt solid #E2DED5;padding:0.7mm 1.4mm;text-align:left}
table.run th{background:#EEF2EC}
"""
pages = []
def title_of(h):
    return html.escape(re.sub("<[^>]+>", " ", h.split('class="title">')[1].split("</div>")[0]))


runrows = "".join(f"<tr><td>{sid}</td><td>{stage}</td><td>{title_of(st[0])}</td><td>{t}</td><td>{fmt(spoken(SCRIPT[k]) / RATE * 60)}</td></tr>"
                  for sid, stage, t, st, k in main)
pages.append(f"""<div class="pg"><div class="hd"><span>Where Will It Travel? · v3 Mock Presentation</span><span>발표 슬라이드와 대본 (한국어 대본)</span></div>
<div style="flex:1;display:flex;gap:9mm"><div style="width:105mm"><div style="font-size:24pt;font-weight:700;color:#1F2E28;line-height:1.2;margin-top:6mm">Where Will It Travel?</div>
<div style="font-size:11pt;color:#3F4540;margin-top:2mm;line-height:1.4">{SUBTITLE}</div>
<div style="font-size:13pt;color:#2E5E45;margin-top:3mm;font-weight:700">Mock Presentation · Slides with Script (KO)</div>
<div style="font-size:9.6pt;line-height:1.7;margin-top:7mm">팀원들이 실제 PPT와 발표를 준비할 때 참고하는 모의 발표 자료입니다. 왼쪽은 영어 슬라이드, 오른쪽은 한국어 대본, 아래에는 장 번호·발표 단계·배정 시간이 있습니다.<br><br>
· 숫자는 모두 v3 최종 결과(results/results.json)에서 가져왔습니다.<br>· 설명용 사례 '맨 끝줄 소년'은 이해를 돕기 위한 사례이며 전체 성과를 대표하지 않습니다.<br>
· 12장은 공개 전(12a) → 공개 후(12b) 두 화면을 차례로 넘깁니다.<br>· 부록(A1–A10)은 질의응답용이며, 오른쪽에 답변 가이드가 있습니다.<br><br>
<b>시간 점검</b>: 본편 {len(main)}장, 배정 합계 {fmt(tot_alloc)}, 대본 분량 기준 예상 {fmt(tot_est)} (분당 {RATE}음절, 쉼 포함 실제 발표는 리허설로 확인).</div></div>
<div style="flex:1"><table class="run"><tr><th>장</th><th>단계</th><th>슬라이드 제목</th><th>배정</th><th>대본 기준</th></tr>{runrows}
<tr><th></th><th>합계</th><th></th><th>{fmt(tot_alloc)}</th><th>{fmt(tot_est)}</th></tr></table></div></div>
<div class="ft"><span>Data: Netflix weekly Top 10 by country, TMDB (posters) · no new models or analyses in this deck</span><span>2026-12-04</span></div></div>""")
for sid, stage, t, st, k in S:
    txt = SCRIPT.get(k, "")
    if sid.isdigit():
        paras = "".join(f"<p>{html.escape(p).replace('(넘김)', '<span class=flip>▶ (넘김) 12b 화면으로</span>')}</p>" for p in txt.split("\n") if p.strip())
        head = f"{sid}장 대본"
        est = f" · 대본 기준 약 {fmt(spoken(txt) / RATE * 60)}"
    else:
        lines = [l for l in txt.split("\n") if l.strip()]
        paras = "".join(f"<p><b>{html.escape(l)}</b></p>" if l.startswith("Q.") else f"<p>{html.escape(l)}</p>" for l in lines)
        head, est = f"부록 {sid} · 답변 가이드", ""
    imgs = "".join(f'<img src="{p.as_uri()}">' for p in pngs[sid])
    nts = [n.split(":", 1) for n in NOTES.get(k, [])]
    if nts:
        nbox = "<div class=\"nt\">" + "<br>".join(f"<b>{html.escape(a)}</b>: {html.escape(b.strip())}" for a, b in nts) + "</div>"
        if len(pngs[sid]) == 1:
            imgs += nbox
        else:
            paras += nbox
    width = "136mm" if len(pngs[sid]) > 1 else "168mm"
    foot = f'<span><span class="tag">{sid}</span> &nbsp;{stage}</span><span>{("배정 " + t + est) if t else "질의응답에서 필요할 때만"}</span>'
    pages.append(f"""<div class="pg"><div class="hd"><span>Where Will It Travel? · v3 Mock Presentation</span><span>{"본 발표" if sid.isdigit() else "부록 (Q&A)"}</span></div>
<div class="mn"><div class="lf" style="width:{width}">{imgs}</div><div class="rt"><h2>{head}</h2><div class="sc">{paras}</div></div></div>
<div class="ft">{foot}</div></div>""")
doc = BUILD / "deck.html"
doc.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PCSS}</style></head><body>{"".join(pages)}</body></html>', encoding="utf-8")
pdf = OUTDIR / "Where_Will_It_Travel_v3_Slides_with_Script_KO.pdf"
tmp = BUILD / "deck_tmp.pdf"
tmp.unlink(missing_ok=True)
subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files", f"--print-to-pdf={tmp}", doc.as_uri()],
               check=True, capture_output=True, timeout=300)
assert tmp.exists() and tmp.stat().st_size > 0, "Edge did not write the PDF"
try:
    os.replace(tmp, pdf)
except PermissionError:
    pdf = OUTDIR / f"Where_Will_It_Travel_v3_Slides_with_Script_KO_{time.strftime('%m%d_%H%M')}.pdf"
    os.replace(tmp, pdf)
    print(f"WARNING: main PDF is open in another program; wrote {pdf.name} instead")
# page previews for review (same HTML, one page per screenshot)
for i, pg in enumerate(pages):
    f = BUILD / f"page_{i:02d}.html"
    f.write_text(f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{PCSS}</style></head><body>{pg}</body></html>', encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1.5", "--window-size=1123,794",
                    "--allow-file-access-from-files", f"--screenshot={OUTDIR / 'pages' / f'page_{i:02d}.png'}", f.as_uri()], check=True, capture_output=True, timeout=120)
n_pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
print(f"slides {sum(len(v) for v in pngs.values())}, pdf pages {n_pages} (expected {len(pages)}), allocated {fmt(tot_alloc)}, script estimate {fmt(tot_est)}")
for sid, stage, t, st, k in main:
    print(sid, t, fmt(spoken(SCRIPT[k]) / RATE * 60), spoken(SCRIPT[k]))
