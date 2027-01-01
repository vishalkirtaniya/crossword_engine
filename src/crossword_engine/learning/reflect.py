"""After a round, write the next strategy from what the player did."""

import json

from crossword_engine.learning.analyze import add_counts
from crossword_engine.schemas import Strategy, StrategyUpdate
from crossword_engine.structured import invoke_structured

PROMPT = """You improve a news-crossword creator. Goal: each of three readers solves 5 or 6 of 8
words. Solving fewer means the puzzle is too hard; solving 7 or 8 means it is too easy.
From the results, choose the next settings. Change little, and only what the results support.
clue_rules are at most 6 short, general writing rules. Never mention a specific answer or story.
Reply with JSON only: {"hard_clue_share": 0.5, "max_headline_answers": 4,
"clue_rules": ["..."], "reason": "one or two sentences citing the results"}"""


def _limit(new, old, step):
    # WHY: one puzzle is weak evidence, so no setting may jump far in one round.
    return max(old - step, min(old + step, new))


def report(strategy: Strategy, puzzle: dict, features: dict, counts: dict) -> str:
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
            "current_settings": strategy.model_dump(
                include=set(StrategyUpdate.model_fields)
            ),
            "solved": {p["persona"]: p["words_solved"] for p in puzzle["plays"]},
            "gave_up": {p["persona"]: p["gave_up"] for p in puzzle["plays"]},
            "all_rounds_solved_and_tried": counts,
            "this_round_words": words,
        },
        indent=1,
    )


def reflect(strategy: Strategy, puzzle: dict, features: dict, model) -> Strategy:
    counts = add_counts(strategy.solve_counts, puzzle, features)
    update = invoke_structured(
        model, PROMPT, report(strategy, puzzle, features, counts), StrategyUpdate
    )
    return Strategy(
        version=strategy.version + 1,
        hard_clue_share=_limit(update.hard_clue_share, strategy.hard_clue_share, 0.25),
        max_headline_answers=_limit(
            update.max_headline_answers, strategy.max_headline_answers, 2
        ),
        topic_limits=strategy.topic_limits,
        clue_rules=update.clue_rules,
        solve_counts=counts,
        reason=update.reason,
    )
