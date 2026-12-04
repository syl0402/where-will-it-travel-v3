"""Charts for the mock presentation deck (Step 6). Reads stored numbers only: results.json and figures/data. No model, no holdout access.
Writes figures/slides/charts/*.png and the plotted numbers to figures/data/s7_*.csv. Unit on every chart: hits per 10 reviewed markets."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import core as c

J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
OUT = c.ROOT / "figures/slides/charts"
OUT.mkdir(parents=True, exist_ok=True)
DATA = c.ROOT / "figures/data"
INK, MUTED, GRID, CREAM = "#1F2420", "#6B7068", "#DCD8CE", "#F7F4EE"
GREEN, LIGHT, YELLOW, RED, GREY = "#2E5E45", "#E3EAE2", "#E9C46A", "#B4443A", "#B9BDB5"
ALG_COL = {"RF": "#B4443A", "XGB": "#3F6FA8", "ANN": "#C99A2E"}
plt.rcParams.update({"font.family": ["Segoe UI", "Malgun Gothic"], "font.size": 17, "text.color": INK, "axes.labelcolor": MUTED,
                     "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": CREAM, "axes.facecolor": CREAM, "savefig.facecolor": CREAM, "savefig.dpi": 200})


def save(fig, name, data):
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    data.to_csv(DATA / f"s7_{name}.csv", index=False, encoding="utf-8-sig")


# ---- EDA: language x region entry rate (development 2022-25, after the fact) ----
H = pd.read_csv(DATA / "eda_3_language_region.csv")
langs = [("ko", "Korean"), ("es", "Spanish"), ("en", "English"), ("ja", "Japanese"), ("hi", "Hindi")]
regs = [("EAsia", "East &\nSE Asia"), ("SAsia", "South\nAsia"), ("MENA", "Middle East\n& N. Africa"), ("Europe", "Europe"),
        ("LatAm", "Latin\nAmerica"), ("NorthAm", "North\nAmerica"), ("Oceania", "Oceania"), ("SSA", "Sub-Saharan\nAfrica")]
M = H.pivot(index="language", columns="region", values="rate").loc[[l for l, _ in langs], [r for r, _ in regs]]
n = H.groupby("language").n_titles.first()
fig, ax = plt.subplots(figsize=(13, 7.4))
ax.imshow(M.values, cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list("g", ["#F3F1EA", GREEN]), vmin=0, vmax=0.85, aspect="auto")
for i in range(M.shape[0]):
    for j in range(M.shape[1]):
        v = M.values[i, j]
        ax.text(j, i, f"{v * 100:.0f}%", ha="center", va="center", fontsize=19, color="white" if v > 0.45 else INK,
                fontweight="bold" if v > 0.45 else "normal")
ax.set_xticks(range(len(regs)), [l for _, l in regs], fontsize=15)
ax.set_yticks(range(len(langs)), [f"{l}  (n={n[k]})" for k, l in langs], fontsize=17)
ax.tick_params(length=0)
ax.xaxis.tick_top()
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "eda_language_region", M.reset_index())

# ---- EDA: reach by genre ----
G = pd.read_csv(DATA / "eda_5_reach_by_genre.csv").sort_values("mean_markets")
fig, ax = plt.subplots(figsize=(9.5, 8.6))
col = [GREEN if g in ("Mystery", "Reality") else GREY for g in G.genre]
ax.barh(G.genre, G.mean_markets, color=col, height=0.66)
ax.hlines(G.genre, G.ci_lo, G.ci_hi, color=INK, lw=1.4)
for y, (g, v, k) in enumerate(zip(G.genre, G.mean_markets, G.n)):
    ax.text(G.ci_hi.iloc[y] + 1, y, f"{v:.0f}", va="center", fontsize=16, fontweight="bold" if g in ("Mystery", "Reality") else "normal")
ax.set_xlabel("Overseas markets entered within 8 weeks (mean, 95% CI)", fontsize=15)
ax.set_xlim(0, G.ci_hi.max() + 8)
ax.tick_params(axis="y", length=0, labelsize=16)
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
save(fig, "eda_genre_reach", G)

# ---- Step 3: 4 x 4 validation table ----
S3 = pd.read_csv(DATA / "s3_cells.csv").set_index("method")
algs, infos = ["LR", "RF", "XGB", "ANN"], ["I1", "I2", "I3", "I4"]
A = np.array([[S3.p10[f"{i}-{a}"] * 10 for a in algs] for i in infos])
fig, ax = plt.subplots(figsize=(9.6, 7.8))
ax.imshow(A, cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list("g", ["#F3F1EA", "#8FB39B"]), vmin=5.2, vmax=5.75, aspect="auto")
best = np.unravel_index(A.argmax(), A.shape)
for i in range(4):
    for j in range(4):
        ax.text(j, i, f"{A[i, j]:.2f}", ha="center", va="center", fontsize=24, fontweight="bold" if (i, j) == best else "normal")
ax.add_patch(plt.Rectangle((best[1] - 0.48, best[0] - 0.48), 0.96, 0.96, fill=False, ec=INK, lw=3.5))
lab_i = ["I1  language + country", "I2  + genre", "I3  + similar titles", "I4  + similar (with synopsis)"]
ax.set_xticks(range(4), ["Logistic\nRegression", "Random\nForest", "XGBoost", "ANN"], fontsize=16)
ax.set_yticks(range(4), lab_i, fontsize=16)
ax.xaxis.tick_top()
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "s3_grid", pd.DataFrame(A, index=infos, columns=algs).reset_index().rename(columns={"index": "info"}))

# ---- Step 3: what information helped (LR staircase + step differences) ----
CMP = pd.read_csv(DATA / "s3_comparisons.csv")
lvl = [("B0", "B0\npopularity"), ("B1", "B1\nlanguage"), ("I1-LR", "I1\n+ country"), ("I2-LR", "I2\n+ genre"),
       ("I3-LR", "I3\n+ similar"), ("I4-LR", "I4\n+ synopsis")]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 6.4), gridspec_kw=dict(width_ratios=[1.25, 1]))
for k, (m, l) in enumerate(lvl):
    v = S3.p10[m] * 10
    a1.bar(k, v, color=GREEN if m == "I3-LR" else (GREY if m.startswith("B") else "#8FB39B"), width=0.68)
    a1.plot([k, k], [S3.ci_lo[m] * 10, S3.ci_hi[m] * 10], color=INK, lw=1.6)
    a1.text(k, 0.25, f"{v:.2f}", ha="center", fontsize=19, color="white", fontweight="bold")
a1.set_xticks(range(len(lvl)), [l for _, l in lvl], fontsize=14)
a1.set_ylim(0, 7)
a1.set_ylabel("Hits per 10 markets (validation, 95% CI)", fontsize=15)
a1.tick_params(axis="x", length=0)
a1.set_title("Level", loc="left", fontsize=18, fontweight="bold", color=INK)
pick = lambda g, a, b: CMP[(CMP.group == g) & (CMP.a == a) & (CMP.b == b)].iloc[0]
steps = [("B1 − B0  language history", pick("B1_minus_B0", "B1", "B0")), ("I1 − B1  + country & region, learned", pick("combined_vs_baseline", "I1-LR", "B1")),
         ("I2 − I1  + genre", pick("info_within_alg", "I2-LR", "I1-LR")), ("I3 − I2  + similar titles", pick("info_within_alg", "I3-LR", "I2-LR")),
         ("I4 − I3  + synopsis on top", pick("info_within_alg", "I4-LR", "I3-LR"))]
rows = []
for k, (l, r) in enumerate(steps):
    d, lo, hi = r["diff"] * 10, r.ci_lo * 10, r.ci_hi * 10
    conf = lo > 0
    a2.plot([lo, hi], [k, k], color=INK, lw=2.2)
    a2.plot(d, k, "o", ms=12, color=GREEN if conf else "white", mec=GREEN, mew=2.5)
    a2.text(hi + 0.04 if k else hi - 0.02, k - 0.3, f"{d:+.2f}  [{lo:+.2f}, {hi:+.2f}]", fontsize=14, ha="left" if k else "right", color=INK)
    rows.append(dict(step=l, diff=d, ci_lo=lo, ci_hi=hi))
a2.axvline(0, color=MUTED, lw=1)
a2.set_yticks(range(len(steps)), [l for l, _ in steps], fontsize=14)
a2.set_ylim(len(steps) - 0.4, -0.7)
a2.set_xscale("symlog", linthresh=0.3)
a2.set_xticks([-0.1, 0, 0.1, 0.2, 0.3, 1, 1.5], ["−0.1", "0", "0.1", "0.2", "0.3", "1", "1.5"], fontsize=13)
a2.set_xlabel("Extra hits per 10 markets (95% CI; axis compressed above 0.3)", fontsize=14)
a2.tick_params(axis="y", length=0)
a2.set_title("Step gain (filled = interval above 0)", loc="left", fontsize=18, fontweight="bold", color=INK)
fig.tight_layout(w_pad=3)
save(fig, "s3_info_gain", pd.DataFrame(rows))

# ---- Step 3: algorithm minus LR within each information set ----
fig, ax = plt.subplots(figsize=(14, 8.6))
rows = []
for i, info in enumerate(infos):
    for k, a in enumerate(["RF", "XGB", "ANN"]):
        r = pick("alg_within_info", f"{info}-{a}", f"{info}-LR")
        y = i + (k - 1) * 0.24
        d, lo, hi = r["diff"] * 10, r.ci_lo * 10, r.ci_hi * 10
        ax.plot([lo, hi], [y, y], color=ALG_COL[a], lw=2.4)
        ax.plot(d, y, "o", ms=11, color=ALG_COL[a], mec="white", mew=1.5)
        rows.append(dict(info=info, alg=a, diff=d, ci_lo=lo, ci_hi=hi))
ax.axvline(0, color=INK, lw=1.4)
ax.text(0.01, -0.62, "LR = 0", fontsize=14, color=INK)
ax.set_yticks(range(4), ["I1  language + country", "I2  + genre", "I3  + similar titles", "I4  + similar (synopsis)"], fontsize=16)
ax.set_ylim(3.6, -0.75)
ax.set_xlim(-0.27, 0.12)
ax.set_xlabel("Algorithm minus Logistic Regression: hits per 10 markets (validation, 95% CI)", fontsize=15)
ax.tick_params(axis="y", length=0)
ax.grid(axis="x", color=GRID, lw=0.8)
ax.set_axisbelow(True)
for k, a in enumerate(["Random Forest", "XGBoost", "ANN"]):
    ax.text(-0.265, -0.5 + k * 0.0, "", fontsize=1)
hand = [plt.Line2D([], [], color=ALG_COL[a], marker="o", ms=10, lw=2.4, label=l) for a, l in zip(["RF", "XGB", "ANN"], ["Random Forest", "XGBoost", "ANN"])]
ax.legend(handles=hand, loc="lower left", frameon=False, fontsize=15, ncol=3, bbox_to_anchor=(0, 1.0))
save(fig, "s3_alg_vs_lr", pd.DataFrame(rows))

# ---- Step 5: 2026 evaluation ----
E = J["s5"]["evaluation"]
B = J["s3"]["comparisons"]["best_minus_B1"] if "best_minus_B1" in J["s3"]["comparisons"] else None
bm = pick("best_minus_B1", "I3-LR", "B1")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 6.3), gridspec_kw=dict(width_ratios=[1.05, 1]))
lab = [("B0", "B0\nmarket popularity"), ("B1", "B1\nlanguage history"), ("ML", "Final model\nI3 + LR")]
for k, (m, l) in enumerate(lab):
    v = E[m]["p10"] * 10
    a1.bar(k, v, color=GREEN if m == "ML" else GREY, width=0.62)
    a1.plot([k, k], [x * 10 for x in E[m]["ci"]], color=INK, lw=1.8)
    a1.text(k, 0.3, f"{v:.2f}", ha="center", fontsize=24, color="white", fontweight="bold")
a1.axhline(E["ceiling"] * 10, color=INK, ls="--", lw=1.2)
a1.text(2.42, E["ceiling"] * 10 + 0.12, f"ceiling {E['ceiling'] * 10:.2f}", ha="right", fontsize=15, color=MUTED)
a1.set_xticks(range(3), [l for _, l in lab], fontsize=15)
a1.set_ylim(0, 7)
a1.set_ylabel(f"Hits per 10 markets ({E['titles']} titles, 95% CI)", fontsize=15)
a1.tick_params(axis="x", length=0)
a1.set_title("2026 test: hits in the top 10", loc="left", fontsize=18, fontweight="bold")
dd = [("Validation 2023–25\nfinal − B1  (799 titles)", bm["diff"], bm.ci_lo, bm.ci_hi, GREY),
      ("2026 test\nfinal − B1  (229 titles)", E["ML_minus_B1"]["diff"], *E["ML_minus_B1"]["ci"], GREEN)]
rows = []
for k, (l, d, lo, hi, cc) in enumerate(dd):
    a2.plot([lo * 10, hi * 10], [k, k], color=INK, lw=2.4)
    a2.plot(d * 10, k, "o", ms=16, color=cc, mec=INK, mew=1)
    a2.text(d * 10, k - 0.24, f"{d * 10:+.2f}  [{lo * 10:+.2f}, {hi * 10:+.2f}]", ha="center", fontsize=17, fontweight="bold" if k else "normal")
    rows.append(dict(what=l.replace("\n", " "), diff=d, ci_lo=lo, ci_hi=hi))
a2.axvline(0, color=MUTED, lw=1)
a2.set_yticks(range(2), [l for l, *_ in dd], fontsize=15)
a2.set_ylim(1.55, -0.65)
a2.set_xlim(-0.1, 0.6)
a2.set_xlabel("Extra hits per 10 markets over B1 (95% CI)", fontsize=15)
a2.tick_params(axis="y", length=0)
a2.set_title("Gain over language history", loc="left", fontsize=18, fontweight="bold")
fig.tight_layout(w_pad=4)
save(fig, "s5_test", pd.DataFrame([dict(what=m, p10=E[m]["p10"], ci_lo=E[m]["ci"][0], ci_hi=E[m]["ci"][1]) for m, _ in lab] + rows
                                  + [dict(what="ceiling", p10=E["ceiling"])]))

# ---- Cases: hits by information set ----
CS = J["illustrative_cases"]["cases"]
show = [("286360", "Notes from the Last Row", "main case"), ("290720", "The Final Problem", "support"),
        ("313995", "Single's Inferno Reunion", "support"), ("315595", "Made with Love", "counterexample")]
meths = ["B0", "B1", "I1", "I2", "I3", "I4"]
fig, axs = plt.subplots(1, 4, figsize=(19, 5.6), sharey=True)
rows = []
for ax, (tid, nm, role) in zip(axs, show):
    cs = CS[tid]
    h = [cs["hits"][m] for m in meths]
    colr = RED if role == "counterexample" else GREEN
    ax.axhline(cs["ceiling"], color=MUTED, ls="--", lw=1)
    ax.text(-0.3, cs["ceiling"] + 0.25, f"ceiling {cs['ceiling']}", ha="left", fontsize=13, color=MUTED)
    ax.plot(range(6), h, color=colr, lw=2.5, zorder=1)
    for k, (m, v) in enumerate(zip(meths, h)):
        fin = m == "I3"
        ax.plot(k, v, "o", ms=17 if fin else 11, color=colr if fin else ("white" if m.startswith("B") else colr), mec=colr, mew=2.5, zorder=2)
        if m in ("B0", "B1", "I3"):
            ax.text(k - 0.22 if (m == "B0" and h[1] - v > 3) else k, v + 0.6, str(v), ha="right" if (m == "B0" and h[1] - v > 3) else "center", fontsize=17, fontweight="bold")
        rows.append(dict(tmdb_id=tid, title=nm, method=m, hits=v, ceiling=cs["ceiling"], entries=cs["entries"]))
    ax.set_xticks(range(6), ["B0", "B1", "I1", "I2", "I3\nfinal", "I4"], fontsize=14)
    ax.set_title(f"{nm}\n{role} · entered {cs['entries']} markets", loc="left", fontsize=15, fontweight="bold", color=RED if role == "counterexample" else INK)
    ax.set_ylim(-0.6, 11.6)
    ax.set_xlim(-0.4, 5.4)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
axs[0].set_ylabel("Hits in the top 10 (2026)", fontsize=15)
fig.tight_layout(w_pad=2)
save(fig, "cases_hits", pd.DataFrame(rows))

# ---- Cases: position in the 229-title distribution ----
P = pd.read_parquet(c.PROC / "s5_titles.parquet")
cnt = P.ML_hits.value_counts().reindex(range(11), fill_value=0) if "ML_hits" in P else None
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.bar(cnt.index, cnt.values, color=GREY, width=0.72)
for tid, nm, role in show:
    h = CS[tid]["hits"]["I3"]
    ax.bar(h, cnt[h], color=RED if role == "counterexample" else GREEN, width=0.72)
ax.axvline(P.ML_hits.mean(), color=INK, ls="--", lw=1.2)
ax.text(P.ML_hits.mean() + 0.15, cnt.max() * 0.92, f"mean {P.ML_hits.mean():.2f}", fontsize=18)
ax.text(0, cnt[0] + 2, f"{cnt[0]}", ha="center", fontsize=18)
ax.text(10, cnt[10] + 2, f"{cnt[10]}", ha="center", fontsize=18)
ax.set_xticks(range(11))
ax.set_xlabel("Final-model hits per 2026 title (229 titles)", fontsize=18)
ax.set_ylabel("Titles", fontsize=18)
ax.tick_params(labelsize=16)
ax.set_ylim(0, cnt.max() + 12)
save(fig, "cases_position", pd.DataFrame(dict(hits=cnt.index, titles=cnt.values)))
print("charts saved")
