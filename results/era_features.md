# Style features by era

Poet-level medians (each poet's poems averaged first). Poets per era: {'early': 17, 'middle': 31, 'recent': 8}. Kruskal-Wallis across the 3 eras, Holm-corrected over 18 features.

| Feature | Early | Middle | Recent | p (Holm) | Effect (ε²) |
|---|---|---|---|---|---|
| danda_per_line | 0.187 | 0.059 | 0.028 | 0.0029 * | 0.29 |
| words_per_line | 5.665 | 4.620 | 4.140 | 0.0035 * | 0.28 |
| line_length_cv | 0.231 | 0.300 | 0.375 | 0.0137 * | 0.23 |
| aksharas_per_line | 14.165 | 12.358 | 10.902 | 0.0190 * | 0.21 |
| akshara_cv | 0.194 | 0.267 | 0.376 | 0.0225 * | 0.21 |
| chars_per_word | 4.790 | 5.015 | 5.066 | 0.0282 * | 0.19 |
| first_singular_rate | 0.015 | 0.033 | 0.036 | 0.0319 * | 0.19 |
| second_person_rate | 0.006 | 0.013 | 0.019 | 0.2920 | 0.10 |
| mattr | 0.870 | 0.825 | 0.836 | 0.3241 | 0.09 |
| exclaim_per_line | 0.090 | 0.021 | 0.034 | 0.3861 | 0.08 |
| hapax_ratio | 0.688 | 0.619 | 0.609 | 1.0000 | 0.03 |
| repeated_line_share | 0.042 | 0.052 | 0.071 | 1.0000 | 0.03 |
| negation_rate | 0.049 | 0.046 | 0.044 | 1.0000 | 0.03 |
| end_rhyme_share | 0.306 | 0.267 | 0.239 | 1.0000 | 0.01 |
| tatsam_share | 0.036 | 0.033 | 0.034 | 1.0000 | -0.02 |
| n_lines | 29.222 | 32.043 | 29.783 | 1.0000 | -0.03 |
| question_per_line | 0.016 | 0.026 | 0.021 | 1.0000 | -0.03 |
| first_plural_rate | 0.003 | 0.004 | 0.004 | 1.0000 | -0.04 |

\* significant at 0.05 after Holm correction. ε² above 0.14 is usually read as a large effect.