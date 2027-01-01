from fastapi import APIRouter, HTTPException

from ..schemas import LiveRunRequest

router = APIRouter(prefix="/api/live", tags=["Live Execution"])


def get_manager():
    from ..main import live_manager

    return live_manager


@router.post("/runs")
def create_run(request: LiveRunRequest):
    manager = get_manager()

    run = manager.create(request.model_dump())

    return manager.snapshot(run["run_id"])


@router.post("/runs/{run_id}/start")
async def start_run(run_id: str):
    manager = get_manager()

    try:
        await manager.start(run_id)
        return manager.snapshot(run_id)
    except KeyError:
        raise HTTPException(404, "Run not found")


@router.post("/runs/{run_id}/pause")
def pause_run(run_id: str):
    manager = get_manager()

    try:
        run = manager.pause(run_id)
        return manager.snapshot(run["run_id"])
    except KeyError:
        raise HTTPException(404, "Run not found")


@router.post("/runs/{run_id}/resume")
def resume_run(run_id: str):
    manager = get_manager()

    try:
        run = manager.resume(run_id)
        return manager.snapshot(run["run_id"])
    except KeyError:
        raise HTTPException(404, "Run not found")


@router.post("/runs/{run_id}/cancel")
def cancel_run(run_id: str):
    manager = get_manager()

    try:
        run = manager.cancel(run_id)
        return manager.snapshot(run["run_id"])
    except KeyError:
        raise HTTPException(404, "Run not found")


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    manager = get_manager()

    try:
        return manager.snapshot(run_id)
    except KeyError:
        raise HTTPException(404, "Run not found")


@router.get("/runs/{run_id}/events")
def get_run_events(run_id: str, after: int = 0):
    manager = get_manager()

    try:
        manager.get(run_id)
        return {
            "events": manager.events.get_events(run_id, after),
        }
    except KeyError:
        raise HTTPException(404, "Run not found")
