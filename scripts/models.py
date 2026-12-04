"""The four algorithms with the plan-8 search ranges. Scaling (LR, ANN) and fitting use the training rows only; no early stopping."""
import warnings
from itertools import product

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

ALGS = ["LR", "RF", "XGB", "ANN"]
GRID = {"LR": [dict(C=x) for x in (0.01, 0.1, 1)],
        "RF": [dict(max_features=a, min_samples_leaf=b) for a, b in product(("sqrt", 0.5), (50, 200))],
        "XGB": [dict(max_depth=a, n_estimators=b) for a, b in product((2, 4), (300, 800))],
        "ANN": [dict(nodes=a, alpha=b) for a, b in product((8, 16, 32), (0.01, 1))]}
SIMPLEST = {"LR": dict(C=0.01), "RF": dict(max_features="sqrt", min_samples_leaf=200),
            "XGB": dict(max_depth=2, n_estimators=300), "ANN": dict(nodes=8, alpha=1)}
SEEDS = range(5)
# Tie rule within a cell (plan 8): prefer the simpler setting = stronger regularisation, smaller model. Lower key = simpler.
SIMPLER = {"LR": lambda p: (p["C"],), "RF": lambda p: (-p["min_samples_leaf"], p["max_features"] != "sqrt"),
           "XGB": lambda p: (p["max_depth"], p["n_estimators"]), "ANN": lambda p: (p["nodes"], -p["alpha"])}
assert all(min(GRID[a], key=SIMPLER[a]) == SIMPLEST[a] for a in ALGS)


def fit_predict(alg, p, Xtr, ytr, Xte):
    """Fit on training rows, return entry scores for the test rows."""
    if alg in ("LR", "ANN"):
        sc = StandardScaler().fit(Xtr)
        Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    if alg == "LR":
        return LogisticRegression(C=p["C"], max_iter=5000).fit(Xtr, ytr).predict_proba(Xte)[:, 1]
    if alg == "RF":
        m = RandomForestClassifier(n_estimators=500, max_features=p["max_features"], min_samples_leaf=p["min_samples_leaf"], n_jobs=8, random_state=0)
        return m.fit(Xtr, ytr).predict_proba(Xte)[:, 1]
    if alg == "XGB":
        m = XGBClassifier(learning_rate=0.05, subsample=0.8, colsample_bytree=0.8, max_depth=p["max_depth"], n_estimators=p["n_estimators"],
                          tree_method="hist", n_jobs=8, random_state=0, eval_metric="logloss")
        return m.fit(Xtr, ytr).predict_proba(Xte)[:, 1]
    out = []
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ConvergenceWarning)
        for s in SEEDS:       # 30 epochs fixed: the stopping rule is switched off (n_iter_no_change > max_iter)
            m = MLPClassifier(hidden_layer_sizes=(p["nodes"],), activation="relu", solver="adam", learning_rate_init=0.001, batch_size=512,
                              max_iter=30, alpha=p["alpha"], early_stopping=False, n_iter_no_change=10_000, random_state=s)
            out.append(m.fit(Xtr, ytr).predict_proba(Xte)[:, 1])
    return np.mean(out, 0)
