# Era classification

Poems by dated poets; era from the poet's birth year. Test poets are never in training (StratifiedGroupKFold by poet, 5 folds x 5 seeds). Linear models, balanced class weights.

| Era | Poems | Poets |
|---|---|---|
| early | 337 | 18 |
| middle | 675 | 32 |
| recent | 158 | 8 |

| Features | Split | Macro-F1 | SD | Accuracy |
|---|---|---|---|---|
| style | unseen poets | 0.451 | 0.053 | 0.481 |
| metre | unseen poets | 0.299 | 0.074 | 0.283 |
| style+metre | unseen poets | 0.457 | 0.044 | 0.483 |
| word | unseen poets | 0.532 | 0.051 | 0.731 |
| char | unseen poets | 0.539 | 0.041 | 0.752 |
| char+style+metre | unseen poets | 0.485 | 0.047 | 0.666 |
| char | poem-level (leaky) | 0.640 | 0.031 | 0.809 |
| majority class | – | 0.244 | – | – |
| random labels | – | 0.333 | – | – |

Confusion matrix, char n-grams, unseen poets, seed 13 (rows = true era):

| | early | middle | recent |
|---|---|---|---|
| early | 248 | 89 | 0 |
| middle | 39 | 624 | 12 |
| recent | 0 | 157 | 1 |
