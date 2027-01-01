"""Save today's news to disk.   Usage: uv run python -m crossword.news.ingest

WHY ingest is separate from the agents: RSS feeds drop old stories. Saving a
snapshot means every later run reads the same news, even weeks afterwards.
Run it several times a day; each run only adds what is new.
"""

import hashlib
import importlib.util
import json
import logging
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import date as Date, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

from crossword import config
from crossword.logs import log_call, setup

# WHY 3: enough for late updates and weekend lag, too few to let old features in.
MAX_DAYS_BACK = 3
DATA_DIR = Path(__file__).resolve().parents[2] / "data"


class Fetcher:
    """Downloads pages politely.

    WHY a class: the delay and the robots.txt cache must be shared by all requests.
    """

    def __init__(self):
        self._last = 0.0
        self._robots = {}

    def _download(self, url):
        time.sleep(max(0.0, config.REQUEST_DELAY_SECONDS - (time.time() - self._last)))
        self._last = time.time()
        request = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
        # WHY a timeout: without one, a single stuck page freezes the whole run.
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.read()

    def _allowed(self, url):
        # WHY check robots.txt: it is how a site says what automated tools may fetch.
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        if root not in self._robots:
            rules = urllib.robotparser.RobotFileParser()
            try:
                text = self._download(root + "/robots.txt").decode("utf-8", "replace")
                rules.parse(text.splitlines())
            except urllib.error.HTTPError as error:
                # A missing file means no rules; a server error means we cannot tell.
                rules.parse(
                    [] if 400 <= error.code < 500 else ["User-agent: *", "Disallow: /"]
                )
            self._robots[root] = rules
        return self._robots[root].can_fetch(config.USER_AGENT, url)

    @log_call(logging.DEBUG)
    def get(self, url):
        if not self._allowed(url):
            raise PermissionError(f"robots.txt disallows {url}")
        return self._download(url)


@log_call(logging.DEBUG)
def extract(html):
    """Return the readable article from a web page.

    WHY trafilatura: it strips menus, ads and "related stories", which would
    otherwise leak words from other articles into this one.
    WHY imported here: the tests can then run without installing it.
    """
    # WHY: trafilatura probes for SOCKS proxy support we don't use, and the
    # warning looks like a failure. Only this one message is hidden.
    import warnings

    warnings.filterwarnings("ignore", message="SOCKS support in urllib3")
    import trafilatura

    text = trafilatura.extract(html, include_comments=False, include_tables=False)
    meta = trafilatura.extract_metadata(html)
    return {
        "text": text or "",
        "title": (meta.title if meta else "") or "",
        "date": (meta.date if meta else "") or "",
    }


def clean_url(url):
    # WHY drop the query string: tracking tags make one story look like several.
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def is_usable(title, url):
    return not (
        any(part in url.lower() for part in config.SKIP_URL_PARTS)
        or any(part in title.lower() for part in config.SKIP_TITLE_PARTS)
    )


def parse_feed(xml_bytes):
    """Yield (title, url, published) for each item in an RSS feed.

    WHY the standard library: RSS is simple XML, so one dependency fewer.
    """
    for item in ET.fromstring(xml_bytes).iter("item"):
        title = (item.findtext("title") or "").strip()
        url = (item.findtext("link") or "").strip()
        try:
            published = parsedate_to_datetime((item.findtext("pubDate") or "").strip())
        except (TypeError, ValueError):
            continue  # WHY skip: a story we cannot date cannot prove it is that day's news.
        if title and url and published.tzinfo:
            yield title, clean_url(url), published


class Store:
    """One JSON file per news day."""

    def __init__(self, data_dir=DATA_DIR):
        self.news = Path(data_dir) / "news"  # full text: stays on your machine
        self.index = Path(data_dir) / "index"  # titles and links: safe to commit

    def load(self, date):
        path = self.news / f"{date}.json"
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))["articles"]

    def has(self, date, url, title=""):
        # WHY compare titles too: the same story is often filed under two sections.
        return any(
            a["url"] == url or (title and a["title"].lower() == title.lower())
            for a in self.load(date)
        )

    @log_call(logging.DEBUG)
    def add(self, date, topic, section, title, url, text):
        if len(text) < config.MIN_TEXT_CHARS or self.has(date, url, title):
            return False
        articles = self.load(date)
        articles.append(
            {
                # WHY an id made from the URL: it stays the same across runs and machines.
                "id": hashlib.sha1(url.encode()).hexdigest()[:12],
                "topic": topic,
                "section": section,
                "title": title,
                "url": url,
                "published_date": date,  # same field name as the puzzle format
                "text": text,
            }
        )
        self._write(
            self.news / f"{date}.json", {"news_date": date, "articles": articles}
        )
        # WHY two files: publishing full articles in a public repo would be
        # republishing them, so only the index goes to git.
        listing = [
            {k: a[k] for k in ("id", "topic", "section", "title", "url")}
            for a in articles
        ]
        self._write(
            self.index / f"{date}.json", {"news_date": date, "articles": listing}
        )
        return True

    @staticmethod
    def _write(path, payload):
        # WHY write then rename: stopping the script mid-write cannot corrupt the day.
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        temp.replace(path)


def require_trafilatura():
    # WHY check first: otherwise every article is downloaded and then skipped.
    if importlib.util.find_spec("trafilatura") is None:
        sys.exit("trafilatura is missing. Start the command with: uv run python -m ...")


@log_call()
def ingest(store, get, extractor=extract):
    """Read every feed and save new articles. Returns (added, feeds_read).

    WHY get and extractor are passed in: tests can replace the internet with fakes.
    """
    added = feeds_read = 0
    for topic, section, feed_url in config.FEEDS:
        try:
            items = list(parse_feed(get(feed_url)))
        except (
            Exception
        ) as error:  # WHY so broad: one broken feed must not stop the others.
            print(f"feed failed [{section}]: {error}", file=sys.stderr)
            continue
        feeds_read += 1
        print(f"{section}: {len(items)} listed", flush=True)
        for number, (title, url, published) in enumerate(items, 1):
            # WHY print progress: a silent run looks frozen and invites Ctrl+C.
            if number % 10 == 0:
                print(
                    f"  {section} {number}/{len(items)}, added {added} so far",
                    flush=True,
                )
            listed = published.astimezone(config.IST).date()
            # WHY look back a few days: a story updated after midnight is listed
            # under today, but we save it under the day it was published.
            recent = [
                (listed - timedelta(days=n)).isoformat()
                for n in range(MAX_DAYS_BACK + 1)
            ]
            # WHY check before downloading: repeat runs stay fast and light on the site.
            if not is_usable(title, url) or any(
                store.has(day, url, title) for day in recent
            ):
                continue
            try:
                page = extractor(get(url))
            except Exception as error:
                print(f"skipped {url}: {error}", file=sys.stderr)
                continue
            # WHY trust the page's date: it is when the story was published.
            # Anything older than the window is an old article listed again.
            news_date = page["date"] or listed.isoformat()
            if news_date not in recent:
                continue
            added += store.add(news_date, topic, section, title, url, page["text"])
    return added, feeds_read


@log_call()
def load_pool(store, date, per_topic=config.POOL_PER_TOPIC):
    """The day's articles that both agents will see.

    WHY a fixed selection rather than random: the same saved day gives the same
    pool, so two creator versions can be compared fairly.
    Note: only use a day after you have stopped ingesting it.
    """
    pool = []
    articles = store.load(date)
    for topic in sorted({feed[0] for feed in config.FEEDS}):
        queues = {}
        # WHY sort by id: it is a hash, so this is unbiased by time but repeatable.
        for article in sorted(articles, key=lambda a: a["id"]):
            if article["topic"] == topic:
                queues.setdefault(article["section"], []).append(article)
        picked = []
        # WHY take turns between sections: otherwise national news could crowd out
        # business and technology.
        while len(picked) < per_topic and any(queues.values()):
            for section in sorted(queues):
                if queues[section] and len(picked) < per_topic:
                    picked.append(queues[section].pop(0))
        if len(picked) < config.MIN_PER_TOPIC:
            raise ValueError(f"{date}: only {len(picked)} {topic} articles")
        pool += picked
    return pool


def main():
    setup()
    require_trafilatura()
    store = Store()
    added, feeds_read = ingest(store, Fetcher().get)
    print(f"added {added} articles from {feeds_read}/{len(config.FEEDS)} feeds")
    for path in sorted(store.news.glob("*.json")):
        counts = {}
        for article in store.load(path.stem):
            counts[article["topic"]] = counts.get(article["topic"], 0) + 1
        print(path.stem, counts)
    # WHY fail loudly: a scheduled job should not look successful when nothing was read.
    return 0 if feeds_read else 1


if __name__ == "__main__":
    sys.exit(main())
