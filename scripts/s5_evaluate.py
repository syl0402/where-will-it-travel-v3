"""Step 5 (plan 10, method_rationale 'Step 5 계산 세부'): the one evaluation of the final model and B0/B1 on the 229 titles of 2026 Jan-Sep,
Lady Dua's I1-I4 rankings, auxiliary cases and cards. Only this script calls core.load_holdout(), once.
  python scripts/s5_evaluate.py --dry OUTDIR   pipeline test on random fake outcomes (no outcome file read, nothing saved in the project)
  python scripts/s5_evaluate.py                the real evaluation (refused if results.json already has 's5')"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

import core as c
import features as f
import metrics as me
import models as mo

DRY = "--dry" in sys.argv
OUT = Path(sys.argv[sys.argv.index("--dry") + 1]) if DRY else c.PROC
J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
SEL = J["selection"]

# ---- the frozen selection: committed, model file unchanged ----
head = json.loads(subprocess.run(["git", "show", "HEAD:results/results.json"], capture_output=True, text=True, encoding="utf-8",
                                 cwd=c.ROOT, check=True).stdout)
assert head.get("selection") == SEL, "selection in results.json must be committed before the evaluation"
MF = c.ROOT / SEL["model_file"]
assert hashlib.sha256(MF.read_bytes()).hexdigest() == SEL["model_sha256"], "final model file changed"
FM = joblib.load(MF)
assert FM["features"] == SEL["features"] == f.SETS[SEL["info"]]

# ---- tables: development + 2026 (metadata), outcomes ----
T = c.titles()
T26 = c.titles_2026()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
Y26, AV = c.load_holdout(c.FINAL_TOKEN, T26, dry=DRY)
O26 = np.array([~np.isin(C, o.split("|")) for o in T26.origin])
cols = ["tmdb_id", "lang", "origin", "genres", "release", "closed", "qs"]
TA = pd.concat([T[cols], T26[cols]], ignore_index=True)
VA = np.vstack([c.embeddings(T.tmdb_id), c.embeddings_2026(T26.tmdb_id)])
idx26 = np.arange(len(T), len(TA))
OA = np.vstack([O, O26])
ctx = f.Context(TA, np.vstack([Y, Y26]), OA, VA)
F = f.build(ctx, idx26)
R = dict(dry_run=DRY, titles=len(T26), by_quarter={int(q): int(n) for q, n in T26.release.dt.quarter.value_counts().sort_index().items()},
         missing_origin=T26.tmdb_id[T26.origin.eq("")].astype(int).tolist())

# leakage checks: Q1 features do not depend on 2026 outcomes; Lady Dua equals the stored pre-release rows
F0 = f.build(f.Context(TA, np.vstack([Y, np.zeros_like(Y26)]), OA, VA), idx26[(T26.qs == "2026-01-01").to_numpy()])
fc = f.MARKET_VARS + f.TITLE_VARS
q1 = F[F.tmdb_id.isin(F0.tmdb_id)].reset_index(drop=True)
R["check_q1_independent_of_2026"] = bool(q1[["tmdb_id", "market"]].equals(F0[["tmdb_id", "market"]]) and np.array_equal(q1[fc].to_numpy(), F0[fc].to_numpy()))
LEAD = pd.read_parquet(c.PROC / "features_lead.parquet")
ld = F[F.tmdb_id == c.LEAD_ID].reset_index(drop=True)
R["check_lead_equals_prerelease"] = bool(np.array_equal(ld[fc].to_numpy(), LEAD[fc].to_numpy()) and ld.market.equals(LEAD.market))
assert R["check_q1_independent_of_2026"] and R["check_lead_equals_prerelease"]

pos = pd.Series(np.arange(len(T26)), index=T26.tmdb_id)
F["y"] = Y26[pos[F.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[F.market].to_numpy()]
F["ML"] = FM["model"].predict(F[FM["features"]].to_numpy())
F["B0"], F["B1"] = F.market_pop, F.lang_hist
METHODS = ["ML", "B0", "B1"]
PT = {m: me.title_metrics(F, m).reindex(T26.tmdb_id) for m in METHODS}
H = pd.DataFrame({m: PT[m].hits for m in METHODS}).astype(int)
n_pos = PT["ML"].n_pos
quarter = T26.release.dt.quarter.to_numpy()


def boot(sel):
    """Row indices of 2,000 quarter-stratified title resamples within the rows selected by the boolean mask sel."""
    rng = np.random.default_rng(0)
    g = [np.flatnonzero(sel & (quarter == q)) for q in (1, 2, 3)]
    return np.concatenate([x[rng.integers(0, len(x), (2000, len(x)))] for x in g if len(x)], axis=1)


def ci(hits, idx):
    m = hits[idx].sum(1) / (10 * idx.shape[1])
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def verdict(lo, hi):
    return "higher confirmed" if lo > 0 else ("lower confirmed" if hi < 0 else "no evidence of a difference")


def block(sel):
    """P@10 of the three methods and ML - B1, ML - B0 with quarter-stratified intervals on the selected titles."""
    idx = boot(sel)
    out = dict(titles=int(sel.sum()), ceiling=float((n_pos[sel].clip(upper=10) / 10).mean()))
    for m in METHODS:
        out[m] = dict(p10=float(H[m][sel].sum() / (10 * sel.sum())), ci=ci(H[m].to_numpy(), idx))
    for b in ("B1", "B0"):
        d = (H["ML"] - H[b]).to_numpy()
        lo, hi = ci(d, idx)
        out[f"ML_minus_{b}"] = dict(diff=float(d[sel].sum() / (10 * sel.sum())), ci=[lo, hi], reading=verdict(lo, hi))
    return out


ALL = np.ones(len(T26), bool)
main = block(ALL)
for m in METHODS:
    main[m].update(auc=float(PT[m].auc.mean()), ndcg=float(PT[m].ndcg.mean()), hits_total=int(H[m].sum()),
                   achievement=main[m]["p10"] / main["ceiling"])
main["no_entry_share"] = float((n_pos == 0).mean())
main["quarters"] = {int(q): dict(titles=int((quarter == q).sum()), ceiling=float((n_pos[quarter == q].clip(upper=10) / 10).mean()),
                                 **{m: float(H[m][quarter == q].sum() / (10 * (quarter == q).sum())) for m in METHODS}) for q in (1, 2, 3)}
R["evaluation"] = main
lang = T26.lang.where(T26.lang.isin(["en", "ko", "es", "ja"]), "other").to_numpy()
R["language_groups"] = {g: block(lang == g) for g in ["en", "ko", "es", "ja", "other"]}
known = (quarter <= 2) & AV.isin(["Yes", "No"]).to_numpy()
R["availability_sensitivity"] = dict(note="2026 Q1-Q2 titles with known availability; same predictions re-aggregated",
                                     no_titles=int((known & (AV == "No").to_numpy()).sum()),
                                     with_no=block(known), without_no=block(known & (AV != "No").to_numpy()))

# ---- Lady Dua: I1-I4 LR models (cell settings from Step 3) on the final training titles ----
FD = pd.read_parquet(c.PROC / "features_dev.parquet")
pos_d = pd.Series(np.arange(len(T)), index=T.tmdb_id)
FD["y"] = Y[pos_d[FD.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[FD.market].to_numpy()]
ftr = FD.tmdb_id.isin(T.tmdb_id[T.release.between(c.DEV_START, c.DEV_END) & (T.closed <= pd.Timestamp("2026-01-01"))]).to_numpy()
assert ftr.sum() == SEL["final_training"]["rows"]
alg = SEL["alg"]
L = F[F.tmdb_id == c.LEAD_ID].copy()
for info, fcols in f.SETS.items():
    p = J["s3"]["cells"][f"{info}-{alg}"]["setting"]
    L[info] = mo.fit(alg, p, FD.loc[ftr, fcols].to_numpy(), FD.y[ftr].to_numpy()).predict(L[fcols].to_numpy())
assert np.allclose(L[SEL["info"]], L["ML"], rtol=0, atol=1e-12), "the I-model of the selected cell must equal the final model"
REG = {m: r for m, r in c.REGION_OF.items()}


def top10(d, score):
    o = me.ordered(d, score).head(10)
    return [dict(rank=int(r["rank"]), market=r.market, region=REG[r.market], hit=int(r.y)) for _, r in o.iterrows()]


names = pd.concat([c.titles()[["tmdb_id", "name", "release"]], T26[["tmdb_id", "name", "release"]]]).set_index("tmdb_id")


def neighbours(i, k=3):
    t = TA.iloc[i]
    fx = ctx.target(np.flatnonzero(c.history(TA, t.qs)), t.lang, t.origin.split("|"), t.genres.split("|"), VA[i])
    return [dict(tmdb_id=int(x), name=names.name[x], release=str(names.release[x].date())) for x in fx["_nnLG_ids"][:k]]


def card(tid, d):
    i = len(T) + int(pos[tid])
    t = T26.iloc[int(pos[tid])]
    return dict(tmdb_id=int(tid), name=t["name"], original_name=t.original_name, lang=t.lang, origin=t.origin, genres=t.genres,
                release=str(t.release.date()), poster=t.poster, overseas_markets=int(OA[i].sum()), entries=int(n_pos[tid]),
                ceiling=float(min(n_pos[tid], 10) / 10), similar=neighbours(i),
                top10={m: top10(d, m) for m in d.columns if m in ("B0", "B1", "ML", "I1", "I2", "I3", "I4")},
                hits={m: int(me.title_metrics(d, m).hits.iloc[0]) for m in d.columns if m in ("B0", "B1", "ML", "I1", "I2", "I3", "I4")})


p10 = H["ML"] / 10
lead = card(c.LEAD_ID, L)
lv = p10[c.LEAD_ID]
lead["percentile_ML_p10"] = float(((p10 < lv).sum() + (p10 == lv).sum() / 2) / len(p10))
R["lead"] = lead
L.to_parquet(OUT / "s5_lead_scores.parquet", index=False)

# ---- auxiliary cases: not US-English, 10-60 overseas entries, poster, not Lady Dua; nearest to ML P@10 quartiles ----
us_en = (T26.lang == "en") & T26.origin.str.split("|").apply(lambda o: "US" in o)
cand = T26[~us_en & n_pos.between(10, 60).to_numpy() & T26.poster.notna() & (T26.tmdb_id != c.LEAD_ID)].copy()
cand["p10"] = p10[cand.tmdb_id].to_numpy()
qs = np.quantile(p10, [.25, .5, .75])
aux, used = [], set()
for q in qs:
    pool = cand[~cand.tmdb_id.isin(used)].assign(dist=lambda d: (d.p10 - q).abs())
    pick = pool.sort_values(["dist", "release", "tmdb_id"], ascending=[True, False, True]).iloc[0]
    used.add(pick.tmdb_id)
    aux.append(dict(quantile_value=float(q), **card(pick.tmdb_id, F[F.tmdb_id == pick.tmdb_id][["tmdb_id", "market", "market_pop", "y", "ML", "B0", "B1"]])))
R["aux_cases"] = dict(candidates=len(cand), quantiles=[.25, .5, .75], cases=aux)

per = pd.concat({m: PT[m][["hits", "p10", "auc", "ndcg", "n_pos"]] for m in METHODS}, axis=1)
per.columns = [f"{a}_{b}" for a, b in per.columns]
per = per.reset_index().merge(T26[["tmdb_id", "name", "lang", "release"]], on="tmdb_id")
per.to_parquet(OUT / "s5_titles.parquet", index=False)

if DRY:
    (OUT / "s5_dry.json").write_text(json.dumps(R, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
else:
    c.save_results("s5", R)
print(json.dumps({k: R[k] for k in ("dry_run", "titles", "by_quarter", "check_q1_independent_of_2026", "check_lead_equals_prerelease")}, indent=1))
print(json.dumps(R["evaluation"], indent=1, default=str)[:3000])
print("lead hits", R["lead"]["hits"], "percentile", R["lead"]["percentile_ML_p10"])
print("aux", [(a["name"], a["entries"]) for a in aux])
