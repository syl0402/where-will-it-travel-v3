"""Step 2 checks before any real fit (plan 8, method_rationale). Writes results.json['step2_check'].
1 future invariance (strict): outcomes of titles not closed by a decision date are randomised -> that quarter's features must not change.
2 shuffled outcomes: outcome rows permuted across titles within release year (market/year totals kept before the overseas mask; the
  receiving title's own origin markets are masked, so overseas levels can shift slightly) -> I4 x 4 algorithms (simplest settings);
  pooled validation P@10 above fake B0 + 0.01 is an anomaly to investigate (not an automatic failure).
3 hand calculation: all variables of 3 random development titles recomputed with plain loops from the entry table."""
import json
import time

import numpy as np
import pandas as pd

import core as c
import features as f
import models as mo

T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
V = c.embeddings(T.tmdb_id)
dev = c.dev_index(T)
F0 = pd.read_parquet(c.PROC / "features_dev.parquet")
cols = f.MARKET_VARS + f.TITLE_VARS
R = {}

# ---- 1. future invariance ----
rng = np.random.default_rng(0)
bad = []
quarters = sorted(T.qs.iloc[dev].unique())
for q in quarters:
    Y2 = Y.copy()
    fut = (T.closed > q).to_numpy()
    Y2[fut] = rng.integers(0, 2, Y2[fut].shape)
    sub = dev[(T.qs.iloc[dev] == q).to_numpy()]
    F1 = f.build(f.Context(T, Y2, O, V), sub)
    ref = F0[F0.tmdb_id.isin(T.tmdb_id.iloc[sub])].reset_index(drop=True)
    same = F1[["tmdb_id", "market"]].equals(ref[["tmdb_id", "market"]]) and np.array_equal(F1[cols].to_numpy(), ref[cols].to_numpy())
    if not same:
        bad.append(str(q.date()))
R["future_invariance"] = dict(quarters=len(quarters), failed=bad, passed=not bad)
print("1 future invariance:", R["future_invariance"], flush=True)

# ---- 2. shuffled outcomes ----
t0 = time.time()
rng = np.random.default_rng(0)
yr = T.release.dt.year.to_numpy()
perm = np.arange(len(T))
for y in np.unique(yr):
    idx = np.flatnonzero(yr == y)
    perm[idx] = rng.permutation(idx)
Yp = Y[perm]
Fp = f.build(f.Context(T, Yp, O, V), dev)
pos = pd.Series(np.arange(len(T)), index=T.tmdb_id)
Fp["y"] = Yp[pos[Fp.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[Fp.market].to_numpy()]
X = Fp[f.SETS["I4"]].to_numpy()
out = {a: [] for a in mo.ALGS + ["B0"]}
for yv, (tr, va) in c.folds(T).items():
    mtr = Fp.tmdb_id.isin(T.tmdb_id.iloc[tr]).to_numpy()
    mva = Fp.tmdb_id.isin(T.tmdb_id.iloc[va]).to_numpy()
    V_ = Fp[mva].copy()
    out["B0"].append(f.p_at_10(V_, "market_pop"))
    for a in mo.ALGS:
        V_["s"] = mo.fit_predict(a, mo.SIMPLEST[a], X[mtr], Fp.y[mtr].to_numpy(), X[mva])
        out[a].append(f.p_at_10(V_, "s"))
    print("  fold", yv, f"{time.time() - t0:.0f}s", flush=True)
p10 = {k: float(pd.concat(v).mean()) for k, v in out.items()}
R["shuffled_outcomes"] = dict(info_set="I4", settings=mo.SIMPLEST, pooled_valid_p10=p10, threshold=p10["B0"] + 0.01,
                              anomalies=[a for a in mo.ALGS if p10[a] > p10["B0"] + 0.01], valid_titles=int(sum(len(v) for v in out["B0"])))
print("2 shuffled:", R["shuffled_outcomes"], flush=True)

# ---- 3. hand calculation (independent plain loops over the entry table) ----
E = pd.read_parquet(c.PROC / "entries_dev.parquet").groupby("tmdb_id").country_iso2.apply(set).to_dict()
info = [dict(id=int(r.tmdb_id), lang=r.lang, org=set(r.origin.split("|")), gen=set(r.genres.split("|")), rel=r.release, closed=r.closed, k=k)
        for k, r in enumerate(T.itertuples())]
for d in info:
    d["ov"] = [m for m in C if m not in d["org"]]
    d["ent"] = {m for m in E.get(d["id"], set()) if m in d["ov"]}
    d["share"] = len(d["ent"]) / len(d["ov"])


def naive(i):
    t = info[i]
    H = [d for d in info if d["closed"] <= T.qs.iloc[i]]
    pooled = sum(len(d["ent"]) for d in H) / sum(len(d["ov"]) for d in H)
    base = {m: sum(m in d["ent"] for d in H if m in d["ov"]) / sum(m in d["ov"] for d in H) for m in C}
    sbar = sum(d["share"] for d in H) / len(H)

    def rate(G, m):
        return (sum(m in d["ent"] for d in G if m in d["ov"]) + base[m]) / (sum(m in d["ov"] for d in G) + 1) / pooled

    def reach(G):
        return (sum(d["share"] for d in G) + sbar) / (len(G) + 1) / sbar

    gl = [d for d in H if d["lang"] == t["lang"]]
    go = [d for d in H if d["org"] & t["org"]]
    gg = [[d for d in H if g in d["gen"]] for g in sorted(t["gen"])]
    vi = V[i]
    cos = {d["id"]: float(V[d["k"]] @ vi) for d in H if np.isfinite(V[d["k"]]).all()} if np.isfinite(vi).all() else {}
    vals = {k: round(x, 9) for k, x in cos.items()}
    n_ok = len(vals)

    def pct(j):
        if j not in vals or n_ok < 2:
            return None
        less = sum(x < vals[j] for x in vals.values())
        eq = sum(x == vals[j] for x in vals.values())
        return (less + (eq + 1) / 2 - 1) / (n_ok - 1)

    sims = {}
    for d in H:
        L = .5 * (d["lang"] == t["lang"]) + .5 * bool(d["org"] & t["org"])
        G = len(d["gen"] & t["gen"]) / len(d["gen"] | t["gen"])
        Tp = pct(d["id"])
        sims[d["id"]] = dict(LG=(L + G) / 2, LGT=(L + G + Tp) / 3 if Tp is not None else (L + G) / 2)
    rows = []
    for m in t["ov"]:
        r = dict(market=m, market_pop=base[m] / pooled, same_lang=float(m in c.MAIN_LANG.get(t["lang"], "").split()),
                 same_region=float(c.REGION_OF[m] in {c.REGION_OF[o] for o in t["org"] if o in c.REGION_OF}),
                 lang_hist=rate(gl, m), country_hist=rate(go, m), genre_hist=np.mean([rate(g, m) for g in gg]),
                 lang_reach=reach(gl), genre_reach=np.mean([reach(g) for g in gg]))
        for name in ("LG", "LGT"):
            nb = sorted(H, key=lambda d: (-round(sims[d["id"]][name], 12), -d["rel"].value, d["id"]))[:K_DESIGN]
            r[f"nn{name}_rate"] = rate(nb, m)
            r[f"nn{name}_reach"] = np.mean([d["share"] for d in nb]) / sbar
        rows.append(r)
    return pd.DataFrame(rows)


K_DESIGN = 15                                           # design value written independently of features.K
assert f.K == K_DESIGN
pick = np.random.default_rng(0).choice(dev, 3, replace=False)
diffs = {}
for i in pick:
    a = naive(i).set_index("market")[cols]
    b = F0[F0.tmdb_id == T.tmdb_id.iloc[i]].set_index("market")[cols].loc[a.index]
    diffs[int(T.tmdb_id.iloc[i])] = float(np.abs(a.to_numpy() - b.to_numpy()).max())
R["hand_calculation"] = dict(titles=diffs, max_abs_diff=max(diffs.values()), passed=max(diffs.values()) < 1e-9)
print("3 hand calculation:", R["hand_calculation"], flush=True)

c.save_results("step2_check", R)
print(json.dumps(R, indent=1, default=str))
