"""
ingress.py
Seed Crystal v0.2.0 | Ingress Queue + Worker Pool
==================================================

Predicted by INTENT_LEDGER.md Shot 04 — the comet/sphere arriving from
the LEFT during the system's settling phase implies new requests can land
while the prior cycle is still completing. This module models that with
an asyncio.Queue + a configurable worker pool.

Replaces the synchronous "request -> dispatch -> wait -> respond" pattern
of v0.1.0 with "request -> enqueue -> worker pool processes -> respond".

doc_id: MGP-INGRESS-001
zone:   GREEN
"""

from __future__ import annotations
import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional


@dataclass
class IngressItem:
    """One item in the ingress queue — payload + a future to receive the result."""
    payload: object
    future:  asyncio.Future


class IngressQueue:
    """
    Bounded queue + worker pool. Workers pull items, process via the
    configured async handler, and resolve the per-item future.
    """

    def __init__(self, *, maxsize: int = 100, worker_count: int = 3) -> None:
        self._queue: asyncio.Queue[IngressItem] = asyncio.Queue(maxsize=maxsize)
        self._workers: list[asyncio.Task] = []
        self._handler: Optional[Callable[[object], Awaitable[object]]] = None
        self._worker_count = worker_count
        self._running = False

    def set_handler(self, handler: Callable[[object], Awaitable[object]]) -> None:
        """Set the async handler that workers will call for each item."""
        self._handler = handler

    async def start(self) -> None:
        if self._running or self._handler is None:
            return
        self._running = True
        for i in range(self._worker_count):
            t = asyncio.create_task(self._worker(i), name=f"ingress-worker-{i}")
            self._workers.append(t)

    async def stop(self) -> None:
        self._running = False
        for t in self._workers:
            t.cancel()
        # Drain pending tasks
        for t in self._workers:
            try:
                await t
            except (asyncio.CancelledError, Exception):
                pass
        self._workers.clear()

    async def submit(self, payload: object, *, timeout: Optional[float] = None) -> object:
        """
        Submit an item, await its processed result.
        Raises asyncio.QueueFull if queue is full and put doesn't fit.
        """
        loop = asyncio.get_running_loop()
        future: asyncio.Future = loop.create_future()
        item = IngressItem(payload=payload, future=future)
        if timeout is not None:
            await asyncio.wait_for(self._queue.put(item), timeout=timeout)
        else:
            await self._queue.put(item)
        return await future

    async def _worker(self, worker_id: int) -> None:
        assert self._handler is not None
        while self._running:
            try:
                item = await self._queue.get()
            except asyncio.CancelledError:
                return
            try:
                result = await self._handler(item.payload)
                if not item.future.done():
                    item.future.set_result(result)
            except Exception as e:
                if not item.future.done():
                    item.future.set_exception(e)
            finally:
                self._queue.task_done()

    @property
    def qsize(self) -> int:
        return self._queue.qsize()

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def worker_count(self) -> int:
        return len(self._workers)


# Module-level singleton (matches dispatcher pattern)
INGRESS = IngressQueue()
