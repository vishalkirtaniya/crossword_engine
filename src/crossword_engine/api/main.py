import asyncio
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse

from .replay import ReplayManager
from .routes.live import router as live_router
from .schemas import ReplayCreateRequest
from .services.event_manager import EventManager
from .services.run_manager import RunManager

PROJECT_ROOT = Path(__file__).resolve().parents[3]

RESULTS_DIR = PROJECT_ROOT / "results"

manager = ReplayManager(RESULTS_DIR)

app = FastAPI(
    title="Crossword Engine API",
    version="1.0.0",
)

event_manager = EventManager()
live_manager = RunManager(event_manager)

app.include_router(live_router)


@app.get("/api/health")
def health():

    return {
        "status": "healthy",
        "service": "crossword-engine",
    }


@app.get("/api/demo/datasets")
def datasets():

    return {"datasets": manager.list_datasets()}


@app.post("/api/demo/sessions")
def create_session(request: ReplayCreateRequest):

    try:

        session = manager.create_session(
            request.dataset,
            request.interval,
        )

        return {
            "session_id": session["session_id"],
            "dataset": session["dataset"],
            "status": session["status"],
            "total_events": len(session["events"]),
        }

    except FileNotFoundError:
        raise HTTPException(404, "Dataset not found")

    except ValueError as error:
        raise HTTPException(400, str(error))


@app.get("/api/demo/sessions/{session_id}")
def get_session(session_id: str):

    try:

        session = manager.get_session(session_id)

        return {
            "session_id": session_id,
            "dataset": session["dataset"],
            "status": session["status"],
            "current_event": session["current_event"],
            "total_events": len(session["events"]),
            "current": (
                session["events"][session["current_event"] - 1]
                if session["current_event"] > 0
                else None
            ),
        }

    except KeyError:
        raise HTTPException(404, "Session not found")


@app.post("/api/demo/sessions/{session_id}/start")
async def start(session_id: str):

    try:
        await manager.start(session_id)
        return {"status": "running"}

    except KeyError:
        raise HTTPException(404, "Session not found")


@app.post("/api/demo/sessions/{session_id}/pause")
async def pause(session_id: str):

    try:
        await manager.pause(session_id)
        return {"status": "paused"}

    except KeyError:
        raise HTTPException(404, "Session not found")


@app.post("/api/demo/sessions/{session_id}/resume")
async def resume(session_id: str):

    try:
        await manager.resume(session_id)
        return {"status": "running"}

    except KeyError:
        raise HTTPException(404, "Session not found")


@app.post("/api/demo/sessions/{session_id}/reset")
async def reset(session_id: str):

    try:
        await manager.reset(session_id)
        return {"status": "created"}

    except KeyError:
        raise HTTPException(404, "Session not found")


@app.get("/api/demo/sessions/{session_id}/events")
async def stream_events(session_id: str):

    try:
        session = manager.get_session(session_id)
    except KeyError:
        raise HTTPException(404, "Session not found")

    async def event_generator():

        sent = 0

        while True:

            current = session["current_event"]

            while sent < current:

                event = session["events"][sent]
                sent += 1

                import json

                yield f"data: {json.dumps(event)}\n\n"

            if session["status"] in ("completed", "failed"):
                break

            await asyncio.sleep(0.1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
