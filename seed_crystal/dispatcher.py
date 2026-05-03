"""
dispatcher.py
Seed Crystal | Central Event Dispatcher (THE GOLDEN GLOW)
==========================================================

The amber light at the center of the seed-crystal image. Every input,
once classified and routed, passes through here for final dispatch.

Responsibilities:
  - L1 → L7 traversal of the Master Grid contract
  - Lifecycle advancement (RECEIVED → ACKNOWLEDGED)
  - Audit-log emission at every layer crossing
  - Outcome envelope construction (L7 RESPONSE)

doc_id: MGP-DISPATCHER-001
zone:   GREEN
"""

from __future__ import annotations
from typing import Any
from .models import InputEvent, OutcomeEnvelope, generate_doc_id, Channel
from .master_grid import Layer, contract, LAYER_ORDER
from . import lifecycle as lc
from .audit import LOG
from .router import get_handler


@contract(Layer.L1_BASELINE)
def _baseline(event: InputEvent) -> str:
    """Assign a doc_id if missing; record baseline. Returns final doc_id."""
    if event.doc_id is None:
        event.doc_id = generate_doc_id(prefix="INP", subtype=event.artifact_type.value.upper()[:6])
    LOG.record(
        event.doc_id, Layer.L1_BASELINE.value, "baseline_assigned",
        title=event.title, channel=event.channel.value,
        artifact_type=event.artifact_type.value, zone=event.zone.value,
    )
    lc.create(event.doc_id)
    return event.doc_id


@contract(Layer.L2_COORDINATION)
def _coordinate(doc_id: str, event: InputEvent) -> None:
    """Define done = ACKNOWLEDGED; surfaces = the registered handlers."""
    LOG.record(
        doc_id, Layer.L2_COORDINATION.value, "done_state_set",
        target_stage=lc.Stage.ACKNOWLEDGED.value,
        validation_strategy="schema + lifecycle FSM + audit",
    )


@contract(Layer.L3_FACT_WORK)
def _inspect(doc_id: str, event: InputEvent) -> dict[str, Any]:
    """Inspect: surface basic facts about the event."""
    facts = {
        "title_len":      len(event.title),
        "tag_count":      len(event.tags),
        "payload_keys":   sorted(event.payload.keys()),
        "cognitive_load": event.cognitive_load,
        "zone":           event.zone.value,
    }
    LOG.record(doc_id, Layer.L3_FACT_WORK.value, "inspected", **facts)
    lc.get(doc_id).advance(lc.Stage.CLASSIFIED)
    return facts


@contract(Layer.L4_DESIGN_WORK)
async def _route(doc_id: str, event: InputEvent) -> dict[str, Any]:
    """Route to the per-channel handler."""
    handler = get_handler(event.channel)
    result = await handler(event)
    LOG.record(doc_id, Layer.L4_DESIGN_WORK.value, "routed",
               channel=event.channel.value, handler=handler.__name__)
    return result


@contract(Layer.L5_INTEGRATION)
def _integrate(doc_id: str, route_result: dict[str, Any]) -> None:
    """Hand off to downstream — for now, simulate via audit emission."""
    LOG.record(doc_id, Layer.L5_INTEGRATION.value, "integrated",
               downstream="audit_log", route_result=route_result)
    lc.get(doc_id).advance(lc.Stage.DISPATCHED)


@contract(Layer.L6_GOVERNANCE)
def _govern(doc_id: str, event: InputEvent) -> list[str]:
    """Run governance checks. Returns list of risks (empty = clean)."""
    risks: list[str] = []
    # Basic governance: no PII keywords in titles, no over-large payload
    if any(k in event.title.lower() for k in ("password", "secret", "ssn", "token")):
        risks.append("possible_pii_in_title")
    if len(str(event.payload)) > 100_000:
        risks.append("payload_exceeds_100kb")
    if event.cognitive_load >= 8 and event.zone != event.zone.GREEN:
        risks.append("zone_load_misalignment")
    LOG.record(doc_id, Layer.L6_GOVERNANCE.value, "governed", risks=risks)
    return risks


@contract(Layer.L7_RESPONSE)
def _respond(
    doc_id: str,
    event: InputEvent,
    facts: dict[str, Any],
    route_result: dict[str, Any],
    risks: list[str],
) -> OutcomeEnvelope:
    """Build the L7 response envelope."""
    lc.get(doc_id).advance(lc.Stage.ACKNOWLEDGED)
    LOG.record(doc_id, Layer.L7_RESPONSE.value, "responded",
               outcome="acknowledged", risk_count=len(risks))
    audit_entries = LOG.for_doc(doc_id)
    return OutcomeEnvelope(
        doc_id            = doc_id,
        outcome           = "acknowledged",
        master_grid_layer = Layer.L7_RESPONSE.value,
        lifecycle_stage   = lc.Stage.ACKNOWLEDGED.value,
        files             = [],
        rationale         = (
            f"Input on channel {event.channel.value} processed through "
            f"all 7 Master Grid layers; {len(risks)} risk(s) flagged."
        ),
        validation        = {"layers_crossed": len(LAYER_ORDER), "facts": facts, "route": route_result},
        risks             = risks,
        next_step         = None if not risks else "review_risks_before_persistence",
        layer_trace       = [
            {"layer": e["master_grid_layer"], "event": e["event"], "timestamp": e["timestamp"]}
            for e in audit_entries
        ],
    )


# ── PUBLIC ENTRY POINT ────────────────────────────────────────────────
class Dispatcher:
    """Drives an InputEvent through all 7 Master Grid layers."""

    async def dispatch(self, event: InputEvent) -> OutcomeEnvelope:
        doc_id       = _baseline(event)
        _coordinate(doc_id, event)
        facts        = _inspect(doc_id, event)
        route_result = await _route(doc_id, event)
        _integrate(doc_id, route_result)
        risks        = _govern(doc_id, event)
        return _respond(doc_id, event, facts, route_result, risks)


# Module-level singleton
DISPATCHER = Dispatcher()


# ── v0.2.0 PARALLEL DISPATCHER ────────────────────────────────────────
import asyncio


class ParallelDispatcher:
    """
    v0.2.0 dispatcher that fires L3 (inspect), L4 (route), and L6 (govern)
    in parallel via asyncio.gather() — predicted by INTENT_LEDGER Shot 03's
    visual lateral spread / fan-out.

    L1 + L2 still happen sequentially (they establish doc_id + done state).
    L5 + L7 happen sequentially after the parallel group (integration depends
    on route_result; response depends on everything).

    Emits SSE events at every layer crossing via streaming.STREAM if available.
    """

    async def dispatch(self, event: InputEvent) -> OutcomeEnvelope:
        # Late import to avoid hard dependency
        try:
            from .streaming import STREAM
            stream = STREAM
        except Exception:
            stream = None

        async def _emit(layer: str, evt: str, **detail: Any) -> None:
            if stream is None:
                return
            from datetime import datetime, timezone
            await stream.emit({
                "doc_id":    event.doc_id or "<pending>",
                "layer":     layer,
                "event":     evt,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "detail":    detail,
            })

        # L1 BASELINE (sequential)
        doc_id = _baseline(event)
        await _emit(Layer.L1_BASELINE.value, "baseline_assigned", title=event.title)

        # L2 COORDINATION (sequential)
        _coordinate(doc_id, event)
        await _emit(Layer.L2_COORDINATION.value, "done_state_set")

        # L3 + L4 + L6 IN PARALLEL — the visual fan-out of Shot 03
        async def _l3() -> dict[str, Any]:
            f = _inspect(doc_id, event)
            await _emit(Layer.L3_FACT_WORK.value, "inspected", facts_count=len(f))
            return f

        async def _l4() -> dict[str, Any]:
            r = await _route(doc_id, event)
            await _emit(Layer.L4_DESIGN_WORK.value, "routed", channel=event.channel.value)
            return r

        async def _l6() -> list[str]:
            risks = _govern(doc_id, event)
            await _emit(Layer.L6_GOVERNANCE.value, "governed", risks=risks)
            return risks

        facts, route_result, risks = await asyncio.gather(_l3(), _l4(), _l6())

        # L5 INTEGRATION (depends on route_result, must come after parallel group)
        _integrate(doc_id, route_result)
        await _emit(Layer.L5_INTEGRATION.value, "integrated")

        # L7 RESPONSE (sequential, final)
        envelope = _respond(doc_id, event, facts, route_result, risks)
        await _emit(Layer.L7_RESPONSE.value, "responded",
                    outcome=envelope.outcome, risk_count=len(risks))

        return envelope


PARALLEL_DISPATCHER = ParallelDispatcher()
