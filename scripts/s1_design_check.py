"""Two design checks before Step 2 is fixed (method_rationale, written before running). Descriptive; no model is fitted.
1. Does dividing rate features by the decision-date overall rate reduce the train -> validation shift?
2. Is shrinkage m=1 unstable for languages / origins with little history?
Writes results.json['design_check'] and figures/data/design_check_*.csv."""
import numpy as np
import pandas as pd

import core as c
import eda_util as u
import viz_style as v

T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
dev = c.dev_index(T)
yr = T.release.dt.year.to_numpy()
lang = T.lang.to_numpy()
org = [set(o.split("|")) for o in T.origin]
MS = [1, 5, 20]
SPARSE = 20

# Features of every development title at its own decision date.
n = len(T)
pop_raw, lh_raw, pooled = np.full((n, len(C)), np.nan), np.full((n, len(C)), np.nan), np.full(n, np.nan)
rows = []
for a, i in enumerate(dev):
    H = np.flatnonzero(c.history(T, T.qs.iloc[i]))
    base = u.market_rate(Y, O, H)
    pooled[i] = (Y[H] * O[H]).sum() / O[H].sum()
    same_l = H[lang[H] == lang[i]]
    same_o = H[[bool(org[j] & org[i]) for j in H]]
    pop_raw[i], lh_raw[i] = base, u.shrunk_rate(Y, O, same_l, base, 1)
    r = dict(i=i, year=yr[i], n_lang=len(same_l), n_origin=len(same_o))
    for name, S in (("lang", same_l), ("origin", same_o)):
        for m in MS:
            x = u.shrunk_rate(Y, O, S, base, m)
            r[f"auc_{name}_m{m}"] = u.auc_title(x, Y[i], O[i])
            # leave-one-out stability for sparse titles: worst-case rank agreement after dropping one history title
            if 2 <= len(S) < SPARSE:
                sy, so = (Y[S] * O[S]).sum(0), O[S].sum(0)
                rr = [u.rho(x[O[i]], ((sy - Y[j] * O[j] + m * base) / (so - O[j] + m))[O[i]]) for j in S]
                r[f"loo_{name}_m{m}"] = np.nanmin(rr) if np.isfinite(rr).any() else np.nan
    rows.append(r)
    if a % 200 == 0:
        print(a, "of", len(dev), flush=True)
D = pd.DataFrame(rows)
R = {}

# ---- Check 1: shift between training and validation titles, raw vs relative ----
rel = {"market_pop": (pop_raw, pop_raw / pooled[:, None]), "lang_hist": (lh_raw, lh_raw / pooled[:, None])}
c1 = []
for y, (tr, va) in c.folds(T).items():
    for name, (raw, rv) in rel.items():
        for form, X in (("raw", raw), ("relative", rv)):
            a_tr, a_va = X[tr][O[tr]], X[va][O[va]]
            c1.append(dict(fold=y, feature=name, form=form, mean_ratio=float(a_va.mean() / a_tr.mean()),
                           share_above_train_p95=float((a_va > np.percentile(a_tr, 95)).mean())))
C1 = pd.DataFrame(c1)
piv = C1.pivot_table(index=["fold", "feature"], columns="form", values=["mean_ratio", "share_above_train_p95"])
closer = ((piv["mean_ratio"]["relative"] - 1).abs() < (piv["mean_ratio"]["raw"] - 1).abs()) & \
         ((piv["share_above_train_p95"]["relative"] - .05).abs() < (piv["share_above_train_p95"]["raw"] - .05).abs())
R["check1_relative"] = dict(table=C1.round(4).to_dict("records"), mitigated_all=bool(closer.all()),
                            mitigated_by_fold_feature={f"{k[0]}_{k[1]}": bool(x) for k, x in closer.items()})
C1.round(4).to_csv(v.DATA / "design_check_1_relative.csv", index=False, encoding="utf-8-sig")

# ---- Check 2: shrinkage m in sparse groups ----
ok = D.auc_lang_m1.notna()                                # 0 < entries < markets


def group(name, cut):
    g = D[ok & (D[f"n_{name}"] < cut)]
    out = dict(titles=int(len(g)), auc={m: float(g[f"auc_{name}_m{m}"].mean()) for m in MS})
    d = (g[f"auc_{name}_m1"] - g[f"auc_{name}_m5"]).to_numpy()
    out["diff_m1_minus_m5"] = dict(mean=float(d.mean()), ci=u.boot_mean(d, g.year.to_numpy()) if len(g) > 1 else None)
    if cut == SPARSE:
        out["loo_min_rho"] = {m: float(g[f"loo_{name}_m{m}"].mean()) for m in MS}
    best = max(out["auc"].values())
    out["rule_m"] = min(m for m in MS if out["auc"][m] >= best - .005)
    return out


R["check2_shrinkage"] = {f"{name}_under{cut}": group(name, cut) for name in ("lang", "origin") for cut in (SPARSE, 5)}
R["check2_shrinkage"]["all_titles_auc"] = {name: {m: float(D[ok][f"auc_{name}_m{m}"].mean()) for m in MS} for name in ("lang", "origin")}
R["check2_shrinkage"]["rule_m"] = max(R["check2_shrinkage"][f"{nm}_under{SPARSE}"]["rule_m"] for nm in ("lang", "origin"))
pd.DataFrame([dict(group=k, titles=g["titles"], **{f"auc_m{m}": g["auc"][m] for m in MS}, diff_m1_m5=g["diff_m1_minus_m5"]["mean"],
                   **{f"loo_m{m}": g.get("loo_min_rho", {}).get(m) for m in MS}, rule_m=g["rule_m"])
              for k, g in R["check2_shrinkage"].items() if isinstance(g, dict) and "titles" in g]
             ).round(4).to_csv(v.DATA / "design_check_2_shrinkage.csv", index=False, encoding="utf-8-sig")

c.save_results("design_check", R)
print(C1.round(3).to_string())
print("mitigated_all:", R["check1_relative"]["mitigated_all"])
for k, g in R["check2_shrinkage"].items():
    print(k, g)
