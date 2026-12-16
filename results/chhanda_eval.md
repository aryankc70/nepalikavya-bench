# Chhanda scanner: evaluation on poems that name their own metre

53 poems (3,292 lines) name their metre in the title or in a short line at the start or end. That line is removed before scanning. Top-1 = the metre with the best line coverage is the named one (out of 23 metres). Tolerance 1 lets one syllable per line be wrong, missing or extra.

| Rules | Tolerance | Top-1 accuracy | Lines exact under named metre | Lines exact, any metre | Poems with ≥ half lines fitting |
|---|---|---|---|---|---|
| sanskrit | 0 | 0.717 | 0.532 | 0.669 | 0.509 |
| sanskrit | 1 | 0.698 | 0.532 | 0.669 | 0.547 |
| nepali | 0 | 0.698 | 0.576 | 0.720 | 0.528 |
| nepali | 1 | 0.660 | 0.576 | 0.720 | 0.547 |
| nepali_aspirate | 0 | 0.698 | 0.576 | 0.720 | 0.528 |
| nepali_light_ya | 0 | 0.717 | 0.564 | 0.704 | 0.509 |
| nepali_light_ra | 0 | 0.679 | 0.543 | 0.677 | 0.528 |

Per metre (rules=nepali, tolerance=0):

| Metre | Poems | Top-1 |
|---|---|---|
| शार्दूलविक्रीडित | 18 | 0.72 |
| अनुष्टुप | 7 | 1.00 |
| उपजाति | 6 | 0.50 |
| पञ्चचामर | 6 | 0.50 |
| मन्दाक्रान्ता | 6 | 0.50 |
| भुजङ्गप्रयात | 4 | 0.75 |
| मालिनी | 2 | 1.00 |
| तोटक | 1 | 1.00 |
| वसन्ततिलका | 1 | 0.00 |
| शिखरिणी | 1 | 1.00 |
| स्रग्धरा | 1 | 1.00 |
