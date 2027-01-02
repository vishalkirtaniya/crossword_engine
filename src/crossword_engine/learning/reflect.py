"""After a round, write the next strategy from what the player did.

WHY split: code moves the difficulty settings, because in our first run the model
kept them unchanged five times. The model only does what code cannot: work out why
words were missed and, when there is a clear reason, add one clue rule.
"""

import json
import re

from crossword_engine.learning.analyze import add_counts
from crossword_engine.player.personas import INTERESTS
from crossword_engine.schemas import RuleUpdate, Strategy
from crossword_engine.structured import invoke_structured

SHARE_STEP, HEADLINE_STEP = 0.25, 1  # WHY small: one puzzle is weak evidence
LOW, HIGH = 5, 6  # the assignment's target per persona
BASE_RULES = 2  # WHY: the rules in strategy_v0 are never removed
MAX_LEARNED = 4  # WHY: a long list of rules gets ignored

PROMPT = """You improve a news-crossword creator. Three readers should each solve 5 or 6 of 8
words. Study which words they missed or all solved, and what they guessed instead.
If the results show a clear cause, propose ONE short rule about choosing an answer or writing
a clue. Otherwise leave "add" empty. To swap out an earlier learned rule, give its number in
"replace". Never mention a specific answer or story, and do not state scores or counts.
Reply with JSON only: {"add": "rule or empty", "replace": null, "reason": "one sentence"}"""


def next_settings(strategy: Strategy, scores: dict) -> tuple[float, int, dict, str]:
    """Steer by who is above or below the target, not by the average."""
    below = {p: LOW - s for p, s in scores.items() if s < LOW}
    above = {p: s - HIGH for p, s in scores.items() if s > HIGH}
    # WHY compare total distance: one persona missing badly should outweigh
    # another that is only just over.
    direction = (sum(below.values()) > sum(above.values())) - (
        sum(above.values()) > sum(below.values())
    )
    share = max(0.0, min(1.0, strategy.hard_clue_share - direction * SHARE_STEP))
    headlines = max(
        0, min(8, strategy.max_headline_answers + direction * HEADLINE_STEP)
    )

    # WHY topic mix: when one persona finds it too easy and another too hard, making
    # the whole puzzle easier or harder cannot fix both. Moving a word can.
    limits = dict(strategy.topic_limits)
    if above and below:
        easy = INTERESTS[max(above, key=above.get)]
        hard = INTERESTS[max(below, key=below.get)]
        if limits[easy] > 2 and limits[hard] < 4:
            limits[easy] -= 1
            limits[hard] += 1

    level = {1: "made easier", -1: "made harder", 0: "kept the same"}[direction]
    verdict = (
        f"{len(below)} below target, {len(above)} above; overall difficulty {level}."
    )
    return share, headlines, limits, verdict


def apply_change(
    rules: list[str], update: RuleUpdate, answers: list[str]
) -> list[str] | None:
    """The new rule list, or None if the proposal is not allowed."""
    new = update.add.strip()
    if not new:
        return list(rules)
    # WHY: naming an answer memorises one day; "test" or "reader profile" rules
    # ask for something a clue writer cannot do.
    if any(re.search(rf"\b{a}\b", new, re.IGNORECASE) for a in answers):
        return None
    if len(new) > 140 or re.search(
        r"\b(test|publish|profiles?|readers?)\b", new, re.IGNORECASE
    ):
        return None
    result = list(rules)
    if update.replace is not None:
        if not BASE_RULES < update.replace <= len(rules):
            return None
        result[update.replace - 1] = new
    elif len(rules) - BASE_RULES >= MAX_LEARNED:
        return None
    elif new not in rules:
        result.append(new)
    return result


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
        # WHY ask only once: a stubborn reply must not stop an unattended run.
        if apply_change(strategy.clue_rules, update, answers) is None and not warned:
            warned.append(True)
            return [
                "that rule is not allowed. Give one general rule under 140 characters, "
                f"replace only a rule numbered above {BASE_RULES}, or leave add empty"
            ]
        return []

    update = invoke_structured(
        model, PROMPT, report(strategy, puzzle, features), RuleUpdate, check=problems
    )
    rules = apply_change(strategy.clue_rules, update, answers) or list(
        strategy.clue_rules
    )
    scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
    share, headlines, limits, verdict = next_settings(strategy, scores)
    # WHY code writes the numbers: the model misreported them in an earlier run.
    reason = f"Solved {scores}. {verdict}"
    if rules != strategy.clue_rules and not re.search(r"\d", update.reason):
        reason += f" Rule changed because: {update.reason}"
    return Strategy(
        version=strategy.version + 1,
        hard_clue_share=share,
        max_headline_answers=headlines,
        topic_limits=limits,
        clue_rules=rules,
        solve_counts=add_counts(strategy.solve_counts, puzzle, features),
        reason=reason,
    )
