"""Hold the README to its word: every row of its table is asserted here."""

from pathlib import Path

import pytest

from demo import Result, examine_all, failing_tests

ALL_TESTS = {"test_standard", "test_heavy", "test_europe", "test_express"}

EXPECTED: dict[tuple[str, str], tuple[set[str], set[str], str]] = {
    ("none", "weak"): (set(), set(), "correct"),
    ("none", "strong"): (set(), set(), "correct"),
    ("heavy-fee-missing", "weak"): (
        {"test_heavy"},
        set(),
        "seen, then approved by the refresh",
    ),
    ("heavy-fee-missing", "strong"): ({"test_heavy"}, {"test_heavy"}, "caught"),
    ("europe-priced-as-domestic", "weak"): (
        {"test_europe"},
        set(),
        "seen, then approved by the refresh",
    ),
    ("europe-priced-as-domestic", "strong"): (
        {"test_europe"},
        {"test_europe"},
        "caught",
    ),
    ("express-ignored", "weak"): (set(), set(), "MISSED"),
    ("express-ignored", "strong"): ({"test_express"}, {"test_express"}, "caught"),
    ("quote-id-reused", "weak"): (set(), set(), "MISSED"),
    ("quote-id-reused", "strong"): ({"test_standard"}, {"test_standard"}, "caught"),
    ("created-at-frozen", "weak"): (set(), set(), "MISSED"),
    ("created-at-frozen", "strong"): ({"test_standard"}, {"test_standard"}, "caught"),
    ("delivery-one-day-late", "weak"): (
        ALL_TESTS,
        set(),
        "seen, then approved by the refresh",
    ),
    ("delivery-one-day-late", "strong"): (
        ALL_TESTS,
        set(),
        "seen, then approved by the refresh",
    ),
}


@pytest.fixture(scope="module")
def results() -> dict[tuple[str, str], Result]:
    return {(result.fault, result.suite): result for result in examine_all()}


def test_every_result_is_expected_here(
    results: dict[tuple[str, str], Result],
) -> None:
    assert set(results) == set(EXPECTED)


@pytest.mark.parametrize(("fault", "suite"), EXPECTED)
def test_outcome(
    results: dict[tuple[str, str], Result], fault: str, suite: str
) -> None:
    before, after, verdict = EXPECTED[fault, suite]

    result = results[fault, suite]

    assert result.before_refresh == before
    assert result.after_refresh == after
    assert result.verdict == verdict


def test_a_crash_is_not_reported_as_a_caught_defect(tmp_path: Path) -> None:
    (tmp_path / "test_weak.py").write_text("import module_that_does_not_exist\n")
    (tmp_path / "conftest.py").write_text(
        "def pytest_addoption(parser):\n    parser.addoption('--fault')\n"
    )

    with pytest.raises(RuntimeError, match="did not run normally"):
        failing_tests(tmp_path, "weak", "none")
