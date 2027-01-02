"""Tests for the player, with a fake LLM.   Usage: uv run python -m unittest discover tests"""

import re
import unittest

from crossword_engine.creator import checks, grid
from crossword_engine.player import solver
from crossword_engine.player.personas import PERSONAS
from crossword_engine.structured import StructuredOutputError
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
        test = self

        class FakeChat:  # same method name as a LangChain chat model
            def invoke(self, messages):
                user = messages[1].content
                if seen is not None:
                    seen.append(user)
                word = re.search(r"^(\d+[AD]) \(", user, re.MULTILINE).group(1)
                answer = test.answers[word].lower() if correct else ""
                return f'Sure: {{"word": "{word}", "guess": "{answer}"}}'

        return FakeChat()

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

    def test_guess_that_does_not_fit_is_retried_then_left_blank(self):
        calls = []

        class TooLong:
            def invoke(self, messages):
                calls.append(messages)
                word = re.search(
                    r"^(\d+[AD]) \(", messages[1].content, re.MULTILINE
                ).group(1)
                return f'{{"word": "{word}", "guess": "ABCDEFGHIJKL"}}'

        result = solver.play(self.puzzle, POOL, PERSONAS[0], TooLong())
        self.assertEqual([a["guess"] for a in result["attempts"]], ["", "", ""])
        self.assertEqual(len(calls), 6)  # one extra try for each of the three clues

    def test_first_guess_that_fits_is_used(self):
        answers = self.answers

        class SecondTry:
            def invoke(self, messages):
                word = re.search(
                    r"^(\d+[AD]) \(", messages[1].content, re.MULTILINE
                ).group(1)
                return (
                    f'{{"word": "{word}", "guess": "ABCDEFGHIJKL", '
                    f'"others": ["{answers[word]}"]}}'
                )

        result = solver.play(self.puzzle, POOL, PERSONAS[0], SecondTry())
        self.assertEqual(result["words_solved"], 8)

    def test_unreadable_replies_stop_the_run(self):
        class Silent:
            def invoke(self, messages):
                return ""

        with self.assertRaises(StructuredOutputError):
            solver.play(self.puzzle, POOL, PERSONAS[0], Silent())


if __name__ == "__main__":
    unittest.main()
