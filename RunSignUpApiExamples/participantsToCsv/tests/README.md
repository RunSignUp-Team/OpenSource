# Tests for the CSV converters

They run the commands in [the main README](../README.md) on made-up participants. You need Python 3.8 or later, but no
RunSignup account, credentials or internet connection.

## Run them

From the `participantsToCsv` folder:

| | macOS, Linux | Windows |
| --- | --- | --- |
| All tests | `python3 tests/test_to_csv.py` | `py tests\test_to_csv.py` |
| Show each test | `python3 tests/test_to_csv.py -v` | `py tests\test_to_csv.py -v` |
| One test | `python3 tests/test_to_csv.py ConvertTest.test_six_questions` | `py tests\test_to_csv.py ConvertTest.test_six_questions` |

## Read the result

- **`OK`:** every converter passed.
- **`OK (skipped=...)`:** some tools are not installed, so their converters were not tested. Add `-v` to see which ones.
- **`FAILED`:** the lines above it show the converter that failed, and the expected and actual values.

Most tests cover question responses: skipped questions, a different order, several answers, and `response` or `responses`. The
tests work on copies in a temporary folder, so they do not touch your own `participants.json` or `participants.csv`.
