"""Tests for the central dispatcher (the golden glow)."""

import pytest
from seed_crystal.dispatcher import DISPATCHER
from seed_crystal.models import InputEvent, Channel, ArtifactType, Zone
from seed_crystal.audit import LOG
from seed_crystal import lifecycle as lc


@pytest.mark.asyncio
async def test_dispatch_completes_all_seven_layers():
    event = InputEvent(title="hello", channel=Channel.INTERNAL)
    envelope = await DISPATCHER.dispatch(event)
    assert envelope.outcome == "acknowledged"
    assert envelope.master_grid_layer == "L7_RESPONSE"
    assert envelope.lifecycle_stage == "ACKNOWLEDGED"
    # All 7 layers should appear in the layer trace
    layers_seen = {entry["layer"] for entry in envelope.layer_trace}
    assert layers_seen >= {
        "L1_BASELINE", "L2_COORDINATION", "L3_FACT_WORK",
        "L4_DESIGN_WORK", "L5_INTEGRATION", "L6_GOVERNANCE", "L7_RESPONSE",
    }


@pytest.mark.asyncio
async def test_dispatch_assigns_doc_id_when_missing():
    event = InputEvent(title="auto-id", channel=Channel.HTTP)
    envelope = await DISPATCHER.dispatch(event)
    assert envelope.doc_id.startswith("INP-")
    assert envelope.doc_id.split("-")[-1].isdigit()


@pytest.mark.asyncio
async def test_dispatch_writes_audit_entries():
    event = InputEvent(title="audit test", channel=Channel.HTTP)
    envelope = await DISPATCHER.dispatch(event)
    entries = LOG.for_doc(envelope.doc_id)
    assert len(entries) >= 7  # one per layer minimum


@pytest.mark.asyncio
async def test_governance_flags_pii_in_title():
    event = InputEvent(title="my password is hunter2", channel=Channel.HTTP)
    envelope = await DISPATCHER.dispatch(event)
    assert "possible_pii_in_title" in envelope.risks


@pytest.mark.asyncio
async def test_governance_flags_zone_load_misalignment():
    event = InputEvent(
        title="high load yellow",
        channel=Channel.HTTP,
        cognitive_load=9,
        zone=Zone.YELLOW,
    )
    envelope = await DISPATCHER.dispatch(event)
    assert "zone_load_misalignment" in envelope.risks


@pytest.mark.asyncio
async def test_dispatch_advances_lifecycle_to_terminal():
    event = InputEvent(title="lifecycle test", channel=Channel.HTTP)
    envelope = await DISPATCHER.dispatch(event)
    handle = lc.get(envelope.doc_id)
    assert handle is not None
    assert handle.is_terminal
