import pytest

from app.models.pricing import calculate_cost, lookup_pricing


def test_known_model():
    cost = calculate_cost("gpt-4o", 1_000_000, 0)
    assert cost == pytest.approx(2.50, abs=0.01)


def test_known_model_output():
    cost = calculate_cost("gpt-4o", 0, 1_000_000)
    assert cost == pytest.approx(10.00, abs=0.01)


def test_mixed_tokens():
    cost = calculate_cost("gpt-4o", 1000, 500)
    expected = (1000 * 2.50 + 500 * 10.00) / 1_000_000
    assert cost == pytest.approx(expected, abs=1e-6)


def test_unknown_model_is_reported_unknown():
    assert calculate_cost("some-unknown-model", 1_000_000, 0) is None
    assert lookup_pricing("some-unknown-model") is None


def test_longest_key_wins():
    # "gpt-4o" is also a substring of this name; the longer "gpt-4o-mini" must win.
    cost = calculate_cost("gpt-4o-mini-2024-07-18", 1_000_000, 0)
    assert cost == pytest.approx(0.15, abs=1e-6)
    assert lookup_pricing("gpt-4.1-mini-2025-04-14") == lookup_pricing("gpt-4.1-mini")


def test_fuzzy_match():
    cost = calculate_cost("gpt-4o-2024-08-06", 1_000_000, 0)
    assert cost == pytest.approx(2.50, abs=0.01)


def test_zero_tokens():
    cost = calculate_cost("gpt-4o", 0, 0)
    assert cost == 0.0


def test_claude_model():
    cost = calculate_cost("claude-sonnet-4", 1_000_000, 1_000_000)
    expected = (1_000_000 * 3.00 + 1_000_000 * 15.00) / 1_000_000
    assert cost == pytest.approx(expected, abs=0.01)
