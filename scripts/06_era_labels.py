"""Phase 0, step 3c: poet birth years and era labels.

Combines two sources of poet dates:
  data/interim/poet_dates.csv     automatic Wikidata matches (05_poet_dates.py)
  data/poet_dates_manual.csv      hand-checked years, tracked in git; wins over Wikidata.
                                  A row whose note starts with REJECT removes a wrong match.

Era is binned on the poet's birth year, because poem dates are mostly missing:
  early   born before 1930   (Bhanubhakta to Devkota and Rimal)
  middle  born 1930-1964     (Bhupi Sherchan, Parijat, Bairagi Kainla ...)
  recent  born 1965 or later

Run from the project folder:
  python scripts/06_era_labels.py
Writes data/interim/corpus_v3.csv (adds poet_born, poet_died, era) and
data/interim/poet_dates_review.csv (every dated poet, to check by eye).
"""

import importlib.util
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
ERA_BINS = [(-10_000, 1929, "early"), (1930, 1964, "middle"), (1965, 10_000, "recent")]

# Reuse the name key from step 03, so "Bhupi Sherchan" finds "भूपी शेरचन".
_spec = importlib.util.spec_from_file_location("poet_names", ROOT / "scripts" / "03_poet_names.py")
_names = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_names)


def era(born) -> str:
    if pd.isna(born):
        return ""
    for lo, hi, name in ERA_BINS:
        if lo <= born <= hi:
            return name
    return ""


def main() -> None:
    corpus_path = INTERIM / "corpus_v2.csv"
    if not corpus_path.exists():
        sys.exit("Run scripts/04_flag_language.py first.")
    df = pd.read_csv(corpus_path, low_memory=False)
    poets = (df[df.poet_id.fillna("") != ""].groupby(["poet_id", "poet_name"]).size()
             .rename("rows").reset_index())
    # Match manual rows on the spelling key; fall back to the consonant skeleton
    # only when exactly one poet has that skeleton (Mohan Koirala vs Monika Aryal).
    poets["key"] = poets.poet_name.map(_names.latin_key)
    poets["skel"] = poets.key.map(_names.skeleton)
    exact = dict(zip(poets.key, poets.poet_id))
    skel_counts = poets.skel.value_counts()
    by_skel = {k: p for k, p in zip(poets.skel, poets.poet_id) if skel_counts[k] == 1}

    def find_poet(name: str):
        k = _names.latin_key(name)
        return exact.get(k) or by_skel.get(_names.skeleton(k))

    dates = {}
    auto = INTERIM / "poet_dates.csv"
    if auto.exists():
        a = pd.read_csv(auto)
        # Join on the poet's name, not poet_id: IDs are renumbered whenever step 03 reruns.
        for r in a[a.born.notna()].itertuples():
            pid = find_poet(r.poet_name)
            if pid is not None:
                dates[pid] = {"born": int(r.born), "died": r.died, "date_source": f"wikidata {r.qid}"}
    manual_path = ROOT / "data" / "poet_dates_manual.csv"
    unmatched = []
    if manual_path.exists():
        m = pd.read_csv(manual_path, dtype={"note": str}).fillna({"note": ""})
        for r in m.itertuples():
            pid = find_poet(r.poet_name)
            if pid is None:
                unmatched.append(r.poet_name)
                continue
            if r.note.startswith("REJECT"):
                dates.pop(pid, None)
            elif pd.notna(r.born):
                src = "manual, checked" if str(r.checked).lower() == "yes" else "manual, not yet checked"
                dates[pid] = {"born": int(r.born), "died": r.died, "date_source": src}

    d = pd.DataFrame.from_dict(dates, orient="index").rename_axis("poet_id").reset_index()
    if d.empty:
        d = pd.DataFrame(columns=["poet_id", "born", "died", "date_source"])
    df = df.merge(d.rename(columns={"born": "poet_born", "died": "poet_died"}), on="poet_id", how="left")
    df["era"] = df.poet_born.map(era)
    df.to_csv(INTERIM / "corpus_v3.csv", index=False)

    bench = df[df.in_benchmark]
    review = (bench[bench.poet_born.notna()].groupby(["poet_id", "poet_name", "poet_born", "poet_died",
                                                      "date_source", "era"], dropna=False)
              .size().rename("n_poems").reset_index().sort_values("poet_born"))
    review.to_csv(INTERIM / "poet_dates_review.csv", index=False)

    print(f"poets with a birth year: {len(review)}  "
          f"(wikidata {review.date_source.str.startswith('wikidata').sum()}, "
          f"manual {review.date_source.str.startswith('manual').sum()})")
    if unmatched:
        print(f"manual rows that matched no poet in the corpus: {unmatched}")
    print("\nbenchmark poems by era:")
    t = bench[bench.era != ""].groupby("era").agg(poems=("row_id", "size"), poets=("poet_id", "nunique"))
    print(t.reindex([e for _, _, e in ERA_BINS]).to_string())
    print(f"\nno era (poet unknown or undated): {(bench.era == '').sum():,} poems")
    print("\ndated poets, oldest first (check these):")
    print(review[["poet_name", "poet_born", "poet_died", "n_poems", "date_source"]].to_string(index=False))


if __name__ == "__main__":
    main()
