# Tests for the download examples

They run the commands in [the main README](../README.md) against a fake API with made-up participants. You need Python 3.8 or
later, but no RunSignup account, credentials or internet connection.

## Run them

From the `participantsDownload` folder:

| | macOS, Linux | Windows |
| --- | --- | --- |
| All tests | `python3 tests/test_participants.py` | `py tests\test_participants.py` |
| Show each test | `python3 tests/test_participants.py -v` | `py tests\test_participants.py -v` |
| One test | `python3 tests/test_participants.py DownloadTest.test_v2_key` | `py tests\test_participants.py DownloadTest.test_v2_key` |

## Read the result

- **`OK`:** every example passed.
- **`OK (skipped=7)`:** some tools are not installed, so their examples were not tested. Add `-v` to see which ones.
- **`FAILED`:** the lines above it show the command that failed and what it printed.

## Files

| File | Contents |
| --- | --- |
| `test_participants.py` | The tests |
| `fake_api.py` | The fake API, with its fake credentials. It starts and stops with the tests, and only your computer can reach it |
| `made_up_people.py` | The made-up participants |
| `readme_commands.py` | Reads the commands from the main README, so that its instructions are tested too |

The tests work on copies in a temporary folder, so they do not touch your `credentials.json`, `curl.cfg` or downloads.
