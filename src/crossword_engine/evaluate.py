"""Compare the first and final creator on the same unseen days. Never feeds back.

uv run python -m crossword_engine.evaluate   (run after final)
"""

from crossword_engine import final, harness
from crossword_engine.creator.agent import ROOT, load_strategy
from crossword_engine.logging_utils import setup_logging
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store
from crossword_engine.player import personas, solver

REPEATS = 3  # WHY: one play of one puzzle is too noisy to compare


def plays_for(version, n, day, root, store, creator, player) -> list[list[dict]]:
    strategy = load_strategy(root / "strategy" / f"strategy_v{version}.json")
    # WHY reuse the final puzzle: it is already the final creator's work for this day.
    work = (
        root / "results" / "final" / f"final-{n}"
        if version == harness.ROUNDS
        else root / "results" / "comparison" / f"v{version}-day{n}"
    )
    first, _ = harness.make_and_play(
        f"v{version}-day{n}",
        day,
        work,
        store,
        strategy,
        creator,
        player,
        work / "puzzle.json",
    )
    saved = {a["id"]: a for a in store.load(day)}
    pool = [saved[i] for i in harness.read_json(work / "pool.json")]
    all_plays = [first["plays"]]
    for repeat in range(2, REPEATS + 1):
        path = work / f"repeat-{repeat}.json"
        if not path.exists():
            harness.write_json(path, solver.play_all(first, pool, player))
        all_plays.append(harness.read_json(path))
    return all_plays


def run(root, store, creator, player) -> str:
    days = final.final_days(root, store)
    if not days:  # WHY: otherwise it fails later with a confusing division by zero
        raise SystemExit("No unused news days, so nothing to compare. Backfill first.")
    lines = [
        "# First against final creator",
        "",
        f"Same {len(days)} unseen days, {REPEATS} plays of each puzzle. A small sample.",
        "",
        "| Creator | "
        + " | ".join(name for name, _, _ in personas.PERSONAS)
        + " | Plays with 5-6 |",
        "|---|---|---|---|---|",
    ]
    for version in (0, harness.ROUNDS):
        scores = {name: [] for name, _, _ in personas.PERSONAS}
        for n, day in enumerate(days, 1):
            for plays in plays_for(version, n, day, root, store, creator, player):
                for play in plays:
                    scores[play["persona"]].append(play["words_solved"])
        every = [s for values in scores.values() for s in values]
        means = " | ".join(f"{sum(v) / len(v):.1f}" for v in scores.values())
        hit = sum(s in (5, 6) for s in every)
        lines.append(f"| v{version} | {means} | {hit} of {len(every)} |")
    text = "\n".join(lines) + "\n"
    (root / "results" / "evaluation.md").write_text(text, encoding="utf-8")
    return text


def main():
    setup_logging()
    print(
        run(
            ROOT,
            Store(),
            get_chat_model("creator", temperature=0.4),
            get_chat_model("player"),
        )
    )


if __name__ == "__main__":
    main()
