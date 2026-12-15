# NepaliKavya-Bench

A corpus, a chhanda (metre) scanner and a benchmark for testing language models on Nepali poetic form.

Work in progress. See the research plan for the roadmap.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Put the scraped CSV files in `data/raw/` (not tracked by git):

| File | Columns |
| --- | --- |
| `raw_poems.csv` | title, author, text, url, source (iNepal + KavitaKosh) |
| `poems_sahityapost.csv` | Title, Author_Title, Content, Source, URL, Date |
| `poems_setopati.csv` | Title, Author_Title, Content, Source, URL, Date |

## Steps

1. `python scripts/01_build_corpus.py` merges the sources, removes duplicates and flags prose. Output: `data/interim/corpus_v0.csv`.
