"""Phase 0, step 2a: get the author name for every Setopati item.

The first scrape saved "Unknown Author" for all 3,000 Setopati rows. The pages
do show the author, so this re-downloads each page once and reads the name.

Polite by design: one request every 1.5 seconds, pages cached in
data/raw/setopati_html/ so a stopped run resumes where it left off.
3,000 pages take about 75 minutes.

Run from the project folder:
  python scripts/02_scrape_setopati_authors.py --test     # 5 pages, prints what it finds
  python scripts/02_scrape_setopati_authors.py            # all pages
Output: data/interim/setopati_authors.csv  (url, author, status)
"""

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "raw" / "setopati_html"
CORPUS = ROOT / "data" / "interim" / "corpus_v0.csv"
OUT = ROOT / "data" / "interim" / "setopati_authors.csv"
DELAY_SECONDS = 1.5
REMOVED_BELOW_ID = 299491   # Setopati returns 404 for literature pages at or below this ID
HEADERS = {"User-Agent": "Mozilla/5.0 (research corpus; one request per 1.5 s)"}


def fetch(url: str) -> str | None:
    path = CACHE / (hashlib.md5(url.encode()).hexdigest() + ".html")
    if path.exists():
        return path.read_text(encoding="utf-8")
    try:
        r = requests.get(url, headers=HEADERS, timeout=30)
    except requests.RequestException as e:
        print(f"  network error: {e}")
        return None
    time.sleep(DELAY_SECONDS)
    if r.status_code != 200:
        print(f"  HTTP {r.status_code} for {url}")
        return None
    r.encoding = "utf-8"
    path.write_text(r.text, encoding="utf-8")
    return r.text


def clean_name(name: str) -> str:
    name = re.sub(r"\s*::.*$", "", name)          # "पूजा ढुंगाना :: Setopati"
    name = re.sub(r"\s+", " ", name).strip(" -|,")
    return "" if name.lower() in {"setopati", "सेतोपाटी", "admin", ""} else name


def find_author(html: str) -> tuple[str, str]:
    """Return (author, where it was found). Tries several places in order."""
    soup = BeautifulSoup(html, "html.parser")
    for attrs in ({"name": "author"}, {"property": "article:author"},
                  {"name": "twitter:creator"}):
        tag = soup.find("meta", attrs=attrs)
        if tag and tag.get("content"):
            name = clean_name(tag["content"])
            if name:
                return name, f"meta {list(attrs.values())[0]}"
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
        except ValueError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            author = item.get("author") if isinstance(item, dict) else None
            if isinstance(author, list) and author:
                author = author[0]
            if isinstance(author, dict):
                author = author.get("name")
            if isinstance(author, str) and clean_name(author):
                return clean_name(author), "json-ld"
    tag = soup.select_one("[class*=author] a, [class*=author]")
    if tag and clean_name(tag.get_text(" ")):
        return clean_name(tag.get_text(" ")), "author element"
    return "", "not found"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="fetch 5 pages and print results")
    args = ap.parse_args()

    if not CORPUS.exists():
        sys.exit("Run scripts/01_build_corpus.py first.")
    urls = (pd.read_csv(CORPUS, usecols=["source", "url"])
              .query("source == 'Setopati'").url.drop_duplicates().tolist())
    if args.test:
        urls = urls[:5]
    CACHE.mkdir(parents=True, exist_ok=True)

    # Setopati removed its older literature pages (about ID 299,491 and below,
    # before Baisakh 2080). Those are skipped instead of requested.
    def page_id(u: str) -> int:
        m = re.search(r"/(\d+)/?$", u)
        return int(m.group(1)) if m else 0

    rows = []
    for i, url in enumerate(urls, 1):
        if page_id(url) <= REMOVED_BELOW_ID:
            rows.append({"url": url, "author": "", "status": "page removed by site"})
            continue
        html = fetch(url)
        if html is None:
            rows.append({"url": url, "author": "", "status": "fetch failed"})
            continue
        author, where = find_author(html)
        rows.append({"url": url, "author": author, "status": where})
        if args.test or i % 100 == 0:
            print(f"{i:>5}/{len(urls)}  {author or '-':<30} ({where})")

    df = pd.DataFrame(rows)
    if not args.test:
        df.to_csv(OUT, index=False)
        print(f"\nwrote {OUT}")
    print("\nstatus counts:", df.status.value_counts().to_dict())
    print("distinct authors:", df.author[df.author != ""].nunique())
    print("top authors:", df.author[df.author != ""].value_counts().head(10).to_dict())


if __name__ == "__main__":
    main()
