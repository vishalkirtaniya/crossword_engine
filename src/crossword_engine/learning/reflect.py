"""After a round, write the next strategy from what the player did.

WHY split: code moves the difficulty settings, because in our first run the model
kept them unchanged five times. The model only does what code cannot: work out why
words were missed and rewrite the clue rules.
"""

import json
import re

from crossword_engine.learning.analyze import add_counts
from crossword_engine.schemas import RuleUpdate, Strategy
from crossword_engine.structured import invoke_structured

SHARE_STEP, HEADLINE_STEP = 0.25, 1  # WHY small: one puzzle is weak evidence

PROMPT = """You improve a news-crossword creator. Three readers should each solve 5 or 6 of 8
words. Study which words they missed or all solved, and what they guessed instead. Find the
cause, for example obscure answers, trivia known only from the article, or vague clues.
Then return the full new list of at most 6 short, general rules about which answers to pick
and how to write clues. Change at least one rule. Never mention a specific answer or story.
Reply with JSON only: {"clue_rules": ["..."], "reason": "one or two sentences citing the results"}"""


def next_settings(strategy: Strategy, average: float) -> tuple[float, int]:
    """Too few solved makes the next puzzle easier; too many makes it harder."""
    direction = 1 if average < 5 else -1 if average > 6 else 0
    share = strategy.hard_clue_share - direction * SHARE_STEP
    headlines = strategy.max_headline_answers + direction * HEADLINE_STEP
    return max(0.0, min(1.0, share)), max(0, min(8, headlines))


def report(strategy: Strategy, puzzle: dict, features: dict) -> str:
    words = []
    for w in puzzle["words"]:
        guesses = {
            p["persona"]: a["guess"]
            for p in puzzle["plays"]
            for a in p["attempts"]
            if a["word"] == w["id"]
        }
        words.append(
            {
                "clue": w["clue"],
                "answer": w["answer"],
                **features[w["id"]],
                "guesses": guesses,
            }
        )
    return json.dumps(
        {
            "current_rules": strategy.clue_rules,
            "solved": {p["persona"]: p["words_solved"] for p in puzzle["plays"]},
            "words": words,
        },
        indent=1,
    )


def reflect(strategy: Strategy, puzzle: dict, features: dict, model) -> Strategy:
    answers = [w["answer"] for w in puzzle["words"]]
    warned = []

    def problems(update):
        text = " ".join(update.clue_rules)
        # WHY: a rule naming an answer would memorise one day instead of learning.
        if any(re.search(rf"\b{a}\b", text, re.IGNORECASE) for a in answers):
            return ["rules must be general and must not name any answer"]
        # WHY ask only once: a stubborn reply must not stop an unattended run.
        if update.clue_rules == strategy.clue_rules and not warned:
            warned.append(True)
            return ["change at least one rule, based on the words that were missed"]
        return []

    update = invoke_structured(
        model, PROMPT, report(strategy, puzzle, features), RuleUpdate, check=problems
    )
    average = sum(p["words_solved"] for p in puzzle["plays"]) / len(puzzle["plays"])
    share, headlines = next_settings(strategy, average)
    return Strategy(
        version=strategy.version + 1,
        hard_clue_share=share,
        max_headline_answers=headlines,
        topic_limits=strategy.topic_limits,
        clue_rules=update.clue_rules,
        solve_counts=add_counts(strategy.solve_counts, puzzle, features),
        reason=f"Average solved {average:.1f}. {update.reason}",
    )
