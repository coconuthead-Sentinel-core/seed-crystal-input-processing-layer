"""Tests for v0.2.0 parallel dispatcher + SSE event emission."""
import asyncio
import pytest
from seed_crystal.dispatcher import PARALLEL_DISPATCHER
from seed_crystal.streaming import STREAM
from seed_crystal.models import InputEvent, Channel


@pytest.mark.asyncio
async def test_parallel_dispatch_completes_all_seven_layers():
    event = InputEvent(title="parallel test", channel=Channel.INTERNAL)
    envelope = await PARALLEL_DISPATCHER.dispatch(event)
    assert envelope.outcome == "acknowledged"
    assert envelope.master_grid_layer == "L7_RESPONSE"
    layers_seen = {entry["layer"] for entry in envelope.layer_trace}
    assert layers_seen >= {
        "L1_BASELINE", "L2_COORDINATION", "L3_FACT_WORK",
        "L4_DESIGN_WORK", "L5_INTEGRATION", "L6_GOVERNANCE", "L7_RESPONSE",
    }


@pytest.mark.asyncio
async def test_parallel_dispatch_emits_sse_events():
    q = await STREAM.subscribe()
    try:
        event = InputEvent(title="sse test", channel=Channel.INTERNAL)
        await PARALLEL_DISPATCHER.dispatch(event)
        # Drain events from the stream
        events = []
        while not q.empty():
            events.append(q.get_nowait())
        layers = {e["layer"] for e in events}
        # All 7 layers should have emitted at least one event
        assert layers >= {
            "L1_BASELINE", "L2_COORDINATION", "L3_FACT_WORK",
            "L4_DESIGN_WORK", "L5_INTEGRATION", "L6_GOVERNANCE", "L7_RESPONSE",
        }
    finally:
        await STREAM.unsubscribe(q)


@pytest.mark.asyncio
async def test_concurrent_parallel_dispatches():
    """Two events processed in parallel should both complete cleanly."""
    e1 = InputEvent(title="concurrent A", channel=Channel.INTERNAL)
    e2 = InputEvent(title="concurrent B", channel=Channel.HTTP)
    r1, r2 = await asyncio.gather(
        PARALLEL_DISPATCHER.dispatch(e1),
        PARALLEL_DISPATCHER.dispatch(e2),
    )
    assert r1.outcome == "acknowledged"
    assert r2.outcome == "acknowledged"
    assert r1.doc_id != r2.doc_id  # distinct ids
