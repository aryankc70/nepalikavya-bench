"""Stylometry experiment 4: chhanda (metre) scanner.

  1. Finds poems that name their own metre, e.g. "(उपजाति छन्द)". These are
     the silver test set; no person or LLM labelled them.
  2. Scores the scanner on them with two rule sets (nepali, sanskrit) and two
     tolerances (exact; one syllable wrong/missing). Reports how often the
     scanner picks the named metre, and how many lines scan exactly.
  3. Scans every benchmark poem with the better rule set: best metre, share of
     lines that fit it ("metricality").
  4. Era test on metricality, poet-level, Kruskal-Wallis.

Run:
  python scripts/12_chhanda_scan.py
Writes data/interim/chhanda_v1.csv, results/chhanda_eval.md,
results/chhanda_named_review.csv (for spot checks) and results/chhanda_corpus.md
"""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kruskal

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from nkb import chhanda as ch  # noqa: E402

# v3 on purpose: step 14 removes the lines where poets name their metre,
# which are the test labels here. The scanner skips those lines itself.
CORPUS = ROOT / "data" / "interim" / "corpus_v3.csv"
OUT = ROOT / "results"
ERAS = ["early", "middle", "recent"]
METRICAL = 0.5          # a poem is "metrical" if at least half its lines fit one metre
MIN_POEMS = 3


def evaluate(named: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    rows, preds = [], {}
    for rules in ch.RULES:
        for tol in [0, 1]:
            if tol == 1 and rules not in ("nepali", "sanskrit"):
                continue
            correct, strict_lines, metrical, n_lines, exact_any = [], [], [], [], []
            pr = []
            for r in named.itertuples():
                skip = {r.named_line}
                res = ch.poem_metre(r.text, rules, tol, 0.0, skip)  # always pick a best
                pred = "अनुष्टुप" if res["best"].startswith("अनुष्टुप") else res["best"]
                correct.append(pred == r.named)
                lines = [l for l in ch.verse_lines(r.text) if l not in skip]
                lg = [ch.scan(l, rules) for l in lines]
                pats = [r.named] if r.named != "अनुष्टुप" else ["अनुष्टुप", "अनुष्टुप (२ पाद)"]
                strict_lines.append(max(ch.coverage(lg, p, 0) for p in pats))
                metrical.append(max(ch.coverage(lg, p, tol) for p in pats) >= METRICAL)
                n_lines.append(len(lg))
                exact_any.append(sum(any(ch.line_matches(x, p, 0) for p in ch.PATTERNS) for x in lg))
                pr.append(pred)
            preds[(rules, tol)] = pr
            rows.append({"rules": rules, "tolerance": tol, "poems": len(named),
                         "top1_accuracy": np.mean(correct),
                         "lines_exact_under_named_metre": np.mean(strict_lines),
                         "poems_half_lines_fit_named": np.mean(metrical),
                         "lines_exact_any_metre": sum(exact_any) / max(1, sum(n_lines))})
    return pd.DataFrame(rows), preds


def main() -> None:
    if not CORPUS.exists():
        sys.exit("Run scripts 01 to 06 first.")
    df = pd.read_csv(CORPUS, low_memory=False)
    df = df[df.in_benchmark].copy()
    df["text"] = df.text.fillna("")

    # 1. silver labels
    got = [ch.named_metre(t, x) for t, x in zip(df.title.fillna(""), df.text)]
    df["named"] = [g[0] for g in got]
    df["named_line"] = [g[1] for g in got]
    named = df[df.named.notna()].copy()
    n_lines = sum(len(ch.verse_lines(t)) for t in named.text)
    print(f"poems that name their metre: {len(named)} ({n_lines:,} lines)")
    print("  " + ", ".join(f"{k} {v}" for k, v in Counter(named.named).most_common()))

    # 2. evaluation
    ev, preds = evaluate(named)
    print("\nscanner on self-named poems:")
    print(ev.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    key = ev.assign(k1=ev.lines_exact_under_named_metre.round(3), k2=ev.top1_accuracy.round(3))
    best = key.sort_values(["k1", "k2"], ascending=False, kind="stable").iloc[0]   # ties -> simpler rule set
    rules, tol = best.rules, int(best.tolerance)
    print(f"\nbest setting: rules={rules}, tolerance={tol}")
    review = named[["row_id", "source", "poet_name", "named", "named_line"]].copy()
    review["predicted"] = preds[(rules, tol)]
    review["correct"] = review.predicted == review.named
    OUT.mkdir(exist_ok=True)
    review.to_csv(OUT / "chhanda_named_review.csv", index=False)
    per = review.groupby("named").correct.agg(["size", "mean"]).sort_values("size", ascending=False)

    md = ["# Chhanda scanner: evaluation on poems that name their own metre", "",
          f"{len(named)} poems ({n_lines:,} lines) name their metre in the title or in a short line at the start or end. "
          "That line is removed before scanning. Top-1 = the metre with the best line coverage is the "
          "named one (out of %d metres). Tolerance 1 lets one syllable per line be wrong, missing or extra." % len(ch.PATTERNS),
          "", "| Rules | Tolerance | Top-1 accuracy | Lines exact under named metre | Lines exact, any metre | Poems with ≥ half lines fitting |",
          "|---|---|---|---|---|---|"]
    for r in ev.itertuples():
        md.append(f"| {r.rules} | {r.tolerance} | {r.top1_accuracy:.3f} | "
                  f"{r.lines_exact_under_named_metre:.3f} | {r.lines_exact_any_metre:.3f} | {r.poems_half_lines_fit_named:.3f} |")
    md += ["", f"Per metre (rules={rules}, tolerance={tol}):", "", "| Metre | Poems | Top-1 |", "|---|---|---|"]
    md += [f"| {m} | {int(r['size'])} | {r['mean']:.2f} |" for m, r in per.iterrows()]
    (OUT / "chhanda_eval.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # 3. whole corpus
    print(f"\nscanning {len(df):,} poems...")
    res = [ch.poem_metre(t, rules, tol, METRICAL, {l} if isinstance(l, str) else None)
           for t, l in zip(df.text, df.named_line)]
    sc = pd.DataFrame(res, index=df.index)
    out = pd.concat([df[["row_id", "source", "poet_id", "poet_name", "era", "named"]], sc], axis=1)
    out.to_csv(ROOT / "data" / "interim" / "chhanda_v1.csv", index=False)
    dist = out.metre.value_counts()
    print("  metrical poems: %d of %d (%.1f%%)" % ((out.metre != "free").sum(), len(out),
                                                  100 * (out.metre != "free").mean()))
    print("  " + ", ".join(f"{k} {v}" for k, v in dist.head(12).items()))
    by_src = out.groupby("source").agg(poems=("metre", "size"),
                                       metrical_share=("metre", lambda s: (s != "free").mean()),
                                       mean_coverage=("coverage", "mean"))
    print(by_src.to_string(float_format=lambda v: f"{v:.3f}"))

    # 4. era, poet-level
    d = out[out.era.isin(ERAS)]
    n = d.groupby("poet_id").size()
    d = d[d.poet_id.isin(n[n >= MIN_POEMS].index)].copy()
    d["metrical"] = (d.metre != "free").astype(float)
    poet = d.groupby(["poet_id", "era"])[["metrical", "coverage"]].mean().reset_index()
    md2 = ["# Chhanda across the corpus", "", f"Rules = {rules}, tolerance = {tol}. "
           f"A poem is metrical if at least {METRICAL:.0%} of its lines fit one metre.", "",
           "| Metre | Poems |", "|---|---|"]
    md2 += [f"| {k} | {v} |" for k, v in dist.items()]
    md2 += ["", "| Source | Poems | Metrical share | Mean coverage |", "|---|---|---|---|"]
    md2 += [f"| {s} | {int(r.poems)} | {r.metrical_share:.3f} | {r.mean_coverage:.3f} |" for s, r in by_src.iterrows()]
    md2 += ["", "## Era (poet-level means)", "", "| Measure | " + " | ".join(ERAS) + " | p |", "|---|---|---|---|---|"]
    print("\nera, poet-level (poets per era: %s)" % poet.era.value_counts().reindex(ERAS).fillna(0).astype(int).to_dict())
    for m in ["metrical", "coverage"]:
        groups = [poet.loc[poet.era == e, m].values for e in ERAS]
        if min(len(g) for g in groups) < 3:
            print("  not enough poets in every era")
            break
        _, p = kruskal(*groups)
        meds = [np.mean(g) for g in groups]
        print(f"   {m:<10} " + "  ".join(f"{e} {v:.3f}" for e, v in zip(ERAS, meds)) + f"   p {p:.4f}")
        md2.append(f"| {m} | " + " | ".join(f"{v:.3f}" for v in meds) + f" | {p:.4f} |")
    (OUT / "chhanda_corpus.md").write_text("\n".join(md2) + "\n", encoding="utf-8")
    print(f"\nwrote {OUT / 'chhanda_eval.md'}, {OUT / 'chhanda_corpus.md'}, {OUT / 'chhanda_named_review.csv'}")


if __name__ == "__main__":
    main()
