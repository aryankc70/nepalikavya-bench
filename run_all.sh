#!/usr/bin/env bash
# Rebuild the corpus and rerun every experiment. Add --fetch to re-download web data.
set -euo pipefail
cd "$(dirname "$0")"

run() { echo; echo "=== $1"; python "scripts/$1"; }

run 01_build_corpus.py
if [[ "${1:-}" == "--fetch" ]]; then run 02_scrape_setopati_authors.py; fi
run 03_poet_names.py
run 04_flag_language.py
if [[ "${1:-}" == "--fetch" ]]; then run 05_poet_dates.py; fi
run 06_era_labels.py
run 07_dataset_stats.py
run 14_strip_signatures.py
run 08_authorship_baseline.py
run 09_source_confound.py
run 10_style_features.py
run 11_era_within_source.py
run 12_chhanda_scan.py
run 13_era_classification.py
run 15_figures.py
echo; echo "done: see results/ and figures/"
