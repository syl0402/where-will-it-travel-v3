"""Slide 7 example (display only): the stored feature values of the main illustrative case (Notes from the Last Row) for a few markets,
built with the same code and history rule as s6_cases.py, scored with the frozen final model. No training, no new analysis, nothing in
results.json changes. Ranks must match s6_case_ranks.parquet. Writes figures/data/s7_case_features.csv."""
import joblib
import numpy as np
import pandas as pd

import core as c
import features as f

TID = 286360
SHOW = ["SG", "JP", "BD", "QA", "AE", "MT"]

T, T26 = c.titles(), c.titles_2026()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
Y26, _ = c.load_holdout_cases(c.CASE_TOKEN, T26)   # history of 2026 titles closed before the decision date only (as in s5/s6)
cols = ["tmdb_id", "lang", "origin", "genres", "release", "closed", "qs"]
TA = pd.concat([T[cols], T26[cols]], ignore_index=True)
VA = np.vstack([c.embeddings(T.tmdb_id), c.embeddings_2026(T26.tmdb_id)])
OA = np.vstack([O, np.array([~np.isin(C, o.split("|")) for o in T26.origin])])
ctx = f.Context(TA, np.vstack([Y, Y26]), OA, VA)
k = len(T) + int(np.flatnonzero(T26.tmdb_id.to_numpy() == TID)[0])
F = f.build(ctx, np.array([k]))

M = joblib.load(c.PROC / "final_model.joblib")
F["score"] = M["model"].predict(F[M["features"]].to_numpy())
F["rank_final"] = F.score.rank(ascending=False, method="first").astype(int)
F["rank_B1"] = F.lang_hist.rank(ascending=False, method="first").astype(int)
F["rank_B0"] = F.market_pop.rank(ascending=False, method="first").astype(int)

R = pd.read_parquet(c.PROC / "s6_case_ranks.parquet")
print(R.columns.tolist())
out = F[F.market.isin(SHOW)].set_index("market").loc[SHOW]
keep = ["market_pop", "lang_hist", "country_hist", "genre_hist", "nnLG_rate", "same_lang", "same_region", "lang_reach", "genre_reach", "nnLG_reach",
        "score", "rank_B0", "rank_B1", "rank_final"]
out = out[keep].round(3)
print(out.to_string())
out.to_csv(c.ROOT / "figures/data/s7_case_features.csv")
