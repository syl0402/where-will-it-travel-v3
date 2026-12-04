"""Data audit requested after external review (2026-12-04). Metadata only for 2026 (no charted, no entries, no engagement figures).
1 synopsis post-release wording (keyword hits -> manual context review in figures/data/audit_synopsis_hits.csv)
2 titles dropped for missing genre, by year   3 release-date source and report-vs-TMDB gap, by year/quarter
4 chart week and w1 / closed arithmetic        5 never-charting titles kept in the sample
Writes results.json['data_audit']."""
import re

import numpy as np
import pandas as pd

import core as c
import viz_style as v

R = {}
SRC = c.ROOT / "data/source"
META = ["tmdb_id", "name", "genres", "release", "rep_date", "tmdb_date", "w1", "nflx_only", "reason_out"]
S = pd.read_parquet(SRC / "titles.parquet", columns=META).assign(period="dev")
H = pd.read_parquet(c.HOLD / "titles_2026.parquet", columns=META).assign(period="2026")
A = pd.concat([S[S.release.between(c.HIST_START, c.DEV_END)], H], ignore_index=True)
A["year"] = A.release.dt.year
A["q"] = A.release.dt.to_period("Q").astype(str)

# 2. genre missing
g = A.assign(miss=A.genres.eq("")).groupby("year").agg(titles=("tmdb_id", "size"), genre_missing=("miss", "sum"))
g["share"] = g.genre_missing / g.titles
R["genre_missing"] = g.reset_index().to_dict("records")

# 3. release-date source
A["src"] = np.where(A.rep_date.notna() & (A.release == A.rep_date), "report", "tmdb")
A["gap_days"] = (A.rep_date - A.tmdb_date).dt.days
src_y = pd.crosstab(A.year, A.src, normalize="index").round(4)
src_q = pd.crosstab(A.q, A.src)
both = A[A.rep_date.notna() & A.tmdb_date.notna()]
gap = both.gap_days
R["date_source"] = dict(by_year=src_y.reset_index().to_dict("records"), by_quarter=src_q.reset_index().to_dict("records"),
                        both_dates=int(len(both)), gap_zero=float((gap == 0).mean()), gap_abs_le7=float((gap.abs() <= 7).mean()),
                        gap_abs_gt7=int((gap.abs() > 7).sum()), gap_quantiles={str(p): float(gap.quantile(p)) for p in (.01, .05, .5, .95, .99)},
                        different_w1=int((c.week_end(both.rep_date) != c.week_end(both.tmdb_date)).sum()))
src_q.to_csv(v.DATA / "audit_date_source_quarter.csv", encoding="utf-8-sig")

# 4. chart weeks and w1 / closed
ch = pd.read_parquet(SRC / "charts_tv_country.parquet", columns=["week"])
ent = pd.read_parquet(SRC / "entries.parquet", columns=["week"])
T = c.titles()
wk = np.sort(ch.week.unique())
R["weeks"] = dict(chart_weeks_all_sunday=bool((ch.week.dt.weekday == 6).all()), entry_weeks_all_sunday=bool((ent.week.dt.weekday == 6).all()),
                  chart_weeks_gapless=bool((np.diff(wk) == np.timedelta64(7, "D")).all()), first=str(wk[0])[:10], last=str(wk[-1])[:10],
                  w1_is_sunday_on_or_after_release=bool((A.w1 == c.week_end(A.release)).all()),
                  w1_minus_release_days=sorted(int(x) for x in (A.w1 - A.release).dt.days.unique()),
                  closed_eq_w1_plus_56=bool((T.closed == T.w1 + pd.to_timedelta(56, unit="D")).all()),
                  qs_is_quarter_start=bool((T.qs == T.release.dt.to_period("Q").dt.start_time).all()),
                  window_weeks_all_in_charts=bool(all(np.isin(w + np.arange(8) * np.timedelta64(7, "D"), wk).all() for w in A.w1.to_numpy())),
                  last_2026_window_end=str((H.w1.max() + pd.to_timedelta(49, unit="D")).date()))

# 5. never-charting titles (development only; 2026 outcomes are not read)
E_any = set(pd.read_parquet(SRC / "entries.parquet", columns=["tmdb_id"]).tmdb_id)
dev = T.iloc[c.dev_index(T)]
R["never_charted_dev"] = dict(titles=len(dev), never_in_any_chart=int((~dev.tmdb_id.isin(E_any)).sum()),
                              sample_built_from_chart_matches=False,
                              note="title list = TMDB Netflix-only TV season 1; titles absent from every chart are kept as all-zero rows")

# 1. synopsis wording that could only be known after release
D = pd.concat([pd.read_parquet(SRC / "tmdb_details.parquet", columns=["tmdb_id", "overview"]),
               pd.read_parquet(c.HOLD / "tmdb_details_2026.parquet", columns=["tmdb_id", "overview"])])
Z = A.merge(D, on="tmdb_id", how="left")
Z["overview"] = Z.overview.fillna("")
KW = {"success": r"\b(hit|smash|record[- ]breaking|most[- ]watched|global (?:phenomenon|sensation)|top 10|chart|viral|acclaimed|award|emmy|blockbuster|beloved|fan favou?rite)\b",
      "sequel": r"\b(season (?:two|2|one|1)|second season|first season|returns?|renewed|final season|previous season|sequel|continues|picks up)\b",
      "audience": r"\b(viewers|audiences? (?:around|worldwide|across)|millions)\b"}
hits = []
for _, r in Z.iterrows():
    for kind, pat in KW.items():
        for m in re.finditer(pat, r.overview, flags=re.I):
            hits.append(dict(period=r.period, year=r.year, tmdb_id=r.tmdb_id, name=r["name"], kind=kind, word=m.group(0).lower(),
                             context=r.overview[max(0, m.start() - 90): m.end() + 90].replace("\n", " ")))
HT = pd.DataFrame(hits)
HT.to_csv(v.DATA / "audit_synopsis_hits.csv", index=False, encoding="utf-8-sig")
R["synopsis_keywords"] = dict(titles_scanned=int(len(Z)), titles_with_hit=int(HT.tmdb_id.nunique()) if len(HT) else 0,
                              by_kind=HT.groupby("kind").tmdb_id.nunique().to_dict() if len(HT) else {},
                              note="keyword hits only; context judged by hand in docs (data_audit)")
c.save_results("data_audit", R)
print(g.to_string())
print(src_y.to_string())
print({k: x for k, x in R["date_source"].items() if k not in ("by_year", "by_quarter")})
print(R["weeks"]); print(R["never_charted_dev"]); print(R["synopsis_keywords"])
