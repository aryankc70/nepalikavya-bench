"""Chhanda (metre) scanner for Nepali verse.

Each line is split into aksharas (written syllables) and each syllable is
marked laghu (L, light) or guru (G, heavy). The L/G string is then compared
with the patterns of the classical varnik metres used in Nepali poetry.

Weight rules (shared):
  * long vowel (आ ई ऊ ॠ ए ऐ ओ औ and their signs) -> G
  * anusvara ं or visarga ः -> G   (chandrabindu ँ does not change weight)
  * a short syllable followed by a consonant cluster -> G
  * a short syllable closed by a word-final halanta consonant (जगत्) -> G
  * the last syllable of a line may be L or G (pada-anta rule)

Rule sets (see RULES) differ in how clusters are treated:
  sanskrit: a cluster at the start of the next word also makes the previous
            word's last syllable heavy (as in continuous Sanskrit text), and
            every written cluster counts, including म्ह न्ह ल्ह.
  nepali:   words are scanned separately (no effect across a space), and the
            aspirated sonorants म्ह न्ह ल्ह (one sound in Nepali) do not count
            as clusters.
  The other sets in RULES change one rule at a time, for an ablation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# ---------------------------------------------------------------- characters
CONS = set(chr(c) for c in range(0x0915, 0x093A)) | set("क़ख़ग़ज़ड़ढ़फ़य़") | {"\u0958", "\u0959", "\u095A", "\u095B",
                                                                     "\u095C", "\u095D", "\u095E", "\u095F"}
VIRAMA = "\u094D"
NUKTA = "\u093C"
LONG_SIGNS = set("ाीूॄेैोौॅॉ")
SHORT_SIGNS = set("िुृॢ")
LONG_VOWELS = set("आईऊॠएऐओऔऍऑ")
SHORT_VOWELS = set("अइउऋऌ")
HEAVY_MARKS = {"ं", "ः"}
SOFT_MARKS = {"ँ"}
SONORANTS = set("मनलरवयङञण")
WORD = re.compile(r"[\u0900-\u097F]+")
LETTER = re.compile(r"[\u0904-\u0939\u0958-\u0961\u0972-\u097F]")

# Rule sets. Flags: does a cluster make the syllable before it heavy when
#   cross_word: the cluster starts the next word
#   aspirate:   the cluster is a sonorant + ह (म्ह न्ह ल्ह), one sound in Nepali
#   ya:         the cluster is consonant + य (ल्य in मिल्यो, ग्य in पुग्यो), a
#               palatalised consonant in Nepali verb forms
#   ra:         the cluster is consonant + र (प्र, त्र, क्र)
RULES = {
    "sanskrit":        dict(cross_word=True,  aspirate=True,  ya=True,  ra=True),
    "nepali":          dict(cross_word=False, aspirate=False, ya=True,  ra=True),
    "nepali_aspirate": dict(cross_word=False, aspirate=True,  ya=True,  ra=True),
    "nepali_light_ya": dict(cross_word=False, aspirate=False, ya=False, ra=True),
    "nepali_light_ra": dict(cross_word=False, aspirate=False, ya=True,  ra=False),
}


@dataclass
class Syl:
    long: bool = False
    heavy_mark: bool = False
    coda: bool = False      # closed by a word-final halanta consonant
    onset: int = 0          # consonants before the vowel (cluster size)
    aspirated_sonorant: bool = False   # onset is exactly sonorant + ह
    last: str = ""          # last consonant of the onset (य, र, ...)


def syllables(word: str) -> list[Syl]:
    """Split one Devanagari word into written syllables."""
    out: list[Syl] = []
    i, n = 0, len(word)
    while i < n:
        ch = word[i]
        if ch in CONS:
            onset = [ch]
            i += 1
            while i < n and word[i] == NUKTA:
                i += 1
            while i + 1 < n and word[i] == VIRAMA and word[i + 1] in CONS:
                onset.append(word[i + 1])
                i += 2
                while i < n and word[i] == NUKTA:
                    i += 1
            if i < n and word[i] == VIRAMA:          # dead consonant(s) at word end
                i += 1
                if out:
                    out[-1].coda = True
                continue
            s = Syl(onset=len(onset), last=onset[-1],
                    aspirated_sonorant=len(onset) == 2 and onset[0] in SONORANTS and onset[1] == "ह")
            if i < n and word[i] in LONG_SIGNS:
                s.long = True
                i += 1
            elif i < n and word[i] in SHORT_SIGNS:
                i += 1
            out.append(s)
        elif ch in LONG_VOWELS or ch in SHORT_VOWELS:
            out.append(Syl(long=ch in LONG_VOWELS))
            i += 1
        elif ch in HEAVY_MARKS:
            if out:
                out[-1].heavy_mark = True
            i += 1
        else:   # chandrabindu, avagraha, stray signs, digits
            i += 1
    return out


def scan(line: str, rules: str = "nepali") -> str:
    """Return the L/G string of a line under one of the RULES."""
    r = RULES[rules]
    line = line.replace("\u200c", "").replace("\u200d", "")
    line = re.sub(r"(?<=[\u0900-\u097F]):", "ः", line)   # typed colon used as visarga (दु:ख)
    words = [syllables(w) for w in WORD.findall(line)]
    flat: list[tuple[Syl, int, int]] = []   # (syllable, word index, position in word)
    for wi, w in enumerate(words):
        for si, s in enumerate(w):
            flat.append((s, wi, si))
    pattern = []
    for k, (s, wi, si) in enumerate(flat):
        heavy = s.long or s.heavy_mark or s.coda
        if not heavy and k + 1 < len(flat):
            nxt, nwi, _ = flat[k + 1]
            cluster = nxt.onset >= 2
            if nxt.onset == 2:
                if nxt.aspirated_sonorant and not r["aspirate"]:
                    cluster = False
                if nxt.last == "य" and not r["ya"]:
                    cluster = False
                if nxt.last == "र" and not r["ra"]:
                    cluster = False
            if nwi != wi and not r["cross_word"]:
                cluster = False
            heavy = cluster
        pattern.append("G" if heavy else "L")
    return "".join(pattern)


# ------------------------------------------------------------------ metres
GANA = {"य": "LGG", "म": "GGG", "त": "GGL", "र": "GLG", "ज": "LGL",
        "भ": "GLL", "न": "LLL", "स": "LLG", "ल": "L", "ग": "G"}

FORMULAS = {
    "शार्दूलविक्रीडित": "मसजसततग",
    "शिखरिणी": "यमनसभलग",
    "मन्दाक्रान्ता": "मभनततगग",
    "वसन्ततिलका": "तभजजगग",
    "मालिनी": "ननमयय",
    "स्रग्धरा": "मरभनययय",
    "इन्द्रवज्रा": "ततजगग",
    "उपेन्द्रवज्रा": "जतजगग",
    "भुजङ्गप्रयात": "यययय",
    "तोटक": "ससस स".replace(" ", ""),
    "पृथ्वी": "जसजसयलग",
    "द्रुतविलम्बित": "नभभर",
    "स्वागता": "रनभगग",
    "रथोद्धता": "रनरलग",
    "वंशस्थ": "जतजर",
    "इन्द्रवंशा": "ततजर",
    "शालिनी": "मततगग",
    "स्रग्विणी": "रररर",
    "हरिणी": "नसमरसलग",
    "पञ्चचामर": "जरजरजग",
}
PATTERNS = {name: "".join(GANA[g] for g in f) for name, f in FORMULAS.items()}
# upajati mixes indravajra and upendravajra lines: first syllable free
PATTERNS["उपजाति"] = "?" + PATTERNS["इन्द्रवज्रा"][1:]
# anushtup: 8-syllable padas, 5th L and 6th G; written one pada or two per line
PATTERNS["अनुष्टुप"] = "????LG??"
PATTERNS["अनुष्टुप (२ पाद)"] = "????LGG?????LGL?"
STRICT_ONLY = {"अनुष्टुप", "अनुष्टुप (२ पाद)"}   # too loose to allow an error

# spellings used in poems that name their metre
ALIASES = {
    "शार्दूलविक्रीडित": ["शार्दूलविक्रीडित", "शार्दुलविक्रीडित", "शार्दूल विक्रीडित", "शार्दूल"],
    "शिखरिणी": ["शिखरिणी"], "मन्दाक्रान्ता": ["मन्दाक्रान्ता", "मंदाक्रान्ता", "मन्दाक्रन्ता"],
    "वसन्ततिलका": ["वसन्ततिलका", "वसन्ततिलक", "बसन्ततिलका"], "मालिनी": ["मालिनी"],
    "स्रग्धरा": ["स्रग्धरा", "स्रग्‍धरा", "श्रग्धरा"], "इन्द्रवज्रा": ["इन्द्रवज्रा"],
    "उपेन्द्रवज्रा": ["उपेन्द्रवज्रा"], "उपजाति": ["उपजाति"],
    "भुजङ्गप्रयात": ["भुजङ्गप्रयात", "भुजंगप्रयात", "भुजङ्ग प्रयात"], "तोटक": ["तोटक"],
    "पृथ्वी": ["पृथ्वी छन्द"], "द्रुतविलम्बित": ["द्रुतविलम्बित", "द्रुतविलंबित"], "स्वागता": ["स्वागता"],
    "रथोद्धता": ["रथोद्धता"], "वंशस्थ": ["वंशस्थ"], "इन्द्रवंशा": ["इन्द्रवंशा"], "शालिनी": ["शालिनी"],
    "स्रग्विणी": ["स्रग्विणी"], "हरिणी": ["हरिणी"], "पञ्चचामर": ["पञ्चचामर", "पंचचामर"],
    "अनुष्टुप": ["अनुष्टुप", "अनुष्टुभ्"],
}


def _match_exact(lg: str, pat: str) -> bool:
    if len(lg) != len(pat):
        return False
    return all(p == "?" or p == c or k == len(pat) - 1 for k, (c, p) in enumerate(zip(lg, pat)))


def distance(lg: str, pat: str) -> int:
    """Edit distance with '?' as a wildcard and a free last syllable."""
    if lg and pat:
        lg, pat = lg[:-1] + "?", pat[:-1] + "?"   # last syllable free (pada-anta)
    prev = list(range(len(pat) + 1))
    for i, c in enumerate(lg, 1):
        cur = [i]
        for j, p in enumerate(pat, 1):
            sub = prev[j - 1] + (0 if (p == "?" or c == "?" or p == c) else 1)
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, sub))
        prev = cur
    return prev[-1]


def line_matches(lg: str, name: str, tol: int) -> bool:
    pat = PATTERNS[name]
    if tol == 0 or name in STRICT_ONLY:
        return _match_exact(lg, pat)
    return abs(len(lg) - len(pat)) <= tol and distance(lg, pat) <= tol


META = re.compile(r"छन्द|गणः|गण:|गण ः|विश्राम|यति[:ः]")


def verse_lines(text: str) -> list[str]:
    """Lines to scan: drop notes about the metre ('गणः म स ज ...') and a short
    byline or title (3 words or fewer) among the first two lines."""
    lines = [l for l in (x.strip() for x in str(text).split("\n")) if LETTER.search(l)]
    out = []
    for k, l in enumerate(lines):
        if META.search(l):
            continue
        if k < 2 and len(l.split()) <= 3 and len(lines) > 4:
            continue
        out.append(l)
    return out


def coverage(lines_lg: list[str], name: str, tol: int) -> float:
    """Share of lines that scan as the metre; a pada split over two lines counts."""
    if not lines_lg:
        return 0.0
    covered, i = 0, 0
    while i < len(lines_lg):
        if line_matches(lines_lg[i], name, tol):
            covered += 1
            i += 1
        elif i + 1 < len(lines_lg) and line_matches(lines_lg[i] + lines_lg[i + 1], name, tol):
            covered += 2
            i += 2
        else:
            i += 1
    return covered / len(lines_lg)


def poem_metre(text: str, rules: str = "nepali", tol: int = 1, min_cov: float = 0.5,
               skip: set | None = None) -> dict:
    """Best metre for a poem, its coverage, and the strict-match share."""
    lines = verse_lines(text)
    if skip:
        lines = [l for l in lines if l not in skip]
    lg = [scan(l, rules) for l in lines]
    scores = {m: coverage(lg, m, tol) for m in PATTERNS}
    best = max(scores, key=scores.get)
    strict = coverage(lg, best, 0)
    label = best if scores[best] >= min_cov else "free"
    if label.startswith("अनुष्टुप"):
        label = "अनुष्टुप"
    return {"metre": label, "best": best, "coverage": scores[best], "strict_coverage": strict,
            "n_lines": len(lines)}


def named_metre(title: str, text: str) -> tuple[str | None, str | None]:
    """Metre that a poem names about itself, e.g. '(उपजाति छन्द)', and the line that names it.

    Only short lines (6 words or fewer) in the title, the first 3 or the last 3
    lines count, so a poem that merely talks about a metre is not labelled.
    """
    lines = [l for l in (x.strip() for x in str(text).split("\n")) if LETTER.search(l)]
    cand = [str(title)] + lines[:5] + lines[-3:]
    order = ["उपजाति"] + [n for n in ALIASES if n != "उपजाति"]   # "उपजाति (इन्द्रवज्रा+...)"
    for line in cand:
        if len(line.split()) > 6 or "झ्याउरे" in line:
            continue
        bare = re.sub(r"[()\s।:ः\-–!]", "", line)
        for name in order:
            spellings = ALIASES[name]
            if not any(s in line for s in spellings):
                continue
            # the line must say छन्द, or be only the metre's name, e.g. "(मालिनी)"
            if "छन्द" in line or bare in {s.replace(" ", "") for s in spellings}:
                return name, line
    return None, None
