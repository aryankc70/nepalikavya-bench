# Source confound checks

## A. Predicting the website from the poem

6000 poems, balanced over 4 sites (chance 25%).

| Method | Accuracy | Macro-F1 |
|---|---|---|
| word_ngrams | 0.640 ± 0.008 | 0.637 ± 0.008 |
| char_ngrams | 0.675 ± 0.013 | 0.673 ± 0.013 |

## B. Authorship within a single site

Poets with 20+ poems on that site, up to 40 poems each.

| Site | Poets | Poems | Chance | Word n-grams acc | Char n-grams acc | Char n-grams macro-F1 |
|---|---|---|---|---|---|---|
| KavitaKosh | 33 | 1027 | 3.0% | 0.591 ± 0.023 | 0.701 ± 0.019 | 0.672 ± 0.021 |
| Sahityapost | 10 | 256 | 10.0% | 0.930 ± 0.026 | 0.953 ± 0.009 | 0.951 ± 0.014 |
| iNepal | 38 | 1226 | 2.6% | 0.736 ± 0.022 | 0.798 ± 0.012 | 0.786 ± 0.016 |

Fewer poets means an easier task, so compare each site with its own chance rate, not only with the mixed-site score.