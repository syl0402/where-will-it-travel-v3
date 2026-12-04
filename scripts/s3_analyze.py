"""Step 3 analysis (plan 8, method_rationale 'Step 3·4 계산 세부'): setting per cell, 4 x 4 table with B0/B1, fixed paired comparisons
(title bootstrap 2,000, year-stratified, percentile 95%), yearly achievement, language groups, Train - Validation gap.
Writes results.json['s3'], figures/data/s3_*.csv, figures/analysis/s3_*.png. All comparisons are exploratory."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import core as c
import features as f
import models as mo
import selection as se
import viz_style as vs

RUNS = c.PROC / "s3_runs"
AN, DATA = c.ROOT / "figures/analysis", c.ROOT / "figures/data"
T = c.titles().set_index("tmdb_id")
R = {}

# ---- settings and per-title validation results of the 16 chosen cells + B0/B1 ----
per = {}                                    # method -> valid per-title frame (index tmdb_id)
train = {}
cells, chosen = {}, {}
for info in f.SETS:
    for alg in mo.ALGS:
        r = pd.read_parquet(RUNS / f"{info}_{alg}.parquet")
        assert r.groupby(["setting", "part"]).fold.nunique().eq(3).all() and r.setting.nunique() == len(mo.GRID[alg])
        v = r[r.part == "valid"]
        k = se.pick_setting(alg, v)
        name = f"{info}-{alg}"
        chosen[name] = dict(setting=mo.GRID[alg][k], grid_hits={str(mo.GRID[alg][j]): int(h) for j, h in v.groupby("setting").hits.sum().items()})
        per[name] = v[v.setting == k].set_index("tmdb_id")
        train[name] = r[(r.part == "train") & (r.setting == k)]
        cells[(info, alg)] = se.summary(per[name])
B = pd.read_parquet(RUNS / "baselines.parquet")
for b in f.BASELINES:
    per[b] = B[B.method == b].set_index("tmdb_id")
ids = per["B0"].index
assert len(ids) == 799 and all(per[m].index.sort_values().equals(ids.sort_values()) for m in per)
P = pd.DataFrame({m: per[m].p10.reindex(ids) for m in per})
H = pd.DataFrame({m: per[m].hits.reindex(ids) for m in per}).astype(int)    # integer hits: resampled sums are exact
year = per["B0"].fold.reindex(ids).to_numpy()
best = se.pick_cell(cells)
BEST = f"{best[0]}-{best[1]}"
print("best cell", BEST, cells[best], flush=True)

# ---- bootstrap (title, year-stratified) ----
rng = np.random.default_rng(0)
groups = [np.flatnonzero(year == y) for y in sorted(set(year))]
BOOT = np.concatenate([g[rng.integers(0, len(g), (2000, len(g)))] for g in groups], axis=1)    # 2000 x 799 resampled rows


def ci(hits, idx=BOOT):
    """Percentile 95% CI of the mean P@10. Integer hits are summed per draw and converted at the end, so a bound of 0 is exactly 0."""
    m = hits[idx].sum(1) / (10 * idx.shape[1])
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def diff(a, b):
    d = (H[a] - H[b]).to_numpy()
    return dict(a=a, b=b, diff=float(d.sum() / (10 * len(d))), ci=ci(d))


# ---- 4 x 4 table ----
rows = []
for m in list(per):
    v = per[m]
    s = se.summary(v)
    yr = v.groupby("fold").p10.mean()
    row = dict(method=m, **s, p10_ci=ci(H[m].to_numpy()), **{f"p10_{y}": float(yr[y]) for y in yr.index})
    if m in train:
        tp = train[m].groupby("fold").p10.mean()
        n = v.groupby("fold").size()
        row["train_minus_valid"] = float(((tp - yr) * n).sum() / n.sum())
        row["train_p10"] = {int(y): float(tp[y]) for y in tp.index}
        row["setting"] = chosen[m]["setting"]
    rows.append(row)
tab = pd.DataFrame(rows)
R["cells"] = {r["method"]: {k: v for k, v in r.items() if k != "method" and not (isinstance(v, float) and np.isnan(v))} for r in tab.to_dict("records")}
R["grid"] = {m: chosen[m]["grid_hits"] for m in chosen}
R["best"] = dict(cell=BEST, info=best[0], alg=best[1], **cells[best], setting=chosen[BEST]["setting"],
                 tie=sum(c_["hits"] == cells[best]["hits"] for c_ in cells.values()) > 1)

# ---- fixed comparisons ----
C = dict(B1_minus_B0=[diff("B1", "B0")])
C["info_within_alg"] = [diff(f"{a2}-{alg}", f"{a1}-{alg}") for alg in mo.ALGS for a2, a1 in (("I2", "I1"), ("I3", "I2"), ("I4", "I2"), ("I4", "I3"))]
C["alg_within_info"] = [diff(f"{info}-{alg}", f"{info}-LR") for info in f.SETS for alg in mo.ALGS[1:]]
C["combined_vs_baseline"] = [diff(f"I1-{alg}", b) for alg in mo.ALGS for b in ("B0", "B1")]
C["others_minus_best"] = [diff(m, BEST) for m in chosen if m != BEST]
C["best_minus_B1"] = [diff(BEST, "B1")]                       # added 2026-12-04 at user request after Step 3 (descriptive)
R["comparisons"] = C

# ---- yearly achievement and language groups (selected cell, B1, B0) ----
n_pos = per["B0"].n_pos.reindex(ids)
ceil = (n_pos.clip(upper=10) / 10).groupby(year).mean()
R["yearly"] = {int(y): dict(titles=int((year == y).sum()), ceiling=float(ceil[y]),
                            **{m: dict(p10=float(P[m][year == y].mean()), achievement=float(P[m][year == y].mean() / ceil[y])) for m in (BEST, "B1", "B0")})
               for y in ceil.index}
R["ceiling_pooled"] = float((n_pos.clip(upper=10) / 10).mean())
lang = T.lang.reindex(ids).where(T.lang.reindex(ids).isin(["en", "ko", "es", "ja"]), "other").to_numpy()
LG = {}
for g in ["en", "ko", "es", "ja", "other"]:
    sel = lang == g
    sub = [np.flatnonzero(sel & (year == y)) for y in sorted(set(year))]
    r2 = np.random.default_rng(0)
    idx = np.concatenate([s[r2.integers(0, len(s), (2000, len(s)))] for s in sub if len(s)], axis=1)
    LG[g] = dict(titles=int(sel.sum()), ceiling=float((n_pos[sel].clip(upper=10) / 10).mean()),
                 **{m: dict(p10=float(P[m][sel].mean()), ci=ci(H[m].to_numpy(), idx)) for m in (BEST, "B1", "B0")},
                 best_minus_B1=dict(diff=float((P[BEST] - P["B1"])[sel].mean()), ci=ci((H[BEST] - H["B1"]).to_numpy(), idx)))
R["language_groups"] = LG
R["notes"] = "exploratory; intervals not adjusted for multiple comparisons; not used for selection. Bootstrap 2,000, seed 0, year-stratified."
c.save_results("s3", R)

# ---- data CSVs ----
DATA.mkdir(parents=True, exist_ok=True)
tab.drop(columns=["p10_ci"]).assign(ci_lo=[x[0] for x in tab.p10_ci], ci_hi=[x[1] for x in tab.p10_ci]).to_csv(DATA / "s3_cells.csv", index=False, encoding="utf-8-sig")
pd.DataFrame([dict(group=g, **x, ci_lo=x["ci"][0], ci_hi=x["ci"][1]) for g, L in C.items() for x in L]).drop(columns="ci").to_csv(DATA / "s3_comparisons.csv", index=False, encoding="utf-8-sig")

# ---- figures (analysis) ----
vs.apply_style()
AN.mkdir(parents=True, exist_ok=True)
fig, ax = plt.subplots(figsize=(11, 6.5))
order = [f"{i}-{a}" for a in mo.ALGS for i in f.SETS]
xs = np.arange(len(order))
for k, m in enumerate(order):
    lo, hi = R["cells"][m]["p10_ci"]
    col = vs.ACCENT if m == BEST else vs.TEXT
    ax.plot([k, k], [lo, hi], color=col, lw=1.5)
    ax.plot(k, R["cells"][m]["p10"], "o", color=col)
for b, ls in (("B1", "--"), ("B0", ":")):
    ax.axhline(R["cells"][b]["p10"], color=vs.NEUTRAL, ls=ls, lw=1.2)
    ax.text(len(order) - 0.4, R["cells"][b]["p10"], f" {b} {R['cells'][b]['p10']:.3f}", va="center", color=vs.MUTED, fontsize=11)
ax.set_xticks(xs, order, rotation=60, ha="right", fontsize=10)
ax.set_ylabel("Validation P@10 (799 titles, 95% CI)")
ax.set_title(f"Best validation cell: {BEST} (P@10 {cells[best]['p10']:.3f})")
fig.savefig(AN / "s3_cells.png")
plt.close(fig)

fig, axes = plt.subplots(1, 2, figsize=(14, 8), sharex=True)
for ax, key, ttl in ((axes[0], "info_within_alg", "Information added (same algorithm)"), (axes[1], "alg_within_info", "Algorithm vs LR (same information)")):
    L = C[key]
    for k, x in enumerate(L):
        ax.plot(x["ci"], [k, k], color=vs.TEXT, lw=1.5)
        lo, hi = x["ci"]
        ax.plot(x["diff"], k, "o", color=vs.ACCENT if lo > 0 else (vs.SUPPORT if hi < 0 else vs.TEXT))
    ax.axvline(0, color=vs.NEUTRAL, lw=1)
    ax.set_yticks(range(len(L)), [f"{x['a']} − {x['b']}" for x in L], fontsize=10)
    ax.invert_yaxis()
    ax.set_title(ttl, fontsize=15)
    ax.set_xlabel("Δ validation P@10 (95% CI)")
fig.savefig(AN / "s3_comparisons.png")
plt.close(fig)
print(json.dumps({k: R[k] for k in ("best", "yearly", "ceiling_pooled")}, indent=1, default=str))
