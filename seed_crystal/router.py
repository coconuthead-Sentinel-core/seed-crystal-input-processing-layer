"""
router.py
Seed Crystal | Channel → Handler Routing (L4 Design Work)
==========================================================

Implements the column-array of the seed-crystal visual: each known
channel maps to a handler. Adding a new channel = registering a new
handler. Variable column heights in the image correspond to handlers
of variable depth (some handlers do one inspection, others run a whole
pipeline).

doc_id: MGP-ROUTER-001
zone:   GREEN
"""

from __future__ import annotations
from typing import Callable, Awaitable, Any
from .models import Channel, InputEvent
from .master_grid import contract, Layer


# Type for an async handler: takes an InputEvent, returns the dispatch payload
Handler = Callable[[InputEvent], Awaitable[dict[str, Any]]]


_REGISTRY: dict[Channel, Handler] = {}


def register(channel: Channel) -> Callable[[Handler], Handler]:
    """Decorator to register a handler for a channel."""
    def decorator(fn: Handler) -> Handler:
        _REGISTRY[channel] = fn
        return fn
    return decorator


def get_handler(channel: Channel) -> Handler:
    """Look up the handler. Falls back to the default if not registered."""
    if channel in _REGISTRY:
        return _REGISTRY[channel]
    if Channel.INTERNAL in _REGISTRY:
        return _REGISTRY[Channel.INTERNAL]
    raise KeyError(f"no handler registered for channel {channel.value!r}")


def registered_channels() -> list[str]:
    return sorted(c.value for c in _REGISTRY)


# ── DEFAULT HANDLERS ───────────────────────────────────────────────────
@contract(Layer.L4_DESIGN_WORK)
@register(Channel.HTTP)
async def handle_http(event: InputEvent) -> dict[str, Any]:
    return {
        "channel": "http",
        "payload_keys": sorted(event.payload.keys()),
        "tag_count": len(event.tags),
    }


@contract(Layer.L4_DESIGN_WORK)
@register(Channel.WEBHOOK)
async def handle_webhook(event: InputEvent) -> dict[str, Any]:
    return {
        "channel": "webhook",
        "payload_keys": sorted(event.payload.keys()),
        "external": True,
    }


@contract(Layer.L4_DESIGN_WORK)
@register(Channel.FILESYSTEM)
async def handle_filesystem(event: InputEvent) -> dict[str, Any]:
    path = event.payload.get("path", "")
    return {
        "channel": "filesystem",
        "path": path,
        "exists_check_required": bool(path),
    }


@contract(Layer.L4_DESIGN_WORK)
@register(Channel.INTERNAL)
async def handle_internal(event: InputEvent) -> dict[str, Any]:
    return {"channel": "internal", "received": True}
