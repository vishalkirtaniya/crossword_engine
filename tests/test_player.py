"""Tests for the player, with a fake LLM.   Usage: uv run python -m unittest discover tests"""

import re
import unittest

from crossword.creator import checks, grid
from crossword.player import solver
from crossword.player.personas import PERSONAS
from tests.test_grid import candidates

POOL = [
    {"topic": t, "title": f"{t} headline", "text": f"{t} body"}
    for t in ("sports", "entertainment", "current_affairs")
]


class PlayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.puzzle = {
            "puzzle_id": "test",
            "news_date": "2026-12-30",
            **grid.build(candidates()),
        }
        cls.answers = {w["id"]: w["answer"] for w in cls.puzzle["words"]}

    def fake(self, correct, seen=None):
        def ask(system, user):
            if seen is not None:
                seen.append(user)
            word = re.search(r"^(\d+[AD]) \(", user, re.MULTILINE).group(1)
            answer = self.answers[word].lower() if correct else ""
            return f'Sure: {{"word": "{word}", "guess": "{answer}"}}'

        return ask

    def test_perfect_player_solves_all_and_reveals_letters(self):
        seen = []
        result = solver.play(self.puzzle, POOL, PERSONAS[0], self.fake(True, seen))
        self.assertEqual((result["words_solved"], result["gave_up"]), (8, False))
        self.assertRegex(seen[1], r"\[[_ ]*[A-Z][A-Z_ ]*\]")

    def test_each_persona_gives_up_at_its_limit(self):
        plays = solver.play_all(self.puzzle, POOL, self.fake(False))
        self.assertEqual([len(p["attempts"]) for p in plays], [3, 4, 6])
        self.assertEqual(checks.check({**self.puzzle, "plays": plays}), [])

    def test_only_own_topic_is_read_in_full(self):
        material = solver.reading_material(POOL, "sports")
        self.assertIn("sports body", material)
        self.assertNotIn("entertainment body", material)
        self.assertIn("entertainment headline", material)

    def test_answers_are_never_shown(self):
        seen = []
        solver.play(self.puzzle, POOL, PERSONAS[2], self.fake(False, seen))
        for prompt in seen:
            self.assertFalse([a for a in self.answers.values() if a in prompt])

    def test_unreadable_replies_stop_the_run(self):
        with self.assertRaises(RuntimeError):
            solver.play(self.puzzle, POOL, PERSONAS[0], lambda s, u: "no idea")


if __name__ == "__main__":
    unittest.main()
