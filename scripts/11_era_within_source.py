"""Check: are the era trends from step 10 real, or caused by which website a poem came from?

Older poems mostly come from KavitaKosh and iNepal, whose editors may type
punctuation and line breaks in their own way. Here we:
  1. count dated poets per site and era,
  2. repeat the era test inside each site separately (poet-level medians,
     Kruskal-Wallis when every era present on that site has >= 3 poets),
  3. a pooled test that removes the site effect: each poet's mean per site,
     minus that site's average, then a Spearman correlation with era order
     (early=0, middle=1, recent=2). Holm-corrected over all features.

Run after step 10:
  python scripts/11_era_within_source.py
Writes results/era_within_source.md
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kruskal, spearmanr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nkb.features import FEATURES  # noqa: E402

FEAT = ROOT / "data" / "interim" / "features_v1.csv"
OUT = ROOT / "results"
ERAS = ["early", "middle", "recent"]
MIN_POEMS = 3     # poems a poet needs on one site to count


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def main() -> None:
    if not FEAT.exists():
        sys.exit("Run scripts/10_style_features.py first.")
    f = pd.read_csv(FEAT, low_memory=False)
    d = f[f.era.isin(ERAS)]
    n = d.groupby(["source", "poet_id"]).size()
    keep = n[n >= MIN_POEMS].index
    d = d.set_index(["source", "poet_id"]).loc[lambda x: x.index.isin(keep)].reset_index()
    ps = d.groupby(["source", "poet_id", "era"])[FEATURES].mean().reset_index()

    md = ["# Era trends inside each site", ""]
    counts = ps.groupby(["source", "era"]).size().unstack().reindex(columns=ERAS).fillna(0).astype(int)
    print("dated poets per site and era (>= %d poems on that site):" % MIN_POEMS)
    print(counts.to_string(), "\n")
    md += ["Dated poets per site and era (poets with >= %d poems on that site):" % MIN_POEMS, "",
           "| Site | " + " | ".join(ERAS) + " |", "|---" * (len(ERAS) + 1) + "|"]
    md += [f"| {s} | " + " | ".join(str(v) for v in row) + " |" for s, row in counts.iterrows()]

    # 2. per-site tests
    md += ["", "## Per-site tests (poet-level medians; p not Holm-corrected)", "",
           "| Site | Feature | " + " | ".join(ERAS) + " | p |", "|---" * (len(ERAS) + 3) + "|"]
    for site, g in ps.groupby("source"):
        eras_here = [e for e in ERAS if (g.era == e).sum() >= 3]
        if len(eras_here) < 2:
            continue
        print(f"{site}: eras with >= 3 poets: {eras_here}")
        for feat in FEATURES:
            groups = [g.loc[g.era == e, feat].dropna().values for e in eras_here]
            _, p = kruskal(*groups)
            meds = {e: np.median(g.loc[g.era == e, feat]) if (g.era == e).any() else np.nan for e in ERAS}
            cells = " | ".join("–" if np.isnan(meds[e]) else f"{meds[e]:.3f}" for e in ERAS)
            md.append(f"| {site} | {feat} | {cells} | {p:.4f} |")
            if p < 0.05:
                print(f"   {feat:<22} " + "  ".join(f"{e} {meds[e]:7.3f}" for e in ERAS) + f"   p {p:.4f}")

    # 3. pooled, site-adjusted trend
    adj = ps.copy()
    adj[FEATURES] = adj[FEATURES] - adj.groupby("source")[FEATURES].transform("mean")
    adj["era_rank"] = adj.era.map({e: i for i, e in enumerate(ERAS)})
    rows = []
    for feat in FEATURES:
        x = adj[[feat, "era_rank"]].dropna()
        rho, p = spearmanr(x.era_rank, x[feat])
        rows.append({"feature": feat, "rho": rho, "p": p})
    res = pd.DataFrame(rows)
    res["p_holm"] = holm(res.p.values)
    res = res.sort_values("p")
    print(f"\nsite-adjusted trend across eras ({len(adj)} poet-site rows), Spearman rho with era order:")
    md += ["", f"## Site-adjusted trend ({len(adj)} poet-site rows)", "",
           "Each poet's mean on a site minus that site's mean, correlated with era order "
           "(early=0, middle=1, recent=2). Negative rho = falls over time.", "",
           "| Feature | rho | p (Holm) |", "|---|---|---|"]
    for r in res.itertuples():
        star = " *" if r.p_holm < 0.05 else ""
        print(f"   {r.feature:<22} rho {r.rho:+.3f}   p_holm {r.p_holm:.4f}{star}")
        md.append(f"| {r.feature} | {r.rho:+.3f} | {r.p_holm:.4f}{star} |")

    OUT.mkdir(exist_ok=True)
    (OUT / "era_within_source.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT / 'era_within_source.md'}")


if __name__ == "__main__":
    main()
