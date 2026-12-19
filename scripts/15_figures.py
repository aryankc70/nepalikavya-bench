"""Paper figures, drawn from the files that steps 08, 10 and 12 write.

  fig1_era_trends    poet-level dots by era: syllables per line, line length
                     variation, share of poems in classical metre
  fig2_authorship    authorship accuracy by method (85 poets)
  fig3_metre_rules   share of lines that scan exactly under the named metre,
                     for each syllable-weight rule set

Run after steps 08, 10 and 12:
  python scripts/15_figures.py
Writes figures/*.pdf (for the paper) and figures/*.png (for slides).
Labels are in English so no Devanagari font is needed.
"""

import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
RESULTS = ROOT / "results"
OUT = ROOT / "figures"

ERAS = ["early", "middle", "recent"]
ERA_LABELS = ["Early\nborn <1930", "Middle\n1930–64", "Recent\n≥1965"]
MIN_POEMS = 3
ACCENT = "#257de0"      # one hue; the highlighted bar
MUTED = "#b4b4b4"       # other bars, individual poets
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "savefig.dpi": 300, "savefig.bbox": "tight",
})


def save(fig, name: str) -> None:
    OUT.mkdir(exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"{name}.{ext}")
    plt.close(fig)
    print(f"wrote figures/{name}.pdf and .png")


def fig1_era() -> None:
    feat = pd.read_csv(INTERIM / "features_v1.csv", low_memory=False)
    chh = pd.read_csv(INTERIM / "chhanda_v1.csv", low_memory=False)[["row_id", "metre"]]
    d = feat.merge(chh, on="row_id")
    d = d[d.era.isin(ERAS)]
    n = d.groupby("poet_id").size()
    d = d[d.poet_id.isin(n[n >= MIN_POEMS].index)].copy()
    d["metrical"] = (d.metre != "free").astype(float) * 100
    poet = d.groupby(["poet_id", "era"])[["aksharas_per_line", "akshara_cv", "metrical"]].mean().reset_index()
    counts = poet.era.value_counts().reindex(ERAS).fillna(0).astype(int)

    panels = [("aksharas_per_line", "Syllables (aksharas) per line", "{:.0f}"),
              ("akshara_cv", "Variation in line length (CV)", "{:.2f}"),
              ("metrical", "Poems in a classical metre (%)", "{:.0f}%")]
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 2.8))
    rng = np.random.default_rng(0)
    for ax, (col, title, fmt) in zip(axes, panels):
        for i, e in enumerate(ERAS):
            v = poet.loc[poet.era == e, col].values
            if len(v) == 0:
                continue
            ax.scatter(i + rng.uniform(-0.17, 0.17, len(v)), v, s=14, color=MUTED, edgecolor="white",
                       linewidth=0.5, zorder=2)
            med = np.median(v) if col != "metrical" else np.mean(v)
            ax.plot([i - 0.3, i + 0.3], [med, med], color=ACCENT, linewidth=2, solid_capstyle="round", zorder=3)
            ax.annotate(fmt.format(med), (i + 0.32, med), va="center", fontsize=8, color=TEXT)
        ax.set_title(title)
        ax.set_xticks(range(len(ERAS)))
        ax.set_xticklabels([f"{l}\n{counts[e]} poets" for l, e in zip(ERA_LABELS, ERAS)], fontsize=7.5)
        ax.set_xlim(-0.5, len(ERAS) - 0.3)
        ax.yaxis.grid(True, color=GRID, linewidth=0.6)
        ax.set_axisbelow(True)
    axes[2].set_ylim(bottom=-3)
    fig.text(0.01, -0.07, "Each dot is one poet (poets with 3+ dated poems). Blue line: median "
             "(mean for the metre panel, since most poets are at 0%).", fontsize=7.5, color=TEXT2)
    fig.tight_layout()
    save(fig, "fig1_era_trends")


def fig2_authorship() -> None:
    a = pd.read_csv(RESULTS / "authorship_baseline.csv")
    names = {"char_ngrams": "Char 2–5 grams", "word_ngrams": "Word 1–2 grams", "function_words": "Function words",
             "delta": "Burrows' Delta", "majority": "Majority class"}
    a = a[a.method.isin(names)].copy()
    a["label"] = a.method.map(names)
    a = a.sort_values("accuracy")
    fig, ax = plt.subplots(figsize=(4.6, 2.2))
    colors = [ACCENT if m == "char_ngrams" else MUTED for m in a.method]
    ax.barh(a.label, a.accuracy * 100, xerr=a.accuracy_std * 100, color=colors, height=0.6,
            error_kw=dict(ecolor=TEXT2, elinewidth=0.8, capsize=2))
    for y, (v, sd) in enumerate(zip(a.accuracy * 100, a.accuracy_std * 100)):
        ax.annotate(f"{v:.1f}%", (v + sd + 1.5, y), va="center", fontsize=8, color=TEXT)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Accuracy (%), 5-fold CV")
    ax.set_title("Authorship attribution, 85 poets (chance 1.2%)")
    ax.xaxis.grid(True, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    save(fig, "fig2_authorship")


def fig3_metre_rules() -> None:
    md = (RESULTS / "chhanda_eval.md").read_text(encoding="utf-8")
    rows = []
    for line in md.splitlines():
        m = re.match(r"\|\s*([a-z_]+)\s*\|\s*0\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|\s*([\d.]+)\s*\|", line)
        if m:
            rows.append((m.group(1), float(m.group(3)) * 100, float(m.group(4)) * 100))
    if not rows:
        print("no rule rows found in results/chhanda_eval.md; skipping fig3")
        return
    labels = {"sanskrit": "Sanskrit rules", "nepali": "Nepali rules",
              "nepali_aspirate": "Nepali + aspirate clusters heavy",
              "nepali_light_ya": "Nepali + C+ya light", "nepali_light_ra": "Nepali + C+ra light"}
    r = pd.DataFrame(rows, columns=["rules", "named", "any"])
    r["first"] = (r.rules != "nepali").astype(int)          # Nepali rules above a tie
    r = r.sort_values(["named", "first"], ascending=[True, False])
    fig, ax = plt.subplots(figsize=(4.8, 2.3))
    # dots, not bars: the axis does not start at zero
    y = np.arange(len(r))
    ax.hlines(y, r.named.min() - 2, r.named, color=GRID, linewidth=1, zorder=1)
    colors = [ACCENT if x == "nepali" else MUTED for x in r.rules]
    ax.scatter(r.named, y, s=60, color=colors, edgecolor="white", linewidth=1, zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([labels.get(x, x) for x in r.rules])
    for yy, v in zip(y, r.named):
        ax.annotate(f"{v:.1f}%", (v + 0.35, yy), va="center", fontsize=8, color=TEXT)
    lo = np.floor(r.named.min()) - 2
    ax.set_xlim(lo, r.named.max() + 2)
    ax.set_xlabel("Lines that scan exactly under the poem's named metre (%)")
    ax.set_title("Which syllable-weight rules Nepali poets follow")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    fig.text(0.01, -0.13, "53 poems that name their metre, 3,292 lines.", fontsize=7.5, color=TEXT2)
    save(fig, "fig3_metre_rules")


def main() -> None:
    need = [INTERIM / "features_v1.csv", INTERIM / "chhanda_v1.csv", RESULTS / "authorship_baseline.csv",
            RESULTS / "chhanda_eval.md"]
    missing = [str(p.relative_to(ROOT)) for p in need if not p.exists()]
    if missing:
        sys.exit("Missing: " + ", ".join(missing) + ". Run steps 08, 10 and 12 first.")
    fig1_era()
    fig2_authorship()
    fig3_metre_rules()


if __name__ == "__main__":
    main()
