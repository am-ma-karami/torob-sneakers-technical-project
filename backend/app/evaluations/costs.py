"""Versioned public Metis tariffs; estimates are never claimed to be wallet debits."""

import json
from decimal import Decimal
from pathlib import Path

PRICING = Path(__file__).resolve().parents[1] / "content/evals/metis-pricing-2026-11-29.json"


def pricing_snapshot(model):
    snapshot = json.loads(PRICING.read_text())
    return snapshot if snapshot["model"] == model else None


def estimate(records, pricing):
    calls = [r for r in records if r.get("status") != "quota"]
    if not calls:
        return dict(amount=0, currency="USD", status="no_provider_calls", unknown_calls=0)
    if pricing is None:
        return dict(amount=None, currency=None, status="tariff_unavailable", unknown_calls=len(calls))
    total = Decimal(0)
    unknown, assumed = 0, 0
    for call in calls:
        inp, out = call.get("input_tokens"), call.get("output_tokens")
        if (
            type(inp) is not int
            or type(out) is not int
            or min(inp, out) < 0
            or call.get("model") != pricing["model"]
        ):
            unknown += 1
            continue
        tier = next(t for t in pricing["tiers"] if t.get("context_max") is None or inp <= t["context_max"])
        cached, written = call.get("cached_input_tokens"), call.get("cache_write_tokens")
        if written is None:
            written = 0  # This application requests no explicit cache creation.
        if (
            type(cached) is not int
            or type(written) is not int
            or min(cached, written) < 0
            or cached + written > inp
        ):
            cached, written = 0, 0
            assumed += 1
        total += Decimal(inp - cached - written) * Decimal(str(tier["input_token"]))
        total += Decimal(cached) * Decimal(str(tier["cached_input_token"]))
        total += Decimal(written) * Decimal(str(tier["cache_write_token"]))
        total += Decimal(out) * Decimal(str(tier["output_token"]))
        total += Decimal(str(pricing["fixed_call"]))
    return dict(
        amount=round(float(total), 10) if not unknown else None,
        known_subtotal=round(float(total), 10),
        currency=pricing["currency"],
        status="estimate",
        unknown_calls=unknown,
        uncached_assumption_calls=assumed,
        source=pricing["source"],
        observed_at=pricing["observed_at"],
        caveat="public_tariff_estimate_not_confirmed_metis_wallet_debit",
    )
