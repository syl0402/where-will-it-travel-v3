"""Step 4 (plan 9): apply the fixed selection rule to the Step 3 cells, then retrain the selected cell once on the final training
titles (released 2022-25 and closed by 2026-01-01; features at each title's own decision date). Saves the model to
data/processed/final_model.joblib and settings, features and the file hash to results.json['selection']. No 2026 data is read."""
import hashlib
import json

import joblib
import numpy as np
import pandas as pd

import core as c
import features as f
import models as mo
import selection as se

J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
S3 = J["s3"]["cells"]
cells = {(i, a): {k: S3[f"{i}-{a}"][k] for k in ("hits", "p10", "auc", "ndcg")} for i in f.SETS for a in mo.ALGS}
info, alg = se.pick_cell(cells)
name = f"{info}-{alg}"
assert name == J["s3"]["best"]["cell"]
p = S3[name]["setting"]
ranking = sorted(cells, key=lambda k: (-cells[k]["hits"], -cells[k]["auc"], -cells[k]["ndcg"], se.ALG_ORDER[k[1]], se.INFO_ORDER[k[0]]))

T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
F = pd.read_parquet(c.PROC / "features_dev.parquet")
pos = pd.Series(np.arange(len(T)), index=T.tmdb_id)
F["y"] = Y[pos[F.tmdb_id].to_numpy(), pd.Series(np.arange(len(C)), index=C)[F.market].to_numpy()]
final = T.release.between(c.DEV_START, c.DEV_END) & (T.closed <= pd.Timestamp("2026-01-01"))
ids = set(T.tmdb_id[final])
m = F.tmdb_id.isin(ids).to_numpy()
cols = f.SETS[info]
model = mo.fit(alg, p, F.loc[m, cols].to_numpy(), F.y[m].to_numpy())
path = c.PROC / "final_model.joblib"
joblib.dump(dict(info=info, alg=alg, setting=p, features=cols, model=model), path)
sha = hashlib.sha256(path.read_bytes()).hexdigest()
R = dict(cell=name, info=info, alg=alg, setting=p, features=cols, rule="highest pooled validation P@10 (integer hit sum over 799 titles); "
         "exact ties -> AUC -> NDCG -> LR,RF,XGB,ANN -> I1..I4", tie=J["s3"]["best"]["tie"],
         ranking=[f"{i}-{a}" for i, a in ranking], valid=cells[(info, alg)], runner_up=dict(cell="-".join(ranking[1]), **cells[ranking[1]]),
         final_training=dict(titles=len(ids), rows=int(m.sum()), closed_by="2026-01-01", release=f"{c.DEV_START}..{c.DEV_END}"),
         model_file=str(path.relative_to(c.ROOT)).replace("\\", "/"), model_sha256=sha, holdout_read=False)
c.save_results("selection", R)
print(json.dumps(R, indent=1, default=str))
