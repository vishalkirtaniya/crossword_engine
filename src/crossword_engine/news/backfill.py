"""Fetch news for a past day.   Usage: uv run python -m crossword_engine.news.backfill 2026-12-28 [more dates]

WHY this exists: feeds only hold recent stories, and we need 8 different days.
WHY it is only the backup: GDELT often rate-limits and only returns what it has
indexed, so a day saved by ingest.py is better.
"""

import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from crossword_engine.news import feeds as config
from crossword_engine.logging_utils import log_call, setup_logging
from crossword_engine.news.ingest import (
    Fetcher,
    Store,
    clean_url,
    extract,
    is_usable,
    require_trafilatura,
)

API = "https://api.gdeltproject.org/api/v2/doc/doc"
PER_SECTION = 15  # WHY a cap: more than the pool needs, without hundreds of downloads.


@log_call
def search(start, end):
    """Ask GDELT which pages of our publisher it saw between two times."""
    query = urlencode(
        {
            "query": f"domain:{config.SITE}",
            "mode": "artlist",
            "format": "json",
            "maxrecords": 75,
            "startdatetime": start.strftime("%Y%m%d%H%M%S"),
            "enddatetime": end.strftime("%Y%m%d%H%M%S"),
        }
    )
    for wait in (6, 12, 24):
        # WHY wait before each call: GDELT allows roughly one request every 5 seconds.
        time.sleep(wait)
        try:
            request = urllib.request.Request(
                f"{API}?{query}", headers={"User-Agent": config.USER_AGENT}
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                return [
                    a["url"] for a in json.loads(response.read()).get("articles", [])
                ]
        except (urllib.error.URLError, ValueError, TimeoutError) as error:
            print(f"search retry: {error}", file=sys.stderr)
    return []


def section_of(url):
    # WHY use the URL path: it matches the feed sections, so topics mean the same
    # thing whether a day was ingested or backfilled.
    path = urlsplit(url).path
    for topic, section, feed_url in config.FEEDS:
        if path.startswith(urlsplit(feed_url).path.replace("feeder/default.rss", "")):
            return topic, section
    return None


@log_call
def backfill(date, store, get, searcher=search, extractor=extract):
    start = (
        datetime.fromisoformat(date).replace(tzinfo=config.IST).astimezone(timezone.utc)
    )
    urls = []
    # WHY 6-hour windows: one request returns at most 75 links.
    # WHY five of them: GDELT can notice a story hours after it was published.
    for i in range(5):
        urls += searcher(
            start + timedelta(hours=6 * i), start + timedelta(hours=6 * (i + 1))
        )

    counts, added = {}, 0
    for url in dict.fromkeys(
        clean_url(u) for u in urls
    ):  # removes repeats, keeps order
        label = section_of(url)
        if not label or counts.get(label, 0) >= PER_SECTION or store.has(date, url):
            continue
        try:
            page = extractor(get(url))
        except Exception as error:
            print(f"skipped {url}: {error}", file=sys.stderr)
            continue
        # WHY trust the page's date, not GDELT's: GDELT records when it saw the page,
        # and the assignment requires the story to be from news_date.
        if (
            page["date"] != date
            or not page["title"]
            or not is_usable(page["title"], url)
        ):
            continue
        if store.add(date, label[0], label[1], page["title"], url, page["text"]):
            counts[label] = counts.get(label, 0) + 1
            added += 1
    return added


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    require_trafilatura()
    setup_logging()
    fetcher, store = Fetcher(), Store()
    for day in sys.argv[1:]:
        print(day, "added", backfill(day, store, fetcher.get))
