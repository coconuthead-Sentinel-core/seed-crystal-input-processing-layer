"""Tests for v0.2.0 ingress queue + worker pool."""
import asyncio
import pytest
from seed_crystal.ingress import IngressQueue


@pytest.mark.asyncio
async def test_basic_submit_processes_via_handler():
    q = IngressQueue(maxsize=10, worker_count=2)

    async def handler(payload):
        return payload * 2

    q.set_handler(handler)
    await q.start()
    try:
        result = await q.submit(7)
        assert result == 14
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_multiple_concurrent_submissions():
    q = IngressQueue(maxsize=20, worker_count=3)

    async def handler(payload):
        await asyncio.sleep(0.01)
        return payload + 100

    q.set_handler(handler)
    await q.start()
    try:
        # Submit 10 in parallel; workers should process concurrently
        results = await asyncio.gather(*[q.submit(i) for i in range(10)])
        assert sorted(results) == [100 + i for i in range(10)]
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_handler_exception_propagates():
    q = IngressQueue(maxsize=10, worker_count=1)

    async def handler(payload):
        raise ValueError("boom")

    q.set_handler(handler)
    await q.start()
    try:
        with pytest.raises(ValueError, match="boom"):
            await q.submit("anything")
    finally:
        await q.stop()


@pytest.mark.asyncio
async def test_status_attributes():
    q = IngressQueue(maxsize=5, worker_count=2)
    assert q.qsize == 0
    assert q.worker_count == 0  # not started
    assert not q.is_running

    async def handler(p):
        return p

    q.set_handler(handler)
    await q.start()
    try:
        assert q.is_running
        assert q.worker_count == 2
    finally:
        await q.stop()
        assert not q.is_running


@pytest.mark.asyncio
async def test_double_start_is_idempotent():
    q = IngressQueue(maxsize=5, worker_count=1)

    async def handler(p):
        return p

    q.set_handler(handler)
    await q.start()
    await q.start()  # should not double up workers
    try:
        assert q.worker_count == 1
    finally:
        await q.stop()
