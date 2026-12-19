# NepaliKavya: Computational Stylometric Analysis of Low-Resource Nepali Poetry Text

Code for the NepaliKavya dataset and paper: a corpus of 10,133 Nepali poems, a rule-based
chhanda (metre) scanner, and stylometric experiments on authorship and literary era.

Poem texts are copyrighted and are **not** in this repository. `data/raw/` and
`data/interim/` are git-ignored. The `results/` and `figures/` folders hold only numbers.

## Main results

| Experiment | Result | Script |
| --- | --- | --- |
| Authorship, 85 poets | char 2–5 grams 71.6% accuracy (Burrows' Delta 21.6%, chance 1.2%) | 08 |
| Era trends | lines shorter and more uneven after 1930; 7 of 18 features significant after Holm, also within each website | 10, 11 |
| Metre rules | 57.6% of lines scan exactly under Nepali rules vs 53.2% under Sanskrit rules (53 self-labelled poems) | 12 |
| Metre by era | 26% of an early poet's poems are in classical metre vs 2% for later poets (p < 0.0001) | 12 |
| Era classification, unseen poets | char n-grams macro-F1 0.539 (majority 0.244); middle and recent eras are not separable | 13 |

## Setup

Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put the scraped CSV files in `data/raw/`:

| File | Columns |
| --- | --- |
| `raw_poems.csv` | title, author, text, url, source (iNepal + KavitaKosh) |
| `poems_sahityapost.csv` | Title, Author_Title, Content, Source, URL, Date |
| `poems_setopati.csv` | Title, Author_Title, Content, Source, URL, Date |

## Run everything

```bash
bash run_all.sh            # steps 01, 03, 04, 06-15, using cached web data
bash run_all.sh --fetch    # also re-download Setopati bylines (02) and Wikidata dates (05)
```

Steps 02 and 05 use the network and keep caches in `data/raw/`, so they only need to run once.

## Steps

| Step | Script | What it does | Main output |
| --- | --- | --- | --- |
| 01 | `01_build_corpus.py` | merges the sources, fuzzy-dedupes, flags prose, book pages and bundles | `data/interim/corpus_v0.csv` |
| 02 | `02_scrape_setopati_authors.py` | reads author bylines from Setopati pages (cached, 1.5 s apart) | `data/interim/setopati_authors.csv` |
| 03 | `03_poet_names.py` | merges poet spellings across Latin and Devanagari; fixes in `data/poet_overrides.csv` | `corpus_v1.csv`, `poets.csv` |
| 04 | `04_flag_language.py` | flags Hindi texts and translations, sets `in_benchmark` | `corpus_v2.csv` |
| 05 | `05_poet_dates.py` | birth and death years from Wikidata (cached) | `poet_dates.csv` |
| 06 | `06_era_labels.py` | joins dates (hand-checked rows in `data/poet_dates_manual.csv` win) and assigns eras | `corpus_v3.csv` |
| 07 | `07_dataset_stats.py` | dataset statistics, no poem text | `data/stats/dataset_stats.md` |
| 14 | `14_strip_signatures.py` | removes address, e-mail and metre-note lines that give the poet away (no labels used) | `corpus_v4.csv` |
| 08 | `08_authorship_baseline.py` | authorship baselines, 85 poets, 5-fold CV | `results/authorship_baseline.md` |
| 09 | `09_source_confound.py` | predicts the website from text; authorship inside each site | `results/source_confound.md` |
| 10 | `10_style_features.py` | 18 style features; era tests; feature authorship | `results/era_features.md` |
| 11 | `11_era_within_source.py` | era trends with the website effect removed | `results/era_within_source.md` |
| 12 | `12_chhanda_scan.py` | metre scanner: rule comparison on self-labelled poems, metre of every poem | `results/chhanda_eval.md` |
| 13 | `13_era_classification.py` | era prediction with test poets unseen in training | `results/era_classification.md` |
| 15 | `15_figures.py` | paper figures | `figures/*.pdf` |

Step 14 runs before 08: steps 08–13 read `corpus_v4.csv` when it exists. Step 12 reads
`corpus_v3.csv` on purpose, because the lines where poets name their metre are its test labels.

## Package

- `nkb/text.py`: text cleaning and line helpers
- `nkb/features.py`: the 18 per-poem style features
- `nkb/chhanda.py`: syllable splitting, laghu/guru marking, 23 metre patterns, rule sets

```python
from nkb.chhanda import scan, poem_metre
scan("या कुन्देन्दु तुषारहार धवला या शुभ्र वस्त्रावृता")   # 'GGGLLGLGLLLGGGLGGLG' (shardulavikridita)
```

## Data sources

iNepal, KavitaKosh (Nepali section), Sahityapost and Setopati. All rights to the poems stay
with their authors and publishers.
