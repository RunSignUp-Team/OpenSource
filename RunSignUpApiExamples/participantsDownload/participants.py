"""Usage: python3 participants.py RACE_ID EVENT_ID[,EVENT_ID...]"""
import json
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

if len(sys.argv) != 3:
    sys.exit(__doc__)
race_id, event_ids = sys.argv[1:]
credentials = json.loads(Path(__file__).with_name("credentials.json").read_text(encoding="utf-8"))
page_size = 2500  # The most that the API allows now. A lower limit works too.
participants = []
page = 1

# Get pages until one is empty
while True:
    query = urlencode({
        **credentials["params"],
        "format": "json",
        "event_id": event_ids,
        "page": page,
        "results_per_page": page_size,
        "supports_nb": "T",
        "include_questions": "T",
    })
    url = f"https://api.runsignup.com/rest/race/{race_id}/participants?{query}"
    try:
        with urlopen(Request(url, headers=credentials["headers"]), timeout=60) as response:
            data = json.load(response)
    except HTTPError as error:
        sys.exit(f"Request failed (HTTP {error.code}): {error.read().decode(errors='replace')}")

    # Errors can arrive with HTTP status 200, so check the body as well
    if "error" in data:
        sys.exit(f"Request failed: {json.dumps(data)}")

    # The response is a list with one entry per event
    rows = [row for event in data for row in event.get("participants") or []]
    if not rows:
        break
    participants += rows
    page += 1

Path("participants.json").write_text(json.dumps(participants, indent=2), encoding="utf-8")
print(f"Saved {len(participants)} participants to participants.json")
