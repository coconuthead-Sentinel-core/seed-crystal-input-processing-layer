"""Tests for the lifecycle FSM."""

import pytest
from seed_crystal import lifecycle as lc


def test_create_and_initial_stage():
    handle = lc.create("INP-EVENT-001")
    assert handle.stage == lc.Stage.RECEIVED
    assert len(handle.history) == 1


def test_full_forward_progression():
    h = lc.create("INP-EVENT-002")
    h.advance(lc.Stage.CLASSIFIED)
    h.advance(lc.Stage.DISPATCHED)
    h.advance(lc.Stage.ACKNOWLEDGED)
    assert h.stage == lc.Stage.ACKNOWLEDGED
    assert h.is_terminal
    assert len(h.history) == 4


def test_reverse_transition_blocked():
    h = lc.create("INP-EVENT-003")
    h.advance(lc.Stage.CLASSIFIED)
    with pytest.raises(lc.LifecycleError):
        h.advance(lc.Stage.RECEIVED)


def test_skip_transition_blocked():
    h = lc.create("INP-EVENT-004")
    with pytest.raises(lc.LifecycleError):
        h.advance(lc.Stage.DISPATCHED)  # skipping CLASSIFIED


def test_terminal_cannot_advance():
    h = lc.create("INP-EVENT-005")
    h.advance(lc.Stage.CLASSIFIED)
    h.advance(lc.Stage.DISPATCHED)
    h.advance(lc.Stage.ACKNOWLEDGED)
    with pytest.raises(lc.LifecycleError):
        h.advance(lc.Stage.ACKNOWLEDGED)


def test_duplicate_create_blocked():
    lc.create("INP-EVENT-006")
    with pytest.raises(lc.LifecycleError):
        lc.create("INP-EVENT-006")


def test_get_returns_handle():
    lc.create("INP-EVENT-007")
    assert lc.get("INP-EVENT-007") is not None
    assert lc.get("INP-EVENT-MISSING") is None
