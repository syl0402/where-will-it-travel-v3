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


def load_holdout(token):
    """2026 outcomes. Only the final evaluation script may call this, after the selection is frozen and committed."""
    J = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    assert token == FINAL_TOKEN and "selection" in J, "selection must be frozen before the holdout is opened"
    raise NotImplementedError("written in Step 5")


def save_results(key, value):
    J = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    J[key] = value
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(J, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
