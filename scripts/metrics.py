"""Per-title ranking metrics (method_rationale 'Step 3·4 계산 세부'). Rows = one title x overseas market, column y = entry (0/1)."""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


def ordered(df, score):
    """Rows sorted within title by score desc, then market_pop desc, then market code (the p_at_10 tie rule), with rank 1.."""
    d = df.assign(_s=df[score]).sort_values(["tmdb_id", "_s", "market_pop", "market"], ascending=[True, False, False, True])
    return d.assign(rank=d.groupby("tmdb_id", sort=False).cumcount() + 1)


def title_metrics(df, score, y="y"):
    """DataFrame indexed by tmdb_id: hits (top-10 integer), p10, auc (NaN unless 0 < entries < markets), ndcg (NaN if no entry), n_pos."""
    d = ordered(df, score)
    g = d.groupby("tmdb_id", sort=False)
    out = pd.DataFrame({"n_pos": g[y].sum().astype(int), "n": g.size()})
    top = d[d["rank"] <= 10]
    out["hits"] = top.groupby("tmdb_id")[y].sum().reindex(out.index, fill_value=0).astype(int)
    out["p10"] = out.hits / 10
    dcg = (top[y] / np.log2(top["rank"] + 1)).groupby(top.tmdb_id).sum().reindex(out.index, fill_value=0)
    ideal = out.n_pos.clip(upper=10).map(lambda k: float(np.sum(1 / np.log2(np.arange(2, k + 2)))))
    out["ndcg"] = np.where(out.n_pos > 0, dcg / ideal.where(ideal > 0, 1), np.nan)
    ok = (out.n_pos > 0) & (out.n_pos < out.n)
    auc = {t: roc_auc_score(s[y], s["_s"]) for t, s in d[d.tmdb_id.isin(out.index[ok])].groupby("tmdb_id", sort=False)}
    out["auc"] = pd.Series(auc).reindex(out.index)
    return out.drop(columns="n")
