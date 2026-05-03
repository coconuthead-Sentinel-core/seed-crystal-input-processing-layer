"""
master_grid.py
Seed Crystal | Master Grid 7-Layer Execution Contract
======================================================

Codifies the SQA Master System Grid execution contract — the discipline
contract every input crosses on its way through the platform.

Lineage:
  AI_Memory_Core/Claude AI/Complete code base/codex_skills/
      sqa-master-system-grid/SKILL.md
        │
        ▼
  THIS FILE — runtime instantiation of the 7-layer contract

Layers:
    L1 BASELINE      — Restate objective, constraints, lifecycle stage
    L2 COORDINATION  — Define done, surfaces, validation strategy
    L3 FACT WORK     — Inspect files, configs, schemas, tests, docs
    L4 DESIGN WORK   — Compare viable approaches; choose smallest defensible
    L5 INTEGRATION   — Keep docs, contracts, implementation, tests aligned
    L6 GOVERNANCE    — Safety, security, privacy, compliance, hallucination
    L7 RESPONSE      — Report outcome, files, rationale, validation, risks

doc_id: MGP-CONTRACT-001
zone:   GREEN
"""

from __future__ import annotations
from enum import Enum
from typing import Callable, TypeVar, Any
from functools import wraps
from dataclasses import dataclass


class Layer(str, Enum):
    """The seven layers of the Master Grid execution contract."""
    L1_BASELINE     = "L1_BASELINE"
    L2_COORDINATION = "L2_COORDINATION"
    L3_FACT_WORK    = "L3_FACT_WORK"
    L4_DESIGN_WORK  = "L4_DESIGN_WORK"
    L5_INTEGRATION  = "L5_INTEGRATION"
    L6_GOVERNANCE   = "L6_GOVERNANCE"
    L7_RESPONSE     = "L7_RESPONSE"

    @property
    def role(self) -> str:
        return _LAYER_ROLES[self]


_LAYER_ROLES = {
    Layer.L1_BASELINE:     "Restate objective, constraints, lifecycle stage",
    Layer.L2_COORDINATION: "Define done, surfaces, validation strategy",
    Layer.L3_FACT_WORK:    "Inspect files, configs, schemas, tests, docs",
    Layer.L4_DESIGN_WORK:  "Compare viable approaches; choose smallest defensible",
    Layer.L5_INTEGRATION:  "Keep docs, contracts, implementation, tests aligned",
    Layer.L6_GOVERNANCE:   "Safety, security, privacy, compliance, hallucination",
    Layer.L7_RESPONSE:     "Report outcome, files, rationale, validation, risks",
}


# Canonical layer order (used for traversal)
LAYER_ORDER = [
    Layer.L1_BASELINE,
    Layer.L2_COORDINATION,
    Layer.L3_FACT_WORK,
    Layer.L4_DESIGN_WORK,
    Layer.L5_INTEGRATION,
    Layer.L6_GOVERNANCE,
    Layer.L7_RESPONSE,
]


@dataclass(frozen=True)
class LayerTrace:
    """An audit-trace entry showing which layer handled what."""
    layer: Layer
    description: str
    timestamp: str  # ISO8601


F = TypeVar("F", bound=Callable[..., Any])


def contract(layer: Layer) -> Callable[[F], F]:
    """
    Decorator: tag a function with the Master Grid layer it implements.

    Usage:
        @contract(Layer.L3_FACT_WORK)
        def inspect_event(event): ...

    The tag is queryable via fn.master_grid_layer for introspection
    and for the audit log.
    """
    def decorator(fn: F) -> F:
        @wraps(fn)
        def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)
        wrapper.master_grid_layer = layer  # type: ignore[attr-defined]
        return wrapper  # type: ignore[return-value]
    return decorator


def describe_contract() -> dict:
    """Introspection: return the full 7-layer contract as a dict."""
    return {
        layer.value: {"order": i + 1, "role": layer.role}
        for i, layer in enumerate(LAYER_ORDER)
    }
