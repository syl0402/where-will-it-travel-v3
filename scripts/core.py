"""Shared loading for v3 (plan 3-5). Titles and outcomes are kept apart; the 2026 holdout opens only through load_holdout()."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROC, HOLD = ROOT / "data/processed", ROOT / "data/holdout_2026"
RESULTS = ROOT / "results/results.json"
HIST_START, DEV_START, DEV_END = "2021-07-01", "2022-01-01", "2025-12-31"
FOLDS = {2023: "2023-01-01", 2024: "2024-01-01", 2025: "2025-01-01"}   # validation year -> training titles closed by
FINAL_TOKEN = "s5_evaluate: selection frozen and committed"
LEAD_ID = 273977                                                        # Lady Dua (The Art of Sarah), 2026-02-13

# General knowledge, no outcomes: main language(s) spoken in each market, and a broad region per market.
MAIN_LANG = {"en": "AU BS CA GB IE JM KE MU MT NZ NG SG TT US ZA IN PK LK PH", "es": "AR BO CL CO CR DO EC SV GT HN MX NI PA PY PE ES UY VE",
             "pt": "BR PT", "fr": "FR BE CH GP LU MQ NC RE CA", "de": "AT DE CH LU", "it": "IT CH", "nl": "NL BE", "ja": "JP", "ko": "KR",
             "hi": "IN", "ar": "AE BH EG JO KW LB MA OM QA SA", "tr": "TR", "pl": "PL", "sv": "SE", "da": "DK", "no": "NO", "nb": "NO",
             "fi": "FI", "zh": "TW HK SG", "cn": "HK", "th": "TH", "id": "ID", "ms": "MY", "vi": "VN", "tl": "PH", "el": "GR CY", "he": "IL",
             "hu": "HU", "cs": "CZ", "ro": "RO", "uk": "UA", "bn": "BD", "ur": "PK", "ta": "LK", "is": "IS", "zu": "ZA", "af": "ZA", "sk": "SK",
             "bg": "BG", "hr": "HR", "sr": "RS", "sl": "SI", "lt": "LT", "lv": "LV", "et": "EE", "sw": "KE"}
REGION = {"LatAm": "AR BO BR CL CO CR DO EC SV GT HN MX NI PA PY PE UY VE BS JM TT GP MQ", "NorthAm": "US CA",
          "Europe": "AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LT LU MT NL NO PL PT RO RS SK SI ES SE CH UA GB",
          "MENA": "AE BH EG IL JO KW LB MA OM QA SA TR", "SAsia": "BD IN LK MV PK", "EAsia": "HK ID JP KR MY PH SG TH TW VN CN",
          "SSA": "KE MU NG ZA RE", "Oceania": "AU NZ NC"}
REGIONS = list(REGION)
REGION_OF = {c: r for r, s in REGION.items() for c in s.split()}


def week_end(d):
    """Sunday on or after the date (chart weeks end on Sunday)."""
    return d + pd.to_timedelta((6 - d.dt.weekday) % 7, unit="D")


def markets():
    return json.loads((PROC / "markets.json").read_text(encoding="utf-8"))


def titles():
    """Development titles 2021H2-2025 (history + development). No outcome columns."""
    return pd.read_parquet(PROC / "titles_dev.parquet")


def outcomes(T, C=None):
    """Y (titles x markets) 0/1 entry within 8 weeks, and O (overseas mask: origin countries left out)."""
    C = C or markets()
    E = pd.read_parquet(PROC / "entries_dev.parquet")
    Y = (E.assign(v=1).pivot_table(index="tmdb_id", columns="country_iso2", values="v", fill_value=0)
         .reindex(index=T.tmdb_id, columns=C, fill_value=0).to_numpy(float))
    O = np.array([~np.isin(C, o.split("|")) for o in T.origin])
    return Y, O


def history(T, qs):
    """Titles usable as history for a decision made on qs (closed by then)."""
    H = (T.closed <= qs).to_numpy()
    assert (T.release[H] < qs).all()
    return H


def dev_index(T):
    return np.flatnonzero(T.release.between(DEV_START, DEV_END).to_numpy())


def folds(T):
    """Rolling-origin folds: {year: (train idx, valid idx)}. Training starts 2022; 2021H2 is history only."""
    out = {}
    for y, c in FOLDS.items():
        tr = T.release.between(DEV_START, f"{y - 1}-12-31") & (T.closed <= c)
        out[y] = (np.flatnonzero(tr.to_numpy()), np.flatnonzero(T.release.between(f"{y}-01-01", f"{y}-12-31").to_numpy()))
    return out


def embeddings(ids):
    """Stored synopsis embeddings (unit length); NaN row for an empty synopsis."""
    E = pd.read_parquet(ROOT / "data/source/embeddings.parquet").set_index("tmdb_id").drop(columns="text_sha256")
    return E.reindex(list(ids)).to_numpy(float)


def lead():
    """Lady Dua: pre-release metadata and stored embedding only (no outcome)."""
    meta = json.loads((PROC / "lead_2026.json").read_text(encoding="utf-8"))
    return meta, np.load(PROC / "lead_2026_embedding.npy")


def titles_2026():
    """2026 evaluation titles (Jan-Sep), development sample conditions, metadata columns only (no charted, no rep_*)."""
    S = pd.read_parquet(HOLD / "titles_2026.parquet", columns=["tmdb_id", "name", "original_name", "lang", "origin", "genres", "s1_episodes",
                                                               "release", "w1", "nflx_only", "reason_out"])
    S = S[S.reason_out.eq("") & S.nflx_only & S.genres.ne("") & S.release.between("2026-01-01", "2026-09-30")].copy()
    assert (S.w1 == week_end(S.release)).all() and S.tmdb_id.is_unique
    S["closed"] = S.w1 + pd.Timedelta(days=56)
    S["qs"] = S.release.dt.to_period("Q").dt.start_time
    P = pd.read_parquet(HOLD / "posters_2026.parquet").set_index("tmdb_id").poster_path
    S["poster"] = S.tmdb_id.map(P)
    return S.drop(columns=["nflx_only", "reason_out"]).sort_values(["release", "tmdb_id"]).reset_index(drop=True)


def embeddings_2026(ids):
    E = pd.read_parquet(HOLD / "embeddings_2026.parquet").set_index("tmdb_id").drop(columns="text_sha256")
    return E.reindex(list(ids)).to_numpy(float)


def load_holdout(token, T26, dry=False):
    """2026 outcomes Y (titles x 93 markets, entry within w1..w1+49 days) and availability (rep_glob, sensitivity only).
    Only s5_evaluate may call this, once, after the selection is frozen and committed. dry=True returns random fake outcomes
    without reading any outcome file (pipeline test)."""
    J = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    assert token == FINAL_TOKEN and "selection" in J, "selection must be frozen before the holdout is opened"
    C = markets()
    if dry:
        rng = np.random.default_rng(123)
        return (rng.random((len(T26), len(C))) < 0.2).astype(float), pd.Series(rng.choice(["Yes", "No", "NA"], len(T26)), index=T26.tmdb_id)
    assert "s5" not in J, "the 2026 holdout has already been evaluated: rerun refused"
    return _read_holdout(T26, C)


CASE_TOKEN = "s6_cases: illustrative per-title predictions after the frozen evaluation"


def load_holdout_cases(token, T26):
    """Illustrative case screening only (decision_log 2026-12-04): re-reads the 2026 outcomes AFTER the one evaluation is saved.
    Nothing read here may change results.json['s5'], the model or the design; callers must check they reproduce s5 exactly."""
    J = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert token == CASE_TOKEN and "s5" in J, "only after the frozen 2026 evaluation"
    return _read_holdout(T26, markets())


def _read_holdout(T26, C):
    E = pd.read_parquet(HOLD / "entries_2026.parquet")
    assert {"tmdb_id", "country_iso2", "week"} <= set(E.columns), "unexpected entries_2026 columns"
    E = E[E.tmdb_id.isin(T26.tmdb_id)].merge(T26[["tmdb_id", "w1"]], on="tmdb_id")
    off = (E.week - E.w1).dt.days
    E = E[(off >= 0) & (off <= 49) & E.country_iso2.isin(C)]
    Y = (E[["tmdb_id", "country_iso2"]].drop_duplicates().assign(v=1)
         .pivot_table(index="tmdb_id", columns="country_iso2", values="v", fill_value=0)
         .reindex(index=T26.tmdb_id, columns=C, fill_value=0).to_numpy(float))
    A = pd.read_parquet(HOLD / "titles_2026.parquet", columns=["tmdb_id", "rep_glob"]).set_index("tmdb_id").rep_glob
    return Y, A.reindex(T26.tmdb_id).fillna("NA")


def save_results(key, value):
    J = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    J[key] = value
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(J, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
