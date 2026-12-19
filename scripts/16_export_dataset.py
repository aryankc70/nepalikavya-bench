"""Build the public release of the NepaliKavya dataset (for Mendeley Data / Hugging Face).

Poem texts are copyrighted, so the release holds:
  poems.csv                 one row per benchmark poem: IDs, source, URL, title, poet,
                            dates, era, metre label, sizes. No poem text.
  poets.csv                 one row per poet: name, birth/death year, date source, poem count
  features.csv              the 18 style features (step 10)
  metre.csv                 chhanda scanner output (step 12) and self-named metres
  splits.json               the exact folds used in the paper (authorship, era)
  public_domain_texts.csv   full text, only for poets who died 50+ years ago
  README.md                 data card
  LICENSE.txt               CC BY 4.0 for the labels, features and metadata
  CITATION.cff              how to cite (fill in the DOI after Mendeley publishes)

Run after steps 01-14:
  python scripts/16_export_dataset.py
Writes release/nepalikavya_v1.0/ and release/nepalikavya_v1.0.zip.
Check release/public_domain_review.csv before uploading.
"""

import importlib.util
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
VERSION = "1.0"
OUT = ROOT / "release" / f"nepalikavya_v{VERSION}"
COPYRIGHT_YEARS = 50                 # Nepal Copyright Act 2059 (2002): life + 50 years
PD_DIED_BEFORE = date.today().year - COPYRIGHT_YEARS - 1   # died in or before this year -> 50 full years have passed
SETOPATI_REMOVED_BELOW_ID = 299491   # pages at or below this ID were removed by the site (step 02)
ERAS = ["early", "middle", "recent"]

spec = importlib.util.spec_from_file_location("ab", ROOT / "scripts" / "08_authorship_baseline.py")
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)


def url_status(row) -> str:
    if row.source == "Setopati":
        m = re.search(r"/(\d+)/?$", str(row.url))
        if m and int(m.group(1)) <= SETOPATI_REMOVED_BELOW_ID:
            return "removed_by_site"
    return "live_at_scrape"


def authorship_folds(df: pd.DataFrame) -> dict:
    """Same selection and folds as step 08."""
    d = df[df.poet_id.fillna("") != ""]
    counts = d.poet_id.value_counts()
    d = d[d.poet_id.isin(counts[counts >= ab.MIN_POEMS].index)]
    d = d.sample(frac=1, random_state=ab.SEED).groupby("poet_id").head(ab.MAX_POEMS) \
         .sort_values(["poet_id", "row_id"])
    folds = StratifiedKFold(ab.FOLDS, shuffle=True, random_state=ab.SEED).split(d.row_id, d.poet_id)
    out = {}
    for k, (_, te) in enumerate(folds):
        for rid in d.row_id.values[te]:
            out[rid] = k
    return {"task": "authorship", "poets": int(d.poet_id.nunique()), "poems": len(d),
            "rule": f"poets with >= {ab.MIN_POEMS} poems, at most {ab.MAX_POEMS} each, "
                    f"StratifiedKFold({ab.FOLDS}, seed {ab.SEED})",
            "test_fold": out}


def era_folds(df: pd.DataFrame, seed: int = 13) -> dict:
    """Same as step 13, first seed: test poets never appear in training."""
    d = df[df.era.isin(ERAS)].reset_index(drop=True)
    folds = StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(d.row_id, d.era, d.poet_id)
    out = {}
    for k, (_, te) in enumerate(folds):
        for rid in d.row_id.values[te]:
            out[rid] = k
    return {"task": "era", "poems": len(d), "poets": int(d.poet_id.nunique()),
            "rule": f"StratifiedGroupKFold(5, seed {seed}) grouped by poet; paper averages seeds 13-17",
            "test_fold": out}


def main() -> None:
    need = ["corpus_v3.csv", "corpus_v4.csv", "features_v1.csv", "chhanda_v1.csv"]
    missing = [f for f in need if not (INTERIM / f).exists()]
    if missing:
        sys.exit("Missing data/interim/" + ", ".join(missing) + ": run steps 01-14 first.")

    v3 = pd.read_csv(INTERIM / "corpus_v3.csv", low_memory=False)
    v4 = pd.read_csv(INTERIM / "corpus_v4.csv", low_memory=False)[["row_id", "text"]]
    df = v3[v3.in_benchmark].drop(columns=["text"]).merge(v4, on="row_id", how="left")
    df["text"] = df.text.fillna("")
    feat = pd.read_csv(INTERIM / "features_v1.csv", low_memory=False)
    chh = pd.read_csv(INTERIM / "chhanda_v1.csv", low_memory=False)

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # poems.csv -------------------------------------------------------------
    lines = df.text.map(lambda t: [l for l in str(t).split("\n") if l.strip()])
    poems = pd.DataFrame({
        "poem_id": df.row_id,
        "source": df.source,
        "url": df.url,
        "url_status": df.apply(url_status, axis=1),
        "title": df.title,
        "poet_id": df.poet_id,
        "poet_name": df.poet_name,
        "poet_born": df.poet_born,
        "poet_died": df.poet_died,
        "era": df.era,
        "published_raw": df.date_raw,
        "n_lines": lines.map(len),
        "n_words": df.text.map(lambda t: len(str(t).split())),
        "duplicate_group": df.dup_group,
    })
    poems = poems.merge(chh[["row_id", "metre", "named"]].rename(
        columns={"row_id": "poem_id", "metre": "metre_scanner", "named": "metre_self_named"}),
        on="poem_id", how="left")
    poems["public_domain_text"] = poems.poet_died.notna() & (poems.poet_died <= PD_DIED_BEFORE)
    poems.to_csv(OUT / "poems.csv", index=False)

    # poets.csv -------------------------------------------------------------
    poets = (df[df.poet_id.fillna("") != ""]
             .groupby("poet_id")
             .agg(poet_name=("poet_name", "first"), born=("poet_born", "first"),
                  died=("poet_died", "first"), date_source=("date_source", "first"),
                  era=("era", "first"), poems=("row_id", "size"),
                  sources=("source", lambda s: ";".join(sorted(set(s)))))
             .reset_index().sort_values("poems", ascending=False))
    poets.to_csv(OUT / "poets.csv", index=False)

    # features and metre ----------------------------------------------------
    fcols = [c for c in feat.columns if c not in ("source", "poet_id", "poet_name", "era")]
    feat[feat.row_id.isin(df.row_id)][fcols].rename(columns={"row_id": "poem_id"}) \
        .to_csv(OUT / "features.csv", index=False)
    mcols = [c for c in chh.columns if c not in ("source", "poet_id", "poet_name", "era")]
    chh[chh.row_id.isin(df.row_id)][mcols].rename(columns={"row_id": "poem_id"}) \
        .to_csv(OUT / "metre.csv", index=False)

    # splits ----------------------------------------------------------------
    splits = {"authorship": authorship_folds(df), "era": era_folds(df)}
    (OUT / "splits.json").write_text(json.dumps(splits, ensure_ascii=False, indent=1), encoding="utf-8")

    # public-domain texts ---------------------------------------------------
    pd_rows = df[df.row_id.isin(poems.poem_id[poems.public_domain_text])]
    pd_rows[["row_id", "poet_name", "poet_died", "title", "text"]].rename(columns={"row_id": "poem_id"}) \
        .to_csv(OUT / "public_domain_texts.csv", index=False)
    review = (pd_rows.groupby(["poet_name", "poet_born", "poet_died", "date_source"], dropna=False)
              .size().rename("poems").reset_index())
    review.to_csv(ROOT / "release" / "public_domain_review.csv", index=False)

    # data card, licence, citation -----------------------------------------
    write_card(poems, poets, splits, len(pd_rows))
    (OUT / "LICENSE.txt").write_text(LICENSE, encoding="utf-8")
    (OUT / "CITATION.cff").write_text(CITATION.format(version=VERSION, today=date.today().isoformat()),
                                      encoding="utf-8")

    zip_path = shutil.make_archive(str(OUT), "zip", OUT.parent, OUT.name)
    size = Path(zip_path).stat().st_size / 1e6
    print(f"poems: {len(poems):,}   poets: {len(poets):,}   with era: {poems.era.notna().sum():,}")
    print(f"URLs removed by site: {(poems.url_status == 'removed_by_site').sum():,}")
    print(f"public-domain texts: {len(pd_rows):,} poems by {pd_rows.poet_name.nunique()} poets "
          f"(died in or before {PD_DIED_BEFORE})")
    print(review.to_string(index=False))
    print(f"\nwrote {OUT.relative_to(ROOT)}/ and {Path(zip_path).relative_to(ROOT)} ({size:.1f} MB)")
    print("check release/public_domain_review.csv, then fill in authors in CITATION.cff and README.md")


def write_card(poems: pd.DataFrame, poets: pd.DataFrame, splits: dict, n_pd: int) -> None:
    src = poems.groupby("source").agg(poems=("poem_id", "size"),
                                      with_poet=("poet_id", lambda s: s.notna().sum()))
    era = poems.era.value_counts().reindex(ERAS).fillna(0).astype(int)
    metr = poems.metre_scanner.value_counts()
    rows = "\n".join(f"| {s} | {int(r.poems):,} | {int(r.with_poet):,} |" for s, r in src.iterrows())
    card = f"""# NepaliKavya: a Nepali poetry dataset for stylometry (version {VERSION})

NepaliKavya describes {len(poems):,} Nepali poems by {len(poets):,} poets, collected from four
websites in 2025-2026, cleaned of near-duplicates, prose, Hindi texts and translations. It comes
with poet names merged across scripts, poet birth and death years, era labels, metre (chhanda)
labels, 18 style features per poem and the train/test splits used in the paper.

**Poem texts are not included**, except for poets who died {COPYRIGHT_YEARS}+ years ago
({n_pd:,} poems, `public_domain_texts.csv`). For every other poem the dataset gives the source
URL; the code at <GitHub link> can rebuild the texts.

## Files

| File | Rows | Content |
|---|---|---|
| poems.csv | {len(poems):,} | poem_id, source, url, url_status, title, poet, dates, era, metre labels, sizes |
| poets.csv | {len(poets):,} | poet_id, name, birth/death year, date source, era, poem count, sources |
| features.csv | {len(poems):,} | 18 style features (line length, vocabulary richness, rhyme, pronouns, ...) |
| metre.csv | {len(poems):,} | best metre, line coverage, exact coverage, self-named metre |
| splits.json | - | authorship folds ({splits['authorship']['poets']} poets, {splits['authorship']['poems']:,} poems) and era folds grouped by poet |
| public_domain_texts.csv | {n_pd:,} | full text for poets who died {COPYRIGHT_YEARS}+ years ago |

## Sources

| Source | Poems | With poet |
|---|---|---|
{rows}

`url_status = removed_by_site` marks {int((poems.url_status == 'removed_by_site').sum()):,} Setopati
pages that the site no longer serves; those texts cannot be rebuilt.

## Labels and how they were made

No label was made by a language model or by paid annotators.

- **Poet**: from the source page; Latin and Devanagari spellings merged by transliteration and a
  consonant skeleton, with manual fixes. Site and editor names removed.
- **Dates**: Wikidata birth and death years, with manual checks against Nepali Wikipedia.
- **Era** (by birth year): early < 1930 ({era['early']:,} poems), middle 1930-1964
  ({era['middle']:,}), recent >= 1965 ({era['recent']:,}).
- **Metre**: a rule-based laghu/guru scanner with 23 classical varnik metres; a poem is metrical
  if half its lines fit one metre ({int((poems.metre_scanner.fillna('free') != 'free').sum()):,} poems).
  `metre_self_named` is the metre a poem names about itself, found by pattern matching.
- **Features**: computed by `nkb/features.py` after removing signature and address lines.

Most common scanner labels: {", ".join(f"{k} {v:,}" for k, v in metr.head(6).items())}.

## Known limitations

- Era is by the poet's birth year, not the writing date. Only {int(poets.era.notna().sum())} poets are dated.
- The scanner covers classical varnik metres only; folk metres (e.g. jhyaure) and ghazal count as free.
- Sources differ in editing style; see the paper for website-effect checks.

## Licence

Metadata, labels, features and splits: CC BY 4.0. Public-domain poem texts: no rights reserved
by the dataset authors. All other poems remain the property of their authors and publishers.

## Citation

See CITATION.cff. DOI: <to be added after publication>
"""
    (OUT / "README.md").write_text(card, encoding="utf-8")


LICENSE = """NepaliKavya dataset - licence

The metadata, labels, features and splits in this dataset are licensed under the
Creative Commons Attribution 4.0 International licence (CC BY 4.0):
https://creativecommons.org/licenses/by/4.0/

The poem texts in public_domain_texts.csv are by authors who died more than 50 years ago
and are, to the best of our knowledge, in the public domain in Nepal (Copyright Act 2059,
life + 50 years). The dataset authors claim no rights in them.

No other poem texts are distributed. Titles and source URLs are given for reference only;
the poems remain the property of their authors and publishers.
"""

CITATION = """cff-version: 1.2.0
message: "If you use this dataset, please cite it as below."
title: "NepaliKavya: a Nepali poetry dataset for stylometry"
version: "{version}"
date-released: "{today}"
license: CC-BY-4.0
type: dataset
authors:
  - family-names: "<family name>"
    given-names: "<given names>"
doi: "<DOI from Mendeley Data>"
"""


if __name__ == "__main__":
    main()
