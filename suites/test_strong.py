"""The same four tests, each with the rule it exists to protect.

The rules come first. If one is broken, the test stops before the snapshot,
so refreshing the snapshots cannot turn it green.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from syrupy.assertion import SnapshotAssertion


def create_quote(api: httpx.Client, **request: object) -> dict[str, Any]:
    response = api.post("/quotes", json=request)
    assert response.status_code == 201, response.text
    quote: dict[str, Any] = response.json()
    return quote


def test_standard(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    before = datetime.now(UTC)
    quote = create_quote(api, zone="domestic", weight_kg=2)
    after = datetime.now(UTC)
    another = create_quote(api, zone="domestic", weight_kg=2)

    assert quote["quote_id"] != another["quote_id"]
    created_at = datetime.fromisoformat(quote["created_at"])
    assert created_at.utcoffset() == timedelta(0)
    assert before <= created_at <= after
    assert quote == snapshot


def test_heavy(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    at_limit = create_quote(api, zone="domestic", weight_kg=20)
    above_limit = create_quote(api, zone="domestic", weight_kg=20.1)

    assert above_limit["price_cents"] - at_limit["price_cents"] == 1500
    assert above_limit == snapshot


def test_europe(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    domestic = create_quote(api, zone="domestic", weight_kg=2)
    europe = create_quote(api, zone="europe", weight_kg=2)

    assert europe["price_cents"] - domestic["price_cents"] == 1000
    assert europe["delivery_days"] > domestic["delivery_days"]
    assert europe == snapshot


def test_express(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    standard = create_quote(api, zone="domestic", weight_kg=2)
    express = create_quote(api, zone="domestic", weight_kg=2, service="express")

    assert express["service"] == "express"
    assert express["price_cents"] - standard["price_cents"] == 1200
    assert express["delivery_days"] < standard["delivery_days"]
    assert express == snapshot
