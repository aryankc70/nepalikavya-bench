# Era trends inside each site

Dated poets per site and era (poets with >= 3 poems on that site):

| Site | early | middle | recent |
|---|---|---|---|
| KavitaKosh | 11 | 26 | 4 |
| Sahityapost | 0 | 1 | 0 |
| iNepal | 8 | 8 | 5 |

## Per-site tests (poet-level medians; p not Holm-corrected)

| Site | Feature | early | middle | recent | p |
|---|---|---|---|---|---|
| KavitaKosh | n_lines | 34.667 | 33.021 | 29.512 | 0.4089 |
| KavitaKosh | words_per_line | 5.722 | 4.655 | 4.140 | 0.0020 |
| KavitaKosh | line_length_cv | 0.216 | 0.297 | 0.325 | 0.0179 |
| KavitaKosh | aksharas_per_line | 14.526 | 12.515 | 11.104 | 0.0074 |
| KavitaKosh | akshara_cv | 0.143 | 0.262 | 0.300 | 0.0200 |
| KavitaKosh | chars_per_word | 4.793 | 5.079 | 4.957 | 0.0121 |
| KavitaKosh | mattr | 0.870 | 0.823 | 0.827 | 0.0149 |
| KavitaKosh | hapax_ratio | 0.688 | 0.614 | 0.629 | 0.2351 |
| KavitaKosh | repeated_line_share | 0.047 | 0.056 | 0.051 | 0.7661 |
| KavitaKosh | end_rhyme_share | 0.304 | 0.273 | 0.239 | 0.9014 |
| KavitaKosh | danda_per_line | 0.187 | 0.086 | 0.059 | 0.0050 |
| KavitaKosh | question_per_line | 0.048 | 0.019 | 0.030 | 0.1357 |
| KavitaKosh | exclaim_per_line | 0.092 | 0.016 | 0.018 | 0.0076 |
| KavitaKosh | tatsam_share | 0.036 | 0.032 | 0.035 | 0.7755 |
| KavitaKosh | first_singular_rate | 0.012 | 0.033 | 0.030 | 0.0098 |
| KavitaKosh | first_plural_rate | 0.003 | 0.004 | 0.004 | 0.9937 |
| KavitaKosh | second_person_rate | 0.006 | 0.014 | 0.014 | 0.1904 |
| KavitaKosh | negation_rate | 0.051 | 0.047 | 0.038 | 0.0890 |
| iNepal | n_lines | 19.785 | 18.938 | 30.300 | 0.1076 |
| iNepal | words_per_line | 5.386 | 4.218 | 3.951 | 0.0156 |
| iNepal | line_length_cv | 0.267 | 0.326 | 0.391 | 0.0344 |
| iNepal | aksharas_per_line | 13.694 | 12.291 | 10.922 | 0.0383 |
| iNepal | akshara_cv | 0.227 | 0.317 | 0.376 | 0.0391 |
| iNepal | chars_per_word | 4.813 | 5.038 | 5.095 | 0.0790 |
| iNepal | mattr | 0.869 | 0.853 | 0.828 | 0.5263 |
| iNepal | hapax_ratio | 0.701 | 0.704 | 0.577 | 0.1403 |
| iNepal | repeated_line_share | 0.035 | 0.035 | 0.081 | 0.0506 |
| iNepal | end_rhyme_share | 0.362 | 0.236 | 0.236 | 0.1207 |
| iNepal | danda_per_line | 0.143 | 0.051 | 0.026 | 0.4162 |
| iNepal | question_per_line | 0.012 | 0.029 | 0.014 | 0.7264 |
| iNepal | exclaim_per_line | 0.034 | 0.045 | 0.041 | 0.8261 |
| iNepal | tatsam_share | 0.037 | 0.040 | 0.034 | 0.6844 |
| iNepal | first_singular_rate | 0.021 | 0.023 | 0.044 | 0.0499 |
| iNepal | first_plural_rate | 0.005 | 0.002 | 0.003 | 0.6274 |
| iNepal | second_person_rate | 0.007 | 0.005 | 0.020 | 0.0821 |
| iNepal | negation_rate | 0.045 | 0.042 | 0.046 | 0.9958 |

## Site-adjusted trend (63 poet-site rows)

Each poet's mean on a site minus that site's mean, correlated with era order (early=0, middle=1, recent=2). Negative rho = falls over time.

| Feature | rho | p (Holm) |
|---|---|---|
| words_per_line | -0.573 | 0.0000 * |
| aksharas_per_line | -0.529 | 0.0001 * |
| line_length_cv | +0.500 | 0.0005 * |
| akshara_cv | +0.485 | 0.0008 * |
| first_singular_rate | +0.439 | 0.0045 * |
| danda_per_line | -0.405 | 0.0130 * |
| chars_per_word | +0.392 | 0.0176 * |
| second_person_rate | +0.334 | 0.0825 |
| exclaim_per_line | -0.326 | 0.0914 |
| mattr | -0.309 | 0.1247 |
| hapax_ratio | -0.250 | 0.3838 |
| repeated_line_share | +0.227 | 0.5136 |
| end_rhyme_share | -0.222 | 0.5136 |
| negation_rate | -0.194 | 0.6334 |
| question_per_line | -0.102 | 1.0000 |
| tatsam_share | -0.049 | 1.0000 |
| first_plural_rate | -0.031 | 1.0000 |
| n_lines | -0.017 | 1.0000 |
