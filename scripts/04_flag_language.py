"""Phase 0, step 3a: flag texts that are not original Nepali poems.

Adds three columns to the corpus:
  lang                  'ne', or 'hi' when Hindi words clearly outnumber Nepali ones
                        (KavitaKosh also hosts Hindi translations of Nepali poems)
  translation_flag      '' or a reason: a known foreign poet, or a translator credit
  in_benchmark          True for poems the benchmark tasks may use

Run from the project folder:
  python scripts/04_flag_language.py
Reads data/interim/corpus_v1.csv, writes data/interim/corpus_v2.csv and
data/interim/translation_review.csv (the flagged poems, for a quick look).
"""

import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"

# Whole-word markers. Lookarounds stop "छ" matching inside "छन्" and so on.
_B, _E = r"(?<![ऀ-ॿ])", r"(?![ऀ-ॿ])"
HINDI_WORDS = re.compile(_B + r"(है|हैं|नहीं|और|में|मैं|तुम्हें|था|थी|रहा|गया|हूँ|हूं)" + _E)
NEPALI_WORDS = re.compile(_B + r"(छ|छन्|छु|छौ|हो|पनि|मेरो|तिम्रो|लाई|भने|थियो|गर्छ|हुन्छ)" + _E)
MIN_HINDI_HITS = 3

# Poets whose work in the corpus can only be translation into Nepali.
# Add names here (any spelling the corpus uses) as you find them.
FOREIGN_POETS = {
    "रवीन्द्रनाथ ठाकुर", "Rabindra Nath Thakur", "रवीन्द्रनाथ टैगोर",
    "Kahlil Gibran", "खलिल जिब्रान", "Pablo Neruda", "पाब्लो नेरुदा",
    "Rumi", "रुमी", "Mirza Ghalib", "मिर्जा गालिब",
}
TRANSLATOR_CREDIT = re.compile(r"(भावानुवाद|अनुदित|अनूदित|अनुवादक|अनुवाद\s*[:：]|मूल\s*(कवि|रचना|लेखक)\s*[:：]?)")


def language(text: str) -> str:
    hi = len(HINDI_WORDS.findall(text))
    ne = len(NEPALI_WORDS.findall(text))
    return "hi" if hi >= MIN_HINDI_HITS and hi > ne else "ne"


def translation_reason(row) -> str:
    if str(row.poet_name) in FOREIGN_POETS or str(row.author) in FOREIGN_POETS:
        return "foreign poet"
    if TRANSLATOR_CREDIT.search(str(row.text)) or TRANSLATOR_CREDIT.search(str(row.title)):
        return "translator credit in text"
    return ""


def main() -> None:
    path = INTERIM / "corpus_v1.csv"
    if not path.exists():
        sys.exit("Run scripts/03_poet_names.py first.")
    df = pd.read_csv(path, low_memory=False)
    df["text"] = df["text"].fillna("").astype(str)

    df["lang"] = df["text"].map(language)
    df["translation_flag"] = df.apply(translation_reason, axis=1)
    df["in_benchmark"] = (df.is_canonical & ~df.prose_rule & ~df.is_bundle
                          & (df.lang == "ne") & (df.translation_flag == ""))
    df.to_csv(INTERIM / "corpus_v2.csv", index=False)

    unique = df[df.is_canonical & ~df.prose_rule & ~df.is_bundle]
    flagged = unique[(unique.lang != "ne") | (unique.translation_flag != "")]
    flagged[["row_id", "source", "title", "poet_name", "lang", "translation_flag", "url"]] \
        .to_csv(INTERIM / "translation_review.csv", index=False)

    print(f"unique poems before this step: {len(unique):,}")
    print(f"Hindi texts:                   {(unique.lang == 'hi').sum():,}  "
          f"{unique[unique.lang == 'hi'].source.value_counts().to_dict()}")
    print(f"translations:                  {(unique.translation_flag != '').sum():,}  "
          f"{unique.translation_flag[unique.translation_flag != ''].value_counts().to_dict()}")
    final = df[df.in_benchmark]
    print(f"poems in the benchmark:        {len(final):,}")
    print(f"  with a poet:                 {(final.poet_id.fillna('') != '').sum():,}")
    print(f"  by source: {final.source.value_counts().to_dict()}")
    print("\nflagged poems listed in data/interim/translation_review.csv")


if __name__ == "__main__":
    main()
