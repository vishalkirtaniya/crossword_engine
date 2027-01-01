"""Turn play logs into counts: how often is each kind of word solved?"""

from crossword_engine.player.personas import INTERESTS


def cell(own: bool, level: str, in_headline: bool) -> str:
    # WHY only three features: at most 120 attempts, so finer groups would stay empty.
    return (
        f"{'own' if own else 'other'}/{level}/{'headline' if in_headline else 'body'}"
    )


def add_counts(counts: dict, puzzle: dict, features: dict) -> dict:
    """Return new {cell: [solved, tried]} totals including this round."""
    new = {key: list(value) for key, value in counts.items()}
    words = {w["id"]: w for w in puzzle["words"]}
    for play in puzzle["plays"]:
        # WHY attempts only: a word never tried after giving up is not evidence.
        for attempt in play["attempts"]:
            word, info = words[attempt["word"]], features[attempt["word"]]
            own = INTERESTS[play["persona"]] == word["topic"]
            entry = new.setdefault(
                cell(own, info["clue_level"], info["in_headline"]), [0, 0]
            )
            entry[0] += attempt["guess"] == word["answer"]
            entry[1] += 1
    return new
