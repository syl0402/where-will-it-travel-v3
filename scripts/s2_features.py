"""Step 2: feature rows for development titles (2022-25) and Lady Dua (pre-release, decision date 2026-01-01).
Writes data/processed/features_dev.parquet (no outcome column), features_lead.parquet and results.json['features']."""
import json

import numpy as np
import pandas as pd

import core as c
import features as f

T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
V = c.embeddings(T.tmdb_id)
meta, EL = c.lead()
ctx = f.Context(T, Y, O, V, extra_origins=meta["origin"].split("|"), extra_genres=meta["genres"].split("|"))
dev = c.dev_index(T)
F = f.build(ctx, dev)
L = f.build_new(ctx, meta, EL)
F.to_parquet(c.PROC / "features_dev.parquet", index=False)
L.to_parquet(c.PROC / "features_lead.parquet", index=False)

cols = f.MARKET_VARS + f.TITLE_VARS
const = F.groupby("tmdb_id")[f.TITLE_VARS].nunique().max().to_dict()
R = dict(rows=len(F), titles=int(F.tmdb_id.nunique()), rows_expected=int(O[dev].sum()), nonfinite=int((~np.isfinite(F[cols])).sum().sum()),
         title_vars_constant_within_title={k: int(v) == 1 for k, v in const.items()},
         sets={k: v for k, v in f.SETS.items()}, baselines=f.BASELINES,
         summary=F[cols].describe().T[["mean", "std", "min", "50%", "max"]].round(4).to_dict("index"),
         lead=dict(rows=len(L), history_titles=int(c.history(T, pd.Timestamp(meta["qs"])).sum()),
                   top10_B0=L.sort_values(["market_pop", "market"], ascending=[False, True]).market.head(10).tolist(),
                   top10_B1=L.sort_values(["lang_hist", "market_pop", "market"], ascending=[False, False, True]).market.head(10).tolist()))
assert R["rows"] == R["rows_expected"] and R["nonfinite"] == 0 and all(R["title_vars_constant_within_title"].values())
c.save_results("features", R)
print(json.dumps({k: R[k] for k in ("rows", "titles", "nonfinite", "title_vars_constant_within_title", "lead")}, indent=1))
print(pd.DataFrame(R["summary"]).T.to_string())
