"""Five rounds with fake models."""

import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from crossword_engine import harness
from crossword_engine.creator.agent import ROOT
from crossword_engine.news.ingest import Store
from tests.test_creator import POOL, FakeCreator


class Creator(FakeCreator):
    def invoke(self, messages):
        if messages[0].content.startswith("You improve"):
            return json.dumps(
                {
                    "hard_clue_share": 0,
                    "max_headline_answers": 8,
                    "clue_rules": [],
                    "reason": "r",
                }
            )
        return super().invoke(messages)


class Blank:
    calls = 0

    def invoke(self, messages):
        Blank.calls += 1
        word = re.search(r"^(\d+[AD]) \(", messages[1].content, re.MULTILINE).group(1)
        return f'{{"word": "{word}", "guess": ""}}'


class HarnessTests(unittest.TestCase):
    def test_five_rounds_then_resume_without_new_calls(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "strategy").mkdir()
            shutil.copy(ROOT / "strategy" / "strategy_v0.json", root / "strategy")
            store = Store(root / "data")
            store.news.mkdir(parents=True)
            for day in range(1, 7):
                date = f"2026-11-0{day}"
                articles = [
                    {
                        **a,
                        "published_date": date,
                        "section": "s",
                        "id": f"{n}{a['topic']}",
                        "text": a["text"] if n == 0 else "filler",
                        "title": f"{a['title']} {n}",
                    }
                    for a in POOL
                    for n in range(6)
                ]
                (store.news / f"{date}.json").write_text(
                    json.dumps({"articles": articles})
                )

            self.assertEqual(harness.run(root, store, Creator(), Blank()), 5)
            last = harness.read_json(root / "strategy" / "strategy_v5.json")
            # each round: 3 + 4 + 6 blank attempts
            self.assertEqual(
                sum(tried for _, tried in last["solve_counts"].values()), 65
            )
            self.assertEqual(last["hard_clue_share"], 0)
            plan = root / "results" / "plan.json"
            saved = harness.read_json(plan)
            # an older day saved later must still fill a free round
            harness.write_json(plan, {**saved, "days": saved["days"][2:]})
            self.assertEqual(harness.plan_rounds(root, store)[:3], saved["days"][2:])
            self.assertIn("2026-11-01", harness.plan_rounds(root, store))
            harness.write_json(plan, saved)
            calls = Blank.calls
            harness.run(root, store, Creator(), Blank())
            self.assertEqual(Blank.calls, calls)


if __name__ == "__main__":
    unittest.main()
