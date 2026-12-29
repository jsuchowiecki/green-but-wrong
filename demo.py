"""Plant defects in the API and see which test suite notices.

Run it with: uv run demo.py
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from faults import QUOTERS

ROOT = Path(__file__).parent
SUITES = ("weak", "strong")
ROW = "{:<24}{:<10}{:<10}{}"


@dataclass(frozen=True)
class Result:
    fault: str
    suite: str
    before_refresh: frozenset[str]
    after_refresh: frozenset[str]

    @property
    def verdict(self) -> str:
        if self.fault == "none":
            return "false alarm" if self.before_refresh else "correct"
        if not self.before_refresh:
            return "MISSED"
        if not self.after_refresh:
            return "seen, then approved by the refresh"
        return "caught"


def failing_tests(
    suites: Path, suite: str, fault: str, *options: str
) -> frozenset[str]:
    """Run one suite in its own pytest process and return the tests that failed."""
    command = [sys.executable, "-m", "pytest", f"test_{suite}.py", f"--fault={fault}"]
    # Settings from the caller's shell must not change what the demo shows.
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_")}
    run = subprocess.run(
        [*command, "-rfE", "--color=no", "-p", "no:cacheprovider", *options],
        cwd=suites,
        env=env | {"PYTHONPATH": str(ROOT), "COLUMNS": "200"},
        capture_output=True,
        text=True,
        check=False,
    )
    lines = run.stdout.splitlines()
    failed = frozenset(
        line.split("::")[1].split()[0] for line in lines if line.startswith("FAILED ")
    )
    # A suite that crashed did not catch anything, so it must not look like a catch.
    broken = any(line.startswith("ERROR ") for line in lines)
    if broken or run.returncode != (1 if failed else 0):
        message = f"pytest did not run normally:\n{run.stdout}{run.stderr}"
        raise RuntimeError(message)
    return failed


def examine(fault: str, suite: str) -> Result:
    """Test the faulty API, refresh the snapshots as if in a hurry, test again."""
    with TemporaryDirectory() as directory:
        # Work on a copy, so the approved snapshots in the repository stay as they are.
        suites = Path(directory, "suites")
        shutil.copytree(ROOT / "suites", suites)
        (suites / "pytest.ini").write_text("[pytest]\n")

        before = failing_tests(suites, suite, fault)
        failing_tests(suites, suite, fault, "--snapshot-update")
        after = failing_tests(suites, suite, fault)
    return Result(fault, suite, before, after)


def examine_all() -> Iterator[Result]:
    pairs = [(fault, suite) for fault in QUOTERS for suite in SUITES]
    with ThreadPoolExecutor() as pool:
        yield from pool.map(lambda pair: examine(*pair), pairs)


def main() -> None:
    print(ROW.format("Planted defect", "Suite", "Result", "After --snapshot-update"))
    for result in examine_all():
        print(
            ROW.format(
                result.fault if result.suite == SUITES[0] else "",
                result.suite,
                "red" if result.before_refresh else "green",
                f"{'red' if result.after_refresh else 'green':<8}{result.verdict}",
            )
        )


if __name__ == "__main__":
    main()
