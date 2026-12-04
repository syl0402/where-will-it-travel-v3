"""Illustrative case study figures and cards (results.json['illustrative_cases'], s6_case_ranks.parquet, s5_titles.parquet). Stored numbers only.
Main case: Notes from the Last Row. Cases were shown or chosen after the frozen 2026 evaluation: description, not evidence."""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

import core as c
import viz_style as vs

J = json.loads(c.RESULTS.read_text(encoding="utf-8"))
CS = J["illustrative_cases"]["cases"]
E = J["s5"]["evaluation"]
SEL = J["selection"]
MAIN = CS["286360"]
RK = pd.read_parquet(c.PROC / "s6_case_ranks.parquet")
P = pd.read_parquet(c.PROC / "s5_titles.parquet")
METH = ["B0", "B1", "I1", "I2", "I3", "I4"]
LAB = {"B0": "B0\nmarket\npopularity", "B1": "B1\nlanguage\nhistory", "I1": "I1\nlanguage +\ncountry", "I2": "I2\n+ genre",
       "I3": "I3\n+ similar\n(lang, genre)", "I4": "I4\n+ similar\n(+ synopsis)"}
SHORT = {"Notes from the Last Row": "Notes from the Last Row", "The Final Problem": "The Final Problem",
         "Single's Inferno Reunion": "Single's Inferno Reunion", "Made with Love": "Made with Love"}
vs.apply_style()
plt.rcParams["font.family"] = ["DejaVu Sans", "Malgun Gothic"]          # fallback for Korean original titles

# ---- 1. similar titles of the main case (the final model's definition: language/origin + genre) ----
fig, ax = plt.subplots(figsize=(13, 5.6))
ax.axis("off")
sim = MAIN["similar"]["nnLG"][:5]
hdr = ["Similar past title", "Released", "Genres", "Overseas markets entered"]
xs = [0.0, 0.42, 0.58, 0.82]
for x, h in zip(xs, hdr):
    ax.text(x, 0.9, h, fontsize=13, color=vs.MUTED, transform=ax.transAxes)
for k, s in enumerate(sim):
    y = 0.76 - k * 0.14
    ax.text(xs[0], y, f"{k + 1}. {s['name']}", fontsize=15, fontweight="bold" if k < 3 else "normal", transform=ax.transAxes)
    ax.text(xs[1], y, s["release"][:7], fontsize=14, transform=ax.transAxes)
    ax.text(xs[2], y, s["genres"].replace("|", ", "), fontsize=14, transform=ax.transAxes)
    ax.add_patch(Rectangle((xs[3], y - 0.01), 0.16 * s["overseas_entries"] / 92, 0.05, color=vs.ACCENT if k < 3 else vs.NEUTRAL,
                           transform=ax.transAxes))
    ax.text(xs[3] + 0.16 * s["overseas_entries"] / 92 + 0.008, y, f"{s['overseas_entries']}", fontsize=14, transform=ax.transAxes)
ax.set_title(f"{MAIN['name']} ({MAIN['original_name']}): its 5 closest past titles are Korean mystery dramas that reached {min(x['overseas_entries'] for x in sim)}–{max(x['overseas_entries'] for x in sim)} markets (it reached {MAIN['entries']})\n"
             f"(similarity = same language/origin + genre overlap, titles closed by the decision date {MAIN['decision_date']}; top 3 on the card)",
             fontsize=15)
vs.save_final(fig, "s6_case_similar", pd.DataFrame(sim))
plt.close(fig)


# ---- 2. top 10 markets by information set (same layout as the Lady Dua figure) ----
def grid(case, name, title):
    xpos = {"B0": 0, "B1": 1, "I1": 2.4, "I2": 3.4, "I3": 4.6, "I4": 5.6}
    fig, ax = plt.subplots(figsize=(14, 8.8))
    rows = []
    base = {"I1": "B1", "I2": "I1", "I3": "I2", "I4": "I2"}          # outline = not in the list it extends (I3 and I4 both extend I2)
    for m in METH:
        prev = {r["market"] for r in case["top10"][base[m]]} if m in base else None
        for r in case["top10"][m]:
            x, y = xpos[m], r["rank"]
            new = prev is not None and r["market"] not in prev
            ax.add_patch(Rectangle((x - 0.45, y - 0.42), 0.9, 0.84, facecolor=vs.ACCENT if r["hit"] else "white", alpha=0.18 if r["hit"] else 1,
                                   edgecolor=vs.GRID, lw=1))
            if new:
                ax.add_patch(Rectangle((x - 0.45, y - 0.42), 0.9, 0.84, fill=False, edgecolor=vs.TEXT, lw=2.5))
            ax.text(x, y, r["market"], ha="center", va="center", fontsize=15, fontweight="bold" if r["hit"] else "normal",
                    color=vs.TEXT if r["hit"] else vs.MUTED)
            rows.append(dict(method=m, new_vs_previous=new, **r))
        ax.text(xpos[m], 0.1, LAB[m], ha="center", va="bottom", fontsize=12)
        ax.text(xpos[m], 10.75, f"{case['hits'][m]}/10", ha="center", va="top", fontsize=15, fontweight="bold",
                color=vs.ACCENT if m == SEL["info"] else vs.TEXT)
    ax.axvline(1.7, color=vs.TEXT, lw=1.2)
    ax.axvline(4.0, color=vs.NEUTRAL, lw=1, ls=":")
    ax.text(0.5, -1.9, "Rules (no training)", ha="center", fontsize=13, color=vs.MUTED)
    ax.text(2.9, -1.9, f"ML ({SEL['alg']}), information added →", ha="center", fontsize=13, color=vs.MUTED)
    ax.text(5.1, -1.9, f"parallel branches of I2; final model = {SEL['info']}", ha="center", fontsize=13, color=vs.MUTED)
    ax.set_xlim(-0.6, 6.2)
    ax.set_ylim(11.2, -2.3)
    ax.set_yticks(range(1, 11), [f"#{k}" for k in range(1, 11)])
    ax.set_xticks([])
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.set_title(title + f"\n(shaded = entered within 8 weeks, {case['entries']} of {case['overseas_markets']} overseas markets; "
                 f"outlined = new vs the list it extends: I1 vs B1, I2 vs I1, I3·I4 vs I2)", fontsize=14)
    vs.save_final(fig, name, pd.DataFrame(rows))
    plt.close(fig)


grid(MAIN, "s6_case_rank_change", "Notes from the Last Row: language history lifts hits from 0 to 9; later information swaps one or two markets (10 → 9 → 10)")

# ---- 3. rank moves of the markets near the top-10 cut-off (main case) ----
R = RK[RK.tmdb_id == 286360].pivot(index="market", columns="method", values="rank")[METH]
Y = RK[(RK.tmdb_id == 286360) & (RK.method == "I3")].set_index("market").y
show = R[(R[["B1", "I1", "I2", "I3", "I4"]] <= 10).any(axis=1) & ~(R[["B1", "I1", "I2", "I3", "I4"]] <= 8).all(axis=1)].index
fig, ax = plt.subplots(figsize=(12, 7))
mx = ["B1", "I1", "I2", "I3"]
for mk in show:
    col = {"JP": vs.ACCENT, "BD": vs.SUPPORT}.get(mk, vs.NEUTRAL)
    v = R.loc[mk, mx].clip(upper=20).to_numpy()
    ax.plot(range(len(mx)), v, "-o", color=col, lw=3 if col != vs.NEUTRAL else 1.5, ms=8)
    ax.text(len(mx) - 1 + 0.08, v[-1], f"{mk} ({'entered' if Y[mk] else 'not entered'})", va="center", fontsize=13, color=col if col != vs.NEUTRAL else vs.MUTED)
    for k, val in enumerate(R.loc[mk, mx]):
        if val > 20:
            ax.text(k, 20.6, f"#{int(val)}", ha="center", fontsize=11, color=col)
ax.axhspan(10.5, 21.5, color=vs.GRID, alpha=0.5, lw=0)
ax.text(-0.25, 10.8, "outside the top 10", fontsize=12, color=vs.MUTED, va="top")
ax.set_ylim(21.5, 0.5)
ax.set_yticks([1, 5, 10, 15, 20], ["#1", "#5", "#10", "#15", "#20+"])
ax.set_xticks(range(len(mx)), [LAB[m].replace("\n", " ") for m in mx], fontsize=12)
ax.set_xlim(-0.3, len(mx) + 0.5)
ax.set_title("Notes from the Last Row: Japan enters with country information, drops with genre history, returns with similar titles\n"
             "(ranks of markets near the top-10 cut-off; one title, illustrative)", fontsize=15)
vs.save_final(fig, "s6_case_rank_moves", R.loc[show].reset_index().assign(entered=lambda d: d.market.map(Y).astype(int)))
plt.close(fig)

# ---- 4. where the cases sit among the 229 titles (final model hits) ----
fig, ax = plt.subplots(figsize=(13, 6.2))
p = P.ML_p10.to_numpy()
cnt = pd.Series(p).value_counts().sort_index()
ax.bar(cnt.index * 10, cnt.values, width=0.7, color=vs.NEUTRAL)
ax.axvline(p.mean() * 10, color=vs.TEXT, ls="--", lw=1)
ax.text(p.mean() * 10 + 0.1, cnt.max() * 0.93, f"final model mean {p.mean() * 10:.2f}\nceiling {E['ceiling'] * 10:.2f}\nB1 {E['B1']['p10'] * 10:.2f}\n"
        f"B0 {E['B0']['p10'] * 10:.2f}", va="top", fontsize=12)
marks = [("286360", vs.ACCENT, (-1.0, 26)), ("290720", vs.SUPPORT, (-3.2, 2)), ("313995", vs.SUPPORT, (-0.9, 14)), ("315595", vs.TEXT, (-0.4, 20))]
for tid, col, (dx, dy) in marks:
    cs = CS[tid]
    h, hb = cs["hits"][SEL["info"]], cs["hits"]["B1"]
    top = cnt.get(h / 10, 0)
    tag = {"main": "main case", "support": "support", "counterexample": "counterexample"}[cs["role"]]
    ax.annotate(f"{cs['name']} [{tag}]\nfinal {h} · B1 {hb}", (h, top), (h + dx, top + 6 + dy), ha="center", fontsize=12, color=col,
                fontweight="bold", arrowprops=dict(arrowstyle="-", color=col))
ax.set_ylim(0, cnt.max() + 40)
ax.set_xticks(range(0, 11))
ax.set_xlabel("Final-model hits in the top 10 markets (2026 title)")
ax.set_ylabel("Titles")
ax.set_title(f"The main case's 10/10 is in the top group (percentile {MAIN['final_percentile'] * 100:.0f}), not typical: the 229-title mean is {p.mean() * 10:.2f}",
             fontsize=15)
vs.save_final(fig, "s6_case_position", pd.DataFrame(dict(hits=(cnt.index * 10).round().astype(int), titles=cnt.values)))
plt.close(fig)

# ---- 5. case cards ----
NOTE = {"main": "Illustrative case chosen after the 2026 results to explain the method. Its gain over B1 (+1) is larger than the 2026 average (+0.15).",
        "support": "Illustrative case. Differences between B1 and the I1–I4 lists reflect all added variables together, not one variable.",
        "counterexample": "Counterexample: the final model hit fewer markets than the language-history rule (B1). Average gains do not hold for every title."}


def card(cs, name):
    fig = plt.figure(figsize=(16, 9))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 9)
    ax.add_patch(FancyBboxPatch((0.4, 4.3), 2.6, 3.9, boxstyle="round,pad=0.05", fc="#f2f2f2", ec=vs.GRID))
    ax.text(1.7, 6.25, "poster\n(TMDB)", ha="center", va="center", fontsize=12, color=vs.MUTED)
    role = {"main": "MAIN ILLUSTRATIVE CASE", "support": "SUPPORTING CASE", "counterexample": "COUNTEREXAMPLE"}[cs["role"]]
    ax.text(0.4, 8.55, role, fontsize=13, color=vs.ACCENT if cs["role"] == "main" else vs.MUTED, fontweight="bold")
    ax.text(3.3, 7.95, cs["name"], fontsize=24, fontweight="bold")
    ax.text(3.3, 7.35, f"{cs['original_name']}  ·  {cs['lang']} / {cs['origin'] or 'origin missing'}  ·  {cs['genres'].replace('|', ', ')}", fontsize=14)
    ax.text(3.3, 6.85, f"Released {cs['release']}  ·  decision date {cs['decision_date']}  ·  final model {SEL['info']}-{SEL['alg']}", fontsize=13, color=vs.MUTED)
    ax.text(3.3, 6.05, f"Entered {cs['entries']} of {cs['overseas_markets']} overseas markets within 8 weeks   (ceiling {cs['ceiling']}/10)", fontsize=15)
    hs = "   ".join(f"{m} {cs['hits'][m]}" for m in METH)
    ax.text(3.3, 5.45, f"Hits in the top 10:  {hs}", fontsize=15, fontweight="bold")
    ax.text(3.3, 4.85, f"Final model {cs['hits'][SEL['info']]}/10 vs B1 {cs['hits']['B1']}/10 vs B0 {cs['hits']['B0']}/10"
            f"   ·   percentile {cs['final_percentile'] * 100:.0f} of 229 titles", fontsize=14, color=vs.MUTED)
    ax.text(0.4, 3.85, "Similar past titles (language/origin + genre)", fontsize=13, color=vs.MUTED)
    for k, s in enumerate(cs["similar"]["nnLG"][:3]):
        ax.text(0.4, 3.35 - k * 0.5, f"{s['name']} ({s['release'][:4]}) — {s['overseas_entries']} market{'' if s['overseas_entries'] == 1 else 's'}", fontsize=13)
    ax.text(8.2, 3.85, f"Final model's top 10 (shaded = entered)", fontsize=13, color=vs.MUTED)
    for k, r in enumerate(cs["top10"][SEL["info"]]):
        x, y = 8.2 + (k % 5) * 1.5, 3.05 - (k // 5) * 1.0
        ax.add_patch(Rectangle((x, y - 0.3), 1.35, 0.75, facecolor=vs.ACCENT if r["hit"] else "white", alpha=0.2 if r["hit"] else 1, ec=vs.GRID))
        ax.text(x + 0.675, y + 0.13, f"{r['rank']}. {r['market']}", ha="center", fontsize=14, fontweight="bold" if r["hit"] else "normal")
        ax.text(x + 0.675, y - 0.17, r["region"], ha="center", fontsize=10, color=vs.MUTED)
    ax.text(0.4, 0.45, NOTE[cs["role"]] + "  A review order for market discussions, not a demand forecast.", fontsize=12, color=vs.MUTED, style="italic")
    vs.save_final(fig, name, pd.DataFrame([dict(method=m, hits=cs["hits"][m]) for m in METH]))
    plt.close(fig)


for tid, fname in (("286360", "s6_card_notes_from_the_last_row"), ("290720", "s6_card_the_final_problem"),
                   ("313995", "s6_card_singles_inferno_reunion"), ("315595", "s6_card_made_with_love")):
    card(CS[tid], fname)
grid(CS["290720"], "s6_support_final_problem_rank_change",
     "The Final Problem: language history points to Latin America (7/10); adding I1 shifts the list to Europe (10/10)")
print("saved")
