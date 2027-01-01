"""Fetch news for past days.   Usage: uv run python -m crossword_engine.news.backfill 2026-12-23 [more dates]

WHY the publisher's sitemap: feeds only hold recent stories, and we need 8
different days. The Hindu publishes one list of article links for each day, so
no third-party search service (or its rate limit) is involved.
"""

import hashlib
import re
import sys
from urllib.parse import urlsplit

from crossword_engine.logging_utils import log_call, setup_logging
from crossword_engine.news import feeds as config
from crossword_engine.news.ingest import (
    Fetcher,
    Store,
    clean_url,
    extract,
    is_usable,
    require_trafilatura,
)

INDEX = "https://www.thehindu.com/sitemap/archive.xml"
PER_SECTION = 15  # WHY a cap: more than the pool needs, without hundreds of downloads.


def locations(xml: bytes) -> list[str]:
    text = xml.decode("utf-8", "replace")
    found = re.findall(
        r"<loc>\s*(?:<!\[CDATA\[)?\s*(.*?)\s*(?:\]\]>)?\s*</loc>", text, re.DOTALL
    )
    return [url.replace("&amp;", "&") for url in found]


def day_urls(date: str, index: list[str], get) -> list[str]:
    """Every article link listed for one day."""
    # WHY match by name: files look like .../all/20261231_1.xml, and a busy day may have more.
    marker = f"/{date.replace('-', '')}_"
    urls = [url for part in index if marker in part for url in locations(get(part))]
    # WHY sort by hash: a repeatable, mixed sample instead of one time of day.
    return sorted(
        dict.fromkeys(clean_url(u) for u in urls),
        key=lambda u: hashlib.sha1(u.encode()).hexdigest(),
    )


def section_of(url):
    # WHY use the URL path: it matches the feed sections, so topics mean the same
    # thing whether a day was ingested or backfilled.
    path = urlsplit(url).path
    for topic, section, feed_url in config.FEEDS:
        if path.startswith(urlsplit(feed_url).path.replace("feeder/default.rss", "")):
            return topic, section
    return None


@log_call
def backfill(date, store, get, index, extractor=extract):
    # WHY count what is already saved: a rerun then stops at the cap instead of adding more.
    counts = {}
    for article in store.load(date):
        label = (article["topic"], article["section"])
        counts[label] = counts.get(label, 0) + 1

    added = 0
    for url in day_urls(date, index, get):
        label = section_of(url)
        if not label or counts.get(label, 0) >= PER_SECTION or store.has(date, url):
            continue
        try:
            page = extractor(get(url))
        except Exception as error:
            print(f"skipped {url}: {error}", file=sys.stderr)
            continue
        # WHY check the page's date: the assignment requires the story to be from news_date.
        if (
            page["date"] != date
            or not page["title"]
            or not is_usable(page["title"], url)
        ):
            continue
        if store.add(date, label[0], label[1], page["title"], url, page["text"]):
            counts[label] = counts.get(label, 0) + 1
            added += 1
            if added % 10 == 0:
                print(f"  {date}: {added} added so far", flush=True)
    return added


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    require_trafilatura()
    setup_logging()
    fetcher, store = Fetcher(), Store()
    index = locations(fetcher.get(INDEX))
    for day in sys.argv[1:]:
        added = backfill(day, store, fetcher.get, index)
        topics = [a["topic"] for a in store.load(day)]
        print(
            day,
            "added",
            added,
            {t: topics.count(t) for t in sorted(set(topics))},
            flush=True,
        )


if __name__ == "__main__":
    main()
