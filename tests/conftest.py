"""Shared pytest fixtures."""

import pytest
from seed_crystal import lifecycle as lc
from seed_crystal.audit import LOG


@pytest.fixture(autouse=True)
def _reset_state():
    """Reset module-local stores between tests for isolation."""
    lc.reset()
    LOG.reset()
    yield
    lc.reset()
    LOG.reset()
