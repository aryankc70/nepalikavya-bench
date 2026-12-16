"""Dataset statistics for the NepaliKavya dataset paper.

Reads data/interim/corpus_v3.csv and writes, without any poem text:
  data/stats/dataset_stats.md     tables to paste into the paper or send
  data/stats/dataset_stats.json   the same numbers, machine-readable
  data/stats/poets_table.csv      poems, lines and words per poet

Run from the project folder:
  python scripts/07_dataset_stats.py
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
OUT = ROOT / "data" / "stats"

WORD = re.compile(r"[\u0900-\u0963\u0971-\u097F]+")      # Devanagari words, no danda or digits
FORM_WORDS = {"gazal": r"गजल|गज़ल|ग़ज़ल|gajal|gazal|ghazal", "geet": r"गीत|geet|geet",
              "muktak": r"मुक्तक|muktak", "haiku": r"हाइकु|haiku",
              "bhajan": r"भजन|आरती|bhajan"}
METRES = ["शार्दूलविक्रीडित", "शिखरिणी", "अनुष्टुप", "वसन्ततिलका", "मन्दाक्रान्ता", "झ्याउरे",
          "सवाई", "मालिनी", "उपजाति", "इन्द्रवज्रा", "उपेन्द्रवज्रा", "स्रग्धरा", "भुजङ्गप्रयात",
          "तोटक", "द्रुतविलम्बित", "पञ्चचामर", "शालिनी", "स्वागता", "रथोद्धता", "हरिणी"]
SOURCE_URL = {"iNepal": "inepal.org", "KavitaKosh": "kavitakosh.org",
              "Sahityapost": "sahityapost.com", "Setopati": "setopati.com"}


def stanzas(text: str) -> int:
    return len([b for b in re.split(r"\n\s*\n", text) if b.strip()])


def end_rhyme_share(lines: list[str]) -> float:
    ends = [re.sub(r"[^\u0900-\u097F]", "", l)[-2:] for l in lines]
    ends = [e for e in ends if e]
    if len(ends) < 4:
        return np.nan
    pairs = [ends[i] == ends[i + 1] or (i + 2 < len(ends) and ends[i] == ends[i + 2])
             for i in range(len(ends) - 1)]
    return float(np.mean(pairs))


def describe(x: pd.Series) -> dict:
    return {"mean": round(float(x.mean()), 1), "median": float(x.median()),
            "min": int(x.min()), "max": int(x.max()),
            "p5": float(x.quantile(.05)), "p95": float(x.quantile(.95))}


def fmt(v) -> str:
    if isinstance(v, str):
        return v
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "0"
    if isinstance(v, (int, np.integer)) or float(v).is_integer():
        return f"{int(v):,}"
    return f"{v:,.4f}".rstrip("0") if abs(v) < 1 else f"{v:,.1f}"


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join(fmt(v) for v in row) + " |")
    return "\n".join(out)


def main() -> None:
    path = INTERIM / "corpus_v3.csv"
    if not path.exists():
        sys.exit("Run scripts 01 to 06 first.")
    all_rows = pd.read_csv(path, low_memory=False)
    all_rows["text"] = all_rows.text.fillna("").astype(str)
    b = all_rows[all_rows.in_benchmark].copy()

    b["lines"] = b.text.map(lambda t: [l for l in t.split("\n") if l.strip()])
    b["n_lines"] = b.lines.map(len)
    b["n_stanzas"] = b.text.map(stanzas)
    b["words"] = b.text.map(WORD.findall)
    b["n_words"] = b.words.map(len)
    b["n_chars"] = b.text.map(lambda t: len(re.sub(r"\s", "", t)))
    b["words_per_line"] = b.n_words / b.n_lines.clip(lower=1)
    b["rhyme_share"] = b.lines.map(end_rhyme_share)
    has_poet = b.poet_id.fillna("") != ""
    vocab = Counter(w for ws in b.words for w in ws)

    # Pipeline: how 12,434 rows became the dataset
    canon = all_rows[all_rows.is_canonical]
    pipeline = pd.DataFrame([
        ("Rows scraped (4 sites)", len(all_rows)),
        ("Book/index pages removed", int((all_rows.drop_reason == "book_page").sum())),
        ("Empty texts removed", int((all_rows.drop_reason == "empty").sum())),
        ("Duplicate copies merged", int(((all_rows.drop_reason.fillna("") == "") & ~all_rows.is_canonical).sum())),
        ("Prose items removed", int(canon.prose_rule.sum())),
        ("Multi-poem bundle posts removed", int((canon.is_bundle & ~canon.prose_rule).sum())),
        ("Hindi texts removed", int(((canon.lang != "ne") & ~canon.prose_rule & ~canon.is_bundle).sum())),
        ("Translations removed", int(((canon.translation_flag.fillna("") != "") & (canon.lang == "ne")
                                      & ~canon.prose_rule & ~canon.is_bundle).sum())),
        ("Poems in the dataset", len(b)),
    ], columns=["Step", "Count"])

    # Per source
    g = b.groupby("source")
    per_source = pd.DataFrame({
        "Poems": g.size(),
        "With poet": g.apply(lambda x: int((x.poet_id.fillna("") != "").sum()), include_groups=False),
        "Poets": g.poet_id.nunique(),
        "Lines": g.n_lines.sum(),
        "Words": g.n_words.sum(),
        "Mean lines/poem": g.n_lines.mean().round(1),
        "Mean words/poem": g.n_words.mean().round(1),
    }).reset_index().rename(columns={"source": "Source"})
    per_source.insert(1, "Site", per_source.Source.map(SOURCE_URL))
    total = {"Source": "Total", "Site": "", "Poems": len(b), "With poet": int(has_poet.sum()),
             "Poets": b.poet_id.nunique(), "Lines": int(b.n_lines.sum()), "Words": int(b.n_words.sum()),
             "Mean lines/poem": round(b.n_lines.mean(), 1), "Mean words/poem": round(b.n_words.mean(), 1)}
    per_source = pd.concat([per_source, pd.DataFrame([total])], ignore_index=True)

    # Poets
    pp = b[has_poet].groupby(["poet_id", "poet_name"]).agg(
        poems=("row_id", "size"), lines=("n_lines", "sum"), words=("n_words", "sum"),
        born=("poet_born", "first"), era=("era", "first")).reset_index().sort_values("poems", ascending=False)
    buckets = pd.DataFrame([(f"{k}+ poems", int((pp.poems >= k).sum()), int(pp.poems[pp.poems >= k].sum()))
                            for k in (1, 5, 10, 20, 50)], columns=["Poets with", "Poets", "Poems covered"])
    top = pp.head(20)[["poet_name", "poems", "lines", "words", "born"]].copy()
    top["born"] = top.born.map(lambda v: "" if pd.isna(v) else str(int(v)))

    # Era
    era = (b[b.era.fillna("") != ""].groupby("era")
           .agg(Poems=("row_id", "size"), Poets=("poet_id", "nunique"))
           .reindex(["early", "middle", "recent"]).reset_index()
           .rename(columns={"era": "Era (poet born)"}))
    era["Era (poet born)"] = era["Era (poet born)"].map(
        {"early": "early (before 1930)", "middle": "middle (1930-1964)", "recent": "recent (1965+)"})

    # Form and metre hints
    title_text = b.title.fillna("").astype(str)
    forms = pd.DataFrame([(k, int(title_text.str.contains(v, case=False, regex=True).sum()))
                          for k, v in FORM_WORDS.items()], columns=["Form word in title", "Poems"])
    metre = pd.DataFrame([(m, int(b.text.str.contains(m, regex=False).sum())) for m in METRES],
                         columns=["Metre named in poem", "Poems"])
    metre = metre[metre.Poems > 0].sort_values("Poems", ascending=False)

    lengths = {k: describe(b[c]) for k, c in [("lines per poem", "n_lines"),
                                              ("words per poem", "n_words"), ("characters per poem", "n_chars")]}
    wpl = b.words_per_line
    stats = {
        "poems": len(b), "poems_with_poet": int(has_poet.sum()), "poets": int(b.poet_id.nunique()),
        "lines": int(b.n_lines.sum()), "stanzas": int(b.n_stanzas.sum()), "words": int(b.n_words.sum()),
        "characters": int(b.n_chars.sum()), "vocabulary": len(vocab),
        "hapax_legomena": sum(1 for c in vocab.values() if c == 1),
        "type_token_ratio": round(len(vocab) / max(1, b.n_words.sum()), 4),
        "mean_words_per_line": round(float(wpl.mean()), 2),
        "poems_mostly_rhymed": int((b.rhyme_share > 0.5).sum()),
        "poems_with_era": int((b.era.fillna("") != "").sum()),
        "lengths": lengths,
        "setopati_years_bs": sorted(set(re.findall(r"२०[०-९]{2}", " ".join(b.date_raw.fillna("").astype(str))))),
        "pipeline": dict(zip(pipeline.Step, pipeline.Count.astype(int))),
    }

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "dataset_stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False, default=int))
    pp.to_csv(OUT / "poets_table.csv", index=False)

    L = lengths
    md = [
        "# NepaliKavya dataset statistics", "",
        f"{len(b):,} Nepali poems by {b.poet_id.nunique():,} identified poets, from 4 public websites. "
        f"{has_poet.sum():,} poems ({has_poet.mean():.0%}) have a poet name.", "",
        "## Overall", "",
        md_table(pd.DataFrame([
            ("Poems", len(b)), ("Poems with an identified poet", int(has_poet.sum())),
            ("Identified poets", int(b.poet_id.nunique())), ("Lines", int(b.n_lines.sum())),
            ("Words (tokens)", int(b.n_words.sum())),
            ("Vocabulary (word types)", len(vocab)), ("Words seen once (hapax)", stats["hapax_legomena"]),
            ("Type-token ratio", stats["type_token_ratio"]), ("Characters (no spaces)", int(b.n_chars.sum())),
            ("Mean words per line", stats["mean_words_per_line"]),
            ("Poems with most lines rhyming (end-rhyme heuristic)", stats["poems_mostly_rhymed"]),
            ("Poems with an era label", stats["poems_with_era"]),
        ], columns=["Measure", "Value"])), "",
        "## By source", "", md_table(per_source), "",
        "## Poem length", "",
        md_table(pd.DataFrame([(k, v["mean"], v["median"], v["p5"], v["p95"], v["min"], v["max"])
                               for k, v in L.items()],
                              columns=["Per poem", "Mean", "Median", "5th pct", "95th pct", "Min", "Max"])), "",
        "## Poets", "", md_table(buckets), "",
        "### 20 poets with the most poems", "",
        md_table(top.rename(columns={"poet_name": "Poet", "poems": "Poems", "lines": "Lines",
                                     "words": "Words", "born": "Born"})), "",
        "## Era (from poet's birth year)", "", md_table(era), "",
        "## Forms and metres (from titles and text; rough counts, not hand-checked)", "",
        md_table(forms), "", md_table(metre), "",
        "## How the dataset was built", "", md_table(pipeline), "",
        "Stanza counts are not reported: some sites put a blank line after every line, so blank lines "
        "do not mark stanzas reliably.",
        "Deduplication: spelling-normalised text, character 5-gram cosine >= 0.7 or >= 60% of lines shared.",
        "Era labels cover only poets with a verified birth year (Wikidata, checked by hand against "
        "ne.wikipedia.org). Setopati pages older than April 2023 were removed by the site, so 1,889 "
        "Setopati items have no poet name.",
    ]
    (OUT / "dataset_stats.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"\nwrote {OUT / 'dataset_stats.md'}, dataset_stats.json and poets_table.csv")


if __name__ == "__main__":
    main()
