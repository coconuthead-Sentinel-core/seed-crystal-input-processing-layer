"""
models.py
Seed Crystal | Pydantic Models + NLCA 10-Field Metadata
========================================================

Every input event entering the platform is shaped by these models.
The 10-field metadata schema is borrowed directly from Neural Lattice
Cognitive Architecture (NLCA) so emitted envelopes can be POSTed to
NLCA's /api/documents endpoint without translation.

doc_id: MGP-MODELS-001
zone:   GREEN
"""

from __future__ import annotations
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator
import re


# ── NLCA-COMPATIBLE ENUMS ─────────────────────────────────────────────
class Zone(str, Enum):
    GREEN  = "GREEN"   # cognitive load 7–10 (high)
    YELLOW = "YELLOW"  # cognitive load 4–6 (medium)
    RED    = "RED"     # cognitive load 1–3 (low / archived)


class Status(str, Enum):
    DRAFT     = "DRAFT"
    ACTIVE    = "ACTIVE"
    TESTING   = "TESTING"
    ARCHIVED  = "ARCHIVED"
    REFERENCE = "REFERENCE"


class ArtifactType(str, Enum):
    EVENT     = "event"
    GLYPH     = "glyph"
    DOCUMENT  = "document"
    SIGNAL    = "signal"
    QUERY     = "query"
    COMMAND   = "command"


class Channel(str, Enum):
    """The 'columns' of the seed crystal — each parallel ingest channel."""
    HTTP       = "http"
    GLYPH_DSL  = "glyph_dsl"
    FILESYSTEM = "filesystem"
    WEBHOOK    = "webhook"
    INTERNAL   = "internal"


# ── DOC_ID VALIDATION (matches NLCA regex) ────────────────────────────
DOC_ID_PATTERN = re.compile(r"^[A-Z]{3,4}-[A-Z]{3,6}-[0-9]{3}$")


def validate_doc_id(doc_id: str) -> str:
    if not DOC_ID_PATTERN.match(doc_id):
        raise ValueError(
            f"doc_id must match {DOC_ID_PATTERN.pattern}; got {doc_id!r}"
        )
    return doc_id


# ── INPUT EVENT MODEL ─────────────────────────────────────────────────
class InputEvent(BaseModel):
    """The shape every input takes once it has crossed the boundary."""
    doc_id:         Optional[str]   = Field(None, description="Auto-generated if omitted; matches NLCA regex")
    title:          str             = Field(..., min_length=1, max_length=200)
    channel:        Channel         = Channel.HTTP
    artifact_type:  ArtifactType    = ArtifactType.EVENT
    zone:           Zone            = Zone.YELLOW
    cognitive_load: int             = Field(5, ge=1, le=10)
    payload:        dict[str, Any]  = Field(default_factory=dict)
    tags:           list[str]       = Field(default_factory=list)
    dependencies:   list[str]       = Field(default_factory=list)
    status:         Status          = Status.ACTIVE
    timestamp:      str             = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    protocol:       str             = "Onset_Omega_1"

    @field_validator("doc_id")
    @classmethod
    def _check_doc_id(cls, v):
        if v is None:
            return v
        return validate_doc_id(v)

    @field_validator("zone")
    @classmethod
    def _check_zone_load_alignment(cls, v, info):
        # Soft alignment — warn-only behavior could be added; keep model permissive
        return v


# ── GLYPH DSL EVENT MODEL ─────────────────────────────────────────────
class GlyphInput(BaseModel):
    """A glyph DSL expression entering through the dedicated channel."""
    expression: str = Field(..., min_length=1, max_length=2000)
    title:      Optional[str] = None
    tags:       list[str] = Field(default_factory=list)


# ── OUTCOME ENVELOPE (L7 RESPONSE CONTRACT) ───────────────────────────
class OutcomeEnvelope(BaseModel):
    """
    The L7 RESPONSE shape — every endpoint returns this. Mirrors the
    SQA Master System Grid L7 contract: outcome, files, rationale,
    validation, risks, next.
    """
    doc_id:            str
    outcome:           str                                = Field(..., description="One-line result")
    master_grid_layer: str                                = Field(..., description="Final layer that handled it")
    lifecycle_stage:   str                                = Field(..., description="Final lifecycle stage")
    files:             list[str]                          = Field(default_factory=list)
    rationale:         str                                = ""
    validation:        dict[str, Any]                     = Field(default_factory=dict)
    risks:             list[str]                          = Field(default_factory=list)
    next_step:         Optional[str]                      = None
    layer_trace:       list[dict[str, str]]               = Field(default_factory=list)
    timestamp:         str                                = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ── DOC_ID GENERATION ─────────────────────────────────────────────────
_doc_id_counters: dict[str, int] = {}


def generate_doc_id(prefix: str = "INP", subtype: str = "EVENT") -> str:
    """
    Generate a NLCA-compatible doc_id like 'INP-EVENT-001'.
    Counter is per (prefix, subtype). Process-local — for production,
    swap to a DB-backed sequence.
    """
    prefix  = prefix.upper()[:4]
    subtype = subtype.upper()[:6]
    key = f"{prefix}-{subtype}"
    _doc_id_counters[key] = _doc_id_counters.get(key, 0) + 1
    return f"{key}-{_doc_id_counters[key]:03d}"
