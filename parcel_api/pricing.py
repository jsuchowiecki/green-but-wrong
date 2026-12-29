"""Pricing rules. Every number here is invented."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

type Zone = Literal["domestic", "europe"]
type Service = Literal["standard", "express"]

BASE_PRICE_CENTS: dict[Zone, int] = {"domestic": 900, "europe": 1900}
STANDARD_DAYS: dict[Zone, int] = {"domestic": 3, "europe": 6}
EXPRESS_DAYS: dict[Zone, int] = {"domestic": 1, "europe": 2}

EXPRESS_FEE_CENTS = 1200
HEAVY_FEE_CENTS = 1500
HEAVY_ABOVE_KG = 20
MAX_WEIGHT_KG = 30


@dataclass(frozen=True)
class QuoteRequest:
    zone: Zone
    weight_kg: float
    service: Service = "standard"


@dataclass(frozen=True)
class Quote:
    quote_id: str
    created_at: str
    service: Service
    price_cents: int
    currency: str
    delivery_days: int


def make_quote(request: QuoteRequest) -> Quote:
    price = BASE_PRICE_CENTS[request.zone]
    days = STANDARD_DAYS[request.zone]

    if request.weight_kg > HEAVY_ABOVE_KG:
        price += HEAVY_FEE_CENTS
    if request.service == "express":
        price += EXPRESS_FEE_CENTS
        days = EXPRESS_DAYS[request.zone]

    return Quote(
        quote_id=str(uuid4()),
        created_at=datetime.now(UTC).isoformat(),
        service=request.service,
        price_cents=price,
        currency="EUR",
        delivery_days=days,
    )
