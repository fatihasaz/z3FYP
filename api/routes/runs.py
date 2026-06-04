"""
POST /api/runs        — Trigger a new verification run
GET  /api/runs/{id}   — Get run status + counters
GET  /api/runs/       — List all runs
"""

import asyncio
import tempfile
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field

import utils.supabase_client as db
from api import state
from api.auth import require_auth

router = APIRouter(prefix="/api/runs", tags=["runs"],
                   dependencies=[Depends(require_auth)])


class RunRequest(BaseModel):
    target_id: str
    iterations: int = Field(default=3, ge=1, le=10)
    output_dir: str = "output"


@router.post("/", summary="Start a verification run")
@router.post("", include_in_schema=False)
async def start_run(body: RunRequest, background_tasks: BackgroundTasks):
    """
    Kick off the full verification pipeline for a target.
    Returns immediately with a run_id — poll /api/runs/{run_id} or
    stream /api/runs/{run_id}/stream for live progress.
    """
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    # Fetch target
    result = await asyncio.to_thread(
        lambda: client.table("targets").select("*").eq("id", body.target_id).execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Target not found")

    target = result.data[0]
    source_code = target["source_code"]
    target_name = target["name"]

    # Write source to a temp file so the pipeline can read it normally
    tmp_dir = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, target["filename"])
    Path(tmp_path).write_text(source_code, encoding="utf-8")

    # Create a placeholder run row so we can return its ID right away
    run_id = await asyncio.to_thread(
        lambda: db.create_run(target_id=body.target_id, iterations=body.iterations)
    )
    if not run_id:
        raise HTTPException(status_code=500, detail="Failed to create run record")

    # Init in-memory event queue for SSE
    loop = asyncio.get_running_loop()
    state.init_run(run_id)
    emitter = state.make_emitter(run_id, loop)

    # Schedule pipeline in background thread
    background_tasks.add_task(
        _run_pipeline,
        run_id=run_id,
        target_id=body.target_id,
        tmp_path=tmp_path,
        output_dir=body.output_dir,
        iterations=body.iterations,
        emitter=emitter,
    )

    return {"run_id": run_id, "status": "running", "target": target_name}


def _run_pipeline(run_id: str, target_id: str, tmp_path: str, output_dir: str,
                  iterations: int, emitter) -> None:
    """Runs synchronously inside FastAPI's default thread pool."""
    from pipeline.orchestrator import FormalVerificationOrchestrator
    try:
        orch = FormalVerificationOrchestrator(
            target_path=tmp_path,
            output_dir=output_dir,
            on_event=emitter,
        )
        # Pre-set IDs so the orchestrator skips creating duplicate DB rows.
        orch._run_id = run_id
        orch._target_id = target_id

        orch.run(iterations)
    except Exception as exc:
        import traceback
        emitter("error", {"message": str(exc), "trace": traceback.format_exc()})
        db.update_run_status(run_id, "failed")
    finally:
        # Clean up temp file
        try:
            os.remove(tmp_path)
            os.rmdir(os.path.dirname(tmp_path))
        except Exception:
            pass


@router.get("/", summary="List all runs")
@router.get("", include_in_schema=False)
async def list_runs():
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    rows = await asyncio.to_thread(
        lambda: client.table("verification_runs").select(
            "id, target_id, iterations, status, total_verifications, "
            "verified_count, violated_count, error_count, started_at, completed_at"
        ).order("started_at", desc=True).execute()
    )
    return {"runs": rows.data}


@router.get("/{run_id}", summary="Get run status")
async def get_run(run_id: str):
    client = db._get_client()
    if not client:
        raise HTTPException(status_code=503, detail="Database unavailable")

    try:
        rows = await asyncio.to_thread(
            lambda: client.table("verification_runs").select("*").eq("id", run_id).execute()
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database temporarily unavailable: {e}")
    if not rows.data:
        raise HTTPException(status_code=404, detail="Run not found")
    return rows.data[0]
