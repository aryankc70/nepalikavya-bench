# Authorship attribution baselines

85 poets with 20+ poems, up to 40 poems each (2647 poems), 5-fold stratified CV, seed 13. Chance = 1.2%.

| Method | Accuracy | Macro-F1 |
|---|---|---|
| majority | 0.015 ± 0.000 | 0.000 ± 0.000 |
| delta | 0.216 ± 0.020 | 0.206 ± 0.019 |
| function_words | 0.235 ± 0.012 | 0.227 ± 0.012 |
| word_ngrams | 0.612 ± 0.010 | 0.579 ± 0.010 |
| char_ngrams | 0.716 ± 0.008 | 0.692 ± 0.012 |