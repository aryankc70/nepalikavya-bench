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
2. `python scripts/02_scrape_setopati_authors.py` downloads Setopati pages (cached, 1.5 s apart) to recover author names.
3. `python scripts/03_poet_names.py` merges poet name spellings across scripts. Fix wrong merges in `data/poet_overrides.csv`. Output: `data/interim/corpus_v1.csv`, `poets.csv`.
4. `python scripts/04_flag_language.py` flags Hindi texts and translations. Output: `data/interim/corpus_v2.csv` with an `in_benchmark` column.
5. `python scripts/05_poet_dates.py` looks up poets' birth and death years on Wikidata (cached). Output: `data/interim/poet_dates.csv`.
