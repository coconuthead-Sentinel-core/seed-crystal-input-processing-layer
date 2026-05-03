"""Tests for the Master Grid contract module."""

from seed_crystal.master_grid import (
    Layer, LAYER_ORDER, contract, describe_contract,
)


def test_seven_layers_in_canonical_order():
    assert len(LAYER_ORDER) == 7
    assert LAYER_ORDER[0] == Layer.L1_BASELINE
    assert LAYER_ORDER[-1] == Layer.L7_RESPONSE


def test_every_layer_has_a_role():
    for layer in Layer:
        assert layer.role
        assert isinstance(layer.role, str)


def test_describe_contract_shape():
    desc = describe_contract()
    assert len(desc) == 7
    for v in desc.values():
        assert "order" in v and "role" in v


def test_contract_decorator_tags_function():
    @contract(Layer.L3_FACT_WORK)
    def sample(x):
        return x + 1

    assert sample(1) == 2
    assert sample.master_grid_layer == Layer.L3_FACT_WORK


def test_layer_string_value():
    assert Layer.L1_BASELINE.value == "L1_BASELINE"
    assert Layer.L7_RESPONSE.value == "L7_RESPONSE"
