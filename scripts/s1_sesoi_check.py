"""Decision material for the 2026 SESOI (1%p vs 2%p); method_rationale, written before running. No model is fitted; 2026 is not opened.
B0 = market_pop order, B1 = lang_hist(m=1) order, both at each title's decision date. Per-title P@10 on validation titles (2023-25),
d = B1 - B0, then the expected 95% half-width of mean(d) for 229 titles by year-stratified bootstrap, and the reachable zones.
Writes results.json['sesoi_check'] and figures/data/sesoi_check_*.csv."""
import numpy as np
import pandas as pd
from scipy.stats import norm

import core as c
import eda_util as u
import viz_style as v

N_EVAL, B, SEED, K = 229, 2000, 0, 10
SESOI = [0.01, 0.02]
TRUE = [0.0, 0.01, 0.02, 0.03, 0.05]

T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
lang = T.lang.to_numpy()
code_rank = np.argsort(np.argsort(C))                  # tie-break of last resort: market code order


def p_at_k(score, pop, i):
    """P@10 over overseas markets: order by score, then market_pop, then code; zero-entry titles included."""
    m = np.flatnonzero(O[i])
    s, p = np.nan_to_num(score[m], nan=-np.inf), np.nan_to_num(pop[m], nan=-np.inf)
    top = m[np.lexsort((code_rank[m], -p, -s))[:K]]
    return Y[i, top].sum() / K


rows = []
for y, (_, va) in c.folds(T).items():
    for i in va:
        H = np.flatnonzero(c.history(T, T.qs.iloc[i]))
        pop = u.market_rate(Y, O, H)
        lh = u.shrunk_rate(Y, O, H[lang[H] == lang[i]], pop, 1)
        rows.append(dict(tmdb_id=int(T.tmdb_id.iloc[i]), year=y, p10_b0=p_at_k(pop, pop, i), p10_b1=p_at_k(lh, pop, i)))
D = pd.DataFrame(rows)
D["d"] = D.p10_b1 - D.p10_b0
yrs = D.year.to_numpy()

# year-stratified bootstrap of 229 titles, proportional allocation (largest remainder)
n_y = D.year.value_counts().sort_index()
raw = N_EVAL * n_y / n_y.sum()
alloc = np.floor(raw).astype(int)
alloc[(raw - alloc).sort_values(ascending=False).index[:N_EVAL - alloc.sum()]] += 1
rng = np.random.default_rng(SEED)
parts = {y: D.d[yrs == y].to_numpy() for y in n_y.index}
boot = np.array([np.concatenate([p[rng.integers(0, len(p), alloc[y])] for y, p in parts.items()]).mean() for _ in range(B)])
lo, hi = np.percentile(boot, [2.5, 97.5])
h = float((hi - lo) / 2)

per_year = {}
for y, p in parts.items():
    b = np.array([p[rng.integers(0, len(p), N_EVAL)].mean() for _ in range(B)])
    q = np.percentile(b, [2.5, 97.5])
    per_year[int(y)] = dict(titles=len(p), b0=float(D.p10_b0[yrs == y].mean()), b1=float(D.p10_b1[yrs == y].mean()),
                            d_mean=float(p.mean()), d_sd=float(p.std(ddof=1)), half_width_229=float((q[1] - q[0]) / 2))
sd = float(D.d.std(ddof=1))


def zones(delta, hw):
    """Ranges of the observed difference that land in each zone (CI = dhat +- hw)."""
    z = {"meaningful": (delta + hw, np.inf),
         "better_size_uncertain": (max(hw, delta - hw), delta + hw),
         "equivalent": (-delta + hw, delta - hw),
         "worse": (-np.inf, min(-hw, -delta + hw))}
    return {k: (a, b) for k, (a, b) in z.items() if a < b}


def zone_prob(delta, hw, true):
    s = hw / 1.96
    P = {k: float(norm.cdf(b, true, s) - norm.cdf(a, true, s)) for k, (a, b) in zones(delta, hw).items()}
    for k in ("meaningful", "better_size_uncertain", "equivalent", "worse"):
        P.setdefault(k, 0.0)
    P["undecided"] = max(0.0, 1 - sum(P.values()))
    return P


tab, prob = [], []
for scale, label in ((0.5, "sd_x0.5"), (1.0, "base"), (2.0, "sd_x2")):
    hw = h * scale
    for delta in SESOI:
        Z = zones(delta, hw)
        fmt = lambda k: ("unreachable" if k not in Z else f"{Z[k][0]:+.4f} .. {Z[k][1]:+.4f}".replace("inf", "∞"))
        tab.append(dict(scenario=label, half_width=round(hw, 4), sesoi=delta,
                        meaningful=fmt("meaningful"), better_size_uncertain=fmt("better_size_uncertain"),
                        equivalent=fmt("equivalent"), worse=fmt("worse"),
                        undecided="dhat in neither range above"))
        for t in TRUE:
            prob.append(dict(scenario=label, half_width=round(hw, 4), sesoi=delta, true_diff=t,
                             **{k: round(x, 3) for k, x in zone_prob(delta, hw, t).items()}))
Tab, Prob = pd.DataFrame(tab), pd.DataFrame(prob)
Tab.to_csv(v.DATA / "sesoi_check_zones.csv", index=False, encoding="utf-8-sig")
Prob.to_csv(v.DATA / "sesoi_check_zone_prob.csv", index=False, encoding="utf-8-sig")

b1 = float(D.p10_b1.mean())
R = dict(validation_titles=len(D), alloc_229=alloc.to_dict(), b0_p10=float(D.p10_b0.mean()), b1_p10=b1,
         d_mean=float(D.d.mean()), d_sd=sd, d_share_zero=float((D.d == 0).mean()),
         half_width_229_stratified=h, half_width_229_normal=float(1.96 * sd / np.sqrt(N_EVAL)), per_year=per_year,
         zones=Tab.to_dict("records"), zone_prob=Prob.to_dict("records"),
         hits_per_10_titles={str(s): s * K * 10 for s in SESOI},
         note="B1-B0 per-title spread is a stand-in for ML-B1; no model fitted, 2026 not opened")
c.save_results("sesoi_check", R)

print(f"validation titles {len(D)}, alloc {alloc.to_dict()}")
print(f"B0 {D.p10_b0.mean():.4f}  B1 {b1:.4f}  d mean {D.d.mean():+.4f}  sd {sd:.4f}  share d=0 {(D.d == 0).mean():.3f}")
print(f"half-width 229 stratified {h:.4f}  normal {1.96 * sd / np.sqrt(N_EVAL):.4f}")
print(pd.DataFrame(per_year).T.round(4).to_string())
print(Tab.to_string())
print(Prob.to_string())
