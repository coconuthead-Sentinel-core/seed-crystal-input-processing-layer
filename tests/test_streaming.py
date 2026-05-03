"""Tests for v0.2.0 SSE streaming module."""
import asyncio
import pytest
from seed_crystal.streaming import EventStream, sse_format, sse_generator


@pytest.mark.asyncio
async def test_subscribe_returns_queue():
    s = EventStream()
    q = await s.subscribe()
    assert isinstance(q, asyncio.Queue)
    assert s.subscriber_count == 1


@pytest.mark.asyncio
async def test_unsubscribe_removes():
    s = EventStream()
    q = await s.subscribe()
    await s.unsubscribe(q)
    assert s.subscriber_count == 0


@pytest.mark.asyncio
async def test_emit_reaches_subscribers():
    s = EventStream()
    q1 = await s.subscribe()
    q2 = await s.subscribe()
    await s.emit({"event": "test", "n": 1})
    e1 = await q1.get()
    e2 = await q2.get()
    assert e1["event"] == "test"
    assert e2["event"] == "test"


@pytest.mark.asyncio
async def test_emit_no_subscribers_does_not_raise():
    s = EventStream()
    await s.emit({"event": "drops_silently"})  # should not raise


@pytest.mark.asyncio
async def test_full_queue_does_not_block_emit():
    s = EventStream()
    q = await s.subscribe()
    # Fill the queue (maxsize=200)
    for i in range(200):
        await s.emit({"i": i})
    # 201st emit should silently drop, not block
    await asyncio.wait_for(s.emit({"i": 200}), timeout=0.5)


@pytest.mark.asyncio
async def test_sse_format_shape():
    out = await sse_format({"a": 1})
    assert out.startswith("data: ")
    assert out.endswith("\n\n")
    assert '"a": 1' in out


@pytest.mark.asyncio
async def test_sse_generator_yields_event_then_heartbeat():
    s = EventStream()
    q = await s.subscribe()
    await s.emit({"hello": "world"})
    gen = sse_generator(q, heartbeat_secs=0.1)
    first = await gen.__anext__()
    assert "hello" in first
    # Next pull will hit timeout and return heartbeat
    second = await asyncio.wait_for(gen.__anext__(), timeout=1.0)
    assert "heartbeat" in second
