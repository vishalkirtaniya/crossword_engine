import asyncio
import uuid
from datetime import UTC, datetime
from threading import Event
from typing import Any

from .event_manager import EventManager


class RunManager:
    def __init__(self, events: EventManager):
        self.events = events
        self.runs: dict[str, dict[str, Any]] = {}

    def create(self, config: dict) -> dict:
        run_id = str(uuid.uuid4())

        pause_signal = Event()
        pause_signal.set()

        cancel_signal = Event()

        run = {
            "run_id": run_id,
            "status": "created",
            "config": config,
            "created_at": datetime.now(UTC).isoformat(),
            "started_at": None,
            "finished_at": None,
            "error": None,
            "pause_signal": pause_signal,
            "cancel_signal": cancel_signal,
            "task": None,
        }

        self.runs[run_id] = run
        self.events.initialize(run_id)

        return run

    def get(self, run_id: str) -> dict:
        if run_id not in self.runs:
            raise KeyError(run_id)
        return self.runs[run_id]

    def pause(self, run_id: str) -> dict:
        run = self.get(run_id)

        if run["status"] == "running":
            run["pause_signal"].clear()
            run["status"] = "paused"

            self.events.publish(run_id, "workflow", "paused", "Workflow paused.")

        return run

    def resume(self, run_id: str) -> dict:
        run = self.get(run_id)

        if run["status"] == "paused":
            run["pause_signal"].set()
            run["status"] = "running"

            self.events.publish(run_id, "workflow", "resumed", "Workflow resumed.")

        return run

    def cancel(self, run_id: str) -> dict:
        run = self.get(run_id)

        if run["status"] not in ("completed", "failed", "cancelled"):
            run["cancel_signal"].set()
            run["pause_signal"].set()

            self.events.publish(
                run_id, "workflow", "cancellation_requested", "Cancellation requested."
            )

        return run

    def snapshot(self, run_id: str) -> dict:
        run = self.get(run_id)

        return {
            "run_id": run["run_id"],
            "status": run["status"],
            "config": run["config"],
            "created_at": run["created_at"],
            "started_at": run["started_at"],
            "finished_at": run["finished_at"],
            "error": run["error"],
        }

    async def start(self, run_id: str) -> None:

        from .live_run import execute_live_run

        run = self.get(run_id)

        if run["status"] not in ("created", "paused"):
            return

        if run["status"] == "paused":
            return

        run["status"] = "running"
        run["started_at"] = datetime.now(UTC).isoformat()

        async def worker():
            try:
                await asyncio.to_thread(
                    execute_live_run,
                    run,
                    self.events,
                )
            except Exception:
                pass

        run["task"] = asyncio.create_task(worker())
