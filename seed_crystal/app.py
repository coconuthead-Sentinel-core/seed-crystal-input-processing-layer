"""
app.py
Seed Crystal | FastAPI Application Entry Point
================================================

The HTTP surface of the seed crystal. Every request crosses this app
and is processed through the Master Grid 7-layer execution contract.

doc_id: MGP-APP-001
zone:   GREEN

Run:
    uvicorn seed_crystal.app:app --reload
    open http://localhost:8000/docs
"""

from __future__ import annotations
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from . import lifecycle as lc
from .audit import LOG
from .dispatcher import DISPATCHER, PARALLEL_DISPATCHER
from .master_grid import describe_contract
from .models import (
    InputEvent, GlyphInput, OutcomeEnvelope,
    Channel, ArtifactType, generate_doc_id,
)
from .parsers.glyph import translate as glyph_translate, ParseError
from .streaming import STREAM, sse_generator
from .ingress import INGRESS


app = FastAPI(
    title="Seed Crystal — Input Processing Layer",
    version="0.2.0",
    description=(
        "Root of the integrated Master Grid platform. Every input crosses "
        "the 7-layer execution contract: L1 Baseline → L7 Response. "
        "v0.2.0 adds: SSE streaming of layer crossings (/input/event/stream), "
        "parallel dispatch (L3+L4+L6 concurrent via asyncio.gather), and an "
        "ingress queue (asyncio.Queue + worker pool) so requests land while "
        "prior ones are still processing."
    ),
)


# ── v0.2.0 lifecycle ──────────────────────────────────────────────────
async def _ensure_ingress() -> None:
    """Lazy-init the ingress queue on first use (avoids TestClient lifespan issues)."""
    if not INGRESS.is_running:
        INGRESS.set_handler(PARALLEL_DISPATCHER.dispatch)
        await INGRESS.start()


# ── HEALTH + INTROSPECTION ────────────────────────────────────────────
@app.get("/healthz", tags=["meta"])
def healthz() -> dict:
    return {"status": "ok", "service": "seed-crystal", "version": "0.1.0"}


@app.get("/master-grid/contract", tags=["meta"])
def master_grid_contract() -> dict:
    """Inspect the 7-layer execution contract this service enforces."""
    return {"contract": describe_contract()}


# ── INPUT ENDPOINTS ───────────────────────────────────────────────────
@app.post("/input/event", response_model=OutcomeEnvelope, tags=["input"])
async def post_event(event: InputEvent) -> OutcomeEnvelope:
    """
    Accept any input event. Drives it through all 7 Master Grid layers.
    Returns the L7 response envelope including layer trace.
    """
    return await DISPATCHER.dispatch(event)


@app.post("/input/glyph", response_model=OutcomeEnvelope, tags=["input"])
async def post_glyph(payload: GlyphInput) -> OutcomeEnvelope:
    """
    Accept a glyph DSL expression. Parses with Glyphic Codex parser
    and dispatches the parsed result.
    """
    try:
        function_form = glyph_translate(payload.expression)
    except ParseError as e:
        raise HTTPException(status_code=422, detail=f"glyph DSL parse error: {e}")

    event = InputEvent(
        title         = payload.title or f"glyph: {payload.expression[:50]}",
        channel       = Channel.GLYPH_DSL,
        artifact_type = ArtifactType.GLYPH,
        payload       = {
            "expression":   payload.expression,
            "function_form": function_form,
        },
        tags          = payload.tags + ["glyph_dsl", "parsed"],
    )
    return await DISPATCHER.dispatch(event)


# ── INSPECTION ENDPOINTS ──────────────────────────────────────────────
@app.get("/input/lifecycle/{doc_id}", tags=["inspect"])
def get_lifecycle(doc_id: str) -> dict:
    handle = lc.get(doc_id)
    if handle is None:
        raise HTTPException(status_code=404, detail=f"no lifecycle for {doc_id}")
    return handle.to_dict()


@app.get("/input/audit", tags=["inspect"])
def get_audit(doc_id: str | None = None, limit: int = 100) -> dict:
    """
    Read the immutable audit log. Optionally filter by doc_id.
    """
    entries = LOG.for_doc(doc_id) if doc_id else LOG.all()
    return {"count": len(entries), "entries": entries[-limit:]}


@app.get("/input/lifecycles", tags=["inspect"])
def list_lifecycles() -> dict:
    items = [h.to_dict() for h in lc.all_lifecycles()]
    return {"count": len(items), "lifecycles": items}


# ── v0.2.0 ENDPOINTS ──────────────────────────────────────────────────
@app.post("/input/event/parallel", response_model=OutcomeEnvelope, tags=["v0.2.0"])
async def post_event_parallel(event: InputEvent) -> OutcomeEnvelope:
    """
    v0.2.0: process via parallel dispatcher (L3+L4+L6 concurrent).
    Emits SSE events for each layer crossing on the /input/event/stream channel.
    """
    return await PARALLEL_DISPATCHER.dispatch(event)


@app.post("/input/event/queued", response_model=OutcomeEnvelope, tags=["v0.2.0"])
async def post_event_queued(event: InputEvent) -> OutcomeEnvelope:
    """
    v0.2.0: enqueue the event into the ingress queue and await result.
    Multiple in-flight requests are processed by the worker pool concurrently.
    """
    await _ensure_ingress()
    try:
        result = await INGRESS.submit(event, timeout=30.0)
        return result  # type: ignore[return-value]
    except Exception as e:
        raise HTTPException(503, f"ingress submit failed: {e}")


@app.get("/input/event/stream", tags=["v0.2.0"])
async def stream_events():
    """
    v0.2.0: Server-Sent Events stream of every layer crossing across ALL
    in-flight requests. Connect with EventSource() in the browser, or
    `curl -N http://.../input/event/stream` from CLI.
    """
    q = await STREAM.subscribe()
    async def cleanup_gen():
        try:
            async for chunk in sse_generator(q):
                yield chunk
        finally:
            await STREAM.unsubscribe(q)
    return StreamingResponse(cleanup_gen(), media_type="text/event-stream")


@app.get("/input/ingress/status", tags=["v0.2.0"])
async def ingress_status() -> dict:
    """v0.2.0: ingress queue depth + worker count + stream subscriber count."""
    await _ensure_ingress()
    return {
        "queue_depth":           INGRESS.qsize,
        "worker_count":          INGRESS.worker_count,
        "running":               INGRESS.is_running,
        "stream_subscribers":    STREAM.subscriber_count,
    }


# ── ROOT ──────────────────────────────────────────────────────────────
@app.get("/", tags=["meta"])
def root() -> JSONResponse:
    return JSONResponse({
        "service":      "Seed Crystal — Input Processing Layer",
        "role":         "root of the integrated Master Grid platform",
        "swagger_url":  "/docs",
        "endpoints":    [
            "POST /input/event",
            "POST /input/glyph",
            "GET  /input/lifecycle/{doc_id}",
            "GET  /input/lifecycles",
            "GET  /input/audit",
            "GET  /master-grid/contract",
            "GET  /healthz",
            "POST /input/event/parallel        (v0.2.0)",
            "POST /input/event/queued          (v0.2.0)",
            "GET  /input/event/stream          (v0.2.0 SSE)",
            "GET  /input/ingress/status        (v0.2.0)",
        ],
    })
