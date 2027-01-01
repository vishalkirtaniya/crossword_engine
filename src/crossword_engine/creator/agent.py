"""Create one puzzle from one day's news.

Try it: uv run python -m crossword_engine.creator.agent --date 2026-12-30
"""

import argparse
import hashlib
import json
import logging
from pathlib import Path

from crossword_engine.creator import grid
from crossword_engine.creator.candidates import propose
from crossword_engine.creator.checks import format_errors
from crossword_engine.creator.optimizer import make_score
from crossword_engine.logging_utils import log_call, setup_logging
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store, load_pool
from crossword_engine.schemas import Strategy

logger = logging.getLogger("crossword_engine.creator")
ROOT = Path(__file__).resolve().parents[3]

PROPOSE_ATTEMPTS = 2


def load_strategy(path: Path) -> Strategy:
    return Strategy.model_validate_json(Path(path).read_text(encoding="utf-8"))


def assign_clues(words: list[dict], hard_share: float) -> None:
    """Give exactly the strategy's share of the chosen words their hard clue."""
    # WHY after the grid: choosing per candidate gave 7 hard clues of 8 at a share of 0.5.
    # WHY order by hash, not random: the same words always get the same levels.
    order = sorted(
        words, key=lambda w: hashlib.sha256(w["answer"].encode()).hexdigest()
    )
    hard = round(hard_share * len(order))
    for position, word in enumerate(order):
        level = "hard" if position < hard else "easy"
        word["clue"], word["clue_level"] = word[f"{level}_clue"], level


def fit_grid(candidates: list[dict], strategy: Strategy):
    """Build a grid, allowing more headline answers only if it has to."""
    built = None
    # WHY relax step by step: a slightly easier puzzle beats no puzzle in a run
    # that nobody is watching.
    for limit in range(strategy.max_headline_answers, grid.WORDS + 1):
        built = grid.build(
            candidates,
            score=make_score(strategy),
            topic_limits=strategy.topic_limits,
            accept=lambda chosen, new, limit=limit: (
                not new["in_headline"] or sum(w["in_headline"] for w in chosen) < limit
            ),
        )
        if built:
            if limit > strategy.max_headline_answers:
                logger.warning("headline limit raised to %d to fit a grid", limit)
            break
    return built


@log_call
def build_puzzle(
    puzzle_id: str, date: str, pool: list[dict], strategy: Strategy, model
):
    """Return (puzzle, features). `features` is what the learning loop studies."""
    candidates, built = [], None
    # WHY ask again: one bad batch of words must not stop an unattended run.
    for _ in range(PROPOSE_ATTEMPTS):
        known = {c["answer"] for c in candidates}
        fresh = propose(pool, strategy, model)
        candidates += [c for c in fresh if c["answer"] not in known]
        built = fit_grid(candidates, strategy)
        if built:
            break
    if not built:
        raise RuntimeError(f"{date}: no grid fits the {len(candidates)} candidates")

    assign_clues(built["words"], strategy.hard_clue_share)
    features = {}
    for word in built["words"]:
        features[word["id"]] = {k: word.pop(k) for k in ("in_headline", "clue_level")}
        # WHY remove: the puzzle file holds only what the format needs.
        for key in ("easy_clue", "hard_clue", "evidence"):
            word.pop(key)

    puzzle = {"puzzle_id": puzzle_id, "news_date": date, **built}
    errors = format_errors(puzzle)
    if errors:
        raise RuntimeError(f"puzzle fails the checker: {errors}")
    return puzzle, features


def main():
    setup_logging()
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", required=True)
    parser.add_argument("--strategy", default=ROOT / "strategy" / "strategy_v0.json")
    args = parser.parse_args()

    puzzle, features = build_puzzle(
        f"draft-{args.date}",
        args.date,
        load_pool(Store(), args.date),
        load_strategy(args.strategy),
        get_chat_model("creator", temperature=0.4),
    )
    out = ROOT / "results" / "drafts" / f"{args.date}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(puzzle, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n".join(puzzle["grid"]))
    for word in puzzle["words"]:
        info = features[word["id"]]
        where = "headline" if info["in_headline"] else "body"
        print(
            f"{word['id']:>3} {word['answer']:<10} [{info['clue_level']}, {where}] {word['clue']}"
        )
    print("saved", out)


if __name__ == "__main__":
    main()
