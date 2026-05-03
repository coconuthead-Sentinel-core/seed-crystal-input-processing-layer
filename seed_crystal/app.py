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
from fastapi.responses import JSONResponse

from . import lifecycle as lc
from .audit import LOG
from .dispatcher import DISPATCHER
from .master_grid import describe_contract
from .models import (
    InputEvent, GlyphInput, OutcomeEnvelope,
    Channel, ArtifactType, generate_doc_id,
)
from .parsers.glyph import translate as glyph_translate, ParseError


app = FastAPI(
    title="Seed Crystal — Input Processing Layer",
    version="0.1.0",
    description=(
        "Root of the integrated Master Grid platform. Every input crosses "
        "the 7-layer execution contract: L1 Baseline → L7 Response. "
        "Glyph DSL expressions are accepted natively at /input/glyph."
    ),
)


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
        ],
    })
