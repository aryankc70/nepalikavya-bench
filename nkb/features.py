"""Interpretable stylometric features for one Nepali poem.

Every feature is a single number with a plain meaning, so the paper can say
"poets of the early era use X more than recent poets" rather than only
"a classifier works". All features are computed from the raw poem text.
"""

import re
from collections import Counter

import numpy as np

WORD = re.compile(r"[\u0900-\u0963\u0971-\u097F]+")
CONSONANT = "[\u0915-\u0939\u0958-\u095F]"
# One akshara (written syllable): a consonant cluster with optional vowel sign,
# or an independent vowel, with optional nasal/visarga marks.
AKSHARA = re.compile(
    rf"(?:{CONSONANT}(?:\u094D{CONSONANT})*[\u093E-\u094C\u0962\u0963]?|[\u0905-\u0914])"
    r"[\u0901\u0902\u0903]?")
# Marks that are typical of Sanskrit loan words (tatsam): ऋ-vowel, visarga,
# the clusters ष्ट/ष्ठ/क्ष/ज्ञ/त्र/द्ध/र्य, and word-final halanta.
# A consonant with halanta and no consonant after it (छन्) closes the previous
# syllable instead of being one; drop it before counting.
DEAD_CONSONANT = re.compile(rf"{CONSONANT}\u094D(?!{CONSONANT})")
TATSAM = re.compile(r"[\u090B\u0943\u0903]|ष्ट|ष्ठ|क्ष|ज्ञ|त्र|द्ध|र्य|श्र")
FIRST_SINGULAR = {"म", "मेरो", "मेरा", "मेरी", "मलाई", "मैले", "मै", "मैँ", "मसँग"}
FIRST_PLURAL = {"हामी", "हाम्रो", "हाम्रा", "हाम्री", "हामीलाई", "हामीले"}
SECOND = {"तिमी", "तिम्रो", "तिम्रा", "तिम्री", "तिमीलाई", "तिमीले", "तँ", "तेरो", "तपाईं", "तपाईँ", "हजुर"}
NEGATION = re.compile(r"^(न|नि|छैन|छैनन्|होइन|हैन|नभए|नगर)|^न[\u0915-\u0939]")

FEATURES = [
    "n_lines", "words_per_line", "line_length_cv", "aksharas_per_line", "akshara_cv",
    "chars_per_word", "mattr", "hapax_ratio", "repeated_line_share", "end_rhyme_share",
    "danda_per_line", "question_per_line", "exclaim_per_line", "tatsam_share",
    "first_singular_rate", "first_plural_rate", "second_person_rate", "negation_rate",
]


def _lines(text: str) -> list[str]:
    return [l.strip() for l in str(text).split("\n") if WORD.search(l)]


def mattr(words: list[str], window: int = 50) -> float:
    """Moving-average type-token ratio: vocabulary richness that does not fall with length."""
    if len(words) < window:
        return len(set(words)) / max(1, len(words))
    counts = Counter(words[:window])
    ratios = [len(counts) / window]
    for i in range(window, len(words)):
        counts[words[i]] += 1
        old = words[i - window]
        counts[old] -= 1
        if counts[old] == 0:
            del counts[old]
        ratios.append(len(counts) / window)
    return float(np.mean(ratios))


def poem_features(text: str) -> dict:
    lines = _lines(text)
    words_by_line = [WORD.findall(l) for l in lines]
    words = [w for ws in words_by_line for w in ws]
    n_l, n_w = max(1, len(lines)), max(1, len(words))
    wpl = np.array([len(ws) for ws in words_by_line] or [0])
    akl = np.array([len(AKSHARA.findall(DEAD_CONSONANT.sub("", l))) for l in lines] or [0])
    ends = [re.sub(r"[^\u0900-\u097F]", "", l)[-2:] for l in lines]
    rhyme = ([e == ends[i + 1] or (i + 2 < len(ends) and e == ends[i + 2])
              for i, e in enumerate(ends[:-1])] if len(ends) >= 4 else [])
    line_keys = [" ".join(ws) for ws in words_by_line]
    lc = Counter(line_keys)
    vc = Counter(words)
    return {
        "n_lines": len(lines),
        "words_per_line": float(wpl.mean()),
        "line_length_cv": float(wpl.std() / wpl.mean()) if wpl.mean() else 0.0,
        "aksharas_per_line": float(akl.mean()),
        # Low CV = lines of even syllable count, which is what metrical verse looks like.
        "akshara_cv": float(akl.std() / akl.mean()) if akl.mean() else 0.0,
        "chars_per_word": float(np.mean([len(w) for w in words])) if words else 0.0,
        "mattr": mattr(words),
        "hapax_ratio": sum(1 for c in vc.values() if c == 1) / n_w,
        "repeated_line_share": sum(c for c in lc.values() if c > 1) / n_l,   # refrains
        "end_rhyme_share": float(np.mean(rhyme)) if rhyme else np.nan,
        "danda_per_line": str(text).count("।") / n_l,
        "question_per_line": str(text).count("?") / n_l,
        "exclaim_per_line": str(text).count("!") / n_l,
        "tatsam_share": sum(1 for w in words if TATSAM.search(w)) / n_w,
        "first_singular_rate": sum(w in FIRST_SINGULAR for w in words) / n_w,
        "first_plural_rate": sum(w in FIRST_PLURAL for w in words) / n_w,
        "second_person_rate": sum(w in SECOND for w in words) / n_w,
        "negation_rate": sum(bool(NEGATION.match(w)) for w in words) / n_w,
    }
