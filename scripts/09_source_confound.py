"""Stylometry experiment 2: is authorship accuracy really about the poet, or the website?

Most poets appear on only one site, and each site has its own spelling and
typing habits. If a model learned "which site", it would look like it learned
"which poet". Two checks:

  A. Source prediction. How well do the same features name the website?
     A high score means site habits are strong, so check B matters.
  B. Authorship within one site. Run the authorship test separately inside each
     source, where the site is constant and cannot help. If accuracy stays close
     to the mixed-site score, the models are reading the poets.

(A cross-site test, training on one site and testing on another for the same
poets, is not possible: after deduplication only about 6 poets have 5+ poems on
two sites.)

Run from the project folder:
  python scripts/09_source_confound.py
Writes results/source_confound.md
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ab", ROOT / "scripts" / "08_authorship_baseline.py")
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)

MIN_POEMS, MAX_POEMS, SEED, FOLDS = 20, 40, 13, 5
METHODS = ["word_ngrams", "char_ngrams"]


def cv(X, y, method: str) -> tuple[float, float, float, float]:
    acc, f1 = [], []
    for tr, te in StratifiedKFold(FOLDS, shuffle=True, random_state=SEED).split(X, y):
        m = ab.models()[method]
        m.fit(X[tr], y[tr])
        p = m.predict(X[te])
        acc.append(accuracy_score(y[te], p))
        f1.append(f1_score(y[te], p, average="macro"))
    return np.mean(acc), np.std(acc), np.mean(f1), np.std(f1)


def prepare(df: pd.DataFrame) -> np.ndarray:
    banned = ab.name_words(df)
    return np.array([ab.normalise(t, ti, banned.get(p)) for t, ti, p in
                     zip(df.text, df.title, df.poet_id.fillna(""))])


def main() -> None:
    if not ab.CORPUS.exists():
        sys.exit("Run scripts 01 to 06 first.")
    all_df = pd.read_csv(ab.CORPUS, low_memory=False)
    bench = all_df[all_df.in_benchmark].copy()
    md = ["# Source confound checks", ""]

    # A. Which website? Balanced sample, same normalisation as authorship.
    n_per = int(bench.source.value_counts().min())
    a = bench.sample(frac=1, random_state=SEED).groupby("source").head(min(n_per, 1500))
    Xa, ya = prepare(a), a.source.values
    print(f"A. source prediction: {len(a)} poems, {len(set(ya))} sites (chance {1/len(set(ya)):.0%})")
    md += ["## A. Predicting the website from the poem", "",
           f"{len(a)} poems, balanced over {len(set(ya))} sites (chance {1/len(set(ya)):.0%}).", "",
           "| Method | Accuracy | Macro-F1 |", "|---|---|---|"]
    for m in METHODS:
        r = cv(Xa, ya, m)
        print(f"   {m:<12} accuracy {r[0]:.3f} ± {r[1]:.3f}")
        md.append(f"| {m} | {r[0]:.3f} ± {r[1]:.3f} | {r[2]:.3f} ± {r[3]:.3f} |")

    # B. Authorship inside each site.
    md += ["", "## B. Authorship within a single site", "",
           f"Poets with {MIN_POEMS}+ poems on that site, up to {MAX_POEMS} poems each.", "",
           "| Site | Poets | Poems | Chance | Word n-grams acc | Char n-grams acc | Char n-grams macro-F1 |",
           "|---|---|---|---|---|---|---|"]
    print("B. authorship within one site")
    poets = bench[bench.poet_id.fillna("") != ""]
    for site, g in poets.groupby("source"):
        vc = g.poet_id.value_counts()
        g = g[g.poet_id.isin(vc[vc >= MIN_POEMS].index)]
        if g.poet_id.nunique() < 5:
            print(f"   {site:<12} only {g.poet_id.nunique()} poets with {MIN_POEMS}+ poems, skipped")
            continue
        g = g.sample(frac=1, random_state=SEED).groupby("poet_id").head(MAX_POEMS)
        X, y = prepare(g), g.poet_id.values
        w = cv(X, y, "word_ngrams")
        c = cv(X, y, "char_ngrams")
        k = len(set(y))
        print(f"   {site:<12} {k:>3} poets {len(g):>5} poems   word {w[0]:.3f}   char {c[0]:.3f}")
        md.append(f"| {site} | {k} | {len(g)} | {1/k:.1%} | {w[0]:.3f} ± {w[1]:.3f} | "
                  f"{c[0]:.3f} ± {c[1]:.3f} | {c[2]:.3f} ± {c[3]:.3f} |")
    md += ["", "Fewer poets means an easier task, so compare each site with its own chance rate, "
               "not only with the mixed-site score."]
    out = ab.OUT
    out.mkdir(exist_ok=True)
    (out / "source_confound.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nwrote {out / 'source_confound.md'}")


if __name__ == "__main__":
    main()
