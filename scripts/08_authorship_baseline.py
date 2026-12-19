"""Stylometry experiment 1: authorship attribution baselines.

Task: given a poem, pick its poet from the poets with at least MIN_POEMS poems.
Each poet contributes at most MAX_POEMS poems, so prolific poets do not dominate.
Scores are 5-fold stratified cross-validation, reported as mean and std.

Text is normalised before any model sees it (Devanagari letters, spaces and line
breaks only), so models cannot win on site formatting such as blank lines,
punctuation habits or English transliteration added by one website.

Methods (all classic stylometry, all free and CPU-only):
  majority          always the most common poet (floor)
  delta             Burrows' Delta: z-scored frequencies of the 300 most frequent words,
                    nearest poet centroid by Manhattan distance
  function_words    logistic regression on the 150 most frequent words only
  word_ngrams       TF-IDF word 1-2 grams + linear SVM
  char_ngrams       TF-IDF character 2-5 grams + linear SVM (usually strongest)

Lines that name the poet (bylines, iNepal "name – title" headers) and lines that
repeat the title are removed, or a model could just read the answer.

Run from the project folder:
  python scripts/08_authorship_baseline.py              # the real result
  python scripts/08_authorship_baseline.py --no-clean   # same without name removal, to show the leak
Writes results/authorship_baseline.csv and results/authorship_baseline.md
"""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "interim" / "corpus_v4.csv"     # signature lines removed (step 14)
if not CORPUS.exists():
    CORPUS = ROOT / "data" / "interim" / "corpus_v3.csv"
OUT = ROOT / "results"

MIN_POEMS = 20
MAX_POEMS = 40
SEED = 13
FOLDS = 5
TOKEN = r"(?u)[ऀ-ॣॱ-ॿ]+"


DEV_WORD = re.compile(r"[ऀ-ॣॱ-ॿ]+")


def name_words(df: pd.DataFrame) -> dict:
    """Devanagari words that spell each poet's name, from every spelling we have.

    iNepal starts many poems with a header line "poet name – title", which also
    gives the Devanagari spelling of poets whose name field is in Latin script.
    """
    words: dict = {}
    for r in df.itertuples():
        w = words.setdefault(r.poet_id, set())
        for n in (r.poet_name, r.author):
            w |= {t for t in DEV_WORD.findall(str(n)) if len(t) >= 2}
        for line in str(r.text).split("\n")[:3]:
            if "–" in line or " - " in line:
                head = re.split(r"–| - ", line)[0]
                w |= {t for t in DEV_WORD.findall(head) if len(t) >= 2}
    return words


def normalise(text: str, title: str = "", banned: set | None = None) -> str:
    """Letters, spaces and line breaks only; drop lines that name the poet or repeat the title."""
    banned = banned or set()
    title_key = " ".join(DEV_WORD.findall(str(title)))
    out = []
    for line in str(text).split("\n"):
        words = DEV_WORD.findall(line)
        if not words:
            continue
        joined = " ".join(words)
        if joined == title_key:
            continue
        if banned and len(words) <= 8 and any(w in banned for w in words):
            continue          # byline or "name – title" header
        out.append(joined)
    return "\n".join(out)


class BurrowsDelta(BaseEstimator, ClassifierMixin):
    def __init__(self, n_words: int = 300):
        self.n_words = n_words

    def fit(self, X, y):
        self.vec_ = CountVectorizer(token_pattern=TOKEN, max_features=self.n_words)
        counts = self.vec_.fit_transform(X).toarray().astype(float)
        rel = counts / np.maximum(counts.sum(1, keepdims=True), 1)
        self.mu_, self.sd_ = rel.mean(0), rel.std(0) + 1e-9
        z = (rel - self.mu_) / self.sd_
        y = np.asarray(y)
        self.classes_ = np.unique(y)
        self.centroids_ = np.vstack([z[y == c].mean(0) for c in self.classes_])
        return self

    def predict(self, X):
        counts = self.vec_.transform(X).toarray().astype(float)
        rel = counts / np.maximum(counts.sum(1, keepdims=True), 1)
        z = (rel - self.mu_) / self.sd_
        d = np.abs(z[:, None, :] - self.centroids_[None, :, :]).mean(2)
        return self.classes_[d.argmin(1)]


def models() -> dict:
    return {
        "majority": DummyClassifier(strategy="most_frequent"),
        "delta": BurrowsDelta(300),
        "function_words": make_pipeline(
            CountVectorizer(token_pattern=TOKEN, max_features=150),
            StandardScaler(with_mean=False),
            LogisticRegression(max_iter=3000)),
        "word_ngrams": make_pipeline(
            TfidfVectorizer(token_pattern=TOKEN, ngram_range=(1, 2), min_df=2, sublinear_tf=True),
            LinearSVC(C=0.5)),
        "char_ngrams": make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=2, sublinear_tf=True,
                            max_features=300_000),
            LinearSVC(C=0.5)),
    }


def main() -> None:
    if not CORPUS.exists():
        sys.exit("Run scripts 01 to 06 first.")
    df = pd.read_csv(CORPUS, low_memory=False)
    df = df[df.in_benchmark & (df.poet_id.fillna("") != "")].copy()
    counts = df.poet_id.value_counts()
    keep = counts[counts >= MIN_POEMS].index
    df = df[df.poet_id.isin(keep)]
    df = (df.sample(frac=1, random_state=SEED).groupby("poet_id").head(MAX_POEMS)
            .sort_values(["poet_id", "row_id"]))
    banned = name_words(df)
    if "--no-clean" in sys.argv:
        X = df.text.map(lambda t: normalise(t)).values
        print("NOT removing poet names and title lines (leakage check)")
    else:
        X = np.array([normalise(t, ti, banned.get(p)) for t, ti, p in zip(df.text, df.title, df.poet_id)])
    y = df.poet_id.values
    n_poets = len(np.unique(y))
    print(f"poets: {n_poets}, poems: {len(df)}, poems per poet: {MIN_POEMS} to {MAX_POEMS} "
          f"(chance = {1 / n_poets:.1%})")

    folds = list(StratifiedKFold(FOLDS, shuffle=True, random_state=SEED).split(X, y))
    rows = []
    for name, model in models().items():
        acc, f1 = [], []
        for train, test in folds:
            model.fit(X[train], y[train])
            pred = model.predict(X[test])
            acc.append(accuracy_score(y[test], pred))
            f1.append(f1_score(y[test], pred, average="macro"))
        rows.append({"method": name, "accuracy": np.mean(acc), "accuracy_std": np.std(acc),
                     "macro_f1": np.mean(f1), "macro_f1_std": np.std(f1)})
        print(f"{name:<16} accuracy {np.mean(acc):.3f} ± {np.std(acc):.3f}   "
              f"macro-F1 {np.mean(f1):.3f} ± {np.std(f1):.3f}")

    OUT.mkdir(exist_ok=True)
    res = pd.DataFrame(rows)
    stem = "authorship_baseline_noclean" if "--no-clean" in sys.argv else "authorship_baseline"
    res.to_csv(OUT / f"{stem}.csv", index=False)
    md = [f"# Authorship attribution baselines", "",
          f"{n_poets} poets with {MIN_POEMS}+ poems, up to {MAX_POEMS} poems each "
          f"({len(df)} poems), {FOLDS}-fold stratified CV, seed {SEED}. Chance = {1 / n_poets:.1%}.", "",
          "| Method | Accuracy | Macro-F1 |", "|---|---|---|"]
    md += [f"| {r.method} | {r.accuracy:.3f} ± {r.accuracy_std:.3f} | {r.macro_f1:.3f} ± {r.macro_f1_std:.3f} |"
           for r in res.itertuples()]
    (OUT / f"{stem}.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nwrote {OUT / (stem + '.md')}")


if __name__ == "__main__":
    main()
