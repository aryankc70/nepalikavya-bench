"""Stylometry experiment 3: interpretable style features.

  1. Computes the 18 features in nkb/features.py for every benchmark poem.
  2. Era analysis: do early, middle and recent poets differ in style?
     Features are first averaged per poet, so one prolific poet cannot decide
     the result. Kruskal-Wallis test per feature, Holm-corrected p-values,
     effect size epsilon-squared.
  3. Authorship with the 18 features alone (same 85-poet setup as step 08),
     and char n-grams + features together, to see if the features add signal.

Run from the project folder:
  python scripts/10_style_features.py
Writes data/interim/features_v1.csv, results/era_features.md,
results/era_features.csv and results/authorship_features.md
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from scipy.stats import kruskal
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nkb.features import FEATURES, poem_features  # noqa: E402

spec = importlib.util.spec_from_file_location("ab", ROOT / "scripts" / "08_authorship_baseline.py")
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)

ERAS = ["early", "middle", "recent"]
MIN_POEMS_PER_POET_ERA = 3      # a poet needs this many poems to count in the era test


def holm(p: np.ndarray) -> np.ndarray:
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(p) - rank) * p[i])
        adj[i] = min(1.0, running)
    return adj


def era_analysis(feat: pd.DataFrame) -> pd.DataFrame:
    d = feat[feat.era.isin(ERAS)]
    n_per = d.groupby("poet_id").size()
    d = d[d.poet_id.isin(n_per[n_per >= MIN_POEMS_PER_POET_ERA].index)]
    poet = d.groupby(["poet_id", "era"])[FEATURES].mean().reset_index()
    rows = []
    for f in FEATURES:
        groups = [poet.loc[poet.era == e, f].dropna().values for e in ERAS]
        if min(len(g) for g in groups) < 3:
            continue
        H, p = kruskal(*groups)
        n = sum(len(g) for g in groups)
        rows.append({"feature": f, **{f"{e}_median": float(np.median(g)) for e, g in zip(ERAS, groups)},
                     "H": H, "p": p, "epsilon2": (H - len(groups) + 1) / (n - len(groups))})
    poets_per_era = poet.era.value_counts().reindex(ERAS).fillna(0).astype(int).to_dict()
    print("Poets per era (with >= %d poems):" % MIN_POEMS_PER_POET_ERA, poets_per_era)
    if not rows:
        print("  Not enough poets in every era (need >= 3 each); era test skipped.")
        return pd.DataFrame(), poets_per_era
    res = pd.DataFrame(rows)
    res["p_holm"] = holm(res.p.values)
    return res.sort_values("p"), poets_per_era


def authorship(feat: pd.DataFrame) -> list[dict]:
    d = feat[feat.poet_id.fillna("") != ""]
    vc = d.poet_id.value_counts()
    d = d[d.poet_id.isin(vc[vc >= ab.MIN_POEMS].index)]
    d = d.sample(frac=1, random_state=ab.SEED).groupby("poet_id").head(ab.MAX_POEMS) \
         .sort_values(["poet_id", "row_id"])
    banned = ab.name_words(d)
    texts = np.array([ab.normalise(t, ti, banned.get(p)) for t, ti, p in zip(d.text, d.title, d.poet_id)])
    F = d[FEATURES].fillna(0).values
    y = d.poet_id.values
    folds = list(StratifiedKFold(ab.FOLDS, shuffle=True, random_state=ab.SEED).split(texts, y))
    out = []
    for name in ["features_only", "char_ngrams", "char_ngrams_plus_features"]:
        acc, f1 = [], []
        for tr, te in folds:
            sc = StandardScaler().fit(F[tr])
            Ftr, Fte = sc.transform(F[tr]), sc.transform(F[te])
            if name == "features_only":
                m = LogisticRegression(max_iter=5000).fit(Ftr, y[tr])
                p = m.predict(Fte)
            else:
                vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2,
                                      sublinear_tf=True, max_features=300_000)
                Xtr, Xte = vec.fit_transform(texts[tr]), vec.transform(texts[te])
                if name == "char_ngrams_plus_features":
                    w = 0.3   # features are 18 dense columns next to 300k sparse ones
                    Xtr = hstack([Xtr, csr_matrix(Ftr * w)]).tocsr()
                    Xte = hstack([Xte, csr_matrix(Fte * w)]).tocsr()
                p = LinearSVC(C=0.5).fit(Xtr, y[tr]).predict(Xte)
            acc.append(accuracy_score(y[te], p))
            f1.append(f1_score(y[te], p, average="macro"))
        out.append({"method": name, "acc": np.mean(acc), "acc_sd": np.std(acc),
                    "f1": np.mean(f1), "f1_sd": np.std(f1)})
        print(f"   {name:<28} accuracy {np.mean(acc):.3f} ± {np.std(acc):.3f}   macro-F1 {np.mean(f1):.3f}")
    return out, len(set(y)), len(d)


def main() -> None:
    if not ab.CORPUS.exists():
        sys.exit("Run scripts 01 to 06 first.")
    df = pd.read_csv(ab.CORPUS, low_memory=False)
    df = df[df.in_benchmark].copy()
    print(f"computing {len(FEATURES)} features for {len(df):,} poems...")
    f = pd.DataFrame([poem_features(t) for t in df.text.fillna("")], index=df.index)
    feat = pd.concat([df[["row_id", "source", "poet_id", "poet_name", "author", "era", "title", "text"]], f], axis=1)
    feat.drop(columns=["text", "title", "author"]).to_csv(ROOT / "data" / "interim" / "features_v1.csv", index=False)

    out = ab.OUT
    out.mkdir(exist_ok=True)

    print("\nera analysis (poet-level)")
    res, poets_per_era = era_analysis(feat)
    res.to_csv(out / "era_features.csv", index=False)
    md = ["# Style features by era", "",
          f"Poet-level medians (each poet's poems averaged first). Poets per era: {poets_per_era}. "
          f"Kruskal-Wallis across the 3 eras, Holm-corrected over {len(res)} features.", "",
          "| Feature | Early | Middle | Recent | p (Holm) | Effect (ε²) |", "|---|---|---|---|---|---|"]
    for r in res.itertuples():
        star = " *" if r.p_holm < 0.05 else ""
        md.append(f"| {r.feature} | {r.early_median:.3f} | {r.middle_median:.3f} | {r.recent_median:.3f} | "
                  f"{r.p_holm:.4f}{star} | {r.epsilon2:.2f} |")
        print(f"   {r.feature:<22} early {r.early_median:7.3f}  middle {r.middle_median:7.3f}  "
              f"recent {r.recent_median:7.3f}   p_holm {r.p_holm:.4f}{star}")
    md += ["", "\\* significant at 0.05 after Holm correction. ε² above 0.14 is usually read as a large effect."]
    (out / "era_features.md").write_text("\n".join(md), encoding="utf-8")

    print("\nauthorship with style features")
    rows, k, n = authorship(feat)
    md = ["# Authorship: style features vs character n-grams", "",
          f"{k} poets, {n} poems, same folds as step 08.", "",
          "| Method | Accuracy | Macro-F1 |", "|---|---|---|"]
    md += [f"| {r['method']} | {r['acc']:.3f} ± {r['acc_sd']:.3f} | {r['f1']:.3f} ± {r['f1_sd']:.3f} |" for r in rows]
    (out / "authorship_features.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nwrote {out / 'era_features.md'} and {out / 'authorship_features.md'}")


if __name__ == "__main__":
    main()
