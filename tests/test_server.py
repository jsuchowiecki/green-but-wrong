"""The API itself has to be right, or the demonstration proves nothing."""

from collections.abc import Iterator
from datetime import datetime, timedelta
from uuid import UUID

import httpx
import pytest

from parcel_api.pricing import make_quote
from parcel_api.server import running_server


@pytest.fixture(scope="module")
def client() -> Iterator[httpx.Client]:
    with (
        running_server(make_quote) as url,
        httpx.Client(base_url=url, trust_env=False) as client,
    ):
        yield client


@pytest.mark.parametrize(
    ("zone", "weight_kg", "service", "price_cents", "delivery_days"),
    [
        ("domestic", 0.1, "standard", 900, 3),
        ("domestic", 20, "standard", 900, 3),
        ("domestic", 20.1, "standard", 2400, 3),
        ("domestic", 30, "express", 3600, 1),
        ("europe", 2, "standard", 1900, 6),
        ("europe", 2, "express", 3100, 2),
    ],
)
def test_quote(
    client: httpx.Client,
    zone: str,
    weight_kg: float,
    service: str,
    price_cents: int,
    delivery_days: int,
) -> None:
    body = {"zone": zone, "weight_kg": weight_kg, "service": service}

    response = client.post("/quotes", json=body)

    assert response.status_code == 201
    quote = response.json()
    assert UUID(quote.pop("quote_id")).version == 4
    created_at = datetime.fromisoformat(quote.pop("created_at"))
    assert created_at.utcoffset() == timedelta(0)
    assert quote == {
        "service": service,
        "price_cents": price_cents,
        "currency": "EUR",
        "delivery_days": delivery_days,
    }


@pytest.mark.parametrize(
    ("body", "error"),
    [
        ("{", "valid JSON"),
        ("[]", "JSON object"),
        ('{"weight_kg": 2}', "zone"),
        ('{"zone": ["domestic"], "weight_kg": 2}', "zone"),
        ('{"zone": "domestic"}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": null}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": true}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": 0}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": NaN}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": 30.1}', "weight_kg"),
        ('{"zone": "domestic", "weight_kg": 2, "service": "slow"}', "service"),
    ],
)
def test_invalid_request(client: httpx.Client, body: str, error: str) -> None:
    response = client.post("/quotes", content=body)

    assert response.status_code == 422
    assert error in response.json()["error"]


def test_unknown_path(client: httpx.Client) -> None:
    assert client.post("/quote", json={}).status_code == 404
