from __future__ import annotations

from decimal import Decimal

import pytest

from app.llm.names import normalize_model_name
from app.llm.usage import estimate_cost_usd


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("openrouter:nvidia/nemotron-3.5-lightning:free", "nvidia/nemotron-3.5-lightning:free"),
        ("openrouter:baidu/ernie-5.5-flash-preview:free", "baidu/ernie-5.5-flash-preview:free"),
        ("anthropic/claude-haiku-5.5", "anthropic/claude-haiku-5.5"),
        ("  openrouter:openai/gpt-5-nano  ", "openai/gpt-5-nano"),
    ],
)
def test_normalize_model_name(raw: str, expected: str) -> None:
    assert normalize_model_name(raw) == expected


def test_free_models_cost_nothing() -> None:
    for model in (
        "nvidia/nemotron-3.5-lightning:free",
        "openrouter:nvidia/nemotron-3.5-lightning:free",
        "baidu/ernie-5.5-flash-preview:free",
    ):
        assert estimate_cost_usd(model, 100_000, 10_000) == Decimal("0.000000")


def test_paid_model_cost() -> None:
    # 1 M tokens entrée + 1 M sortie à 0,10 / 0,50 $ => 0,60 $
    assert estimate_cost_usd("anthropic/claude-haiku-5.5", 1_000_000, 1_000_000) == Decimal(
        "0.600000"
    )


def test_unknown_model_uses_high_fallback() -> None:
    assert estimate_cost_usd("inconnu/modele", 1_000_000, 0) == Decimal("1.000000")


def test_resolve_model_name_strips_provider_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.llm.models import resolve_model_name

    class FakeSettings:
        llm_model_cheap = "openrouter:foo/bar:free"
        llm_model_strong = "openrouter:baz/qux:free"

    monkeypatch.setattr("app.llm.models.get_settings", lambda: FakeSettings())
    assert resolve_model_name("cheap") == "foo/bar:free"
    assert resolve_model_name("strong") == "baz/qux:free"
