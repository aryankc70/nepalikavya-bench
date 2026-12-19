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
| KavitaKosh | n_lines | 33.833 | 33.021 | 29.512 | 0.4776 |
| KavitaKosh | words_per_line | 5.744 | 4.655 | 4.140 | 0.0020 |
| KavitaKosh | line_length_cv | 0.216 | 0.291 | 0.325 | 0.0122 |
| KavitaKosh | aksharas_per_line | 14.558 | 12.515 | 11.104 | 0.0092 |
| KavitaKosh | akshara_cv | 0.124 | 0.259 | 0.300 | 0.0155 |
| KavitaKosh | chars_per_word | 4.762 | 5.079 | 4.957 | 0.0086 |
| KavitaKosh | mattr | 0.870 | 0.823 | 0.827 | 0.0136 |
| KavitaKosh | hapax_ratio | 0.687 | 0.613 | 0.629 | 0.2473 |
| KavitaKosh | repeated_line_share | 0.047 | 0.056 | 0.051 | 0.7824 |
| KavitaKosh | end_rhyme_share | 0.306 | 0.274 | 0.239 | 0.8246 |
| KavitaKosh | danda_per_line | 0.187 | 0.086 | 0.059 | 0.0041 |
| KavitaKosh | question_per_line | 0.049 | 0.019 | 0.030 | 0.1262 |
| KavitaKosh | exclaim_per_line | 0.094 | 0.016 | 0.018 | 0.0076 |
| KavitaKosh | tatsam_share | 0.036 | 0.032 | 0.035 | 0.7588 |
| KavitaKosh | first_singular_rate | 0.012 | 0.033 | 0.030 | 0.0098 |
| KavitaKosh | first_plural_rate | 0.003 | 0.004 | 0.004 | 0.9925 |
| KavitaKosh | second_person_rate | 0.006 | 0.014 | 0.014 | 0.1904 |
| KavitaKosh | negation_rate | 0.051 | 0.047 | 0.038 | 0.0852 |
| iNepal | n_lines | 19.785 | 18.188 | 30.300 | 0.1035 |
| iNepal | words_per_line | 5.386 | 4.218 | 3.951 | 0.0156 |
| iNepal | line_length_cv | 0.267 | 0.320 | 0.391 | 0.0301 |
| iNepal | aksharas_per_line | 13.694 | 12.336 | 10.922 | 0.0383 |
| iNepal | akshara_cv | 0.227 | 0.312 | 0.376 | 0.0391 |
| iNepal | chars_per_word | 4.813 | 5.038 | 5.095 | 0.0790 |
| iNepal | mattr | 0.869 | 0.853 | 0.828 | 0.5263 |
| iNepal | hapax_ratio | 0.701 | 0.700 | 0.577 | 0.1403 |
| iNepal | repeated_line_share | 0.035 | 0.038 | 0.081 | 0.0486 |
| iNepal | end_rhyme_share | 0.362 | 0.238 | 0.236 | 0.1207 |
| iNepal | danda_per_line | 0.143 | 0.051 | 0.026 | 0.4608 |
| iNepal | question_per_line | 0.012 | 0.029 | 0.014 | 0.7264 |
| iNepal | exclaim_per_line | 0.034 | 0.045 | 0.041 | 0.8261 |
| iNepal | tatsam_share | 0.037 | 0.040 | 0.034 | 0.6844 |
| iNepal | first_singular_rate | 0.021 | 0.024 | 0.044 | 0.0499 |
| iNepal | first_plural_rate | 0.005 | 0.002 | 0.003 | 0.6274 |
| iNepal | second_person_rate | 0.007 | 0.005 | 0.020 | 0.0821 |
| iNepal | negation_rate | 0.045 | 0.042 | 0.046 | 0.9958 |

## Site-adjusted trend (63 poet-site rows)

Each poet's mean on a site minus that site's mean, correlated with era order (early=0, middle=1, recent=2). Negative rho = falls over time.

| Feature | rho | p (Holm) |
|---|---|---|
| words_per_line | -0.572 | 0.0000 * |
| aksharas_per_line | -0.523 | 0.0002 * |
| line_length_cv | +0.512 | 0.0003 * |
| akshara_cv | +0.490 | 0.0007 * |
| first_singular_rate | +0.440 | 0.0043 * |
| danda_per_line | -0.409 | 0.0114 * |
| chars_per_word | +0.408 | 0.0114 * |
| second_person_rate | +0.331 | 0.0876 |
| exclaim_per_line | -0.326 | 0.0914 |
| mattr | -0.313 | 0.1132 |
| hapax_ratio | -0.253 | 0.3648 |
| repeated_line_share | +0.227 | 0.5112 |
| end_rhyme_share | -0.226 | 0.5112 |
| negation_rate | -0.197 | 0.6050 |
| question_per_line | -0.115 | 1.0000 |
| tatsam_share | -0.051 | 1.0000 |
| first_plural_rate | -0.031 | 1.0000 |
| n_lines | -0.006 | 1.0000 |
