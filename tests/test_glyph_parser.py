"""Tests for the embedded glyph DSL parser."""

import pytest
from seed_crystal.parsers.glyph import translate, parse, ParseError


def test_simple_pipeline():
    assert translate("📥 → ⚙️ → 📤") == "input() → process() → output()"


def test_nested_argument():
    assert translate("❓ → 🔄(📊) → 💬") == "query → resonate(frequencies)(data) → response"


def test_implicit_concat():
    assert translate("💠🔺🌀🧊") == (
        "self.reflect() → transform(input) → expand(fractal) → anchor(memory)"
    )


def test_unknown_glyph_falls_through():
    out = translate("📥 → 🦄 → 📤")
    assert "input()" in out
    assert "output()" in out
    assert "unknown" in out  # the parser marks unknowns


def test_empty_returns_empty_pipeline():
    pipe = parse("")
    assert pipe.chains == []


def test_unmatched_paren_raises():
    with pytest.raises(ParseError):
        translate("📥 → (⚙️ → 📤")
