"""Remove signature and boilerplate lines that give away the poet.

Sahityapost poems often end with the poet's address ("बर्तुङ्, पाल्पा (हालः युके)"),
and competition posts carry the same e-mail notice. A model can then
recognise the poet from the address instead of the style, which is why
within-site authorship on Sahityapost reached 95%.

The rule uses no poet labels, so it is safe to apply before any experiment.
Only the first 3 and last 5 lines of each poem are candidates. A candidate line
is removed when it has 6 words or fewer and either
  * matches a signature pattern: हाल / हालः (current address), an e-mail or
    web address, a phone number, a bare number or separator line, or
  * appears as a first/last line in 3 or more benchmark poems, and almost
    never as a whole line inside a poem body (at most 1 body use per 5
    boundary uses). Addresses and contest notices pass this test; short verse
    lines such as "अब" or "जीवन" do not, because poets also use them mid-poem.
A line ending in a danda or ? or ! is never removed (it is verse).
Metre notes ("छन्दः ...", "गणः म स ज ...", "विश्रामः ...") are removed anywhere.

Run once:
  python scripts/14_strip_signatures.py
Writes data/interim/corpus_v4.csv (same columns, cleaned text) and
results/signature_lines.md (counts per source, no poem text).
Scripts 08-13 read corpus_v4.csv when it exists.
"""

import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
IN = ROOT / "data" / "interim" / "corpus_v3.csv"
OUT = ROOT / "data" / "interim" / "corpus_v4.csv"
HEAD, TAIL = 3, 5
MAX_WORDS = 6
MIN_REPEATS = 3

SIGNATURE = re.compile(
    r"(^|\W)हाल\s*[:ः\-–]|\(\s*हाल|@|https?://|www\.|\.com\b|"
    r"[०-९0-9]{7,}|^[\s०-९0-9.\-–—_*•=~)(।]+$|प्रकाशनार्थ|इमेल|ईमेल|email",
    re.IGNORECASE)
METRE_NOTE = re.compile(r"^\(?\s*(छन्द|गण|विश्राम|यति)\s*(सूत्र|सङ्केत|संकेत)?\s*[:ःः\-–]")
VERSE_END = re.compile(r"[।॥?!]\s*[०-९0-9]*\s*[।॥]*\s*$")


def key(line: str) -> str:
    return re.sub(r"[\s\W_]+", " ", line).strip()


def boundary(lines: list[str]) -> set[int]:
    n = len(lines)
    return set(range(min(HEAD, n))) | set(range(max(0, n - TAIL), n))


def main() -> None:
    if not IN.exists():
        sys.exit("Run scripts 01 to 06 first.")
    df = pd.read_csv(IN, low_memory=False)
    texts = df.text.fillna("").astype(str)

    # lines that repeat at poem boundaries across poems but not inside bodies
    seen: Counter = Counter()
    body: Counter = Counter()
    for t in texts[df.in_benchmark.values]:
        lines = [l.strip() for l in t.split("\n")]
        lines = [l for l in lines if l]
        edge = boundary(lines)
        seen.update({key(lines[i]) for i in edge if len(lines[i].split()) <= MAX_WORDS})
        body.update(key(lines[i]) for i in range(len(lines)) if i not in edge)
    repeated = {k for k, c in seen.items() if k and c >= MIN_REPEATS and body[k] * 5 <= c}

    new_texts, removed, kinds = [], [], Counter()
    for t in texts:
        lines = [l.strip() for l in t.split("\n")]
        lines = [l for l in lines if l]
        drop = {i for i, l in enumerate(lines) if len(l.split()) <= 12 and METRE_NOTE.search(l)}
        kinds["metre note"] += len(drop)
        for i in boundary(lines) - drop:
            l = lines[i]
            if len(l.split()) > MAX_WORDS or VERSE_END.search(l) and not SIGNATURE.search(l):
                continue
            if SIGNATURE.search(l):
                drop.add(i)
                kinds["pattern"] += 1
            elif key(l) in repeated:
                drop.add(i)
                kinds["repeated"] += 1
        if len(drop) >= len(lines):      # never empty a poem
            drop = set()
        new_texts.append("\n".join(l for i, l in enumerate(lines) if i not in drop))
        removed.append(len(drop))

    df["text"] = new_texts
    df["signature_lines_removed"] = removed
    df.to_csv(OUT, index=False)

    b = df[df.in_benchmark]
    by_src = b.groupby("source").agg(poems=("row_id", "size"),
                                     poems_changed=("signature_lines_removed", lambda s: (s > 0).sum()),
                                     lines_removed=("signature_lines_removed", "sum"))
    print(f"repeated boundary lines found: {len(repeated):,}")
    print(f"lines removed: pattern {kinds['pattern']:,}, repeated {kinds['repeated']:,}, "
          f"metre notes {kinds['metre note']:,}")
    print(by_src.to_string())
    md = ["# Signature and boilerplate lines removed (benchmark poems)", "",
          f"Candidates: first {HEAD} and last {TAIL} lines, {MAX_WORDS} words or fewer. "
          f"Removed if they match a signature pattern or repeat at the boundary of {MIN_REPEATS}+ poems.", "",
          "| Source | Poems | Poems changed | Lines removed |", "|---|---|---|---|"]
    md += [f"| {s} | {int(r.poems)} | {int(r.poems_changed)} | {int(r.lines_removed)} |" for s, r in by_src.iterrows()]
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "signature_lines.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT} and results/signature_lines.md")


if __name__ == "__main__":
    main()
