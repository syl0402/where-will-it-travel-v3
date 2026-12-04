"""Illustrative case screening (decision_log 2026-12-04, after the frozen Step 5 evaluation). For every 2026 title: top 10 markets and hits
under B0, B1 and the I1-I4 LR models used for the Lady Dua figure (same models as s5), plus the final model's percentile.
Per-title description only: no aggregate of the I-models over the 229 titles is computed or reported, and nothing here changes s5.
Writes data/processed/s6_case_screen.parquet (one row per title) and s6_case_lists.json (top-10 lists)."""
import json

import numpy as np
import pandas as pd

import core as c
import features as f
import metrics as me
import models as mo

J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
SEL = J["selection"]
T, T26 = c.titles(), c.titles_2026()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
Y26, _ = c.load_holdout_cases(c.CASE_TOKEN, T26)
cols = ["tmdb_id", "lang", "origin", "genres", "release", "closed", "qs"]
TA = pd.concat([T[cols], T26[cols]], ignore_index=True)
VA = np.vstack([c.embeddings(T.tmdb_id), c.embeddings_2026(T26.tmdb_id)])
OA = np.vstack([O, np.array([~np.isin(C, o.split("|")) for o in T26.origin])])
ctx = f.Context(TA, np.vstack([Y, Y26]), OA, VA)
F = f.build(ctx, np.arange(len(T), len(TA)))
pos = pd.Series(np.arange(len(T26)), index=T26.tmdb_id)
F["y"] = Y26[pos[F.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[F.market].to_numpy()]
F["B0"], F["B1"] = F.market_pop, F.lang_hist

# I1-I4 with the selected algorithm and each cell's Step 3 setting, trained once on the final training titles (as in s5)
FD = pd.read_parquet(c.PROC / "features_dev.parquet")
pd_ = pd.Series(np.arange(len(T)), index=T.tmdb_id)
FD["y"] = Y[pd_[FD.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[FD.market].to_numpy()]
ftr = FD.tmdb_id.isin(T.tmdb_id[T.release.between(c.DEV_START, c.DEV_END) & (T.closed <= pd.Timestamp("2026-01-01"))]).to_numpy()
for info, fc in f.SETS.items():
    p = J["s3"]["cells"][f"{info}-{SEL['alg']}"]["setting"]
    F[info] = mo.fit(SEL["alg"], p, FD.loc[ftr, fc].to_numpy(), FD.y[ftr].to_numpy()).predict(F[fc].to_numpy())

# must reproduce the frozen evaluation exactly (final model = selected I-cell)
S5 = pd.read_parquet(c.PROC / "s5_titles.parquet").set_index("tmdb_id")
H = {m: me.title_metrics(F, m).hits.reindex(T26.tmdb_id) for m in ["B0", "B1", "I1", "I2", "I3", "I4"]}
assert (H[SEL["info"]].to_numpy() == S5.ML_hits.reindex(T26.tmdb_id).to_numpy()).all()
assert (H["B0"].to_numpy() == S5.B0_hits.reindex(T26.tmdb_id).to_numpy()).all() and (H["B1"].to_numpy() == S5.B1_hits.reindex(T26.tmdb_id).to_numpy()).all()

n_pos = F.groupby("tmdb_id").y.sum().reindex(T26.tmdb_id)
ml = H[SEL["info"]]
pct = ml.map(lambda v: ((ml < v).sum() + (ml == v).sum() / 2) / len(ml))
out = T26[["tmdb_id", "name", "original_name", "lang", "origin", "genres", "release", "poster"]].copy()
out["overseas_markets"] = OA[len(T):].sum(1)
out["entries"] = n_pos.to_numpy().astype(int)
for m, h in H.items():
    out[f"hits_{m}"] = h.to_numpy().astype(int)
out["final_percentile"] = pct.to_numpy()
out.to_parquet(c.PROC / "s6_case_screen.parquet", index=False)
lists = {int(t): {m: [(r.market, int(r.y)) for r in me.ordered(d, m).head(10).itertuples()] for m in H}
         for t, d in F.groupby("tmdb_id")}
(c.PROC / "s6_case_lists.json").write_text(json.dumps(lists), encoding="utf-8")
print("reproduced s5 hits exactly; titles", len(out))

# ---- chosen cases (decision_log 2026-12-04): cards, similar titles, full rankings ----
CASES = {286360: dict(role="main", basis="chosen after the 2026 results for clarity (illustrative case study)"),
         290720: dict(role="support", basis="pre-registered auxiliary case (s5 rule, 75% quantile)"),
         313995: dict(role="support", basis="chosen after the 2026 results for clarity (illustrative case study)"),
         315595: dict(role="counterexample", basis="pre-registered auxiliary case (s5 rule, 25% quantile)"),
         332282: dict(role="kept", basis="pre-registered auxiliary case (s5 rule, 50% quantile); kept, not shown"),
         c.LEAD_ID: dict(role="kept", basis="pre-registered lead case (plan 10); kept, figures in s5")}
names = pd.concat([T[["tmdb_id", "name", "lang", "genres", "release"]], T26[["tmdb_id", "name", "lang", "genres", "release"]]]).set_index("tmdb_id")
reach = pd.Series(ctx.YO.sum(1), index=TA.tmdb_id)                       # overseas entries of every title (history use only)
REG = c.REGION_OF
cards, ranks = {}, []
for tid, meta in CASES.items():
    i = len(T) + int(pos[tid])
    t = TA.iloc[i]
    fx = ctx.target(np.flatnonzero(c.history(TA, t.qs)), t.lang, t.origin.split("|"), t.genres.split("|"), VA[i])
    sim = {k: [dict(tmdb_id=int(x), name=names.name[x], lang=names.lang[x], genres=names.genres[x], release=str(names.release[x].date()),
                    overseas_entries=int(reach[x])) for x in fx[f"_{k}_ids"][:5]] for k in ("nnLG", "nnLGT")}
    d = F[F.tmdb_id == tid]
    top = {}
    for m in H:
        o = me.ordered(d, m)
        ranks.append(o[["market", "rank", "y"]].assign(tmdb_id=tid, method=m))
        top[m] = [dict(rank=int(r["rank"]), market=r.market, region=REG[r.market], hit=int(r.y)) for _, r in o.head(10).iterrows()]
    r = out.set_index("tmdb_id").loc[tid]
    cards[str(tid)] = dict(**meta, tmdb_id=tid, name=r["name"], original_name=r.original_name, lang=r.lang, origin=r.origin, genres=r.genres,
                           release=str(r.release.date()), decision_date=str(t.qs.date()), poster=r.poster, overseas_markets=int(r.overseas_markets),
                           entries=int(r.entries), ceiling=min(int(r.entries), 10), hits={m: int(r[f"hits_{m}"]) for m in H},
                           final_model=SEL["info"], final_percentile=float(r.final_percentile), similar=sim, top10=top,
                           entered_markets=sorted(d.market[d.y == 1]))
pd.concat(ranks).to_parquet(c.PROC / "s6_case_ranks.parquet", index=False)
c.save_results("illustrative_cases", dict(note="Illustrative only: chosen or shown after the frozen 2026 evaluation; not evidence of performance. "
                                               "No I1-I4 aggregate over the 229 titles is computed. s5 is unchanged.", cases=cards))
print("cases saved:", {k: v["name"] for k, v in cards.items()})
