"""Tests for the grid builder.   Usage: uv run python -m unittest discover tests"""

import unittest

from crossword_engine.creator import checks, grid

WORDS = {
    "sports": "WICKET MEDAL CRICKET STADIUM CAPTAIN TENNIS",
    "entertainment": "TRAILER ALBUM ACTOR SINGER CINEMA CONCERT",
    "current_affairs": "BUDGET MERGER TARIFF DROUGHT MARKET COURT",
}


def candidates():
    # WHY full clue and source fields: the official checker reads them.
    return [
        {
            "answer": a,
            "topic": t,
            "clue": "A clue",
            "source": {
                "title": "t",
                "url": "https://x.in",
                "published_date": "2026-12-30",
            },
        }
        for t, words in WORDS.items()
        for a in words.split()
    ]


class GridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = grid.build(candidates())

    def test_passes_official_checker(self):
        puzzle = {"puzzle_id": "test", "news_date": "2026-12-30", **self.built}
        self.assertEqual(checks.format_errors(puzzle), [])

    def test_every_topic_has_two_or_three_words(self):
        topics = [w["topic"] for w in self.built["words"]]
        for topic in WORDS:
            self.assertIn(topics.count(topic), (2, 3))

    def test_same_words_give_same_puzzle(self):
        self.assertEqual(grid.build(candidates()), self.built)

    def test_words_may_not_touch(self):
        base = grid.put({}, "ACTOR", 0, 0, "across")
        self.assertIsNone(grid.can_place(base, "SINGER", 1, 0, "across"))

    def test_impossible_list_returns_none(self):
        self.assertIsNone(grid.build(candidates()[:5]))

    def test_leak_and_grounding(self):
        self.assertTrue(checks.clue_leaks("Radio pal bumped up", "ALBUM"))
        self.assertFalse(checks.grounded("ART", "The match started late."))


if __name__ == "__main__":
    unittest.main()
