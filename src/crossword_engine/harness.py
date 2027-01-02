"""Run rounds: create, play, check, learn. Every step is saved, so a rerun resumes."""

import hashlib
import inspect
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from check_puzzle import check
from crossword_engine import config, models, structured
from crossword_engine.creator.agent import build_puzzle, load_strategy
from crossword_engine.learning.reflect import reflect
from crossword_engine.news.ingest import load_pool
from crossword_engine.player import personas, solver
from crossword_engine.schemas import MoveDraft

logger = logging.getLogger("crossword_engine.harness")
ROUNDS = 5
MIN_PER_TOPIC = 6
PRACTICE_DAYS = {"2026-12-30"}  # WHY: we tuned on this day, so it cannot be a test


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data) -> None:
    # WHY write then rename: a stopped run never leaves a half-written checkpoint.
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)


def player_fingerprint() -> str:
    """Hash of the player's code, model and endpoint."""
    parts = [
        inspect.getsource(m) for m in (solver, personas, structured, models, config)
    ]
    parts += [inspect.getsource(MoveDraft), models.model_name_for("player")]
    parts.append(config.settings.LLM_BASE_URL)
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:12]


def usable_days(store) -> list[str]:
    # WHY not today: its news is still arriving.
    today = datetime.now(timezone(timedelta(hours=5, minutes=30))).date().isoformat()
    days = []
    for path in sorted(store.news.glob("*.json")):
        day = path.stem
        topics = [a["topic"] for a in store.load(day)]
        enough = all(
            topics.count(t) >= MIN_PER_TOPIC for t in personas.INTERESTS.values()
        )
        if day < today and day not in PRACTICE_DAYS and enough:
            days.append(day)
    return days


def plan_rounds(root: Path, store) -> list[str]:
    """Fix which day each round uses. A day, once planned, never moves."""
    path = root / "results" / "plan.json"
    plan = (
        read_json(path)
        if path.exists()
        else {"days": [], "player": player_fingerprint()}
    )
    if plan["player"] != player_fingerprint():
        raise RuntimeError(
            "the player changed since round 1; restore it or restart all rounds"
        )
    # WHY any unused day: a backfilled older day is as good for learning as a newer one.
    unused = [d for d in usable_days(store) if d not in plan["days"]]
    plan["days"] += unused[: ROUNDS - len(plan["days"])]
    write_json(path, plan)
    return plan["days"]


def make_and_play(
    puzzle_id, day, work: Path, store, strategy, creator, player, out: Path
):
    """Create one puzzle, play it as all personas and save it. Each step resumes."""
    # WHY save the ids: a later ingest must not change what the player reads.
    if (work / "pool.json").exists():
        saved = {a["id"]: a for a in store.load(day)}
        pool = [saved[i] for i in read_json(work / "pool.json")]
    else:
        pool = load_pool(store, day)
        write_json(work / "pool.json", [a["id"] for a in pool])

    if not (work / "draft.json").exists():
        puzzle, features = build_puzzle(puzzle_id, day, pool, strategy, creator)
        write_json(work / "draft.json", {"puzzle": puzzle, "features": features})
    draft = read_json(work / "draft.json")

    plays = []
    for persona in personas.PERSONAS:
        saved_play = work / f"play_{persona[0]}.json"
        if not saved_play.exists():
            write_json(saved_play, solver.play(draft["puzzle"], pool, persona, player))
        plays.append(read_json(saved_play))

    puzzle = {**draft["puzzle"], "plays": plays}
    errors = check(puzzle)
    if errors:
        raise RuntimeError(f"{puzzle_id} fails the checker: {errors}")
    write_json(out, puzzle)
    return puzzle, draft["features"]


def run_round(n: int, day: str, root: Path, store, creator, player) -> None:
    rounds = root / "results" / "rounds"
    final = rounds / f"round-{n}.json"
    next_strategy = root / "strategy" / f"strategy_v{n}.json"
    if final.exists() and next_strategy.exists():
        logger.info("round %d already done", n)
        return
    strategy = load_strategy(root / "strategy" / f"strategy_v{n - 1}.json")
    puzzle, features = make_and_play(
        f"round-{n}",
        day,
        rounds / f"round-{n}",
        store,
        strategy,
        creator,
        player,
        final,
    )
    # WHY last: this file marks the round as complete.
    updated = reflect(strategy, puzzle, features, creator)
    write_json(next_strategy, updated.model_dump(mode="json"))


def write_log(root: Path) -> None:
    lines = ["# Improvement log", ""]
    for n in range(1, ROUNDS + 1):
        final = root / "results" / "rounds" / f"round-{n}.json"
        after = root / "strategy" / f"strategy_v{n}.json"
        if not (final.exists() and after.exists()):
            break
        puzzle, new = read_json(final), read_json(after)
        old = read_json(root / "strategy" / f"strategy_v{n - 1}.json")
        scores = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
        hit = sum(s in (5, 6) for s in scores.values())
        lines += [f"## Round {n}: {puzzle['news_date']}, strategy v{n - 1}", ""]
        lines += [f"- Solved: {scores}; {hit} of 3 on target"]
        for key in (
            "hard_clue_share",
            "max_headline_answers",
            "topic_limits",
            "clue_rules",
        ):
            if old[key] != new[key]:
                lines.append(f"- Changed {key}: {old[key]} -> {new[key]}")
        lines += [f"- Reason: {new['reason']}", ""]
    (root / "results" / "improvement_log.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def run(root: Path, store, creator, player) -> int:
    """Run every round that has a news day. Returns how many are planned."""
    days = plan_rounds(root, store)
    for n, day in enumerate(days, 1):
        run_round(n, day, root, store, creator, player)
        write_log(root)
    return len(days)
