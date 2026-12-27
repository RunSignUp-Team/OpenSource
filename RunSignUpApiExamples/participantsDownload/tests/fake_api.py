"""A small copy of GET /race/:race_id/participants. It has one race, 123, with the events in made_up_people.py."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from made_up_people import PARTICIPANTS

# Characters that need encoding in a URL show whether the examples encode them
KEY, SECRET, V2_KEY, V2_SECRET = "test+key", "test&secret", "test-v2-key", "test-v2-secret"
CALLER, PASSWORD = "1.test-token", "test-password"


class FakeApi(BaseHTTPRequestHandler):
    limit = 2500

    def do_GET(self):
        url = urlparse(self.path)
        # The real API can also send errors with HTTP status 200
        body = self.respond(url.path, {name: values[0] for name, values in parse_qs(url.query).items()})
        body = (body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def respond(self, path, query):
        def error(code, message):
            return {"error": {"error_code": code, "error_msg": message}}

        if (query.get("rsu_api_reg"), self.headers.get("X-RSU-API-REG-SECRET")) != (CALLER, PASSWORD):
            return error(17, "Invalid API caller credentials.")
        legacy = (query.get("api_key"), query.get("api_secret")) == (KEY, SECRET)
        v2 = (query.get("rsu_api_key"), self.headers.get("X-RSU-API-SECRET")) == (V2_KEY, V2_SECRET)
        if not legacy and not v2:
            return error(6, "Key authentication failed")
        if path != "/rest/race/123/participants":
            return error(7, "Permission Denied")

        event_ids = query["event_id"].split(",")
        size = min(int(query.get("results_per_page", 50)), self.limit)
        start = (int(query.get("page", 1)) - 1) * size
        rows = [row for event_id in event_ids for row in PARTICIPANTS[event_id]][start:start + size]
        if query.get("format") == "csv":
            return "Registration ID\n" + "".join(f"{row['registration_id']}\n" for row in rows)
        return [{"event": {"event_id": int(event_id)},
                 "participants": [row for row in rows if row["event_id"] == int(event_id)]} for event_id in event_ids]

    def log_message(self, *args):
        pass


def create_server():
    """Return a server that only this computer can reach, on a free port."""
    return ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
