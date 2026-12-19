# Source confound checks

## A. Predicting the website from the poem

6000 poems, balanced over 4 sites (chance 25%).

| Method | Accuracy | Macro-F1 |
|---|---|---|
| word_ngrams | 0.612 ± 0.010 | 0.608 ± 0.010 |
| char_ngrams | 0.647 ± 0.010 | 0.644 ± 0.011 |

## B. Authorship within a single site

Poets with 20+ poems on that site, up to 40 poems each.

| Site | Poets | Poems | Chance | Word n-grams acc | Char n-grams acc | Char n-grams macro-F1 |
|---|---|---|---|---|---|---|
| KavitaKosh | 33 | 1027 | 3.0% | 0.595 ± 0.030 | 0.703 ± 0.017 | 0.673 ± 0.024 |
| Sahityapost | 10 | 256 | 10.0% | 0.875 ± 0.023 | 0.918 ± 0.031 | 0.908 ± 0.036 |
| iNepal | 38 | 1226 | 2.6% | 0.697 ± 0.017 | 0.773 ± 0.019 | 0.760 ± 0.020 |

Fewer poets means an easier task, so compare each site with its own chance rate, not only with the mixed-site score.