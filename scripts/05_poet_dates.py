"""Phase 0, step 3b: birth and death years for poets, from Wikidata.

The era task needs to know when each poet lived. Wikidata is free and has
most well-known Nepali poets. This looks up every poet with at least
MIN_POEMS poems, tries each spelling of their name, and keeps a match only
if Wikidata says it is a human who is Nepali, writes in Nepali, or is a
poet or writer.

Polite and resumable: under 1 request a second, waits when Wikidata says slow down, every answer cached in
data/raw/wikidata_cache/.

Run from the project folder:
  python scripts/05_poet_dates.py --test   # 10 well-known poets, prints matches
  python scripts/05_poet_dates.py          # all poets with MIN_POEMS+ poems
Output: data/interim/poet_dates.csv  (poet_id, poet_name, qid, label, born, died, match)
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import importlib.util
from difflib import SequenceMatcher

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
INTERIM = ROOT / "data" / "interim"
CACHE = ROOT / "data" / "raw" / "wikidata_cache"
API = "https://www.wikidata.org/w/api.php"
# Wikimedia asks bots for a contact in the User-Agent. Optional: export WIKIDATA_CONTACT=<your GitHub profile URL>
HEADERS = {"User-Agent": "NepaliKavyaBench/0.1 (academic research; "
                         + os.environ.get("WIKIDATA_CONTACT", "no contact given") + ")"}
DELAY_SECONDS = 1.5
MIN_POEMS = 5
MIN_NAME_SIMILARITY = 0.8   # a Wikidata label must spell the poet's name this closely

_spec = importlib.util.spec_from_file_location("poet_names", ROOT / "scripts" / "03_poet_names.py")
_names = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_names)


def name_similarity(entity: dict, spellings: list[str]) -> float:
    """Best match between any label of the entity and any spelling of the poet."""
    labels = [v["value"] for v in entity.get("labels", {}).values()]
    best = 0.0
    for a in labels:
        ka = _names.latin_key(a)
        for b in spellings:
            kb = _names.latin_key(b)
            if ka and kb:
                best = max(best, SequenceMatcher(None, ka, kb).ratio())
    return best

HUMAN = "Q5"
NEPAL, INDIA, BHUTAN = "Q837", "Q668", "Q917"
NEPALI_LANGUAGE = "Q33823"
WRITER_JOBS = {"Q49757", "Q36180", "Q482980", "Q4853732", "Q822146", "Q1930187",
               "Q18844224", "Q6625963"}  # poet, writer, author, ..., lyricist, journalist


class LookupFailed(Exception):
    """Wikidata did not answer after several tries. Not the same as 'no result'."""


def api(params: dict) -> dict:
    params = {**params, "format": "json"}
    key = hashlib.md5(json.dumps(params, sort_keys=True).encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    for attempt in range(6):
        try:
            r = requests.get(API, params=params, headers=HEADERS, timeout=30)
        except requests.RequestException as e:
            print(f"  network error: {e}")
            time.sleep(10 * (attempt + 1))
            continue
        if r.status_code == 200:
            time.sleep(DELAY_SECONDS)
            data = r.json()
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data
        # 429 = too many requests: wait as long as Wikidata asks, or longer each time
        wait = int(r.headers.get("Retry-After", 0) or 0) or 15 * (attempt + 1)
        print(f"  HTTP {r.status_code}, waiting {wait}s")
        time.sleep(wait)
    raise LookupFailed(params.get("search") or params.get("ids"))


def search(name: str) -> list[str]:
    lang = "ne" if any("ऀ" <= c <= "ॿ" for c in name) else "en"
    data = api({"action": "wbsearchentities", "search": name, "language": lang,
                "uselang": lang, "type": "item", "limit": 7})
    return [hit["id"] for hit in data.get("search", [])]


def claim_ids(entity: dict, prop: str) -> set[str]:
    out = set()
    for c in entity.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and "id" in v:
            out.add(v["id"])
    return out


def year(entity: dict, prop: str) -> int | None:
    for c in entity.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and "time" in v:
            try:
                return int(v["time"][1:5]) * (-1 if v["time"].startswith("-") else 1)
            except ValueError:
                pass
    return None


def label(entity: dict) -> str:
    labels = entity.get("labels", {})
    for lang in ("ne", "en"):
        if lang in labels:
            return labels[lang]["value"]
    return next(iter(labels.values()), {}).get("value", "")


def score(entity: dict) -> tuple[int, str]:
    """0 = reject. Higher = more likely a Nepali poet."""
    if HUMAN not in claim_ids(entity, "P31"):
        return 0, ""
    points, why = 0, []
    if claim_ids(entity, "P27") & {NEPAL, INDIA, BHUTAN}:
        points += 1; why.append("country")
    if NEPALI_LANGUAGE in claim_ids(entity, "P1412") | claim_ids(entity, "P6886"):
        points += 2; why.append("writes Nepali")
    if claim_ids(entity, "P106") & WRITER_JOBS:
        points += 2; why.append("poet/writer")
    if "ne" in entity.get("labels", {}):
        points += 1; why.append("Nepali label")
    return points, ", ".join(why)


def best_match(spellings: list[str]) -> dict:
    qids = []
    for s in spellings:
        for q in search(s):
            if q not in qids:
                qids.append(q)
    if not qids:
        return {"match": "no result"}
    ents = api({"action": "wbgetentities", "ids": "|".join(qids[:50]),
                "props": "claims|labels"}).get("entities", {})
    scored = []
    for q, e in ents.items():
        pts, why = score(e)
        # Search also returns other people whose page mentions the name: reject them.
        if name_similarity(e, spellings) < MIN_NAME_SIMILARITY:
            continue
        if pts >= 3:
            scored.append((pts, q, e, why))
    if not scored:
        return {"match": "no Nepali poet among results"}
    scored.sort(key=lambda x: -x[0])
    pts, q, e, why = scored[0]
    tie = [s for s in scored[1:] if s[0] == pts and year(s[2], "P569") != year(e, "P569")]
    return {"qid": q, "label": label(e), "born": year(e, "P569"), "died": year(e, "P570"),
            "match": ("AMBIGUOUS: " if tie else "") + why}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()

    corpus = INTERIM / "corpus_v2.csv"
    if not corpus.exists():
        sys.exit("Run scripts/04_flag_language.py first.")
    df = pd.read_csv(corpus, low_memory=False)
    df = df[df.in_benchmark & df.poet_id.notna() & (df.poet_id != "")]
    counts = df.groupby(["poet_id", "poet_name"]).size().rename("n_poems").reset_index()
    counts = counts[counts.n_poems >= MIN_POEMS].sort_values("n_poems", ascending=False)
    spellings = df.groupby("poet_id").author.apply(lambda s: list(dict.fromkeys(s.astype(str))))

    if args.test:
        counts = counts.head(10)
    CACHE.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, r in enumerate(counts.itertuples(), 1):
        names = list(dict.fromkeys([r.poet_name] + spellings.get(r.poet_id, [])))[:4]
        try:
            m = best_match(names)
        except LookupFailed:
            m = {"match": "lookup failed (rerun later)"}
        rows.append({"poet_id": r.poet_id, "poet_name": r.poet_name, "n_poems": r.n_poems, **m})
        if args.test or i % 25 == 0:
            print(f"{i:>4}/{len(counts)}  {r.poet_name:<28} -> {m.get('label', '-')} "
                  f"{m.get('born', '')}-{m.get('died', '') or ''}  ({m['match']})")

    out = pd.DataFrame(rows)
    if not args.test:
        out.to_csv(INTERIM / "poet_dates.csv", index=False)
        print(f"\nwrote {INTERIM / 'poet_dates.csv'}")
    found = out.born.notna() if "born" in out else pd.Series(False, index=out.index)
    print(f"\npoets looked up: {len(out)}, with a birth year: {int(found.sum())}, "
          f"covering {int(out.n_poems[found].sum()):,} of {int(out.n_poems.sum()):,} poems")
    print("match types:", out["match"].str.replace(r":.*", "", regex=True).value_counts().head(8).to_dict())


if __name__ == "__main__":
    main()
