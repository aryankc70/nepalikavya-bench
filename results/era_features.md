# Style features by era

Poet-level medians (each poet's poems averaged first). Poets per era: {'early': 17, 'middle': 31, 'recent': 8}. Kruskal-Wallis across the 3 eras, Holm-corrected over 18 features.

| Feature | Early | Middle | Recent | p (Holm) | Effect (ε²) |
|---|---|---|---|---|---|
| words_per_line | 5.654 | 4.601 | 4.140 | 0.0031 * | 0.29 |
| danda_per_line | 0.187 | 0.058 | 0.028 | 0.0032 * | 0.29 |
| line_length_cv | 0.236 | 0.304 | 0.375 | 0.0141 * | 0.23 |
| aksharas_per_line | 14.144 | 12.354 | 10.902 | 0.0154 * | 0.22 |
| akshara_cv | 0.194 | 0.272 | 0.376 | 0.0264 * | 0.20 |
| first_singular_rate | 0.015 | 0.033 | 0.036 | 0.0339 * | 0.19 |
| chars_per_word | 4.802 | 5.015 | 5.066 | 0.0377 * | 0.18 |
| second_person_rate | 0.006 | 0.012 | 0.019 | 0.2897 | 0.10 |
| mattr | 0.870 | 0.825 | 0.836 | 0.3568 | 0.09 |
| exclaim_per_line | 0.090 | 0.021 | 0.034 | 0.4041 | 0.08 |
| hapax_ratio | 0.690 | 0.619 | 0.609 | 1.0000 | 0.04 |
| repeated_line_share | 0.041 | 0.052 | 0.071 | 1.0000 | 0.03 |
| negation_rate | 0.049 | 0.045 | 0.044 | 1.0000 | 0.03 |
| end_rhyme_share | 0.304 | 0.267 | 0.239 | 1.0000 | 0.01 |
| tatsam_share | 0.036 | 0.033 | 0.034 | 1.0000 | -0.02 |
| n_lines | 29.296 | 32.043 | 29.783 | 1.0000 | -0.03 |
| question_per_line | 0.016 | 0.026 | 0.021 | 1.0000 | -0.03 |
| first_plural_rate | 0.003 | 0.004 | 0.004 | 1.0000 | -0.04 |

\* significant at 0.05 after Holm correction. ε² above 0.14 is usually read as a large effect.