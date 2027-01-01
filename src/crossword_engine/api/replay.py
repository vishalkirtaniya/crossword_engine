import asyncio
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class ReplayManager:

    def __init__(self, results_dir: Path):

        self.results_dir = results_dir
        self.sessions: dict[str, dict[str, Any]] = {}

    def list_datasets(self):

        datasets = []

        final_dir = self.results_dir / "final"

        if not final_dir.exists():
            return datasets

        for path in sorted(final_dir.glob("final-*.json")):

            datasets.append(
                {
                    "id": path.stem,
                    "filename": path.name,
                }
            )

        return datasets

    def load_dataset(self, dataset: str):

        if not dataset.startswith("final-"):
            raise ValueError("Invalid dataset")

        path = self.results_dir / "final" / f"{dataset}.json"

        if not path.exists():
            raise FileNotFoundError(dataset)

        with path.open(encoding="utf-8") as file:
            return json.load(file)

    def create_events(self, dataset: str):

        puzzle = self.load_dataset(dataset)

        events = []

        def add(stage, event_type, message, data=None):

            events.append(
                {
                    "event_id": len(events) + 1,
                    "stage": stage,
                    "event_type": event_type,
                    "message": message,
                    "data": data or {},
                    "timestamp": datetime.now(UTC).isoformat(),
                }
            )

        add("creator", "completed", "Stored puzzle loaded.")

        add("validator", "completed", "Puzzle validation data loaded.")

        add(
            "grid_builder",
            "completed",
            "Crossword grid loaded.",
            {
                "grid": puzzle.get("grid"),
            },
        )

        for play in puzzle.get("plays", []):

            persona = play.get("persona", "unknown")

            add("player", "started", f"{persona} started playing.")

            for attempt in play.get("attempts", []):

                add(
                    "player",
                    "attempt",
                    f"{persona} made an attempt.",
                    {
                        "persona": persona,
                        "attempt": attempt,
                    },
                )

            add(
                "player",
                "completed",
                f"{persona} finished playing.",
                {
                    "persona": persona,
                    "words_solved": play.get("words_solved", 0),
                    "gave_up": play.get("gave_up", False),
                },
            )

        add("learning", "completed", "Stored learning outcome loaded.")

        return events

    def create_session(self, dataset: str, interval: float):

        events = self.create_events(dataset)

        session_id = str(uuid.uuid4())

        session = {
            "session_id": session_id,
            "dataset": dataset,
            "events": events,
            "current_event": 0,
            "interval": interval,
            "status": "created",
            "created_at": datetime.now(UTC),
            "condition": asyncio.Condition(),
            "task": None,
        }

        self.sessions[session_id] = session

        return session

    def get_session(self, session_id: str):

        session = self.sessions.get(session_id)

        if session is None:
            raise KeyError(session_id)

        return session

    async def start(self, session_id: str):

        session = self.get_session(session_id)

        if session["status"] == "completed":
            return session

        if session["task"] and not session["task"].done():
            return session

        session["status"] = "running"

        session["task"] = asyncio.create_task(self._play(session))

        return session

    async def _play(self, session):

        condition = session["condition"]

        try:

            while session["current_event"] < len(session["events"]):

                async with condition:

                    await condition.wait_for(lambda: session["status"] != "paused")

                    if session["status"] != "running":
                        return

                    session["current_event"] += 1

                await asyncio.sleep(session["interval"])

            session["status"] = "completed"

        except Exception:

            session["status"] = "failed"
            raise

    async def pause(self, session_id: str):

        session = self.get_session(session_id)

        if session["status"] == "running":
            session["status"] = "paused"

        return session

    async def resume(self, session_id: str):

        session = self.get_session(session_id)

        if session["status"] == "paused":

            session["status"] = "running"

            async with session["condition"]:
                session["condition"].notify_all()

        return session

    async def reset(self, session_id: str):

        session = self.get_session(session_id)

        task = session["task"]

        if task and not task.done():
            task.cancel()

            try:
                await task
            except asyncio.CancelledError:
                pass

        session["current_event"] = 0
        session["status"] = "created"
        session["task"] = None

        return session
