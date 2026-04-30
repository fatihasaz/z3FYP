"""
In-memory event store for SSE streaming.

Each pipeline run gets an append-only list of JSON events.
The SSE endpoint tails this list and streams new entries to the client.
Thread-safe: pipeline runs in a ThreadPoolExecutor thread, appends via
asyncio loop.call_soon_threadsafe so the asyncio event loop is never
touched directly from the worker thread.
"""

import asyncio
from typing import Any, Callable, Dict, List, Optional

# run_id -> ordered list of events (never modified, only appended)
_run_events: Dict[str, List[Dict[str, Any]]] = {}

# run_id -> asyncio.Event that fires whenever a new event is appended
_run_signals: Dict[str, asyncio.Event] = {}


def init_run(run_id: str) -> None:
    """Called once when a run is created."""
    _run_events[run_id] = []
    _run_signals[run_id] = asyncio.Event()


def push(run_id: str, event: Dict[str, Any]) -> None:
    """
    Append an event and wake up any SSE listeners.
    Must be called from the asyncio thread (use push_threadsafe from workers).
    """
    _run_events.setdefault(run_id, []).append(event)
    signal = _run_signals.get(run_id)
    if signal:
        signal.set()
        signal.clear()


def push_threadsafe(
    run_id: str,
    event: Dict[str, Any],
    loop: asyncio.AbstractEventLoop,
) -> None:
    """Append an event from a background thread."""
    loop.call_soon_threadsafe(push, run_id, event)


def get_events(run_id: str) -> List[Dict[str, Any]]:
    return _run_events.get(run_id, [])


async def wait_for_new(run_id: str, timeout: float = 20.0) -> bool:
    """
    Suspend until a new event is pushed for run_id or timeout expires.
    Returns True if a new event arrived, False on timeout.
    """
    signal = _run_signals.get(run_id)
    if not signal:
        return False
    try:
        await asyncio.wait_for(asyncio.shield(signal.wait()), timeout=timeout)
        return True
    except asyncio.TimeoutError:
        return False


def make_emitter(
    run_id: str,
    loop: asyncio.AbstractEventLoop,
) -> Callable[[str, Any], None]:
    """
    Returns a small emit(type, data) function the pipeline can call
    from its worker thread to push structured SSE events.
    """
    def emit(event_type: str, data: Any = None) -> None:
        push_threadsafe(run_id, {"type": event_type, "data": data}, loop)

    return emit
