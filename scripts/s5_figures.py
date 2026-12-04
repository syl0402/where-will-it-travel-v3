"""Step 5 final figures from stored numbers only (results.json['s5'], data/processed/s5_titles.parquet). No holdout access."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Rectangle

import core as c
import viz_style as vs

J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
R, SEL = J["s5"], J["selection"]
E = R["evaluation"]
P = pd.read_parquet(c.PROC / "s5_titles.parquet")
ML = f"{SEL['info']}-{SEL['alg']}"
vs.apply_style()

# ---- 1. 2026 evaluation: P@10 of B0, B1, final model + the two differences ----
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 6), gridspec_kw=dict(width_ratios=[1.25, 1]))
lab = ["B0\nmarket popularity", "B1\nlanguage history", f"Final model\n{ML}"]
keys = ["B0", "B1", "ML"]
for k, (m, l) in enumerate(zip(keys, lab)):
    v = E[m]
    a1.bar(k, v["p10"] * 10, color=vs.ACCENT if m == "ML" else vs.NEUTRAL, width=0.6)      # unit: hits per 10 reviewed markets
    a1.plot([k, k], [x * 10 for x in v["ci"]], color=vs.TEXT, lw=2)
    a1.text(k, 0.3, f"{v['p10'] * 10:.2f}\nof 10", ha="center", va="bottom", fontsize=15, fontweight="bold", color="white")
a1.axhline(E["ceiling"] * 10, color=vs.TEXT, ls="--", lw=1)
a1.text(-0.42, E["ceiling"] * 10 + 0.08, f"ceiling {E['ceiling'] * 10:.2f} of 10 (many titles enter < 10 markets)", va="bottom", ha="left", fontsize=12, color=vs.MUTED)
a1.set_xticks(range(3), lab, fontsize=12)
a1.set_ylim(0, 7)
a1.set_ylabel("Hits per 10 reviewed markets\n(mean of 229 titles, 95% CI)")
a1.set_title("Hits in the top 10 markets, 2026 Jan–Sep", fontsize=15)
d = [("Final − B1", E["ML_minus_B1"]), ("Final − B0", E["ML_minus_B0"])]
for k, (l, x) in enumerate(d):
    a2.plot([z * 10 for z in x["ci"]], [k, k], color=vs.TEXT, lw=2.5)
    a2.plot(x["diff"] * 10, k, "o", color=vs.ACCENT, ms=10)
    a2.text(x["diff"] * 10, k - 0.22, f"+{x['diff'] * 10:.2f} markets  [{x['ci'][0] * 10:+.2f}, {x['ci'][1] * 10:+.2f}]", ha="center", fontsize=12)
a2.axvline(0, color=vs.NEUTRAL, lw=1)
a2.set_yticks(range(2), [l for l, _ in d])
a2.set_ylim(1.6, -0.6)
a2.set_xlabel("Extra hits per 10 markets (95% CI, title bootstrap by quarter)")
a2.set_title("Difference per title", fontsize=15)
fig.suptitle(f"2026: the final model beats language history by a small but confirmed margin (+{E['ML_minus_B1']['diff'] * 10:.2f} of 10)",
             x=0.01, ha="left", fontsize=18, fontweight="bold")
fig.tight_layout()
vs.save_final(fig, "s5_eval_2026", pd.DataFrame([dict(method=m, p10=E[m]["p10"], ci_lo=E[m]["ci"][0], ci_hi=E[m]["ci"][1], n=E["titles"]) for m in keys]
                                                + [dict(method=l, p10=x["diff"], ci_lo=x["ci"][0], ci_hi=x["ci"][1], n=E["titles"]) for l, x in d]
                                                + [dict(method="ceiling", p10=E["ceiling"], n=E["titles"])]))
plt.close(fig)

# ---- 2. Lady Dua: market order as information is added (required model-explanation figure) ----
L = R["lead"]
cols = [("B0", "B0\nmarket\npopularity"), ("B1", "B1\nlanguage\nhistory"), ("I1", "I1\nlanguage +\ncountry"), ("I2", "I2\n+ genre"),
        ("I3", "I3\n+ similar\n(lang, genre)"), ("I4", "I4\n+ similar\n(+ synopsis)")]
xpos = {"B0": 0, "B1": 1, "I1": 2.4, "I2": 3.4, "I3": 4.6, "I4": 5.6}
fig, ax = plt.subplots(figsize=(14, 8.5))
rows = []
for m, lab_ in cols:
    for r in L["top10"][m]:
        x, y = xpos[m], r["rank"]
        ax.add_patch(Rectangle((x - 0.45, y - 0.42), 0.9, 0.84, color=vs.ACCENT if r["hit"] else "white", ec=vs.GRID, alpha=0.18 if r["hit"] else 1))
        ax.text(x, y, r["market"], ha="center", va="center", fontsize=15, fontweight="bold" if r["hit"] else "normal",
                color=vs.TEXT if r["hit"] else vs.MUTED)
        rows.append(dict(method=m, **r))
    ax.text(xpos[m], 0.1, lab_, ha="center", va="bottom", fontsize=12, color=vs.TEXT)
    ax.text(xpos[m], 10.75, f"{L['hits'][m]}/10", ha="center", va="top", fontsize=14, fontweight="bold")
ax.axvline(1.7, color=vs.TEXT, lw=1.2)
ax.axvline(4.0, color=vs.NEUTRAL, lw=1, ls=":")
ax.text(0.5, -1.9, "Rules (no training)", ha="center", fontsize=13, color=vs.MUTED)
ax.text(2.9, -1.9, f"ML ({SEL['alg']}), information added →", ha="center", fontsize=13, color=vs.MUTED)
ax.text(5.1, -1.9, "I3 and I4 both extend I2 (parallel)", ha="center", fontsize=13, color=vs.MUTED)
ax.set_xlim(-0.6, 6.2)
ax.set_ylim(11.2, -2.3)
ax.set_yticks(range(1, 11), [f"#{k}" for k in range(1, 11)])
ax.set_xticks([])
ax.spines[["left", "bottom"]].set_visible(False)
ax.set_title(f"Lady Dua: language history moves the list from small markets to Asia; added information changes the order and some markets\n"
             f"(shaded = entered the Top 10 within 8 weeks; she entered {L['entries']} of {L['overseas_markets']} overseas markets: B1 and every ML list 10/10, B0 9/10)",
             fontsize=15)
vs.save_final(fig, "s5_lead_rank_change", pd.DataFrame(rows))
plt.close(fig)

# ---- 3. Lady Dua and the auxiliary cases within the 229 titles ----
fig, ax = plt.subplots(figsize=(13, 6))
p = P.ML_p10.to_numpy()
cnt = pd.Series(p).value_counts().sort_index()
ax.bar(cnt.index * 10, cnt.values, width=0.7, color=vs.NEUTRAL)
mean = p.mean()
ax.axvline(mean * 10, color=vs.TEXT, ls="--", lw=1)
ax.text(mean * 10 + 0.1, cnt.max() * 0.97, f"final model mean {mean * 10:.2f}\nceiling {E['ceiling'] * 10:.2f}\nB1 {E['B1']['p10'] * 10:.2f}\nB0 {E['B0']['p10'] * 10:.2f}", va="top", fontsize=12)
marks = [("Lady Dua", L["hits"]["ML"], L["hits"]["B1"], vs.ACCENT)] + \
        [(a["name"], a["hits"]["ML"], a["hits"]["B1"], vs.SUPPORT) for a in R["aux_cases"]["cases"]]
place = {0: (-1.6, 18), 1: (-0.8, 10), 2: (0.5, 4), 3: (-1.6, 6)}            # label offsets so names at the same bar do not overlap
for k, (n, h, hb, col) in enumerate(marks):
    top = cnt.get(h / 10, 0)
    dx, dy = place[k]
    ax.annotate(f"{n} (ML {h} · B1 {hb})", (h, top), (h + dx, top + 6 + dy), ha="center", fontsize=12, color=col, fontweight="bold",
                arrowprops=dict(arrowstyle="-", color=col))
ax.set_ylim(0, cnt.max() + 32)
ax.set_xticks(range(0, 11))
ax.set_xlabel("Final-model hits in the top 10 markets (2026 title)")
ax.set_ylabel("Titles")
ax.set_title(f"Lady Dua's 10/10 is at percentile {L['percentile_ML_p10'] * 100:.0f} of 2026 titles\n{int((p == 0).sum())} titles got 0 hits ({int(round(E['no_entry_share'] * E['titles']))} entered no overseas market)",
             fontsize=16)
vs.save_final(fig, "s5_lead_vs_2026", pd.DataFrame(dict(hits=(cnt.index * 10).round().astype(int), titles=cnt.values)))
plt.close(fig)
print("figures saved")
