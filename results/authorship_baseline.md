# Authorship attribution baselines

85 poets with 20+ poems, up to 40 poems each (2647 poems), 5-fold stratified CV, seed 13. Chance = 1.2%.

| Method | Accuracy | Macro-F1 |
|---|---|---|
| majority | 0.015 ± 0.000 | 0.000 ± 0.000 |
| delta | 0.234 ± 0.015 | 0.228 ± 0.016 |
| function_words | 0.229 ± 0.019 | 0.220 ± 0.021 |
| word_ngrams | 0.714 ± 0.006 | 0.688 ± 0.008 |
| char_ngrams | 0.781 ± 0.015 | 0.763 ± 0.018 |