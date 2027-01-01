from datetime import UTC, datetime
from threading import Lock
from typing import Any


class EventManager:
    def __init__(self):
        self._events: dict[str, list[dict[str, Any]]] = {}
        self._lock = Lock()

    def initialize(self, run_id: str) -> None:
        with self._lock:
            self._events[run_id] = []

    def publish(
        self,
        run_id: str,
        stage: str,
        event_type: str,
        message: str,
        data: dict | None = None,
    ) -> dict:
        with self._lock:
            events = self._events.setdefault(run_id, [])

            event = {
                "id": len(events) + 1,
                "run_id": run_id,
                "stage": stage,
                "event_type": event_type,
                "message": message,
                "data": data or {},
                "timestamp": datetime.now(UTC).isoformat(),
            }

            events.append(event)
            return event

    def get_events(self, run_id: str, after: int = 0) -> list[dict]:
        with self._lock:
            return [
                event for event in self._events.get(run_id, []) if event["id"] > after
            ]

    def clear(self, run_id: str) -> None:
        with self._lock:
            self._events.pop(run_id, None)
