"""
audit.py
Seed Crystal | Immutable Audit Log (L6 Governance)
====================================================

Append-only audit log. Every input, transition, and dispatch lands here.

The substrate visual in the seed-crystal image — the fractured
crystalline base under the columns — is implemented by this module.
Every event leaves a permanent layer in the substrate.

doc_id: MGP-AUDIT-001
zone:   GREEN
"""

from __future__ import annotations
from datetime import datetime, timezone
from dataclasses import dataclass, field, asdict
from typing import Any
from threading import Lock


@dataclass(frozen=True)
class AuditEntry:
    """A single immutable audit record."""
    timestamp:        str
    doc_id:           str
    master_grid_layer: str
    event:            str
    detail:           dict[str, Any] = field(default_factory=dict)


class AuditLog:
    """In-memory append-only log. Swap for SQLite in production."""

    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []
        self._lock = Lock()

    def record(
        self,
        doc_id: str,
        master_grid_layer: str,
        event: str,
        **detail: Any,
    ) -> AuditEntry:
        entry = AuditEntry(
            timestamp        = datetime.now(timezone.utc).isoformat(),
            doc_id           = doc_id,
            master_grid_layer = master_grid_layer,
            event            = event,
            detail           = dict(detail),
        )
        with self._lock:
            self._entries.append(entry)
        return entry

    def all(self) -> list[dict]:
        with self._lock:
            return [asdict(e) for e in self._entries]

    def for_doc(self, doc_id: str) -> list[dict]:
        with self._lock:
            return [asdict(e) for e in self._entries if e.doc_id == doc_id]

    def reset(self) -> None:
        """Test helper."""
        with self._lock:
            self._entries.clear()


# Module-level singleton
LOG = AuditLog()
