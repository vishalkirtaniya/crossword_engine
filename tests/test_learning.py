"""Tests for the learning loop and the round harness, with fake models."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from crossword_engine import evaluate, final, harness
from crossword_engine.creator.agent import ROOT, load_strategy
from crossword_engine.learning.reflect import apply_change, next_settings
from crossword_engine.news.ingest import Store
from crossword_engine.schemas import RuleUpdate
from tests.test_creator import FakeCreator
from tests.test_grid import WORDS

# WHY old dates: a day only counts once it is over.
DAYS = [f"2020-01-0{n}" for n in range(1, 9)]


class FakeModel(FakeCreator):
    """The fake creator, plus a reflector and a player that knows nothing."""

    def __init__(self):
        self.calls = 0

    def invoke(self, messages):
        self.calls += 1
        system, user = messages[0].content, messages[1].content
        if system.startswith("You improve"):
            rule = f"Rule {self.calls}"
            return json.dumps(
                {"add": rule, "replace": None, "reason": "Words were missed."}
            )
        if system.startswith("You are a newspaper reader"):
            clue = user.split("OPEN CLUES\n")[1].split(" ")[0]
            return json.dumps({"word": clue, "guess": ""})
        return super().invoke(messages)


class LearningTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "strategy").mkdir()
        shutil.copy(ROOT / "strategy" / "strategy_v0.json", self.root / "strategy")
        self.store = Store(self.root / "data")
        for day in DAYS:
            for topic, words in WORDS.items():
                text = " ".join(f"Today the {w} story broke." for w in words.split())
                for i in range(6):
                    url = f"https://x.in/{day}/{topic}/{i}"
                    title = f"{topic} {i}"
                    self.store.add(day, topic, topic, title, url, text + " ." * 400)

    def test_five_rounds_learn_and_resume(self):
        model = FakeModel()
        self.assertEqual(harness.run(self.root, self.store, model, model), 5)
        last = load_strategy(self.root / "strategy" / "strategy_v5.json")
        # Nothing is ever solved, so both settings must have moved towards easier.
        self.assertEqual((last.hard_clue_share, last.max_headline_answers), (0.0, 8))
        self.assertTrue(last.solve_counts)
        calls = model.calls
        harness.run(self.root, self.store, model, model)
        self.assertEqual(model.calls, calls)  # a rerun repeats nothing

    def test_final_and_comparison_use_only_unseen_days(self):
        model = FakeModel()
        harness.run(self.root, self.store, model, model)
        # WHY patched: the test days are old, so "yesterday" is pinned to one.
        patcher = mock.patch.object(final, "yesterday", return_value=DAYS[-1])
        patcher.start()
        self.addCleanup(patcher.stop)
        self.assertEqual(final.run(self.root, self.store, model, model), 3)
        days = harness.read_json(self.root / "results" / "final_days.json")
        plan = harness.read_json(self.root / "results" / "plan.json")
        self.assertIn(DAYS[-1], days)
        self.assertFalse(set(days) & set(plan["days"]))
        table = evaluate.run(self.root, self.store, model, model)
        self.assertIn("| v0 |", table)
        self.assertIn("| v5 |", table)

    def test_difficulty_follows_the_scores(self):
        strategy = load_strategy(ROOT / "strategy" / "strategy_v0.json")
        names = ("sports_fan", "entertainment_fan", "current_affairs_fan")
        low = next_settings(strategy, dict(zip(names, (2, 2, 2))))
        self.assertEqual(low[:2], (0.25, 5))
        on_target = next_settings(strategy, dict(zip(names, (5, 6, 5))))
        self.assertEqual(on_target[:3], (0.5, 4, strategy.topic_limits))
        mixed = next_settings(strategy, dict(zip(names, (7, 5, 4))))
        self.assertEqual(mixed[:2], (0.5, 4))
        self.assertEqual((mixed[2]["sports"], mixed[2]["current_affairs"]), (2, 4))

    def test_starting_rules_cannot_be_replaced(self):
        rules = ["a", "b", "c"]
        change = RuleUpdate(add="Prefer surnames", replace=1, reason="")
        self.assertIsNone(apply_change(rules, change, ["RBI"]))
        change = RuleUpdate(add="Prefer surnames", replace=3, reason="")
        self.assertEqual(
            apply_change(rules, change, ["RBI"]), ["a", "b", "Prefer surnames"]
        )
        change = RuleUpdate(add="", replace=None, reason="")
        self.assertEqual(apply_change(rules, change, ["RBI"]), rules)


if __name__ == "__main__":
    unittest.main()
