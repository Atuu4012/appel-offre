"""Estimation locale des coûts LLM (OpenRouter, USD par million de tokens).

Sert de garde-fou immédiat ; la comptabilité définitive est écrite dans
`llm_usage` à partir des tokens retournés par les SDK.

Les modèles `:free` ont un prix nul mais des quotas OpenRouter plus stricts :
ils sont adaptés au développement et aux tests, pas au traitement en masse.
"""

from __future__ import annotations

from decimal import Decimal

from app.llm.names import normalize_model_name

# USD par million de tokens : (entrée, sortie)
MODEL_PRICES: dict[str, tuple[Decimal, Decimal]] = {
    # Modèles par défaut (gratuits sur OpenRouter)
    "nvidia/nemotron-3.5-lightning:free": (Decimal("0"), Decimal("0")),
    "baidu/ernie-5.5-flash-preview:free": (Decimal("0"), Decimal("0")),
    # Alternatives payantes
    "anthropic/claude-haiku-5.5": (Decimal("0.10"), Decimal("0.50")),
    "mistralai/mistral-large-2512": (Decimal("0.50"), Decimal("1.50")),
    "openai/gpt-5-nano": (Decimal("0.05"), Decimal("0.40")),
    "openai/gpt-5-mini": (Decimal("0.25"), Decimal("2.00")),
    "openai/gpt-5.1": (Decimal("1.25"), Decimal("10.00")),
}

# Prix de repli volontairement élevé : un modèle inconnu doit déclencher une alerte
# de budget plutôt que passer inaperçu.
FALLBACK_PRICE = (Decimal("1"), Decimal("3"))


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> Decimal:
    input_price, output_price = MODEL_PRICES.get(normalize_model_name(model), FALLBACK_PRICE)
    cost = (Decimal(input_tokens) * input_price + Decimal(output_tokens) * output_price) / Decimal(
        1_000_000
    )
    return cost.quantize(Decimal("0.000001"))
