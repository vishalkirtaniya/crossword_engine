"""Prefer the 8 words that should leave every persona near the 5-6 target."""

from crossword_engine.learning.analyze import cell
from crossword_engine.player.personas import INTERESTS

TARGET = 5.5
PRIOR_WEIGHT = (
    4  # WHY: the first guess counts like 4 attempts, so one result cannot swing it
)


def solve_rate(counts: dict, own: bool, level: str, in_headline: bool) -> float:
    # WHY these priors: rough common sense, which real play logs then correct.
    prior = 0.5 + (0.15 if own else -0.05) + (0.15 if in_headline else 0)
    prior -= 0.15 if level == "hard" else 0
    solved, tried = counts.get(cell(own, level, in_headline), (0, 0))
    return (solved + PRIOR_WEIGHT * prior) / (tried + PRIOR_WEIGHT)


def make_score(strategy):
    """Score a set of words for the grid builder. Higher is closer to the target."""

    def score(words: list[dict]) -> float:
        total = 0.0
        for topic in INTERESTS.values():
            rates = [
                strategy.hard_clue_share
                * solve_rate(
                    strategy.solve_counts, w["topic"] == topic, "hard", w["in_headline"]
                )
                + (1 - strategy.hard_clue_share)
                * solve_rate(
                    strategy.solve_counts, w["topic"] == topic, "easy", w["in_headline"]
                )
                for w in words
            ]
            # WHY scale to 8: partly built grids can then be compared the same way.
            total -= (8 * sum(rates) / len(rates) - TARGET) ** 2
        return total

    return score
