"""Route handlers."""

import asyncio
import json
import logging
import queue
import threading
import zipfile
from io import BytesIO
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, Response, StreamingResponse

from ..config import get_settings
from ..core.solvers import available_solvers
from ..errors import SolverError
from ..models import ProblemPayload
from ..services.solver_service import SolverService
from .dependencies import verify_api_key

logger = logging.getLogger(__name__)
router = APIRouter()
settings = get_settings()
service = SolverService(settings)
protected = [Depends(verify_api_key)]

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ("CVRPTW_SMALL.json", "CVRPTW_MEDIUM.json", "CVRPTW_LARGE.json")


def _inputs_dir() -> Path:
    path = Path(settings.inputs_dir)
    return path if path.is_absolute() else PROJECT_ROOT / path


def solve_options(
    time_limit: int = Query(settings.default_time_limit, ge=1, le=3600),
    solver: str = Query(settings.default_solver),
    vehicle_penalty_weight: Optional[float] = Query(None, ge=0, le=1e9),
    distance_weight: float = Query(settings.default_distance_weight, gt=0, le=1000),
    mip_gap: float = Query(settings.default_mip_gap, ge=0, le=1),
) -> dict:
    return dict(time_limit=time_limit, solver=solver.lower(),
                vehicle_penalty_weight=vehicle_penalty_weight,
                distance_weight=distance_weight, mip_gap=mip_gap)


@router.get("/health")
def health():
    if service.is_busy():
        return {"status": "busy", "message": "Solver is currently running"}
    return {"status": "ready", "message": None}


@router.get("/config")
def config():
    return {"auth_required": bool(settings.api_key), "solvers": available_solvers()}


@router.post("/solve", dependencies=protected)
def solve(payload: ProblemPayload, options: dict = Depends(solve_options)):
    try:
        return service.solve(payload, **options)
    except SolverError as error:
        raise HTTPException(error.status_code, str(error))


@router.post("/solve-stream", dependencies=protected)
async def solve_stream(payload: ProblemPayload, options: dict = Depends(solve_options)):
    """Server-Sent Events: `log` messages, then one `result` or `error`."""
    try:
        service.reserve()
    except SolverError as error:
        raise HTTPException(error.status_code, str(error))

    events: queue.Queue = queue.Queue()

    class Forward(logging.Handler):
        def emit(self, record):
            if record.thread == worker.ident:  # only this run's messages
                events.put({"type": "log", "message": record.getMessage()})

    def run():
        try:
            events.put({"type": "result",
                        "data": service.run_reserved(payload, **options)})
        except SolverError as error:
            events.put({"type": "error", "message": str(error)})
        except Exception:
            logger.exception("Solver crashed")
            events.put({"type": "error", "message": "Solver failed. See the server log."})
        finally:
            logging.getLogger("src").removeHandler(handler)
            events.put(None)

    handler = Forward()
    worker = threading.Thread(target=run, daemon=True)
    logging.getLogger("src").addHandler(handler)
    worker.start()

    async def stream():
        while True:
            try:
                event = events.get_nowait()
            except queue.Empty:
                await asyncio.sleep(0.1)
                continue
            if event is None:
                return
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


@router.get("/results", dependencies=protected)
def list_results():
    return service.results.list()


@router.get("/results/{result_id}", dependencies=protected)
def get_result(result_id: str):
    result = service.results.get(result_id)
    if not result:
        raise HTTPException(404, "Saved result not found")
    return result


@router.delete("/results/{result_id}", status_code=204, dependencies=protected)
def delete_result(result_id: str):
    if not service.results.delete(result_id):
        raise HTTPException(404, "Saved result not found")


@router.get("/examples/{name}")
def get_example(name: str):
    if name not in EXAMPLES or not (_inputs_dir() / name).is_file():
        raise HTTPException(404, "Example not found")
    return FileResponse(_inputs_dir() / name, media_type="application/json")


@router.get("/download-examples")
def download_examples():
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in EXAMPLES:
            if (_inputs_dir() / name).is_file():
                archive.write(_inputs_dir() / name, name)
    return Response(buffer.getvalue(), media_type="application/zip", headers={
        "Content-Disposition": 'attachment; filename="cvrptw_examples.zip"'})
