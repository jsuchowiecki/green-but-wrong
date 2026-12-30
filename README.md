# Green but wrong

A passing test is a claim. This repository shows how that claim can be false,
and what it takes to notice.

It contains a small HTTP API that quotes parcel deliveries, and two pytest
suites for it. Both use [Syrupy](https://github.com/syrupy-project/syrupy)
snapshots, and both are green. Then a script plants defects in the API, one at a
time, and runs both suites again.

## Run it

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which
fetches Python and the locked dependencies.

```shell
uv run demo.py
```

```text
Planted defect              Suite     Result    After --snapshot-update
none                        weak      green     green   correct
                            strong    green     green   correct
heavy-fee-missing           weak      red       green   seen, then approved by the refresh
                            strong    red       red     caught
europe-priced-as-domestic   weak      red       green   seen, then approved by the refresh
                            strong    red       red     caught
express-ignored             weak      green     green   MISSED
                            strong    red       red     caught
quote-id-reused             weak      green     green   MISSED
                            strong    red       red     caught
created-at-frozen           weak      green     green   MISSED
                            strong    red       red     caught
delivery-one-day-late       weak      red       green   seen, then approved by the refresh
                            strong    red       green   seen, then approved by the refresh
```

The last column answers one question: if someone in a hurry refreshes the
snapshots to get a green build, does the defect get through?

## What each defect shows

**`heavy-fee-missing` and `europe-priced-as-domestic`: a refresh approves
whatever it finds.** The weak suite sees the wrong price. After
`--snapshot-update`, the wrong price is the expected one. The strong suite also
states the rules: a parcel above 20 kg costs 15.00 EUR more, and Europe costs
10.00 EUR more. No refresh changes that.

**`express-ignored`: the test never tested express.** The weak test sends
`"express": true`, but the API expects `"service": "express"` and ignores fields
it does not know. The test has compared a standard quote with a standard quote
since the day it was written. It cannot fail when express breaks. The evidence
was in [its snapshot](suites/__snapshots__/test_weak.ambr) all along:
`'service': 'standard'`. The strong test compares both services and requires
express to cost 12.00 EUR more and arrive sooner.

**`quote-id-reused` and `created-at-frozen`: a hidden field is an unchecked
field.** The id and the creation time change on every call, so both suites store
only their types. That keeps the snapshots stable. It also hides an id that never
changes and a clock that has stopped. The strong test asks for two quotes and
requires two ids. It also requires the creation time to fall between the start
and the end of the request.

**`delivery-one-day-late`: the strong suite has a limit too.** No rule states the
exact number of days, so only the snapshot knows it, and a refresh approves the
defect. Assertions protect the rules someone wrote down. For everything else, a
person has to read the difference before updating.

## Rules to take from this

1. State the rule in an assertion. Let the snapshot watch the rest.
2. Put the assertions before the snapshot, so a response that breaks a rule is
   never recorded.
3. Prove that the test entered the mode it is named after.
4. When a snapshot hides a field, check that field another way.
5. Read the whole difference and name its cause before refreshing.
6. Break the code on purpose. A test that stays green has told you what it checks.

## Look inside

| Path | What it is |
| --- | --- |
| [`suites/test_weak.py`](suites/test_weak.py) | Four tests that look reasonable |
| [`suites/test_strong.py`](suites/test_strong.py) | The same four, with the rules added |
| [`faults.py`](faults.py) | The planted defects |
| [`demo.py`](demo.py) | Runs every suite against every defect |
| [`parcel_api/`](parcel_api) | The API, on Python's standard library |
| [`tests/`](tests) | Checks the API, and every row of the table above |

To see one failure in full:

```shell
uv run pytest suites/test_strong.py --fault express-ignored
```

To run all the checks:

```shell
uv run pytest
uv run ruff check
uv run ruff format --check
uv run mypy .
```

## Limits

- The defects were chosen to make a point. The table does not measure how good
  either suite is in general. A mutation testing tool would plant defects without
  knowing the tests.
- When a rule fails, the test stops before its snapshot. Syrupy then calls that
  snapshot unused, and `--snapshot-update` deletes it. The build stays red, and
  Git has the old version. The demo works on a temporary copy, so it never
  changes the snapshots here.

## About

This is a companion to a case study by Jędrzej Suchowiecki about trusting API
tests. The API, its prices and its defects are invented, and nothing here comes
from an employer's code or data.

## License

[MIT](LICENSE)
