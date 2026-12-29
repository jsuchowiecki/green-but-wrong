from collections.abc import Iterator

import httpx
import pytest
from syrupy.assertion import SnapshotAssertion
from syrupy.matchers import path_type

from faults import QUOTERS
from parcel_api.server import running_server


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--fault",
        choices=list(QUOTERS),
        default="none",
        help="plant this defect in the API before testing it",
    )


@pytest.fixture(scope="session")
def api(pytestconfig: pytest.Config) -> Iterator[httpx.Client]:
    quoter = QUOTERS[pytestconfig.getoption("--fault")]
    with (
        running_server(quoter) as url,
        # trust_env=False: a proxy set on the machine must not see local calls.
        httpx.Client(base_url=url, trust_env=False) as client,
    ):
        yield client


@pytest.fixture
def snapshot(snapshot: SnapshotAssertion) -> SnapshotAssertion:
    """Record the type, not the value, of the fields that change on every call."""
    return snapshot.with_defaults(
        matcher=path_type({"quote_id": (str,), "created_at": (str,)})
    )
