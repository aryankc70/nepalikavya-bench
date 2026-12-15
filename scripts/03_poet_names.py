"""Phase 0, step 2b: one name per poet.

The same poet is written in Latin on iNepal ("Bhupi Sherchan") and in
Devanagari elsewhere ("भूपी शेरचन"), with spelling variants on top. This
script gives each poet one ID and one display name.

How: every name is turned into a rough Latin consonant skeleton
(भूपी शेरचन -> bhupi seracana -> b p s r c n), and names with the same
skeleton and similar spelling are merged. Fake names (site names, "editor",
"Unknown Author") become empty.

You review the merges in data/interim/poet_merge_review.csv. To fix one,
add a line to data/poet_overrides.csv (raw_name,canonical_name), which is
tracked in git, and run this script again.

Run from the project folder:
  python scripts/03_poet_names.py
Outputs:
  data/interim/corpus_v1.csv          corpus_v0 + poet_id, poet_name
  data/interim/poets.csv              one row per poet
  data/interim/poet_merge_review.csv  every merge of 2+ spellings, to check
"""

import re
import sys
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
from indic_transliteration import sanscript

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
OVERRIDES = ROOT / "data" / "poet_overrides.csv"

FAKE_NAMES = {"unknown author", "unknown", "editor", "admin", "साहित्यपोस्ट",
              "sahityapost", "setopati", "सेतोपाटी", "", "nan"}
MIN_SPELLING_SIMILARITY = 0.75   # vowelled keys must be this similar to merge


def display_name(raw: str) -> str:
    name = unicodedata.normalize("NFC", str(raw))
    name = re.sub(r"[\"'‘’“”]", "", name)
    name = re.sub(r"\s+", " ", name).strip(" -,.|")
    return "" if name.lower() in FAKE_NAMES or "साहित्यपोस्ट" in name else name


def is_devanagari(name: str) -> bool:
    return any("ऀ" <= c <= "ॿ" for c in name)


def latin_key(name: str) -> str:
    """Rough Latin spelling, the same for both scripts as far as possible."""
    if is_devanagari(name):
        name = sanscript.transliterate(name, sanscript.DEVANAGARI, sanscript.HK)
        # Drop the inherent 'a' at word ends: seracana -> seracan, prasada -> prasad
        name = re.sub(r"(?<=[^aeiouAEIOU\s])a\b", "", name)
    s = name.lower()
    s = re.sub(r"\(.*?\)", "", s)               # nicknames in brackets
    for a, b in [("ksh", "ks"), ("x", "ks"), ("chh", "c"), ("ch", "c"), ("sh", "s"),
                 ("z", "s"), ("w", "b"), ("v", "b"), ("ph", "f"), ("ee", "i"),
                 ("oo", "u"), ("aa", "a"), ("ai", "e"), ("ng", "n"), ("y", "e")]:
        s = s.replace(a, b)
    s = s.replace("h", "")                      # aspiration is spelt inconsistently
    return re.sub(r"[^a-z]", "", s)


def skeleton(key: str) -> str:
    """Consonants only, repeats collapsed."""
    s = re.sub(r"[aeiou]", "", key)
    return re.sub(r"(.)\1+", r"\1", s)


def main() -> None:
    corpus_path = INTERIM / "corpus_v0.csv"
    if not corpus_path.exists():
        sys.exit("Run scripts/01_build_corpus.py first.")
    df = pd.read_csv(corpus_path, low_memory=False)

    seto = INTERIM / "setopati_authors.csv"
    if seto.exists():
        a = pd.read_csv(seto).fillna("")
        found = dict(zip(a.url, a.author))
        is_seto = df.source == "Setopati"
        df.loc[is_seto, "author"] = df.loc[is_seto, "url"].map(found).fillna("")
        print(f"Setopati authors filled from scrape: {(df.loc[is_seto, 'author'] != '').sum():,}")
    else:
        print("No setopati_authors.csv yet: Setopati rows keep no author for now.")

    df["author_clean"] = df["author"].fillna("").map(display_name)
    overrides = {}
    if OVERRIDES.exists():
        o = pd.read_csv(OVERRIDES).fillna("")
        overrides = {display_name(r): c.strip() for r, c in zip(o.raw_name, o.canonical_name)}
        print(f"applying {len(overrides)} manual overrides")
    df["author_clean"] = df["author_clean"].map(lambda n: overrides.get(n, n))

    names = (df[df.author_clean != ""].groupby("author_clean").size()
             .rename("n_rows").reset_index())
    names["key"] = names.author_clean.map(latin_key)
    names["skeleton"] = names.key.map(skeleton)

    # Within each skeleton, merge spellings that are close enough.
    names = names.sort_values("n_rows", ascending=False)
    group_of, next_id = {}, 0
    for _, grp in names.groupby("skeleton", sort=False):
        heads: list[tuple[str, int]] = []      # (key of first name in group, group id)
        for name, key in zip(grp.author_clean, grp.key):
            for head_key, gid in heads:
                if SequenceMatcher(None, key, head_key).ratio() >= MIN_SPELLING_SIMILARITY:
                    group_of[name] = gid
                    break
            else:
                group_of[name] = next_id
                heads.append((key, next_id))
                next_id += 1
    names["group"] = names.author_clean.map(group_of)

    # Display name: the most used Devanagari spelling, else the most used one.
    def pick(g: pd.DataFrame) -> str:
        dev = g[g.author_clean.map(is_devanagari)]
        return (dev if len(dev) else g).sort_values("n_rows", ascending=False).author_clean.iloc[0]

    canonical = names.groupby("group").apply(pick, include_groups=False)
    names["poet_name"] = names.group.map(canonical)
    totals = names.groupby("group").n_rows.sum().sort_values(ascending=False)
    pid = {g: f"P{i:04d}" for i, g in enumerate(totals.index, 1)}
    names["poet_id"] = names.group.map(pid)

    m = names.set_index("author_clean")
    df["poet_id"] = df.author_clean.map(m.poet_id).fillna("")
    df["poet_name"] = df.author_clean.map(m.poet_name).fillna("")
    df.drop(columns=["author_clean"]).to_csv(INTERIM / "corpus_v1.csv", index=False)

    final = df[df.is_canonical & ~df.prose_rule & ~df.is_bundle]
    poets = (final[final.poet_id != ""].groupby(["poet_id", "poet_name"]).size()
             .rename("n_poems").reset_index().sort_values("n_poems", ascending=False))
    variants = names.groupby("poet_id").author_clean.apply(lambda s: " | ".join(s))
    poets["spellings"] = poets.poet_id.map(variants)
    poets.to_csv(INTERIM / "poets.csv", index=False)

    review = names[names.groupby("poet_id").author_clean.transform("size") > 1]
    review = review.sort_values(["poet_id", "n_rows"], ascending=[True, False])
    review[["poet_id", "poet_name", "author_clean", "n_rows"]].rename(
        columns={"author_clean": "spelling"}).to_csv(INTERIM / "poet_merge_review.csv", index=False)

    print(f"raw author spellings: {len(names):,}")
    print(f"poets after merging:  {names.poet_id.nunique():,}")
    print(f"poets with 2+ spellings merged: {review.poet_id.nunique():,} (check poet_merge_review.csv)")
    print(f"final poems with a poet: {(final.poet_id != '').sum():,} of {len(final):,}")
    for k in (5, 10, 20, 50):
        sel = poets[poets.n_poems >= k]
        print(f"poets with {k}+ poems: {len(sel):>4}  covering {sel.n_poems.sum():,} poems")
    print("\ntop 15 poets:")
    print(poets.head(15).to_string(index=False))


if __name__ == "__main__":
    main()
