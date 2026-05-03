"""
lifecycle.py
Seed Crystal | Input Lifecycle Finite-State Machine
====================================================

Every input that crosses the boundary moves through this FSM:

    RECEIVED → CLASSIFIED → DISPATCHED → ACKNOWLEDGED

Transitions are guarded — no skipping, no reverse moves.

doc_id: MGP-LIFECYCLE-001
zone:   GREEN
"""

from __future__ import annotations
from enum import Enum
from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Optional


class Stage(str, Enum):
    RECEIVED     = "RECEIVED"
    CLASSIFIED   = "CLASSIFIED"
    DISPATCHED   = "DISPATCHED"
    ACKNOWLEDGED = "ACKNOWLEDGED"


# Allowed forward transitions
_ALLOWED = {
    Stage.RECEIVED:     {Stage.CLASSIFIED},
    Stage.CLASSIFIED:   {Stage.DISPATCHED},
    Stage.DISPATCHED:   {Stage.ACKNOWLEDGED},
    Stage.ACKNOWLEDGED: set(),  # terminal
}


class LifecycleError(Exception):
    """Raised when a stage transition is not allowed."""


@dataclass
class Lifecycle:
    """Tracks the lifecycle of a single input."""
    doc_id:    str
    stage:     Stage = Stage.RECEIVED
    history:   list[tuple[Stage, str]] = field(default_factory=list)

    def __post_init__(self):
        if not self.history:
            self.history.append((self.stage, _now()))

    def advance(self, target: Stage) -> "Lifecycle":
        """Move to `target`. Raises LifecycleError if disallowed."""
        if target not in _ALLOWED[self.stage]:
            raise LifecycleError(
                f"cannot advance {self.doc_id} from {self.stage.value} → {target.value}; "
                f"allowed: {sorted(s.value for s in _ALLOWED[self.stage])}"
            )
        self.stage = target
        self.history.append((target, _now()))
        return self

    @property
    def is_terminal(self) -> bool:
        return not _ALLOWED[self.stage]

    def to_dict(self) -> dict:
        return {
            "doc_id":  self.doc_id,
            "stage":   self.stage.value,
            "history": [{"stage": s.value, "timestamp": ts} for s, ts in self.history],
        }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


# Process-local lifecycle store (swap for DB in production)
_LIFECYCLES: dict[str, Lifecycle] = {}


def create(doc_id: str) -> Lifecycle:
    if doc_id in _LIFECYCLES:
        raise LifecycleError(f"lifecycle already exists for {doc_id}")
    lc = Lifecycle(doc_id=doc_id)
    _LIFECYCLES[doc_id] = lc
    return lc


def get(doc_id: str) -> Optional[Lifecycle]:
    return _LIFECYCLES.get(doc_id)


def all_lifecycles() -> list[Lifecycle]:
    return list(_LIFECYCLES.values())


def reset() -> None:
    """Test helper — clear all in-memory lifecycles."""
    _LIFECYCLES.clear()
