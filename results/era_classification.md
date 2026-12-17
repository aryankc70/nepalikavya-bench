# Era classification

Poems by dated poets; era from the poet's birth year. Test poets are never in training (StratifiedGroupKFold by poet, 5 folds x 5 seeds). Linear models, balanced class weights.

| Era | Poems | Poets |
|---|---|---|
| early | 337 | 18 |
| middle | 675 | 32 |
| recent | 158 | 8 |

| Features | Split | Macro-F1 | SD | Accuracy |
|---|---|---|---|---|
| style | unseen poets | 0.448 | 0.051 | 0.478 |
| metre | unseen poets | 0.299 | 0.074 | 0.283 |
| style+metre | unseen poets | 0.455 | 0.046 | 0.480 |
| word | unseen poets | 0.536 | 0.056 | 0.737 |
| char | unseen poets | 0.539 | 0.039 | 0.752 |
| char+style+metre | unseen poets | 0.488 | 0.047 | 0.670 |
| char | poem-level (leaky) | 0.642 | 0.031 | 0.812 |
| majority class | – | 0.244 | – | – |
| random labels | – | 0.333 | – | – |

Confusion matrix, char n-grams, unseen poets, seed 13 (rows = true era):

| | early | middle | recent |
|---|---|---|---|
| early | 247 | 90 | 0 |
| middle | 38 | 625 | 12 |
| recent | 0 | 157 | 1 |
