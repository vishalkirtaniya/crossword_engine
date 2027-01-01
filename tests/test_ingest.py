"""Offline tests.   Usage: uv run python -m unittest discover tests

WHY fake the internet: tests should fail only when our logic is wrong, not when a
news site is slow or has changed today's stories.
"""

import tempfile
import unittest
from unittest import mock

from crossword_engine.news import feeds as config
from crossword_engine.news import backfill, ingest


def rss(items):
    body = "".join(
        f"<item><title>{t}</title><link>{u}</link><pubDate>{d}</pubDate></item>"
        for t, u, d in items
    )
    return f"<rss><channel>{body}</channel></rss>".encode()


def page(_, date="2026-12-30", text="x" * 700):
    return {"text": text, "title": "A story", "date": date}


class IngestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = ingest.Store(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_feed(self, items, extractor=page):
        with mock.patch.object(config, "FEEDS", config.FEEDS[:1]):
            return ingest.ingest(
                self.store,
                lambda url: rss(items) if "feeder" in url else url,
                extractor,
            )

    def test_late_utc_story_belongs_to_next_indian_day(self):
        self.run_feed(
            [("Final over", "https://x.in/a", "Wed, 30 Dec 2026 20:00:00 +0000")],
            lambda url: page(url, date="2026-12-31"),
        )
        self.assertEqual(len(self.store.load("2026-12-31")), 1)

    def test_old_article_listed_again_is_skipped(self):
        # WHY: the feed says today, but the page says it was published earlier.
        items = [
            ("Old interview", "https://x.in/old", "Wed, 30 Dec 2026 10:00:00 +0530")
        ]
        self.assertEqual(
            self.run_feed(items, lambda url: page(url, date="2026-05-01"))[0], 0
        )

    def test_late_update_is_saved_under_publication_day(self):
        items = [("Late story", "https://x.in/late", "Wed, 30 Dec 2026 00:30:00 +0530")]
        earlier = lambda url: page(url, date="2026-12-29")
        self.assertEqual(self.run_feed(items, earlier)[0], 1)
        self.assertEqual(len(self.store.load("2026-12-29")), 1)
        self.assertEqual(self.run_feed(items, earlier)[0], 0)

    def test_second_run_adds_nothing(self):
        items = [
            ("Final over", "https://x.in/a?utm=1", "Wed, 30 Dec 2026 10:00:00 +0530")
        ]
        self.assertEqual(self.run_feed(items)[0], 1)
        self.assertEqual(self.run_feed(items)[0], 0)

    def test_bad_pages_are_skipped_without_crashing(self):
        date = "Wed, 30 Dec 2026 10:00:00 +0530"

        def extractor(url):
            if "broken" in url:
                raise OSError("timeout")
            return page(url, text="short")

        items = [
            ("Broken", "https://x.in/broken", date),
            ("Stub", "https://x.in/stub", date),
            ("Live updates: match", "https://x.in/live", date),
            ("No date", "https://x.in/n", ""),
        ]
        self.assertEqual(self.run_feed(items, extractor)[0], 0)

    def test_pool_is_balanced_and_repeatable(self):
        for topic, section, _ in config.FEEDS:
            for i in range(15):
                self.store.add(
                    "2026-12-30",
                    topic,
                    section,
                    f"{section} {i}",
                    f"https://x.in/{section}/{i}",
                    "x" * 700,
                )
        pool = ingest.load_pool(self.store, "2026-12-30")
        self.assertEqual(len(pool), 36)
        self.assertEqual(pool, ingest.load_pool(self.store, "2026-12-30"))
        self.assertEqual({a["section"] for a in pool}, {f[1] for f in config.FEEDS})

    def test_thin_day_is_rejected(self):
        with self.assertRaises(ValueError):
            ingest.load_pool(self.store, "2026-12-30")

    def test_backfill_keeps_only_the_requested_day(self):
        base = "https://www.thehindu.com"
        index = [
            f"{base}/sitemap/archive/all/20261230_1.xml",
            f"{base}/sitemap/x/20261229_1.xml",
        ]
        links = [f"{base}/sport/new", f"{base}/sport/old", f"{base}/opinion/x"]
        xml = "".join(f"<url><loc>{u}</loc></url>" for u in links).encode()
        fetched = []

        def get(url):
            fetched.append(url)
            return xml if url.endswith(".xml") else url

        def extractor(url):
            return page(url, date="2026-12-29" if "old" in url else "2026-12-30")

        added = backfill.backfill("2026-12-30", self.store, get, index, extractor)
        self.assertEqual(added, 1)
        self.assertNotIn(index[1], fetched)


if __name__ == "__main__":
    unittest.main()
