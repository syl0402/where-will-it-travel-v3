"""Plan 8-9 selection rules on the Step 3 per-title results (validation titles of the three folds pooled)."""
import pandas as pd

import features as f
import models as mo

ALG_ORDER = {a: k for k, a in enumerate(mo.ALGS)}            # LR -> RF -> XGB -> ANN
INFO_ORDER = {s: k for k, s in enumerate(f.SETS)}            # I1 -> I4


def summary(v):
    """Pooled validation summary of one method: integer hit sum, P@10, AUC and NDCG (title means where defined), titles."""
    return dict(hits=int(v.hits.sum()), p10=float(v.p10.mean()), auc=float(v.auc.mean()), ndcg=float(v.ndcg.mean()), titles=int(len(v)))


def pick_setting(alg, runs):
    """runs: valid rows of one cell, all settings. Highest hit sum; exact tie -> simpler setting (models.SIMPLER)."""
    tot = runs.groupby("setting").hits.sum()
    best = tot[tot == tot.max()].index
    return min(best, key=lambda k: mo.SIMPLER[alg](mo.GRID[alg][k]))


def pick_cell(cells):
    """cells: {(info, alg): summary}. Highest hit sum; exact ties -> AUC -> NDCG -> algorithm order -> information order."""
    return min(cells, key=lambda k: (-cells[k]["hits"], -cells[k]["auc"], -cells[k]["ndcg"], ALG_ORDER[k[1]], INFO_ORDER[k[0]]))
