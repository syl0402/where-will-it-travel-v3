"""Step 1 EDA, E1-E6 (plan 6). Development titles released 2022-25; history-based parts use only titles closed by the decision date.
Writes figures/analysis/eda_*.png, figures/data/eda_*.csv and results.json['eda']."""
import json
from itertools import combinations

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import core as c
import eda_util as u
import viz_style as v

v.apply_style()
AN = c.ROOT / "figures/analysis"
AN.mkdir(parents=True, exist_ok=True)
v.DATA.mkdir(parents=True, exist_ok=True)
T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
dev = c.dev_index(T)
yr = T.release.dt.year.to_numpy()
creg = np.array([c.REGION_OF[m] for m in C])
n_ov_all = (Y * O).sum(1)
n_mk_all = O.sum(1)
R = {}
LANG = dict(en="English", es="Spanish", ko="Korean", ja="Japanese", hi="Hindi", pt="Portuguese", fr="French", de="German", it="Italian",
            tr="Turkish", pl="Polish", th="Thai", id="Indonesian", zh="Chinese", nl="Dutch", sv="Swedish", da="Danish", no="Norwegian", ar="Arabic")


def save(df, name):
    df.to_csv(v.DATA / f"{name}.csv", index=False, encoding="utf-8-sig")


def show(fig, name):
    fig.savefig(AN / f"{name}.png")
    plt.close(fig)


# ---------------- E1. outcome shape ----------------
n_ov, n_mk, y_d = n_ov_all[dev], n_mk_all[dev], yr[dev]
lab, edges = ["0", "1-4", "5-9", "10-19", "20-49", "50+"], [-1, 0, 4, 9, 19, 49, 93]
cnt = pd.cut(pd.Series(n_ov), edges, labels=lab).value_counts().reindex(lab)
rate_t = n_ov / n_mk                                  # = expected Precision@10 of a random order
ceil_t = np.minimum(n_ov, 10) / 10
E1 = dict(n=len(dev), zero=int((n_ov == 0).sum()), under10=int((n_ov < 10).sum()), median=float(np.median(n_ov)),
          bins={k: int(x) for k, x in cnt.items()}, p10_ceiling=float(ceil_t.mean()), p10_random=float(rate_t.mean()), by_year={})
for y in range(2022, 2026):
    m = y_d == y
    E1["by_year"][y] = dict(n=int(m.sum()), entry_rate=float(rate_t[m].mean()), entry_rate_ci=u.boot_mean(rate_t[m]),
                            ceiling=float(ceil_t[m].mean()), ceiling_ci=u.boot_mean(ceil_t[m]), zero_share=float((n_ov[m] == 0).mean()))
R["E1_outcome"] = E1
save(pd.DataFrame(dict(markets=lab, titles=cnt.values, share=cnt.values / len(dev))), "eda_1_entry_counts")
save(pd.DataFrame([dict(year=y, **{k: (x if not isinstance(x, list) else None) for k, x in d.items()},
                        entry_lo=d["entry_rate_ci"][0], entry_hi=d["entry_rate_ci"][1], ceil_lo=d["ceiling_ci"][0], ceil_hi=d["ceiling_ci"][1])
                   for y, d in E1["by_year"].items()]), "eda_1_by_year")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 5.8), gridspec_kw=dict(width_ratios=[1.25, 1]))
a1.bar(lab, cnt, color=[v.ACCENT if k in lab[:3] else v.NEUTRAL for k in lab], width=.7)
for i, x in enumerate(cnt):
    a1.text(i, x + 4, f"{x}\n({x / len(dev):.0%})", ha="center", fontsize=12)
a1.set_ylim(0, cnt.max() * 1.25)
a1.set_yticks([])
a1.set_xlabel("Overseas markets entered within 8 weeks")
a1.set_title(f"{E1['under10'] / len(dev):.0%} of titles entered fewer than 10 markets", fontsize=15)
ys = list(E1["by_year"])
for key, col, name in [("ceiling", v.ACCENT, "Best possible P@10 (ceiling)"), ("entry_rate", v.NEUTRAL, "Random order P@10 (= entry rate)")]:
    val = [E1["by_year"][y][key] for y in ys]
    lo = [E1["by_year"][y][key + "_ci"][0] for y in ys]
    hi = [E1["by_year"][y][key + "_ci"][1] for y in ys]
    a2.fill_between(ys, lo, hi, color=col, alpha=.15, lw=0)
    a2.plot(ys, val, "o-", color=col, lw=2.5, label=name)
    for x, yv in zip(ys, val):
        a2.text(x, yv + .025, f"{yv:.0%}", ha="center", color=col, fontsize=12)
a2.set_xticks(ys)
a2.set_ylim(0, .9)
a2.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
a2.legend(frameon=False, fontsize=11, loc="lower right")
e22, e25 = E1["by_year"][2022]["entry_rate"], E1["by_year"][2025]["entry_rate"]
a2.set_title(f"Entry rate moved from {e22:.0%} (2022) to {e25:.0%} (2025)", fontsize=15)
a2.set_xlabel("Release year (95% intervals, titles resampled)")
show(fig, "eda_1_outcome")

# ---------------- E2. market openness: order vs level over time ----------------
E2 = dict(by_year={}, realized_year_pairs={})
real = {}
for y in range(2022, 2026):
    H = c.history(T, pd.Timestamp(f"{y}-01-01"))
    base = u.market_rate(Y, O, np.flatnonzero(H))
    rows = np.flatnonzero(yr == y)
    real[y] = u.market_rate(Y, O, rows)
    E2["by_year"][y] = dict(history_titles=int(H.sum()), rho_base_vs_realized=u.rho(base, real[y]),
                            level_ratio=float((Y[rows] * O[rows]).sum() / O[rows].sum() / ((Y[H] * O[H]).sum() / O[H].sum())),
                            markets_above_base_max=int((real[y] > np.nanmax(base)).sum()))
    if y == 2025:
        b25 = base
for a, b in combinations(range(2022, 2026), 2):
    E2["realized_year_pairs"][f"{a}-{b}"] = u.rho(real[a], real[b])
R["E2_market"] = E2
save(pd.DataFrame(dict(market=C, region=creg, base_2025_01_01=b25, realized_2025=real[2025])), "eda_2_market_2025")
fig, ax = plt.subplots(figsize=(9.5, 8))
for r_ in c.REGIONS:
    m = creg == r_
    ax.scatter(b25[m], real[2025][m], s=45, alpha=.8, label=r_, color=v.ACCENT if r_ == "EAsia" else None)
mx = np.nanmax([b25.max(), np.nanmax(real[2025])]) * 1.05
ax.plot([0, mx], [0, mx], color=v.MUTED, lw=1, ls="--")
ax.text(mx * .62, mx * .55, "same level", color=v.MUTED, fontsize=11, rotation=38)
ax.set_xlabel("Market entry rate in history (titles closed by 2025-01-01)")
ax.set_ylabel("Market entry rate of 2025 releases")
ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
ax.legend(frameon=False, fontsize=10, ncol=2, loc="upper left")
rhos = [E2["by_year"][y]["rho_base_vs_realized"] for y in range(2022, 2026)]
ratios = [E2["by_year"][y]["level_ratio"] for y in range(2022, 2026)]
ax.set_title(f"Market order carries over (rho {min(rhos):.2f}-{max(rhos):.2f}),\nbut new releases enter {min(ratios):.2f}-{max(ratios):.2f}x the historical rate", fontsize=15)
show(fig, "eda_2_market_order_vs_level")

# ---------------- E3. language and proximity ----------------
langs = [l for l, n in T.lang.iloc[dev].value_counts().items() if n >= 15]
rows = []
rng = np.random.default_rng(0)
for l in langs:
    t = dev[T.lang.iloc[dev].to_numpy() == l]
    for r_ in c.REGIONS:
        cols = np.flatnonzero(creg == r_)
        k = (Y[np.ix_(t, cols)] * O[np.ix_(t, cols)]).sum(1)
        nn = O[np.ix_(t, cols)].sum(1)
        lo, hi = u.boot_ratio(k, nn) if nn.sum() > 0 else (np.nan, np.nan)
        rows.append((l, r_, len(t), int(nn.sum()), k.sum() / nn.sum() if nn.sum() else np.nan, lo, hi))
LR_ = pd.DataFrame(rows, columns=["language", "region", "n_titles", "n_cells", "rate", "ci_lo", "ci_hi"])
save(LR_, "eda_3_language_region")
P = LR_.pivot(index="language", columns="region", values="rate").loc[langs, c.REGIONS]
fig, ax = plt.subplots(figsize=(12.5, 7))
im = ax.imshow(P, cmap="Blues", vmin=0, aspect="auto")
ax.set_xticks(range(8), [f"{r_}\n({(creg == r_).sum()})" for r_ in c.REGIONS])
ax.set_yticks(range(len(langs)), [f"{LANG.get(l, l)} (n={(T.lang.iloc[dev] == l).sum()})" for l in langs])
for i in range(len(langs)):
    for j in range(8):
        x = P.iloc[i, j]
        if not np.isnan(x):
            ax.text(j, i, f"{x:.0%}", ha="center", va="center", color="white" if x > np.nanmax(P.values) * .55 else v.TEXT, fontsize=12)
ax.tick_params(length=0)
q = LR_.set_index(["language", "region"]).rate
ax.set_title(f"Language splits the map: East Asia entry rate is {q['ko', 'EAsia']:.0%} for Korean titles,\n"
             f"{q['en', 'EAsia']:.0%} for English; North America {q['ko', 'NorthAm']:.0%} vs {q['en', 'NorthAm']:.0%}", fontsize=15)
ax.set_xlabel("Share of overseas title-market cells entered (2022-25 releases). (n) = markets in the region; home market left out")
fig.colorbar(im, format=lambda x, _: f"{x:.0%}", shrink=.8)
show(fig, "eda_3_language_region")

overall = u.market_rate(Y, O, dev)
lift = []
for l in langs + ["all"]:
    t = dev if l == "all" else dev[T.lang.iloc[dev].to_numpy() == l]
    same_l = np.array([np.isin(C, c.MAIN_LANG.get(T.lang.iloc[i], "").split()) for i in t]) & O[t]
    reg_o = np.array([np.isin(creg, [c.REGION_OF[o] for o in T.origin.iloc[i].split("|") if o in c.REGION_OF]) for i in t]) & O[t]
    rec = dict(language=l, n_titles=len(t))
    for name, M in (("same_language", same_l), ("same_region", reg_o)):
        k1, n1 = (Y[t] * M).sum(1), M.sum(1)
        k0, n0 = (Y[t] * (O[t] & ~M)).sum(1), (O[t] & ~M).sum(1)
        ok = n1 > 0
        rec[f"{name}_titles"] = int(ok.sum())
        if ok.sum() >= 10:
            rr = (k1[ok].sum() / n1[ok].sum()) / (k0[ok].sum() / n0[ok].sum())
            b = []
            for _ in range(2000):
                i = rng.integers(0, ok.sum(), ok.sum())
                b.append((k1[ok][i].sum() / n1[ok][i].sum()) / (k0[ok][i].sum() / n0[ok][i].sum()))
            rec[f"{name}_ratio"], (rec[f"{name}_lo"], rec[f"{name}_hi"]) = float(rr), np.percentile(b, [2.5, 97.5])
    rec["rho_with_overall_order"] = u.rho(u.market_rate(Y, O, t), overall) if l != "all" else 1.0
    lift.append(rec)
LF = pd.DataFrame(lift)
save(LF, "eda_3_proximity_lift")
R["E3_language"] = dict(rate=LR_.round(4).to_dict("records"), lift=LF.round(4).to_dict("records"))
fig, ax = plt.subplots(figsize=(11, 6.5))
L2 = LF[LF.language != "all"].copy()
L2["rho"] = L2.rho_with_overall_order
L2 = L2.sort_values("rho")
yy = np.arange(len(L2))
ax.barh(yy, L2.rho, color=[v.ACCENT if r_ < .6 else v.NEUTRAL for r_ in L2.rho], height=.6)
for i, (r_, n) in enumerate(zip(L2.rho, L2.n_titles)):
    ax.text(r_ + .01, i, f"{r_:.2f}", va="center", fontsize=12)
ax.set_yticks(yy, [f"{LANG.get(l, l)} (n={n})" for l, n in zip(L2.language, L2.n_titles)])
ax.set_xlim(0, 1.1)
ax.set_xlabel("Spearman correlation: language group's market order vs all titles' market order")
al = LF[LF.language == "all"].iloc[0]
ax.set_title(f"Non-English titles reorder the markets; same-language markets are entered\n"
             f"{al.same_language_ratio:.1f}x as often (95% {al.same_language_lo:.1f}-{al.same_language_hi:.1f}), same-region {al.same_region_ratio:.1f}x", fontsize=14)
show(fig, "eda_3b_language_reorders")

# ---------------- E4. language vs production country ----------------
single = T.origin.iloc[dev].str.count(r"\|").to_numpy() == 0
grp = pd.Series(T.lang.iloc[dev].to_numpy() + "-" + T.origin.iloc[dev].to_numpy())[single]
G4 = [g for g, n in grp.value_counts().items() if n >= 15]
vec = {g: u.market_rate(Y, O, dev[single][grp.to_numpy() == g]) for g in G4}
pairs = []
for a, b in combinations(G4, 2):
    pairs.append(dict(a=a, b=b, same_language=a.split("-")[0] == b.split("-")[0], same_origin=a.split("-")[1] == b.split("-")[1], rho=u.rho(vec[a], vec[b])))
PR = pd.DataFrame(pairs)
save(PR, "eda_4_group_pairs")
same_l = PR[PR.same_language & ~PR.same_origin]
diff_l = PR[~PR.same_language]
R["E4_language_origin"] = dict(groups={g: int((grp == g).sum()) for g in G4}, same_language_pairs=same_l.round(4).to_dict("records"),
                               mean_rho_same_language=float(same_l.rho.mean()) if len(same_l) else None,
                               mean_rho_different_language=float(diff_l.rho.mean()),
                               multi_origin_titles=int((~single).sum()))
M4 = pd.DataFrame(np.eye(len(G4)), index=G4, columns=G4)
for p in pairs:
    M4.loc[p["a"], p["b"]] = M4.loc[p["b"], p["a"]] = p["rho"]
fig, ax = plt.subplots(figsize=(11, 9.5))
im = ax.imshow(M4, cmap="RdBu_r", vmin=-1, vmax=1)
for i in range(len(G4)):
    for j in range(len(G4)):
        if i != j:
            same = G4[i].split("-")[0] == G4[j].split("-")[0]
            ax.text(j, i, f"{M4.iloc[i, j]:.2f}", ha="center", va="center", fontsize=10, fontweight="bold" if same else "normal",
                    color="white" if abs(M4.iloc[i, j]) > .6 else v.TEXT)
ax.set_xticks(range(len(G4)), [f"{g}\n({(grp == g).sum()})" for g in G4], fontsize=10, rotation=45, ha="right")
ax.set_yticks(range(len(G4)), [f"{g} ({(grp == g).sum()})" for g in G4], fontsize=11)
ax.set_title(f"Same language, different country: market order rho {same_l.rho.mean():.2f} on average\n"
             f"(different languages {diff_l.rho.mean():.2f}). Bold = same language", fontsize=14)
ax.set_xlabel("Spearman correlation of market entry rates between language-country groups (2022-25, groups with 15+ titles)")
fig.colorbar(im, shrink=.7)
show(fig, "eda_4_language_vs_country")

# ---------------- E5. genre and format on top of language ----------------
tags = T.genres.iloc[dev].str.split("|")
TAGS = sorted({g for gs in tags for g in gs})
has = {g: tags.apply(lambda x: g in x).to_numpy() for g in TAGS}
ld = T.lang.iloc[dev].to_numpy()
w_lang, w_genre = [], []
for l in [l for l, n in pd.Series(ld).value_counts().items() if n >= 40]:
    gs = [g for g in TAGS if (has[g] & (ld == l)).sum() >= 15]
    vv = {g: u.market_rate(Y, O, dev[has[g] & (ld == l)]) for g in gs}
    w_lang += [dict(lang=l, a=a, b=b, rho=u.rho(vv[a], vv[b])) for a, b in combinations(gs, 2)]
for g in TAGS:
    ls = [l for l in np.unique(ld) if (has[g] & (ld == l)).sum() >= 15]
    vv = {l: u.market_rate(Y, O, dev[has[g] & (ld == l)]) for l in ls}
    w_genre += [dict(genre=g, a=a, b=b, rho=u.rho(vv[a], vv[b])) for a, b in combinations(ls, 2)]
WL, WG = pd.DataFrame(w_lang), pd.DataFrame(w_genre)
save(WL, "eda_5_same_language_diff_genre")
save(WG, "eda_5_same_genre_diff_language")
reach = []
for g in TAGS:
    if has[g].sum() >= 30:
        x = n_ov[has[g]]
        reach.append(dict(genre=g, n=int(has[g].sum()), mean_markets=float(x.mean()), ci=u.boot_mean(x), zero_share=float((x == 0).mean())))
RC = pd.DataFrame(reach).sort_values("mean_markets")
save(RC.assign(ci_lo=RC.ci.str[0], ci_hi=RC.ci.str[1]).drop(columns="ci"), "eda_5_reach_by_genre")
unscripted = tags.apply(lambda x: bool({"Reality", "Documentary", "Talk", "News"} & set(x))).to_numpy()
ep = np.log1p(T.s1_episodes.iloc[dev].to_numpy())
R["E5_genre"] = dict(same_language_diff_genre=dict(n_pairs=len(WL), median=float(WL.rho.median()), by_lang=WL.groupby("lang").rho.median().round(4).to_dict()),
                     same_genre_diff_language=dict(n_pairs=len(WG), median=float(WG.rho.median())),
                     reach_by_genre=RC.round(4).to_dict("records"),
                     episodes_vs_reach=dict(all=u.rho(ep, n_ov.astype(float)), scripted=u.rho(ep[~unscripted], n_ov[~unscripted].astype(float)),
                                            unscripted=u.rho(ep[unscripted], n_ov[unscripted].astype(float))),
                     unscripted_titles=int(unscripted.sum()))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(17, 6.5), gridspec_kw=dict(width_ratios=[1, 1.3], wspace=.55))
for k, (D_, name, col) in enumerate([(WL, "Same language,\ndifferent genre", v.NEUTRAL), (WG, "Same genre,\ndifferent language", v.ACCENT)]):
    jit = np.random.default_rng(k).uniform(-.15, .15, len(D_))
    a1.scatter(np.full(len(D_), k) + jit, D_.rho, s=22, alpha=.55, color=col)
    a1.hlines(D_.rho.median(), k - .3, k + .3, color=v.TEXT, lw=2.5)
    a1.text(k + .33, D_.rho.median(), f"median {D_.rho.median():.2f}\n({len(D_)} pairs)", va="center", fontsize=11)
a1.set_xticks([0, 1], [x for _, x, _ in [(0, "Same language,\ndifferent genre", 0), (0, "Same genre,\ndifferent language", 0)]])
a1.set_xlim(-.5, 2.1)
a1.set_ylabel("Spearman rho of market entry rates")
a1.set_title(f"Market order follows language more than genre", fontsize=14)
yy = np.arange(len(RC))
a2.hlines(yy, RC.ci.str[0], RC.ci.str[1], color=v.NEUTRAL, lw=2)
a2.plot(RC.mean_markets, yy, "o", color=v.ACCENT, ms=8)
a2.set_yticks(yy, [f"{g} (n={n})" for g, n in zip(RC.genre, RC.n)], fontsize=11)
a2.set_xlabel("Mean overseas markets entered (95% interval)")
a2.set_title(f"Genre is linked to how far a title travels", fontsize=14)
show(fig, "eda_5_genre")

# ---------------- E6. does market order depend on reach? ----------------
RB = [("1-4", 1, 4), ("5-19", 5, 19), ("20+", 20, 93)]
E6 = {}
for scope, sel in [("all", np.ones(len(dev), bool)), ("ko-KR", (ld == "ko") & (T.origin.iloc[dev].to_numpy() == "KR")),
                   ("en-US", (ld == "en") & (T.origin.iloc[dev].to_numpy() == "US")), ("es", ld == "es")]:
    vv, ns = {}, {}
    for name, lo, hi in RB:
        m = sel & (n_ov >= lo) & (n_ov <= hi)
        ns[name] = int(m.sum())
        vv[name] = u.market_rate(Y, O, dev[m]) if m.sum() >= 5 else np.full(len(C), np.nan)
    E6[scope] = dict(n=ns, rho_low_mid=u.rho(vv["1-4"], vv["5-19"]), rho_mid_high=u.rho(vv["5-19"], vv["20+"]), rho_low_high=u.rho(vv["1-4"], vv["20+"]))
    if scope == "ko-KR":
        ko_v = vv
R["E6_reach"] = E6
save(pd.DataFrame(dict(market=C, region=creg, **{f"ko_{k}": x for k, x in ko_v.items()})), "eda_6_korean_by_reach")
fig, ax = plt.subplots(figsize=(10, 8))
for r_ in c.REGIONS:
    m = creg == r_
    ax.scatter(ko_v["1-4"][m], ko_v["20+"][m], s=50, alpha=.85, label=r_, color=v.ACCENT if r_ == "EAsia" else None)
for i in np.argsort(-np.nan_to_num(ko_v["1-4"]))[:6]:
    ax.annotate(C[i], (ko_v["1-4"][i], ko_v["20+"][i]), xytext=(4, 4), textcoords="offset points", fontsize=10)
ax.set_xlabel(f"Share entered, Korean titles reaching 1-4 overseas markets (n={E6['ko-KR']['n']['1-4']})")
ax.set_ylabel(f"Share entered, Korean titles reaching 20+ markets (n={E6['ko-KR']['n']['20+']})")
ax.xaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0%}")
ax.legend(frameon=False, fontsize=10, ncol=2, loc="lower right")
ax.set_title(f"Narrow and wide Korean hits share the first markets,\nthen spread differently (rho {E6['ko-KR']['rho_low_high']:.2f})", fontsize=15)
show(fig, "eda_6_reach_korean")

c.save_results("eda", R)
print(json.dumps(R, indent=1, ensure_ascii=False, default=str)[:12000])
