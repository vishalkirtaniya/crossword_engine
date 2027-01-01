"""Tests for the creator, with a fake model."""

import json
import re
import unittest
from pathlib import Path

from crossword_engine.creator import agent, candidates, checks
from tests.test_grid import WORDS

POOL = [
    {
        "topic": t,
        "title": f"News about {w.split()[0]}",
        "url": "https://x.in/a",
        "published_date": "2026-12-30",
        "text": " ".join(f"Today the {word} story broke." for word in w.split()),
    }
    for t, w in WORDS.items()
]


class FakeCreator:
    """Suggests every word in the article, plus two that must be rejected."""

    def invoke(self, messages):
        system, user = messages[0].content, messages[1].content
        if system.startswith("You check"):
            ids = re.findall(r"^id (\d+)", user, re.MULTILINE)
            return json.dumps(
                {"verdicts": [{"id": int(i), "supported": True} for i in ids]}
            )
        words = re.findall(r"Today the (\w+) story broke", user)
        items = [
            {
                "article": 1,
                "answer": w,
                "evidence": f"Today the {w} story broke.",
                "easy_clue": "An easy one",
                "hard_clue": "A hard one",
            }
            for w in words
        ]
        items.append({**items[0], "answer": "UNICORN"})  # not in the article
        items.append({**items[1], "easy_clue": f"It is {words[1]}"})  # leaks the answer
        return json.dumps({"candidates": items})


class CreatorTests(unittest.TestCase):
    strategy = agent.load_strategy(Path(agent.ROOT) / "strategy" / "strategy_v0.json")

    def test_bad_candidates_are_dropped(self):
        found = candidates.propose(POOL, self.strategy, FakeCreator())
        self.assertEqual(len(found), 18)
        self.assertNotIn("UNICORN", [c["answer"] for c in found])

    def test_puzzle_passes_checker_and_keeps_headline_limit(self):
        puzzle, features = agent.build_puzzle(
            "test", "2026-12-30", POOL, self.strategy, FakeCreator()
        )
        self.assertEqual(checks.format_errors(puzzle), [])
        self.assertLessEqual(sum(f["in_headline"] for f in features.values()), 4)
        self.assertEqual(
            set(puzzle["words"][0]["source"]), {"title", "url", "published_date"}
        )

    def test_hard_share_is_exact(self):
        for share, expected in ((0.0, 0), (0.5, 4), (1.0, 8)):
            words = [
                {"answer": a, "easy_clue": "e", "hard_clue": "h"} for a in "ABCDEFGH"
            ]
            agent.assign_clues(words, share)
            self.assertEqual(sum(w["clue_level"] == "hard" for w in words), expected)

    def test_roundups_are_not_used(self):
        pool = [{**a, "title": "India in sport in 2026"} for a in POOL]
        self.assertEqual(candidates.propose(pool, self.strategy, FakeCreator()), [])


if __name__ == "__main__":
    unittest.main()
