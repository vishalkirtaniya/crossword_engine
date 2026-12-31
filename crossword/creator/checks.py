"""Rules a candidate word and a puzzle must pass.

WHY code and not an LLM: these rules are exact, so they should never be a judgement.
"""

import re

from check_puzzle import LIMIT, check  # WHY reuse: we pass exactly what dubdub checks.


def answer_ok(answer):
    # WHY 3 to 9: the checker's minimum, and the width of the grid.
    return re.fullmatch(r"[A-Z]{3,9}", answer) is not None


def clue_leaks(clue, answer):
    # WHY strip spaces and punctuation: the checker does, so an answer hidden
    # across two words of a clue also fails.
    return answer.lower() in re.sub(r"[^a-z]", "", clue.lower())


def grounded(answer, article_text):
    # WHY whole words only: "ART" inside "started" is not a mention of art.
    return (
        re.search(rf"\b{re.escape(answer)}\b", article_text, re.IGNORECASE) is not None
    )


def format_errors(puzzle):
    """Run the official checker on a puzzle that has not been played yet."""
    # WHY stub plays: the checker requires three, and empty ones are valid.
    stubs = [
        {"persona": p, "attempts": [], "gave_up": False, "words_solved": 0}
        for p in LIMIT
    ]
    return check({**puzzle, "plays": stubs})
