"""
streaming.py
Seed Crystal v0.2.0 | Server-Sent Events (SSE) emitter for layer-crossing events
=================================================================================

Predicted by INTENT_LEDGER.md Shot 02 — the visual ignition cascade in the
Grok video corresponds to layer crossings being emitted in real time. This
module provides the per-request event stream so a frontend dashboard can
animate the avatar in sync with what the dispatcher is actually doing.

Each subscriber (one per HTTP SSE connection) receives JSON events of shape:

    {"doc_id": "...", "layer": "L3_FACT_WORK", "event": "inspected",
     "timestamp": "2026-...", "detail": {...}}

doc_id: MGP-STREAM-001
zone:   GREEN
"""

from __future__ import annotations
import asyncio
import json
from collections import defaultdict
from typing import AsyncIterator


class EventStream:
    """In-process pub/sub for layer-crossing events. One queue per subscriber."""

    def __init__(self) -> None:
        self._subs: list[asyncio.Queue] = []
        self._lock = asyncio.Lock()

    async def subscribe(self) -> asyncio.Queue:
        async with self._lock:
            q: asyncio.Queue = asyncio.Queue(maxsize=200)
            self._subs.append(q)
            return q

    async def unsubscribe(self, q: asyncio.Queue) -> None:
        async with self._lock:
            if q in self._subs:
                self._subs.remove(q)

    async def emit(self, event: dict) -> None:
        """Push an event to every active subscriber. Drops on full queue."""
        # Snapshot subscribers without holding the lock during put
        async with self._lock:
            subs = list(self._subs)
        for q in subs:
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass  # subscriber too slow; silently drop for that one

    @property
    def subscriber_count(self) -> int:
        return len(self._subs)


# Module-level singleton — same pattern as audit.LOG and dispatcher.DISPATCHER
STREAM = EventStream()


async def sse_format(event: dict) -> str:
    """Format a dict as an SSE event line."""
    return f"data: {json.dumps(event)}\n\n"


async def sse_generator(q: asyncio.Queue, heartbeat_secs: float = 15.0) -> AsyncIterator[str]:
    """
    Async generator yielding SSE-formatted strings from a subscriber queue.
    Sends a heartbeat comment every `heartbeat_secs` to keep the connection alive.
    """
    try:
        while True:
            try:
                event = await asyncio.wait_for(q.get(), timeout=heartbeat_secs)
                yield await sse_format(event)
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"  # SSE comment line, ignored by clients
    except asyncio.CancelledError:
        return
