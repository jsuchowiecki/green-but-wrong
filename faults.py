"""Defects to plant in the API, so that a test suite can be tested."""

from dataclasses import replace

from parcel_api.pricing import HEAVY_ABOVE_KG, Quote, QuoteRequest, make_quote
from parcel_api.server import Quoter


def heavy_fee_missing(request: QuoteRequest) -> Quote:
    """Heavy parcels are quoted without the heavy fee."""
    return make_quote(
        replace(request, weight_kg=min(request.weight_kg, HEAVY_ABOVE_KG))
    )


def europe_priced_as_domestic(request: QuoteRequest) -> Quote:
    """Parcels to Europe are quoted at the domestic price."""
    quote = make_quote(request)
    domestic = make_quote(replace(request, zone="domestic"))
    return replace(quote, price_cents=domestic.price_cents)


def express_ignored(request: QuoteRequest) -> Quote:
    """Express quotes carry the express label, but the standard price and time."""
    quote = make_quote(replace(request, service="standard"))
    return replace(quote, service=request.service)


def quote_id_reused(request: QuoteRequest) -> Quote:
    """Every quote gets the same id."""
    return replace(make_quote(request), quote_id="00000000-0000-4000-8000-000000000000")


def created_at_frozen(request: QuoteRequest) -> Quote:
    """Every quote claims to be created at the same moment in the past."""
    return replace(make_quote(request), created_at="2026-01-01T00:00:00+00:00")


def delivery_one_day_late(request: QuoteRequest) -> Quote:
    """Every delivery takes one day longer than it should."""
    quote = make_quote(request)
    return replace(quote, delivery_days=quote.delivery_days + 1)


QUOTERS: dict[str, Quoter] = {
    "none": make_quote,
    "heavy-fee-missing": heavy_fee_missing,
    "europe-priced-as-domestic": europe_priced_as_domestic,
    "express-ignored": express_ignored,
    "quote-id-reused": quote_id_reused,
    "created-at-frozen": created_at_frozen,
    "delivery-one-day-late": delivery_one_day_late,
}
