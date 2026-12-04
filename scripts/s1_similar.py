"""Step 1 EDA, E7-E9 (plan 6). Every signal for a title uses only titles closed by its decision date (first day of its release
quarter). Descriptive single-signal association (within-title AUC); no model is fitted. Lady Dua uses only her pre-release metadata."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

import core as c
import eda_util as u
import viz_style as v

v.apply_style()
AN = c.ROOT / "figures/analysis"
T = c.titles()
C = np.array(c.markets())
Y, O = c.outcomes(T, list(C))
dev = c.dev_index(T)
yr = T.release.dt.year.to_numpy()
creg = np.array([c.REGION_OF[m] for m in C])
lang = T.lang.to_numpy()
org = [set(o.split("|")) for o in T.origin]
gen = [set(g.split("|")) for g in T.genres]
V = c.embeddings(T.tmdb_id)
rel, ids = T.release.to_numpy().astype("int64"), T.tmdb_id.to_numpy()
KS = [1, 2, 3, 5, 7, 10, 15, 20, 30, 50]
VARS = {"L": "L", "G": "G", "T": "T", "L+G": "LG", "L+T": "LT", "G+T": "GT", "L+G+T": "LGT"}
MS = [1, 5, 20]


def parts(i, H, Vi=None, li=None, oi=None, gi=None):
    """L, G, T of target i (or given metadata) against candidates H; T = cosine percentile within candidates (NaN if no synopsis)."""
    Vi = V[i] if Vi is None else Vi
    li, oi, gi = (lang[i], org[i], gen[i]) if li is None else (li, oi, gi)
    L = np.array([.5 * (lang[j] == li) + .5 * bool(org[j] & oi) for j in H])
    G = np.array([len(gen[j] & gi) / len(gen[j] | gi) for j in H])
    cos = V[H] @ Vi
    Tp = np.full(len(H), np.nan)
    ok = ~np.isnan(cos)
    if ok.sum() > 1:
        Tp[ok] = (rankdata(cos[ok].round(9)) - 1) / (ok.sum() - 1)
    return dict(L=L, G=G, T=Tp)


def combo(P, name):
    with np.errstate(all="ignore"):
        s = np.nanmean(np.stack([P[k] for k in name]), 0)
    return np.nan_to_num(s, nan=0.0)                   # no usable component: all ties, broken by recency


def order(s, H):
    return np.lexsort((ids[H], -rel[H], -np.round(s, 12)))


def nn_rates(H, o, base):
    """Unweighted entry rate per market among the first k neighbours, for every k in KS (fallback: base)."""
    cy, co = np.cumsum(Y[H[o]] * O[H[o]], 0), np.cumsum(O[H[o]], 0)
    out = {}
    for k in KS:
        kk = min(k, len(o)) - 1
        with np.errstate(invalid="ignore", divide="ignore"):
            out[k] = np.where(co[kk] > 0, cy[kk] / co[kk], base)
    return out


# ---------------- E7 and E8: one pass over development titles ----------------
SIG = ["base", "same_lang", "same_region", "lang_hist", "origin_hist", "genre_hist", "nn_LG", "nn_LGT"]
auc7 = {(vn, k): np.full(len(dev), np.nan) for vn in VARS for k in KS}
ref = {n: np.full(len(dev), np.nan) for n in ["base", "lang_all"]}
auc8 = {(n, m): np.full(len(dev), np.nan) for n in ["lang_hist", "origin_hist", "genre_hist"] for m in MS}
sig_auc = {n: np.full(len(dev), np.nan) for n in SIG}
corr = np.full((len(dev), len(SIG), len(SIG)), np.nan)
sparse = []
share = (Y * O).sum(1) / O.sum(1)                       # title-level reach: share of overseas markets entered
reach = {n: np.full(len(dev), np.nan) for n in list(VARS) + ["lang_all", "history_all"]}
for a, i in enumerate(dev):
    H = np.flatnonzero(c.history(T, T.qs.iloc[i]))
    base = u.market_rate(Y, O, H)
    y_i, o_i = Y[i], O[i]
    P = parts(i, H)
    nn = {}
    for vn, code in VARS.items():
        oo = order(combo(P, code), H)
        r_ = nn_rates(H, oo, base)
        nn[code] = r_
        reach[vn][a] = share[H[oo][:10]].mean()
        for k in KS:
            auc7[vn, k][a] = u.auc_title(r_[k] + 1e-6 * base, y_i, o_i)
    same_l = H[lang[H] == lang[i]]
    same_o = H[[bool(org[j] & org[i]) for j in H]]
    ref["base"][a] = u.auc_title(base, y_i, o_i)
    reach["lang_all"][a] = share[same_l].mean() if len(same_l) else share[H].mean()
    reach["history_all"][a] = share[H].mean()
    ref["lang_all"][a] = u.auc_title((u.market_rate(Y, O, same_l) if len(same_l) else base) + 1e-6 * base, y_i, o_i)
    hist = {}
    for m in MS:
        hl = u.shrunk_rate(Y, O, same_l, base, m)
        ho = u.shrunk_rate(Y, O, same_o, base, m)
        hg = np.mean([u.shrunk_rate(Y, O, H[[g in gen[j] for j in H]], base, m) for g in gen[i]], 0)
        for n, x in (("lang_hist", hl), ("origin_hist", ho), ("genre_hist", hg)):
            auc8[n, m][a] = u.auc_title(x, y_i, o_i)
        if m == 5:
            hist = dict(lang_hist=hl, origin_hist=ho, genre_hist=hg)
    S = dict(base=base, same_lang=np.isin(C, c.MAIN_LANG.get(lang[i], "").split()).astype(float),
             same_region=np.isin(creg, [c.REGION_OF[x] for x in org[i] if x in c.REGION_OF]).astype(float),
             nn_LG=nn["LG"][10], nn_LGT=nn["LGT"][10], **hist)
    for n in SIG:
        sig_auc[n][a] = u.auc_title(S[n], y_i, o_i)
    A = np.stack([S[n][o_i] for n in SIG], 1)
    with np.errstate(invalid="ignore"):
        corr[a] = spearmanr(A).statistic
    sparse.append(dict(year=yr[i], history=len(H), same_lang=len(same_l), same_origin=len(same_o)))
    if a % 200 == 0:
        print(a, "of", len(dev), flush=True)

yd = yr[dev]
ok = ~np.isnan(ref["base"])                             # titles with 0 < entries < markets
R = {"n_titles_auc": int(ok.sum())}


def summ(x):
    x = x[ok]
    return dict(mean=float(np.nanmean(x)), ci=u.boot_mean(np.nan_to_num(x, nan=.5), yd[ok]),
                by_year={int(y): float(np.nanmean(x[yd[ok] == y])) for y in range(2022, 2026)})


R["E7_reference"] = {n: summ(x) for n, x in ref.items()}


def dsum(x):
    x = x[ok]
    f = np.isfinite(x)
    return dict(mean=float(x[f].mean()), ci=u.boot_mean(x[f], yd[ok][f]), n=int(f.sum()))


tr = share[dev]
R["E7b_reach"] = {n: dict(rho_all=u.rho(x, tr), rho_within_year_mean=float(np.mean([u.rho(x[yd == y], tr[yd == y]) for y in range(2022, 2026)])))
                  for n, x in reach.items()}
pd.DataFrame([dict(source=n, **d) for n, d in R["E7b_reach"].items()]).to_csv(v.DATA / "eda_7b_reach.csv", index=False, encoding="utf-8-sig")
curve = pd.DataFrame([dict(variant=vn, k=k, auc=float(np.nanmean(auc7[vn, k][ok])), **{f"auc_{y}": float(np.nanmean(auc7[vn, k][ok][yd[ok] == y])) for y in range(2022, 2026)})
                      for vn in VARS for k in KS])
curve.to_csv(v.DATA / "eda_7_similarity_k.csv", index=False, encoding="utf-8-sig")
best = curve.auc.max()
rule = curve[curve.auc >= best - .005]
simple = sorted(VARS, key=len)                          # fewer components = simpler
rec = rule.assign(nc=rule.variant.map(lambda s: len(s.split("+")))).sort_values(["nc", "k"]).iloc[0]
k_rule = {vn: int(curve[(curve.variant == vn) & (curve.auc >= curve[curve.variant == vn].auc.max() - .005)].k.min()) for vn in VARS}
R["E7_similarity"] = dict(curve=curve.round(4).to_dict("records"), best=dict(curve.loc[curve.auc.idxmax()]), rule_pick=dict(variant=rec.variant, k=int(rec.k), auc=float(rec.auc)),
                          smallest_k_within_0005_per_variant=k_rule,
                          at_k10={vn: summ(auc7[vn, 10]) for vn in VARS},
                          diff_LGT_minus_LG_k10=dsum(auc7["L+G+T", 10] - auc7["L+G", 10]),
                          diff_LG_k10_minus_lang_all=dsum(auc7["L+G", 10] - ref["lang_all"]),
                          diff_LT_k15_minus_lang_all=dsum(auc7["L+T", 15] - ref["lang_all"]),
                          diff_LG_k15_minus_L_k15=dsum(auc7["L+G", 15] - auc7["L", 15]))

fig, ax = plt.subplots(figsize=(12, 7))
STY = {"L": (v.NEUTRAL, ":"), "G": (v.NEUTRAL, "--"), "T": (v.NEUTRAL, "-."), "L+G": (v.SUPPORT, "-"), "L+T": ("#7a5195", "-"),
       "G+T": ("#ef8a17", "-"), "L+G+T": (v.ACCENT, "-")}
for vn in VARS:
    d = curve[curve.variant == vn]
    col, ls = STY[vn]
    ax.plot(d.k, d.auc, ls, color=col, lw=2.8 if vn in ("L+G", "L+G+T") else 1.8, marker="o", ms=4, label=vn)
for n, lab_, col in (("base", "Market popularity only", v.MUTED), ("lang_all", "All past same-language titles", v.TEXT)):
    ax.axhline(R["E7_reference"][n]["mean"], color=col, lw=1, ls="--")
    ax.text(51, R["E7_reference"][n]["mean"], f" {lab_}", va="center", fontsize=11, color=col)
ax.set_xscale("log")
ax.set_xticks(KS, [str(k) for k in KS])
ax.set_xlabel("Number of most similar past titles used (k)")
ax.set_ylabel(f"Within-title AUC (mean of {ok.sum()} titles)")
ax.legend(frameon=False, fontsize=11, ncol=2, loc="lower right", title="Similarity from", title_fontsize=11)
b = curve.loc[curve.auc.idxmax()]
ax.set_title(f"Similar titles rank markets about as well as all same-language titles ({R['E7_reference']['lang_all']['mean']:.3f}),\n"
             f"not better: best {b.variant} at k={int(b.k)} ({b.auc:.3f}); genre or synopsis alone {curve[curve.variant == 'G'].auc.max():.2f}", fontsize=14)
fig.savefig(AN / "eda_7_similarity_k.png")
plt.close(fig)

# E8: overlap, single-signal AUC, shrinkage, sparsity
M8 = pd.DataFrame(np.nanmean(corr[ok], 0), index=SIG, columns=SIG)
M8.round(4).to_csv(v.DATA / "eda_8_signal_correlation.csv", encoding="utf-8-sig")
SA = pd.DataFrame([dict(signal=n, **{k: (x if k != "ci" else None) for k, x in summ(sig_auc[n]).items() if k != "by_year"},
                        ci_lo=summ(sig_auc[n])["ci"][0], ci_hi=summ(sig_auc[n])["ci"][1], **{f"auc_{y}": x for y, x in summ(sig_auc[n])["by_year"].items()})
                   for n in SIG]).drop(columns="ci")
SA.to_csv(v.DATA / "eda_8_signal_auc.csv", index=False, encoding="utf-8-sig")
MSD = pd.DataFrame([dict(signal=n, m=m, auc=float(np.nanmean(auc8[n, m][ok]))) for n in ["lang_hist", "origin_hist", "genre_hist"] for m in MS])
m_rule = {n: int(d[d.auc >= d.auc.max() - .005].m.min()) for n, d in MSD.groupby("signal")}
SP = pd.DataFrame(sparse)
R["E8_signals"] = dict(correlation=M8.round(4).to_dict(), single_auc=SA.round(4).to_dict("records"), shrinkage=MSD.round(4).to_dict("records"), m_rule=m_rule,
                       sparsity=dict(same_lang_median=float(SP.same_lang.median()), same_lang_under5=float((SP.same_lang < 5).mean()),
                                     same_lang_under20=float((SP.same_lang < 20).mean()), same_origin_under5=float((SP.same_origin < 5).mean()),
                                     history_by_year=SP.groupby("year").history.median().to_dict()))
LAB = {"base": "Market popularity (A)", "same_lang": "Same main language (B)", "same_region": "Same region (B)", "lang_hist": "Language history (B)",
       "origin_hist": "Country history (B)", "genre_hist": "Genre history (C)", "nn_LG": "Similar titles L+G (D')", "nn_LGT": "Similar titles L+G+T (D)"}
fig, (a1, a2) = plt.subplots(1, 2, figsize=(19, 8), gridspec_kw=dict(width_ratios=[1.15, 1], wspace=.6))
im = a1.imshow(M8, cmap="RdBu_r", vmin=-1, vmax=1)
for i in range(len(SIG)):
    for j in range(len(SIG)):
        a1.text(j, i, f"{M8.iloc[i, j]:.2f}", ha="center", va="center", fontsize=11, color="white" if abs(M8.iloc[i, j]) > .6 else v.TEXT)
a1.set_xticks(range(len(SIG)), [LAB[s] for s in SIG], rotation=40, ha="right", fontsize=11)
a1.set_yticks(range(len(SIG)), [LAB[s] for s in SIG], fontsize=11)
off = M8.where(~np.eye(len(SIG), dtype=bool)).stack().sort_values(ascending=False)
a1.set_title(f"Most overlapping: {LAB[off.index[0][0]].split(' (')[0]} vs\n{LAB[off.index[0][1]].split(' (')[0]} (rho {off.iloc[0]:.2f})", fontsize=14)
a1.set_xlabel("Spearman correlation across a title's overseas markets, averaged over titles")
S2 = SA.sort_values("mean")
yy = np.arange(len(S2))
a2.hlines(yy, S2.ci_lo, S2.ci_hi, color=v.NEUTRAL, lw=2.5)
a2.plot(S2["mean"], yy, "o", color=v.ACCENT, ms=9)
for y_, mm in zip(yy, S2["mean"]):
    a2.text(mm, y_ + .28, f"{mm:.3f}", ha="center", fontsize=11)
a2.axvline(.5, color=v.MUTED, lw=1, ls="--")
a2.set_yticks(yy, [LAB[s] for s in S2.signal], fontsize=11)
a2.set_xlabel("Within-title AUC of the signal alone (0.5 = random; 95% interval)")
top = S2.iloc[-1]
a2.set_title(f"Each signal alone: {LAB[top.signal].split(' (')[0]} ranks best ({top['mean']:.3f})", fontsize=14)
fig.savefig(AN / "eda_8_signals.png")
plt.close(fig)

# ---------------- E9: Lady Dua's comparables at her decision date ----------------
meta, EL = c.lead()
qs = pd.Timestamp(meta["qs"])
H = np.flatnonzero(c.history(T, qs))
P = parts(None, H, Vi=EL, li=meta["lang"], oi=set(meta["origin"].split("|")), gi=set(meta["genres"].split("|")))
rows = []
for method, code in (("Genre only (G)", "G"), ("Language + genre + synopsis (L+G+T)", "LGT")):
    s = combo(P, code)
    for r_, j in enumerate(H[order(s, H)][:5], 1):
        ent = C[(Y[j] * O[j]) == 1]
        reg = pd.Series([c.REGION_OF[x] for x in ent]).value_counts()
        rows.append(dict(method=method, rank=r_, tmdb_id=int(ids[j]), name=T.name.iloc[j], original_name=T.original_name.iloc[j], lang=lang[j],
                         origin=T.origin.iloc[j], genres=T.genres.iloc[j], release=str(T.release.iloc[j].date()), L=P["L"][order(s, H)][r_ - 1],
                         G=P["G"][order(s, H)][r_ - 1], T=P["T"][order(s, H)][r_ - 1], overseas_entered=len(ent),
                         top_regions=", ".join(f"{k} {n}" for k, n in reg.head(3).items())))
L9 = pd.DataFrame(rows)
L9.to_csv(v.DATA / "eda_9_lead_comparables.csv", index=False, encoding="utf-8-sig")
R["E9_lead"] = dict(lead={k: meta[k] for k in ("tmdb_id", "name", "original_name", "genres", "release", "qs")}, history_titles=len(H),
                    comparables=L9.drop(columns=["original_name"]).round(3).to_dict("records"))
fig, ax = plt.subplots(figsize=(16, 7.5))
ax.axis("off")
for col, method in enumerate(L9.method.unique()):
    d = L9[L9.method == method]
    x0 = .02 + col * .5
    ax.text(x0, .95, method, fontsize=15, fontweight="bold", color=v.ACCENT if col else v.MUTED, transform=ax.transAxes)
    for k, r_ in enumerate(d.itertuples()):
        yv = .82 - k * .16
        ax.text(x0, yv, f"{r_.rank}. {r_.name} ({r_.release[:4]}, {r_.lang}-{r_.origin})", fontsize=13, transform=ax.transAxes)
        ax.text(x0 + .02, yv - .055, f"{r_.genres.replace('|', ', ')} | {r_.overseas_entered} overseas markets: {r_.top_regions}", fontsize=10.5,
                color=v.MUTED, transform=ax.transAxes)
ax.set_title(f"Lady Dua ({meta['genres'].replace('|', ', ')}, released {meta['release']}): past titles that look alike\n"
             f"(decision date {meta['qs']}; only titles closed by then, n={len(H)})", fontsize=15)
fig.savefig(AN / "eda_9_lead_comparables.png")
plt.close(fig)

c.save_results("eda_similar", R)
print(json.dumps({k: R[k] for k in R if k not in ("E8_signals",)}, indent=1, ensure_ascii=False, default=str)[:6000])
print(json.dumps(R["E7b_reach"], indent=0))
print({k: R["E7_similarity"][k] for k in R["E7_similarity"] if k.startswith("diff")})
print(M8.round(2).to_string())
print(SA.round(3).to_string())
print(MSD.round(4).to_string(), m_rule)
print(R["E8_signals"]["sparsity"])
print(L9[["method", "rank", "name", "release", "genres", "overseas_entered", "top_regions"]].to_string())
