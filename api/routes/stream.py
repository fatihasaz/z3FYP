"""
GET /api/runs/{run_id}/stream
Server-Sent Events endpoint — streams live pipeline events to the UI.

Event types pushed by the orchestrator:
  run_start        data: {target, iterations}
  iteration_start  data: {iteration, total}
  agent_start      data: {agent, name}
  agent_complete   data: {agent, name, summary?}
  error            data: {message, trace?}
  run_complete     data: {run_id, total, verified, violated, errors}

The stream closes automatically when it receives run_complete or error.
"""

import asyncio
import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from api import state

_HEARTBEAT_INTERVAL = 15  # seconds between keep-alive pings
_MAX_WAIT = 300            # max seconds to keep an idle stream open


async def _event_generator(run_id: str):
    offset = 0
    elapsed = 0.0

    while elapsed < _MAX_WAIT:
        events = state.get_events(run_id)

        # Flush any buffered events the client hasn't seen yet
        while offset < len(events):
            evt = events[offset]
            offset += 1
            payload = json.dumps({"run_id": run_id, **evt})
            yield f"data: {payload}\n\n"

            # Terminal events — close the stream
            if evt.get("type") in ("run_complete", "error"):
                return

        # Wait for new events (suspends cheaply, no polling spin)
        arrived = await state.wait_for_new(run_id, timeout=_HEARTBEAT_INTERVAL)
        if not arrived:
            # Send a keep-alive comment so the connection doesn't time out
            yield ": ping\n\n"
            elapsed += _HEARTBEAT_INTERVAL
        # else: loop back and flush new events immediately


router_sse = APIRouter(prefix="/api/runs", tags=["stream"])


@router_sse.get("/{run_id}/stream", summary="SSE live event stream for a run")
async def stream_run(run_id: str):
    """
    Connect here to receive real-time pipeline events via Server-Sent Events.
    If the run already completed, all buffered events are replayed instantly.
    If the run_id is unknown, an empty stream is returned.
    """
    return StreamingResponse(
        _event_generator(run_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disable nginx buffering
        },
    )
