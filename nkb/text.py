"""Text normalisation helpers for Nepali (Devanagari) poetry."""

import re
import unicodedata

# Devanagari letters and signs, without danda (U+0964/0965) or digits (U+0966-096F).
_NON_DEVANAGARI = re.compile(r"[^ऀ-ॣॱ-ॿ]")

# Collapses common spelling variants so two copies of one poem compare as equal.
# Used only for matching; the stored text is never changed this way.
_SPELLING_VARIANTS = str.maketrans({
    "ी": "ि", "ू": "ु", "ई": "इ", "ऊ": "उ",
    "श": "स", "ष": "स", "ण": "न", "व": "ब",
    "़": None, "्": None, "ः": None, "ँ": None, "ं": None,
})


def clean_text(text: str) -> str:
    """Light cleaning that keeps the poem as written.

    NFC form, fixes the broken o/au vowel signs (ा + े typed instead of ो),
    removes zero-width characters, trims spaces at line ends and collapses
    runs of blank lines into one.
    """
    text = unicodedata.normalize("NFC", str(text))
    text = text.replace("ाे", "ो").replace("ाै", "ौ")
    text = text.replace("‍", "").replace("‌", "").replace("﻿", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in text.split("\n")]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def match_key(text: str) -> str:
    """Devanagari letters only, with spelling variants collapsed. For dedupe."""
    text = clean_text(text)
    return _NON_DEVANAGARI.sub("", text).translate(_SPELLING_VARIANTS)


def verse_lines(text: str) -> list[str]:
    """Non-empty lines of a poem."""
    return [line for line in str(text).split("\n") if line.strip()]


def devanagari_share(text: str) -> float:
    """Share of non-space characters that are Devanagari."""
    chars = [c for c in str(text) if not c.isspace()]
    if not chars:
        return 0.0
    return sum("ऀ" <= c <= "ॿ" for c in chars) / len(chars)
