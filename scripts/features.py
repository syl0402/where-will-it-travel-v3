"""Step 2 features (plan 7, method_rationale 'Step 2 구현 세부 정의'). Every value for a target uses only history titles closed by its
decision date. Rates are relative to the decision-date pooled overseas entry rate; reach variables relative to the mean history share.
The outcome matrix Y is an argument so that leakage checks can rebuild features from altered outcomes."""
import numpy as np
import pandas as pd
from scipy.stats import rankdata

import core as c

K, M = 15, 1
MARKET_VARS = ["market_pop", "same_lang", "same_region", "lang_hist", "country_hist", "genre_hist", "nnLG_rate", "nnLGT_rate"]
TITLE_VARS = ["lang_reach", "genre_reach", "nnLG_reach", "nnLGT_reach"]
I1 = ["market_pop", "same_lang", "same_region", "lang_hist", "country_hist", "lang_reach"]
I2 = I1 + ["genre_hist", "genre_reach"]
SETS = {"I1": I1, "I2": I2, "I3": I2 + ["nnLG_rate", "nnLG_reach"], "I4": I2 + ["nnLGT_rate", "nnLGT_reach"]}
BASELINES = {"B0": "market_pop", "B1": "lang_hist"}            # untrained rules: rank markets by this column


class Context:
    """History arrays for one outcome matrix Y (titles x markets) over the title table T."""

    def __init__(self, T, Y, O, V, extra_origins=(), extra_genres=()):
        self.T, self.O, self.V = T, O, V
        self.C = np.array(c.markets())
        self.creg = np.array([c.REGION_OF[m] for m in self.C])
        self.YO = Y * O
        self.share = self.YO.sum(1) / O.sum(1)
        self.lang = T.lang.to_numpy()
        self.rel, self.ids = T.release.to_numpy().astype("int64"), T.tmdb_id.to_numpy()
        org = [o.split("|") for o in T.origin]
        gen = [g.split("|") for g in T.genres]
        self.ocode = sorted({x for o in org for x in o} | set(extra_origins))
        self.gcode = sorted({x for g in gen for x in g} | set(extra_genres))
        self.Org = np.array([np.isin(self.ocode, o) for o in org])
        self.Gen = np.array([np.isin(self.gcode, g) for g in gen])
        self.gsum = self.Gen.sum(1)

    def target(self, H, lang, origin, genres, emb):
        """Market-level arrays (93) and title-level scalars for a target with the given pre-release metadata and history H."""
        YO, O, S = self.YO[H], self.O[H], self.share[H]
        base = YO.sum(0) / O.sum(0)
        assert np.isfinite(base).all()
        pooled, sbar = YO.sum() / O.sum(), S.mean()

        def rate(rows):
            return (YO[rows].sum(0) + M * base) / (O[rows].sum(0) + M) / pooled

        def reach(mask):
            return (S[mask].sum() + M * sbar) / (mask.sum() + M) / sbar

        same_l = self.lang[H] == lang
        oi = np.isin(self.ocode, origin)
        same_o = (self.Org[H] & oi).any(1)
        gi = [self.Gen[H][:, self.gcode.index(g)] if g in self.gcode else np.zeros(len(H), bool) for g in dict.fromkeys(genres)]
        f = dict(market_pop=base / pooled,
                 same_lang=np.isin(self.C, c.MAIN_LANG.get(lang, "").split()).astype(float),
                 same_region=np.isin(self.creg, [c.REGION_OF[x] for x in origin if x in c.REGION_OF]).astype(float),
                 lang_hist=rate(same_l), country_hist=rate(same_o), genre_hist=np.mean([rate(g) for g in gi], 0),
                 lang_reach=reach(same_l), genre_reach=float(np.mean([reach(g) for g in gi])))
        # similar titles (same definition as EDA E7)
        L = .5 * same_l + .5 * same_o
        inter = self.Gen[H][:, np.isin(self.gcode, genres)].sum(1)
        G = inter / (self.gsum[H] + len(set(genres)) - inter)
        Tp = np.full(len(H), np.nan)
        if np.isfinite(emb).all():
            cos = self.V[H] @ emb
            ok = ~np.isnan(cos)
            if ok.sum() > 1:
                Tp[ok] = (rankdata(cos[ok].round(9)) - 1) / (ok.sum() - 1)
        for name, comps in (("nnLG", (L, G)), ("nnLGT", (L, G, Tp))):
            with np.errstate(all="ignore"):
                s = np.nan_to_num(np.nanmean(np.stack(comps), 0), nan=0.0)
            nb = np.lexsort((self.ids[H], -self.rel[H], -np.round(s, 12)))[:K]
            f[f"{name}_rate"] = rate(nb)
            f[f"{name}_reach"] = S[nb].mean() / sbar
            f[f"_{name}_ids"] = self.ids[H][nb]                 # neighbour list (cards only; not a feature)
        return f


def frame(f, tmdb_id, overseas, C):
    """Rows for the overseas markets of one target."""
    d = {"tmdb_id": tmdb_id, "market": C[overseas]}
    d.update({k: (f[k][overseas] if k in MARKET_VARS else np.full(overseas.sum(), f[k])) for k in MARKET_VARS + TITLE_VARS})
    return pd.DataFrame(d)


def build(ctx, idx):
    """Feature rows (title x overseas market) for the development titles at positions idx, each at its own decision date."""
    T, out = ctx.T, []
    org, gen = T.origin.str.split("|"), T.genres.str.split("|")
    for i in idx:
        H = c.history(T, T.qs.iloc[i])
        f = ctx.target(np.flatnonzero(H), T.lang.iloc[i], org.iloc[i], gen.iloc[i], ctx.V[i])
        out.append(frame(f, int(T.tmdb_id.iloc[i]), ctx.O[i], ctx.C))
    return pd.concat(out, ignore_index=True)


def build_new(ctx, meta, emb):
    """Feature rows for a title outside T (Lady Dua, 2026 titles) from its pre-release metadata, at its decision date."""
    H = np.flatnonzero(c.history(ctx.T, pd.Timestamp(meta["qs"])))
    origin, genres = meta["origin"].split("|"), meta["genres"].split("|")
    f = ctx.target(H, meta["lang"], origin, genres, np.asarray(emb, float))
    return frame(f, int(meta["tmdb_id"]), ~np.isin(ctx.C, origin), ctx.C)


def hits_at_10(df, score, y="y"):
    """Per-title integer hits in the top 10 (same order as p_at_10). Exact ties between settings or cells are judged on the sum."""
    d = df.assign(_s=df[score]).sort_values(["tmdb_id", "_s", "market_pop", "market"], ascending=[True, False, False, True])
    return d.groupby("tmdb_id", sort=False).head(10).groupby("tmdb_id")[y].sum().astype(int)


def p_at_10(df, score, y="y"):
    """Per-title P@10: order by score desc, then market_pop desc, then market code. Zero-entry titles included."""
    d = df.assign(_s=df[score]).sort_values(["tmdb_id", "_s", "market_pop", "market"], ascending=[True, False, False, True])
    return d.groupby("tmdb_id", sort=False).head(10).groupby("tmdb_id")[y].sum() / 10
