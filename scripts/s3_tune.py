"""Step 3 tuning: every setting of the 16 cells (68 settings) on the three rolling-origin folds.
Each fit uses the fold's Train rows only; Train and Validation titles are scored. Per-title metrics are checkpointed per cell
to data/processed/s3_runs/{info}_{alg}.parquet (rerun skips finished cells). Baselines B0/B1 go to s3_runs/baselines.parquet."""
import sys
import time

import numpy as np
import pandas as pd

import core as c
import features as f
import metrics as me
import models as mo

OUT = c.PROC / "s3_runs"
OUT.mkdir(exist_ok=True)
T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
F = pd.read_parquet(c.PROC / "features_dev.parquet")
pos = pd.Series(np.arange(len(T)), index=T.tmdb_id)
F["y"] = Y[pos[F.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[F.market].to_numpy()]
FOLDS = {yv: (F.tmdb_id.isin(T.tmdb_id.iloc[tr]).to_numpy(), F.tmdb_id.isin(T.tmdb_id.iloc[va]).to_numpy()) for yv, (tr, va) in c.folds(T).items()}


def tag(m, **k):
    return m.reset_index().assign(**k)


if not (OUT / "baselines.parquet").exists():
    rows = [tag(me.title_metrics(F[mva], col), method=b, fold=yv, part="valid")
            for b, col in f.BASELINES.items() for yv, (_, mva) in FOLDS.items()]
    pd.concat(rows).to_parquet(OUT / "baselines.parquet", index=False)

only = sys.argv[1:]                                   # optional: restrict to algorithms, e.g. "RF"
t0 = time.time()
for info, cols in f.SETS.items():
    X = F[cols].to_numpy()
    for alg in mo.ALGS:
        path = OUT / f"{info}_{alg}.parquet"
        if path.exists() or (only and alg not in only):
            continue
        rows = []
        for k, p in enumerate(mo.GRID[alg]):
            for yv, (mtr, mva) in FOLDS.items():
                model = mo.fit(alg, p, X[mtr], F.y[mtr].to_numpy())
                for part, m in (("train", mtr), ("valid", mva)):
                    d = F.loc[m, ["tmdb_id", "market", "market_pop", "y"]].assign(s=model.predict(X[m]))
                    rows.append(tag(me.title_metrics(d, "s"), info=info, alg=alg, setting=k, fold=yv, part=part))
            v = pd.concat([r for r in rows if r.setting.iat[0] == k and r.part.iat[0] == "valid"])
            print(f"{info} {alg} {p} valid P@10 {v.p10.mean():.4f}  [{time.time() - t0:.0f}s]", flush=True)
        pd.concat(rows).to_parquet(path, index=False)
print("done", f"{time.time() - t0:.0f}s", flush=True)
