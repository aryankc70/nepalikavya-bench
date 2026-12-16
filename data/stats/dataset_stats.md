# NepaliKavya dataset statistics

10,133 Nepali poems by 2,172 identified poets, from 4 public websites. 8,722 poems (86%) have a poet name.

## Overall

| Measure | Value |
|---|---|
| Poems | 10,133 |
| Poems with an identified poet | 8,722 |
| Identified poets | 2,172 |
| Lines | 387,354 |
| Words (tokens) | 1,649,434 |
| Vocabulary (word types) | 195,924 |
| Words seen once (hapax) | 118,798 |
| Type-token ratio | 0.1188 |
| Characters (no spaces) | 8,583,539 |
| Mean words per line | 4.5 |
| Poems with most lines rhyming (end-rhyme heuristic) | 814 |
| Poems with an era label | 1,170 |

## By source

| Source | Site | Poems | With poet | Poets | Lines | Words | Mean lines/poem | Mean words/poem |
|---|---|---|---|---|---|---|---|---|
| KavitaKosh | kavitakosh.org | 2,363 | 2,349 | 259 | 73,037 | 325,991 | 30.9 | 138 |
| Sahityapost | sahityapost.com | 2,699 | 2,467 | 1,014 | 120,962 | 497,371 | 44.8 | 184.3 |
| Setopati | setopati.com | 1,685 | 527 | 299 | 73,241 | 342,989 | 43.5 | 203.6 |
| iNepal | inepal.org | 3,386 | 3,379 | 767 | 120,114 | 483,083 | 35.5 | 142.7 |
| Total |  | 10,133 | 8,722 | 2,172 | 387,354 | 1,649,434 | 38.2 | 162.8 |

## Poem length

| Per poem | Mean | Median | 5th pct | 95th pct | Min | Max |
|---|---|---|---|---|---|---|
| lines per poem | 38.2 | 32 | 10 | 84 | 2 | 662 |
| words per poem | 162.8 | 132 | 48 | 362 | 8 | 3,288 |
| characters per poem | 847.1 | 693 | 238 | 1,878.4 | 59 | 17,223 |

## Poets

| Poets with | Poets | Poems covered |
|---|---|---|
| 1+ poems | 2,172 | 8,722 |
| 5+ poems | 413 | 5,985 |
| 10+ poems | 200 | 4,614 |
| 20+ poems | 85 | 3,106 |
| 50+ poems | 15 | 1,000 |

### 20 poets with the most poems

| Poet | Poems | Lines | Words | Born |
|---|---|---|---|---|
| राकेश कार्की | 101 | 2,230 | 9,252 |  |
| लक्ष्मीप्रसाद देवकोटा | 92 | 6,621 | 26,390 | 1909 |
| दिनेश अधिकारी | 84 | 2,634 | 11,166 | 1959 |
| गीता त्रिपाठी | 77 | 1,915 | 7,405 | 1972 |
| निमेष निखिल | 76 | 1,058 | 5,769 |  |
| Komal Shrestha Malla | 72 | 1,705 | 5,823 |  |
| Tanka Subba | 66 | 3,443 | 13,174 |  |
| Damodar Pudasainee | 62 | 3,454 | 13,160 |  |
| आचार्य प्रभा (अमेरिका) | 59 | 1,660 | 6,653 |  |
| दिलिप योन्जन | 54 | 1,400 | 6,958 |  |
| दुर्गालाल श्रेष्ठ | 53 | 978 | 3,489 | 1935 |
| Rajab | 52 | 1,327 | 3,948 |  |
| मनप्रसाद सुब्बा | 51 | 1,668 | 7,397 |  |
| अभय श्रेष्ठ | 51 | 1,558 | 7,349 |  |
| Baidyanath Upadhyaya | 50 | 1,275 | 3,924 |  |
| युद्धप्रसाद मिश्र | 49 | 981 | 4,648 | 1907 |
| भूपी शेरचन | 48 | 1,596 | 6,334 | 1937 |
| ईश्वरवल्लभ | 47 | 1,510 | 8,040 | 1937 |
| भूपिन | 47 | 1,699 | 6,468 |  |
| Shrawan Mukarung | 46 | 1,750 | 6,729 | 1964 |

## Era (from poet's birth year)

| Era (poet born) | Poems | Poets |
|---|---|---|
| early (before 1930) | 337 | 18 |
| middle (1930-1964) | 675 | 32 |
| recent (1965+) | 158 | 8 |

## Forms and metres (from titles and text; rough counts, not hand-checked)

| Form word in title | Poems |
|---|---|
| gazal | 254 |
| geet | 115 |
| muktak | 37 |
| haiku | 20 |
| bhajan | 10 |

| Metre named in poem | Poems |
|---|---|
| शार्दूलविक्रीडित | 25 |
| झ्याउरे | 22 |
| उपजाति | 15 |
| अनुष्टुप | 13 |
| भुजङ्गप्रयात | 12 |
| मन्दाक्रान्ता | 11 |
| पञ्चचामर | 10 |
| स्वागता | 9 |
| मालिनी | 9 |
| इन्द्रवज्रा | 9 |
| उपेन्द्रवज्रा | 7 |
| सवाई | 7 |
| शिखरिणी | 5 |
| तोटक | 4 |
| वसन्ततिलका | 3 |
| स्रग्धरा | 2 |
| शालिनी | 2 |
| हरिणी | 2 |
| द्रुतविलम्बित | 1 |
| रथोद्धता | 1 |

## How the dataset was built

| Step | Count |
|---|---|
| Rows scraped (4 sites) | 12,434 |
| Book/index pages removed | 55 |
| Empty texts removed | 33 |
| Duplicate copies merged | 609 |
| Prose items removed | 1,370 |
| Multi-poem bundle posts removed | 15 |
| Hindi texts removed | 85 |
| Translations removed | 134 |
| Poems in the dataset | 10,133 |

Stanza counts are not reported: some sites put a blank line after every line, so blank lines do not mark stanzas reliably.
Deduplication: spelling-normalised text, character 5-gram cosine >= 0.7 or >= 60% of lines shared.
Era labels cover only poets with a verified birth year (Wikidata, checked by hand against ne.wikipedia.org). Setopati pages older than April 2023 were removed by the site, so 1,889 Setopati items have no poet name.