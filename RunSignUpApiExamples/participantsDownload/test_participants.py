"""Run the commands in README.md against a fake API with made-up participants.

Usage: python3 test_participants.py

Needs no RunSignup account, and only this computer can reach the fake API. Skips the tools that are not installed.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SOURCE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
API = "https://api.runsignup.com/rest"

# Characters that need encoding in a URL show whether the examples encode them
KEY, SECRET, V2_KEY, V2_SECRET = "test+key", "test&secret", "test-v2-key", "test-v2-secret"
CALLER, PASSWORD = "1.test-token", "test-password"

EVENTS = {"456": 6000, "789": 10, "2500": 2500, "0": 0}  # Event ID: number of participants
PARTICIPANTS = {event_id: [{
    "registration_id": int(event_id) * 10000 + n,
    "event_id": int(event_id),
    "bib_num": None if n % 5 == 0 else n,
    "user": {"first_name": "Zoë", "last_name": 'O\'Test, "Jr."', "address": {"city": "Sampletown"}},
    "question_responses": [{"question_id": 1, "response": "Yes"}] if n % 3 == 0 else [],
} for n in range(count)] for event_id, count in EVENTS.items()}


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


def readme_commands():
    """Return the commands in the README's section for this system."""
    text = (SOURCE / "README.md").read_text(encoding="utf-8")
    section = text.split(f"<summary><b>{'Windows' if WINDOWS else 'macOS and Linux'}</b></summary>")[1].split("</details>")[0]
    return [line for block in re.findall(r"```\w+\n(.*?)```", section, flags=re.S) for line in block.splitlines()]


COMMANDS = readme_commands()
SETUP = [command for command in COMMANDS if command.startswith(("cp ", "copy ", "chmod "))]
CURL = [command for command in COMMANDS if command.startswith("curl")]
DOWNLOAD = [command for command in COMMANDS if re.search(r"participants\.(mjs|py|php|sh|ps1) ", command)]


class DownloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}/rest"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        """Copy the examples, point the copies at the fake API, and fill in the fake credentials."""
        FakeApi.limit = 2500
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        for file in [*SOURCE.glob("participants.*"), *SOURCE.glob("*.sample.*")]:
            if file.suffix not in (".csv", ".json") or ".sample" in file.name:
                shutil.copy(file, self.folder)
        for file in self.folder.glob("participants.*"):
            self.replace(file.name, {API: self.base_url})
        for command in SETUP:
            self.assertEqual(self.run_command(command).returncode, 0, command)
        for name in ("curl.cfg", "credentials.json"):
            self.replace(name, {"YOUR_API_KEY": KEY, "YOUR_API_SECRET": SECRET,
                                "YOUR_CALLER_TOKEN": CALLER, "YOUR_CALLER_PASSWORD": PASSWORD})

    def replace(self, name, changes):
        text = (self.folder / name).read_text(encoding="utf-8")
        for old, new in changes.items():
            text = text.replace(old, new)
        (self.folder / name).write_text(text, encoding="utf-8")

    def run_command(self, command):
        tool = command.split()[0]
        for needed in [tool, "curl", "jq"] if tool == "sh" else [tool]:
            if needed != "copy" and not shutil.which(needed):  # copy is part of Command Prompt, not a program
                self.skipTest(f"{needed} is not installed")
        result = subprocess.run(command.replace(API, self.base_url), shell=True, cwd=self.folder, timeout=120,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                env={**os.environ, "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"})
        result.stdout = result.stdout.decode("utf-8", errors="replace")
        for secret in (SECRET, "test%26secret", V2_SECRET, PASSWORD):
            self.assertNotIn(secret, result.stdout, f"{command} printed a secret")
        return result

    def check_downloads(self, *event_ids):
        """Download these events with every tool, and compare the people with what the API has."""
        expected = [row for event_id in event_ids for row in PARTICIPANTS[event_id]]
        for command in DOWNLOAD:
            with self.subTest(command):
                (self.folder / "participants.json").unlink(missing_ok=True)
                result = self.run_command(re.sub(r'"?\b456\b"?', f'"{",".join(event_ids)}"', command))
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn(f"Saved {len(expected)} participants", result.stdout)
                actual = json.loads((self.folder / "participants.json").read_text(encoding="utf-8"))
                actual.sort(key=lambda row: row["registration_id"])
                self.assertTrue(actual == sorted(expected, key=lambda row: row["registration_id"]), "The people differ")

    def test_readme_has_every_example(self):
        self.assertEqual((len(DOWNLOAD), len(CURL)), (4 if WINDOWS else 5, 1), COMMANDS)

    def test_several_pages(self):
        self.check_downloads("456")

    def test_several_events(self):
        self.check_downloads("456", "789")

    def test_api_limit_is_lower_than_requested(self):
        FakeApi.limit = 1000
        self.check_downloads("456", "789")

    def test_last_page_is_exactly_full(self):
        self.check_downloads("2500")

    def test_no_participants(self):
        self.check_downloads("0")

    def test_v2_key(self):
        self.replace("credentials.json", {f'"api_key": "{KEY}"': f'"rsu_api_key": "{V2_KEY}"',
                                          f'"api_secret": "{SECRET}",': "",
                                          '"headers": {': f'"headers": {{ "X-RSU-API-SECRET": "{V2_SECRET}",'})
        config = (self.folder / "curl.cfg").read_text(encoding="utf-8")
        config = re.sub(r'(?m)^data-urlencode = "api_.*\n', "", config)
        config = re.sub(r"(?m)^# (data-urlencode|header) =", r"\1 =", config)
        (self.folder / "curl.cfg").write_text(config.replace(KEY, V2_KEY).replace(SECRET, V2_SECRET), encoding="utf-8")
        self.check_downloads("789")

    def test_reports_errors(self):
        for name in ("curl.cfg", "credentials.json"):
            self.replace(name, {PASSWORD: "wrong"})
        for command in DOWNLOAD:
            with self.subTest(command):
                result = self.run_command(command)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Invalid API caller credentials", result.stdout)
                self.assertFalse((self.folder / "participants.json").exists())

    def test_curl_saves_first_page_as_csv(self):
        for command in CURL:
            self.assertEqual(self.run_command(command).returncode, 0)
            self.assertEqual(len((self.folder / "participants.csv").read_text(encoding="utf-8").splitlines()), 2501)


if __name__ == "__main__":
    unittest.main()
