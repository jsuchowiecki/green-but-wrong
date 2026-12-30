"""Four tests that look reasonable and approve almost anything.

Do not copy these. Each one is compared with its namesake in test_strong.py.
"""

import httpx
from syrupy.assertion import SnapshotAssertion


def test_standard(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    response = api.post("/quotes", json={"zone": "domestic", "weight_kg": 2})

    assert response.status_code == 201
    assert response.json() == snapshot


def test_heavy(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    response = api.post("/quotes", json={"zone": "domestic", "weight_kg": 25})

    assert response.status_code == 201
    assert response.json() == snapshot


def test_europe(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    response = api.post("/quotes", json={"zone": "europe", "weight_kg": 2})

    assert response.status_code == 201
    assert response.json() == snapshot


def test_express(api: httpx.Client, snapshot: SnapshotAssertion) -> None:
    response = api.post(
        "/quotes", json={"zone": "domestic", "weight_kg": 2, "express": True}
    )

    assert response.status_code == 201
    assert response.json() == snapshot
