"""Run the commands in README.md against a fake API with made-up participants.

Usage: python3 tests/test_participants.py

Needs no RunSignup account. Skips the tools that are not installed.
"""
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from fake_api import CALLER, KEY, PASSWORD, SECRET, V2_KEY, V2_SECRET, FakeApi, create_server
from made_up_people import PARTICIPANTS
from readme_commands import COMMANDS, CURL, DOWNLOAD, EXAMPLES, SETUP, WINDOWS

API = "https://api.runsignup.com/rest"


class DownloadTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server()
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
        for file in [*EXAMPLES.glob("participants.*"), *EXAMPLES.glob("*.sample.*")]:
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
