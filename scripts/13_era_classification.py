"""Stylometry experiment 5: can the era of a poem be predicted from its text?

Poems by dated poets only (early < 1930, middle 1930-1964, recent >= 1965 by
birth year). Test poets are never seen in training (StratifiedGroupKFold by
poet), so a model cannot win by recognising the poet. Repeated with 5 seeds
because there are few poets. Main metric: macro-F1 (the eras are unbalanced).

Feature sets:
  style       the 18 features from step 10
  metre       chhanda coverage, exact coverage, metrical flag (step 12)
  style+metre
  word        word 1-2 gram TF-IDF
  char        char 2-5 gram TF-IDF
  char+style+metre
Also reports char n-grams with an ordinary poem-level split, to show how much
a split that lets the same poet into train and test inflates the score.

Run after steps 10 and 12:
  python scripts/13_era_classification.py
Writes results/era_classification.md
"""

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nkb.features import FEATURES  # noqa: E402

spec = importlib.util.spec_from_file_location("ab", ROOT / "scripts" / "08_authorship_baseline.py")
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)

ERAS = ["early", "middle", "recent"]
SEEDS = [13, 14, 15, 16, 17]
FOLDS = 5
METRE = ["coverage", "strict_coverage", "metrical"]


def load() -> pd.DataFrame:
    corpus = pd.read_csv(ab.CORPUS, low_memory=False)
    feat = pd.read_csv(ROOT / "data" / "interim" / "features_v1.csv", low_memory=False)
    chh = pd.read_csv(ROOT / "data" / "interim" / "chhanda_v1.csv", low_memory=False)
    chh["metrical"] = (chh.metre != "free").astype(float)
    d = corpus[corpus.in_benchmark & corpus.era.isin(ERAS)][["row_id", "poet_id", "poet_name", "author",
                                                             "era", "title", "text"]]
    d = d.merge(feat[["row_id"] + FEATURES], on="row_id").merge(chh[["row_id"] + METRE], on="row_id")
    return d.reset_index(drop=True)


def dense(d: pd.DataFrame, cols: list[str]) -> np.ndarray:
    return d[cols].fillna(0).values.astype(float)


def run(name: str, d: pd.DataFrame, texts: np.ndarray, y: np.ndarray, splits) -> tuple[list, list, np.ndarray]:
    f1s, accs, preds = [], [], np.empty(len(y), dtype=object)
    for tr, te in splits:
        if name in ("style", "metre", "style+metre"):
            cols = {"style": FEATURES, "metre": METRE, "style+metre": FEATURES + METRE}[name]
            sc = StandardScaler().fit(dense(d.iloc[tr], cols))
            m = LogisticRegression(max_iter=5000, class_weight="balanced")
            m.fit(sc.transform(dense(d.iloc[tr], cols)), y[tr])
            p = m.predict(sc.transform(dense(d.iloc[te], cols)))
        else:
            if name == "word":
                vec = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True,
                                      token_pattern=r"[^\s]+", max_features=200_000)
            else:
                vec = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2, sublinear_tf=True,
                                      max_features=300_000)
            Xtr, Xte = vec.fit_transform(texts[tr]), vec.transform(texts[te])
            if name == "char+style+metre":
                cols = FEATURES + METRE
                sc = StandardScaler().fit(dense(d.iloc[tr], cols))
                w = 0.3
                Xtr = hstack([Xtr, csr_matrix(w * sc.transform(dense(d.iloc[tr], cols)))]).tocsr()
                Xte = hstack([Xte, csr_matrix(w * sc.transform(dense(d.iloc[te], cols)))]).tocsr()
            m = LinearSVC(class_weight="balanced").fit(Xtr, y[tr])
            p = m.predict(Xte)
        f1s.append(f1_score(y[te], p, average="macro"))
        accs.append(accuracy_score(y[te], p))
        preds[te] = p
    return f1s, accs, preds


def main() -> None:
    for f in ["features_v1.csv", "chhanda_v1.csv"]:
        if not (ROOT / "data" / "interim" / f).exists():
            sys.exit(f"Missing data/interim/{f}: run steps 10 and 12 first.")
    d = load()
    eras = [e for e in ERAS if (d.era == e).any()]
    y = d.era.values
    groups = d.poet_id.values
    banned = ab.name_words(d)
    texts = np.array([ab.normalise(t, ti, banned.get(p)) for t, ti, p in zip(d.text, d.title, d.poet_id)])
    counts = d.groupby("era").agg(poems=("row_id", "size"), poets=("poet_id", "nunique")).reindex(eras)
    print("data:\n" + counts.to_string() + "\n")

    rng = np.random.default_rng(0)
    major = pd.Series(y).value_counts().index[0]
    base_major = f1_score(y, [major] * len(y), average="macro")
    base_rand = np.mean([f1_score(y, rng.permutation(y), average="macro") for _ in range(200)])

    results, confusion = [], None
    names = ["style", "metre", "style+metre", "word", "char", "char+style+metre"]
    for name in names:
        f1s, accs = [], []
        for seed in SEEDS:
            splits = list(StratifiedGroupKFold(FOLDS, shuffle=True, random_state=seed).split(texts, y, groups))
            f, a, p = run(name, d, texts, y, splits)
            f1s += f
            accs += a
            if name == "char" and seed == SEEDS[0]:
                confusion = confusion_matrix(y, p, labels=eras)
        results.append({"features": name, "split": "unseen poets", "macro_f1": np.mean(f1s),
                        "f1_sd": np.std(f1s), "accuracy": np.mean(accs)})
        print(f"   {name:<18} unseen poets   macro-F1 {np.mean(f1s):.3f} ± {np.std(f1s):.3f}   "
              f"accuracy {np.mean(accs):.3f}")

    # leaky comparison: same poet may be in train and test
    splits = list(StratifiedKFold(FOLDS, shuffle=True, random_state=SEEDS[0]).split(texts, y))
    f, a, _ = run("char", d, texts, y, splits)
    results.append({"features": "char", "split": "poem-level (leaky)", "macro_f1": np.mean(f),
                    "f1_sd": np.std(f), "accuracy": np.mean(a)})
    print(f"   {'char':<18} poem-level     macro-F1 {np.mean(f):.3f} ± {np.std(f):.3f}   "
          f"accuracy {np.mean(a):.3f}   <- same poets in train and test")
    print(f"\n   baselines: majority class macro-F1 {base_major:.3f}, random labels {base_rand:.3f}")

    md = ["# Era classification", "",
          "Poems by dated poets; era from the poet's birth year. Test poets are never in training "
          f"(StratifiedGroupKFold by poet, {FOLDS} folds x {len(SEEDS)} seeds). Linear models, balanced class weights.",
          "", "| Era | Poems | Poets |", "|---|---|---|"]
    md += [f"| {e} | {int(r.poems)} | {int(r.poets)} |" for e, r in counts.iterrows()]
    md += ["", "| Features | Split | Macro-F1 | SD | Accuracy |", "|---|---|---|---|---|"]
    md += [f"| {r['features']} | {r['split']} | {r['macro_f1']:.3f} | {r['f1_sd']:.3f} | {r['accuracy']:.3f} |"
           for r in results]
    md += [f"| majority class | – | {base_major:.3f} | – | – |", f"| random labels | – | {base_rand:.3f} | – | – |"]
    if confusion is not None:
        md += ["", f"Confusion matrix, char n-grams, unseen poets, seed {SEEDS[0]} (rows = true era):", "",
               "| | " + " | ".join(eras) + " |", "|---" * (len(eras) + 1) + "|"]
        md += [f"| {e} | " + " | ".join(str(v) for v in row) + " |" for e, row in zip(eras, confusion)]
        print("\nconfusion (char, unseen poets; rows = true):")
        print(pd.DataFrame(confusion, index=eras, columns=eras).to_string())
    ab.OUT.mkdir(exist_ok=True)
    (ab.OUT / "era_classification.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nwrote {ab.OUT / 'era_classification.md'}")


if __name__ == "__main__":
    main()
