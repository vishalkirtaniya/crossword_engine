import logging
from datetime import UTC
from pathlib import Path
from typing import Any

from check_puzzle import check
from crossword_engine.creator.agent import build_puzzle, load_strategy
from crossword_engine.harness import write_json
from crossword_engine.learning.reflect import reflect
from crossword_engine.models import get_chat_model
from crossword_engine.news.ingest import Store, load_pool
from crossword_engine.player import personas, solver

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[4]


class RunCancelled(Exception):
    pass


def checkpoint(run: dict, events, stage: str) -> None:
    """Wait while paused and stop when cancellation is requested."""

    if run["cancel_signal"].is_set():
        raise RunCancelled()

    events.publish(
        run["run_id"],
        stage,
        "checkpoint",
        f"Reached {stage} checkpoint.",
    )

    run["pause_signal"].wait()

    if run["cancel_signal"].is_set():
        raise RunCancelled()


def publish(events, run_id, stage, event_type, message, data=None):
    events.publish(
        run_id,
        stage,
        event_type,
        message,
        data,
    )


def execute_live_run(run: dict, events) -> dict[str, Any]:
    """Execute one complete live crossword workflow."""

    run_id = run["run_id"]
    config = run["config"]

    date = config["date"]
    puzzle_id = config.get("puzzle_id", run_id)
    strategy_version = config.get("strategy_version", 0)

    output_dir = PROJECT_ROOT / "results" / "live" / run_id
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        run["status"] = "running"

        publish(
            events,
            run_id,
            "workflow",
            "started",
            "Live crossword workflow started.",
        )

        # 1. Load news pool
        checkpoint(run, events, "news")

        publish(
            events,
            run_id,
            "news",
            "started",
            f"Loading news articles for {date}.",
        )

        store = Store()
        pool = load_pool(store, date)

        if not pool:
            raise RuntimeError(f"No news articles available for {date}.")

        write_json(
            output_dir / "pool.json",
            [article["id"] for article in pool],
        )

        publish(
            events,
            run_id,
            "news",
            "completed",
            f"Loaded {len(pool)} news articles.",
            {"article_count": len(pool)},
        )

        # 2. Load strategy and models
        checkpoint(run, events, "setup")

        strategy_path = PROJECT_ROOT / "strategy" / f"strategy_v{strategy_version}.json"

        if not strategy_path.exists():
            raise FileNotFoundError(f"Strategy file not found: {strategy_path}")

        strategy = load_strategy(strategy_path)

        creator_model = get_chat_model(
            "creator",
            temperature=0.4,
        )

        player_model = get_chat_model("player")

        # 3. Create puzzle
        checkpoint(run, events, "creator")

        publish(
            events,
            run_id,
            "creator",
            "started",
            "Creator is generating the crossword.",
        )

        puzzle, features = build_puzzle(
            puzzle_id,
            date,
            pool,
            strategy,
            creator_model,
        )

        write_json(
            output_dir / "draft.json",
            {
                "puzzle": puzzle,
                "features": features,
            },
        )

        publish(
            events,
            run_id,
            "creator",
            "completed",
            "Crossword draft created.",
            {
                "puzzle_id": puzzle_id,
                "word_count": len(puzzle.get("words", [])),
            },
        )

        # 4. Run player personas
        plays = []

        for persona in personas.PERSONAS:
            checkpoint(run, events, "player")

            name = persona[0]

            publish(
                events,
                run_id,
                "player",
                "persona_started",
                f"{name} started solving the crossword.",
                {"persona": name},
            )

            def handle_player_event(data: dict) -> None:
                correct = data["correct"]
                word = data["word"]
                guess = data["guess"]

                publish(
                    events,
                    run_id,
                    "player",
                    "guess_correct" if correct else "guess_incorrect",
                    (f"{name} solved {word}." if correct else f"{name} missed {word}."),
                    {
                        **data,
                        "guess": guess,
                    },
                )

            result = solver.play(
                puzzle,
                pool,
                persona,
                player_model,
                on_event=handle_player_event,
            )

            plays.append(result)

            write_json(
                output_dir / f"play_{name}.json",
                result,
            )

            publish(
                events,
                run_id,
                "player",
                "persona_completed",
                f"{name} completed the crossword.",
                {
                    "persona": name,
                    "words_solved": result["words_solved"],
                },
            )

        # 5. Validate complete puzzle
        checkpoint(run, events, "validation")

        puzzle = {
            **puzzle,
            "plays": plays,
        }

        errors = check(puzzle)

        if errors:
            raise RuntimeError(f"Puzzle failed validation: {errors}")

        write_json(output_dir / "puzzle.json", puzzle)

        publish(
            events,
            run_id,
            "validation",
            "completed",
            "Puzzle passed validation.",
        )

        # 6. Learn and update strategy
        checkpoint(run, events, "learning")

        publish(
            events,
            run_id,
            "learning",
            "started",
            "Learning agent is analyzing player results.",
        )

        updated_strategy = reflect(
            strategy,
            puzzle,
            features,
            creator_model,
        )

        write_json(
            output_dir / "strategy_next.json",
            updated_strategy.model_dump(mode="json"),
        )

        publish(
            events,
            run_id,
            "learning",
            "completed",
            "Strategy improvement saved.",
            {
                "reason": updated_strategy.reason,
            },
        )

        # 7. Finish
        result = {
            "puzzle": puzzle,
            "features": features,
            "plays": plays,
            "strategy": updated_strategy.model_dump(mode="json"),
        }

        publish(
            events,
            run_id,
            "workflow",
            "completed",
            "Live crossword workflow completed.",
        )

        run["status"] = "completed"

        return result

    except RunCancelled:
        run["status"] = "cancelled"

        publish(
            events,
            run_id,
            "workflow",
            "cancelled",
            "Live workflow was cancelled.",
        )

        return {}

    except Exception as error:
        logger.exception("Live run %s failed", run_id)

        run["status"] = "failed"
        run["error"] = str(error)

        publish(
            events,
            run_id,
            "workflow",
            "failed",
            str(error),
        )

        raise

    finally:
        from datetime import datetime

        run["finished_at"] = datetime.now(UTC).isoformat()
