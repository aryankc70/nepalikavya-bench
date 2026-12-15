"""Phase 0, step 1: merge the scraped sources into one deduplicated corpus.

Reads three raw files from data/raw/ and writes:
  data/interim/corpus_v0.csv         every row, with flags and duplicate groups
  data/interim/corpus_v0_stats.json  the counts printed at the end

Run from the project folder:
  python scripts/01_build_corpus.py
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nkb.text import clean_text, devanagari_share, match_key, verse_lines  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "interim"

# Settings. Keep them here so the paper can quote them.
MIN_LETTERS = 50          # texts with fewer Devanagari letters are treated as empty
PROSE_LINE_CHARS = 90     # mean characters per line above this looks like prose
CANDIDATE_COSINE = 0.2    # pairs below this are never compared further
DUP_COSINE = 0.7          # char 5-gram cosine at or above this = same poem
DUP_LINE_SHARE = 0.6      # or this share of the shorter poem's lines match...
LINE_MATCH_JACCARD = 0.6  # ...where a line "matches" at this 3-gram Jaccard
MAX_LENGTH_RATIO = 2.0    # longer text over 2x the shorter = a bundle, not a copy

# When a poem appears on several sites, keep the copy from the first site here.
# KavitaKosh writes poet names in Devanagari, so it goes first.
SOURCE_PRIORITY = ["KavitaKosh", "iNepal", "Sahityapost", "Setopati"]


def load_sources() -> pd.DataFrame:
    files = {
        "raw_poems.csv": {"title": "title", "author": "author", "text": "text",
                          "url": "url", "source": "source"},
        "poems_sahityapost.csv": {"Title": "title", "Author_Title": "author",
                                  "Content": "text", "URL": "url", "Source": "source"},
        "poems_setopati.csv": {"Title": "title", "Author_Title": "author",
                               "Content": "text", "URL": "url", "Source": "source",
                               "Date": "date_raw"},
    }
    frames = []
    for name, columns in files.items():
        path = RAW / name
        if not path.exists():
            sys.exit(f"Missing {path}. See the setup steps for which file goes where.")
        df = pd.read_csv(path)
        missing = [c for c in columns if c not in df.columns]
        if missing:
            sys.exit(f"{name} has no column(s) {missing}. Columns found: {list(df.columns)}")
        df = df[list(columns)].rename(columns=columns)
        df["raw_file"] = name
        frames.append(df)
        print(f"loaded {name}: {len(df):,} rows")
    df = pd.concat(frames, ignore_index=True)
    for col in ["title", "author", "text", "url", "source"]:
        df[col] = df[col].fillna("").astype(str)
    return df


def add_flags(df: pd.DataFrame) -> pd.DataFrame:
    df["text"] = df["text"].map(clean_text)
    df["key"] = df["text"].map(match_key)
    lines = df["text"].map(verse_lines)
    df["n_lines"] = lines.map(len)
    df["mean_line_chars"] = lines.map(lambda ls: float(np.mean([len(l) for l in ls])) if ls else 0.0)
    df["devanagari_share"] = df["text"].map(devanagari_share).round(3)

    book_page = (df["text"].str.contains("इस पुस्तक के कवर")
                 | (df["text"].str.contains("ISBN") & df["text"].str.contains("प्रकाशक")))
    empty = df["key"].str.len() < MIN_LETTERS
    df["drop_reason"] = np.select([book_page, empty], ["book_page", "empty"], default="")
    df["prose_rule"] = df["mean_line_chars"] > PROSE_LINE_CHARS
    return df


def line_grams(text: str) -> list[set]:
    out = []
    for line in verse_lines(text):
        k = match_key(line)
        if len(k) >= 8:
            out.append({k[i:i + 3] for i in range(len(k) - 2)})
    return out


def line_share(a: list[set], b: list[set]) -> tuple[float, float]:
    """Share of the shorter poem's lines found in the longer one, and length ratio."""
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if not short or not long_:
        return 0.0, 1.0
    hits = 0
    for g in short:
        best = max(len(g & h) / len(g | h) for h in long_)
        hits += best >= LINE_MATCH_JACCARD
    return hits / len(short), len(long_) / len(short)


def find_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    keep = df.index[df["drop_reason"] == ""]
    keys = df.loc[keep, "key"].tolist()
    print(f"comparing {len(keys):,} texts for duplicates...")
    X = TfidfVectorizer(analyzer="char", ngram_range=(5, 5), sublinear_tf=True,
                        dtype=np.float32).fit_transform(keys)
    rows, cols, sims = [], [], []
    for start in range(0, X.shape[0], 1000):
        S = (X[start:start + 1000] @ X.T).tocoo()
        m = (S.data >= CANDIDATE_COSINE) & (S.row + start < S.col)
        rows += list(S.row[m] + start)
        cols += list(S.col[m])
        sims += list(S.data[m])
    pairs = pd.DataFrame({"a": rows, "b": cols, "cosine": sims})

    grams = [line_grams(t) for t in df.loc[keep, "text"]]
    shares = [line_share(grams[a], grams[b]) for a, b in zip(pairs.a, pairs.b)]
    pairs["line_share"] = [s for s, _ in shares]
    pairs["length_ratio"] = [r for _, r in shares]
    pairs["is_dup"] = (pairs.cosine >= DUP_COSINE) | (
        (pairs.line_share >= DUP_LINE_SHARE) & (pairs.length_ratio <= MAX_LENGTH_RATIO))
    pairs["is_bundle"] = (pairs.line_share >= DUP_LINE_SHARE) & (pairs.length_ratio > MAX_LENGTH_RATIO)

    n = len(keys)
    d = pairs[pairs.is_dup]
    _, label = connected_components(coo_matrix((np.ones(len(d)), (d.a, d.b)), shape=(n, n)),
                                    directed=False)
    df["dup_group"] = -1
    df.loc[keep, "dup_group"] = label

    # A long post that contains another poem whole is a bundle of several poems.
    bundle_pos = set()
    for a, b in zip(pairs.a[pairs.is_bundle], pairs.b[pairs.is_bundle]):
        bundle_pos.add(a if len(grams[a]) > len(grams[b]) else b)
    df["is_bundle"] = False
    df.loc[keep[list(bundle_pos)], "is_bundle"] = True

    # One kept copy per group: preferred source first, then the longest text.
    rank = {s: i for i, s in enumerate(SOURCE_PRIORITY)}
    df["source_rank"] = df["source"].map(rank).fillna(len(rank))
    df["text_len"] = df["text"].str.len()
    order = df.loc[keep].sort_values(["dup_group", "source_rank", "text_len"],
                                     ascending=[True, True, False])
    canonical = order.drop_duplicates("dup_group").index
    df["is_canonical"] = False
    df.loc[canonical, "is_canonical"] = True
    df["group_size"] = df.groupby("dup_group")["dup_group"].transform("size").where(df.dup_group >= 0, 0)

    OUT.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(OUT / "dup_pairs_v0.csv", index=False)
    return df.drop(columns=["source_rank", "text_len", "key"])


def main() -> None:
    df = load_sources()
    df = add_flags(df)
    df = find_duplicates(df)
    df.insert(0, "row_id", [f"r{i:05d}" for i in range(len(df))])

    unique = df[df.is_canonical]
    final = unique[~unique.prose_rule & ~unique.is_bundle]
    stats = {
        "rows_total": len(df),
        "rows_by_source": df.source.value_counts().to_dict(),
        "dropped_book_pages": int((df.drop_reason == "book_page").sum()),
        "dropped_empty": int((df.drop_reason == "empty").sum()),
        "duplicate_groups": int((unique.group_size > 1).sum()),
        "extra_copies_removed": int(((df.drop_reason == "") & ~df.is_canonical).sum()),
        "unique_texts": len(unique),
        "unique_prose_like": int(unique.prose_rule.sum()),
        "unique_bundles": int(unique.is_bundle.sum()),
        "unique_poems_final": len(final),
        "final_by_source": final.source.value_counts().to_dict(),
    }
    df.to_csv(OUT / "corpus_v0.csv", index=False)
    (OUT / "corpus_v0_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False))
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    print(f"\nwrote {OUT / 'corpus_v0.csv'}")


if __name__ == "__main__":
    main()
