# Convert participants from JSON to CSV

Turns the JSON from [`GET /race/:race_id/participants`](https://runsignup.com/API/race/:race_id/participants/GET) into a
spreadsheet, including the answers to custom questions.

## Why not ask the API for CSV?

`format=csv` is fine if you only need the basics, such as names, contact details, bib numbers and teams. It leaves out these,
even if you ask for them:

| Only in JSON | Parameter |
| --- | --- |
| Question responses (`question_responses`) | `include_questions=T` |
| Registration add-ons | `include_registration_addons=T` |
| Memberships (`participant_memberships`) | `include_memberships=T` |
| Details of multiple signed waivers (`signed_waiver_details`) | `include_multiple_waivers=T` |

## Run it

Save the participants as `participants.json`: one list of people, joined from every event and page. To try it without your own
data, copy the sample:

| macOS, Linux | Windows |
| --- | --- |
| `cp participants.sample.json participants.json` | `copy participants.sample.json participants.json` |

Then run one of these. They all save the same rows and columns to `participants.csv`:

| | Command | Needs |
| --- | --- | --- |
| Node.js, all systems | `node to-csv.mjs` | Node.js 18+ |
| Python, all systems | `python3 to_csv.py` (Windows: `py`) | Python 3.8+ |
| PowerShell, Windows | `powershell -ExecutionPolicy Bypass -File to-csv.ps1` | Nothing else on Windows 10 or 11 |
| PowerShell, macOS and Linux | `pwsh -File to-csv.ps1` | [PowerShell 7+](https://aka.ms/powershell) |
| jq, all systems | `jq -r -f to-csv.jq participants.json > participants.csv` | [jq](https://jqlang.org/download/) |

On Windows, run the jq command in Command Prompt, because Windows PowerShell re-encodes redirected output.
`-ExecutionPolicy Bypass` lets PowerShell run the script, for that one run only.

## How questions work

Match answers by `question_id`, not by position. People who were not asked a question do not have it in their list, so the
rest move up. Here Ben was not asked for his grade, so his second answer is about something else:

```json
{"first_name": "Ana", "question_responses": [
  {"question_id": 1, "question_text": "School", "response": "High", "response_id": 11},
  {"question_id": 2, "question_text": "Grade", "responses": ["10th"], "response_ids": [21]},
  {"question_id": 3, "question_text": "Staff", "response": "No"}
]}
{"first_name": "Ben", "question_responses": [
  {"question_id": 1, "question_text": "School", "response": "None", "response_id": 13},
  {"question_id": 3, "question_text": "Staff", "response": "Yes"}
]}
```

- An answer comes as `response`, or as a list called `responses`. The same question can use either.
- A list can hold a single answer.
- Some questions have no `response_id`, and some people have no `question_responses`.

The converters give each question one column, named by its ID and text, such as `question_responses.Q2 Grade`. They put `; `
between several answers.

## Good to know

- Other nested values get a column each, such as `user.address.city`. Lists other than questions, such as add-ons, are still
  numbered by position.
- Participants type some of these values themselves. Spreadsheets treat a value that starts with `=`, `+`, `-` or `@` as a
  formula, so be careful with files from people you do not know.
- The files contain personal details. Git ignores them here, but store and share them with care.

## Test it

The tests run the commands above on made-up participants, so they need no RunSignup account:

| macOS, Linux | Windows |
| --- | --- |
| `python3 tests/test_to_csv.py` | `py tests\test_to_csv.py` |

See [tests/README.md](tests/README.md) for more.
