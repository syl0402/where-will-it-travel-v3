"""Step 0 (plan 3, 4): check copied assets, build the development title table (no outcome columns), rebuild the 8-week entry
table from the matched chart rows, fix the market list, and store Lady Dua's pre-release metadata. 2026 outcomes are not read."""
import hashlib
import json

import numpy as np
import pandas as pd

import core as c

SRC = c.ROOT / "data/source"
EXPECT = {  # sha256 recorded when the assets were first copied (docs/PROVENANCE.md)
    "data/source/charts_tv_country.parquet": "92c009d365d00305b0b9aca39ae8ca576da9852adf536b6464ddab0624c5d7e2",
    "data/source/embeddings.parquet": "4b47a3ab9e78a29d7692cdb8ff4f25f30aa77f54a4df5157a14451626e4b1f82",
    "data/source/entries.parquet": "de3aaa27513ca4884ca70aeb60515a2bed132c4c749d4499ab98c07b19cecffa",
    "data/source/posters.parquet": "0a1d0766d37d81469a54db87bebefa01ead32025e3bfd52795fc81e0f10b37ac",
    "data/source/titles.parquet": "662385d8813bb3b6b075d5f3daa342e46c091d7bcdd4b7b8f63719b2bc4ffae7",
    "data/source/tmdb_details.parquet": "f4d17db068c7c2901b0855c4656cf6938cf2a09ddbc45d2891c9fc2add880021",
    "data/holdout_2026/entries_2026.parquet": "983a7ac823b9d6e2533bb8f5c303b6487c4c1b0c28b29573f9e2fe39d41d77cc",
    "data/holdout_2026/titles_2026.parquet": "5e1dc69af0cd79a614f407f330f10eaca48d08177a8f69ad054b6081964a76bf",
    "data/holdout_2026/engagement_2026Jan-Jun.xlsx": "bcfda87e87d09d923472a1e1b30d5c7c799457aacba41310a9d223e834fe2f5f",
}
for p, h in EXPECT.items():
    assert hashlib.sha256((c.ROOT / p).read_bytes()).hexdigest() == h, p
print("hashes ok")
c.PROC.mkdir(parents=True, exist_ok=True)
R = {}

# markets: in the charts in 2021H2 and still charted in the last week (drops Russia, charts stopped 2022-02-27)
ch = pd.read_parquet(SRC / "charts_tv_country.parquet", columns=["country_iso2", "week"])
first = set(ch[ch.week <= "2021-12-26"].country_iso2)
last = set(ch[ch.week == ch.week.max()].country_iso2)
C = sorted(first & last)
assert len(C) == 93 and set(C) <= set(c.REGION_OF)
(c.PROC / "markets.json").write_text(json.dumps(C), encoding="utf-8")
R["markets"] = dict(n=len(C), dropped=sorted(first - last), chart_weeks=[str(ch.week.min().date()), str(ch.week.max().date())])

# titles: sample conditions step by step (plan 3); only pre-release columns are kept
PRE = ["tmdb_id", "name", "original_name", "lang", "origin", "genres", "s1_episodes", "release", "w1", "nflx_only", "reason_out", "undated_only", "rep_glob"]
S = pd.read_parquet(SRC / "titles.parquet", columns=PRE)
steps = [("source table (matched Netflix TV season 1)", len(S))]
S = S[S.reason_out.eq("") & S.nflx_only]
steps.append(("TMDB network Netflix only, dated, no duplicate", len(S)))
S = S[S.release.between(c.HIST_START, c.DEV_END)]
steps.append(("released 2021-07-01 to 2025-12-31", len(S)))
S = S[S.genres.ne("")]
steps.append(("genre present", len(S)))
assert (S.w1 == c.week_end(S.release)).all(), "w1 must be the Sunday of the release week"
D = pd.read_parquet(SRC / "tmdb_details.parquet", columns=["tmdb_id", "overview"])
S = S.merge(D, on="tmdb_id", how="left", validate="1:1")
S["overview"] = S.overview.fillna("").str.strip()
S["closed"] = S.w1 + pd.Timedelta(days=56)
S["qs"] = S.release.dt.to_period("Q").dt.start_time
S["avail"] = S.rep_glob.fillna("NA")                      # post-release report: sensitivity sample condition only
R["undated_only_kept"] = int(S.undated_only.sum())        # report lists them without a date; not a sample condition (plan 3)
T = S.drop(columns=["nflx_only", "reason_out", "undated_only", "rep_glob"]).sort_values(["release", "tmdb_id"]).reset_index(drop=True)
assert T.tmdb_id.is_unique and T.s1_episodes.notna().all()
T.to_parquet(c.PROC / "titles_dev.parquet", index=False)
R["sample_steps"] = steps

# outcomes: chart weeks w1 .. w1 + 49 days, the 93 markets, development titles only
E = pd.read_parquet(SRC / "entries.parquet", columns=["tmdb_id", "country_iso2", "week"])
E = E[E.tmdb_id.isin(T.tmdb_id)].merge(T[["tmdb_id", "w1"]], on="tmdb_id")
off = (E.week - E.w1).dt.days
R["entry_rows_outside_window"] = int(((off < 0) | (off > 49)).sum())
E = E[(off >= 0) & (off <= 49) & E.country_iso2.isin(C)]
Eu = E[["tmdb_id", "country_iso2"]].drop_duplicates().sort_values(["tmdb_id", "country_iso2"])
Eu.to_parquet(c.PROC / "entries_dev.parquet", index=False)
R["entries"] = dict(title_market_pairs=len(Eu), titles_with_any_entry=int(Eu.tmdb_id.nunique()))

# embeddings: stored values only
V = c.embeddings(T.tmdb_id)
R["embeddings"] = dict(missing_row=int(np.isnan(V).all(1).sum()), empty_overview=int((T.overview == "").sum()),
                       model=json.loads((SRC / "embeddings_meta.json").read_text(encoding="utf-8"))["model"])

# counts (metadata only)
dev = c.dev_index(T)
yr = T.release.dt.year
R["counts"] = dict(history_2021H2=int((T.release < c.DEV_START).sum()), development_2022_25=len(dev),
                   by_year={int(y): int((yr == y).sum()) for y in range(2022, 2026)},
                   folds={y: dict(train=len(a), valid=len(b)) for y, (a, b) in c.folds(T).items()},
                   final_train=int((T.release.between(c.DEV_START, c.DEV_END) & (T.closed <= "2026-01-01")).sum()),
                   avail_no_dev=int((T.avail.iloc[dev] == "No").sum()))
H26 = pd.read_parquet(c.HOLD / "titles_2026.parquet", columns=["tmdb_id", "release", "genres"])   # metadata columns only
R["counts"]["holdout_2026"] = int((H26.genres != "").sum())

# Lady Dua: pre-release metadata and stored embedding (plan 10); no outcome column is read
L = pd.read_parquet(c.HOLD / "titles_2026.parquet", columns=["tmdb_id", "name", "original_name", "lang", "origin", "genres", "s1_episodes", "release"])
L = L[L.tmdb_id == c.LEAD_ID].iloc[0]
ov = pd.read_parquet(c.HOLD / "tmdb_details_2026.parquet").set_index("tmdb_id").overview[c.LEAD_ID]
pp = pd.read_parquet(c.HOLD / "posters_2026.parquet").set_index("tmdb_id").poster_path[c.LEAD_ID]
EL = pd.read_parquet(c.HOLD / "embeddings_2026.parquet").set_index("tmdb_id").drop(columns="text_sha256").loc[c.LEAD_ID].to_numpy(float)
meta = dict(tmdb_id=c.LEAD_ID, name=L["name"], original_name=L.original_name, lang=L.lang, origin=L.origin, genres=L.genres,
            s1_episodes=int(L.s1_episodes), release=str(L.release.date()), qs=str(L.release.to_period("Q").start_time.date()),
            overview=ov, poster_path=pp)
(c.PROC / "lead_2026.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
np.save(c.PROC / "lead_2026_embedding.npy", EL)
R["lead"] = {k: meta[k] for k in ("tmdb_id", "name", "original_name", "lang", "origin", "genres", "s1_episodes", "release", "qs")}

c.save_results("data", R)
print(json.dumps(R, indent=1, ensure_ascii=False, default=str))
