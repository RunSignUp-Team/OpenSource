"""Run the commands in README.md on made-up participants, and check the CSV files.

Usage: python3 tests/test_to_csv.py

Skips the tools that are not installed.
"""
import csv
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent
COMMANDS = re.findall(r"`((?:node|python3|pwsh|powershell|jq) [^`]*to[-_]csv\.[^`]*)`", (EXAMPLES / "README.md").read_text(encoding="utf-8"))
COMMANDS = [command for command in COMMANDS if "test_" not in command]
OTHER_SYSTEM = "pwsh" if os.name == "nt" else "powershell"  # Windows comes with powershell. Other systems have pwsh.
COMMANDS = [command for command in COMMANDS if command.split()[0] != OTHER_SYSTEM]
if os.name == "nt":  # The README says to use py
    COMMANDS = [re.sub(r"^python3 ", "py ", command) for command in COMMANDS]


def one(question_id, text, answer):
    """A question with one answer, as the API sends it."""
    return {"question_id": question_id, "question_text": text, "response": answer}


def several(question_id, text, *answers):
    """A question that allows several answers, as the API sends it."""
    return {"question_id": question_id, "question_text": text, "responses": list(answers), "response_ids": [1] * len(answers)}


class ConvertTest(unittest.TestCase):
    def convert(self, participants, check):
        """Convert the participants with every tool, and pass the rows to check()."""
        for command in COMMANDS:
            with self.subTest(command), tempfile.TemporaryDirectory() as folder:
                if not shutil.which(command.split()[0]):
                    self.skipTest(f"{command.split()[0]} is not installed")
                for file in EXAMPLES.glob("to*csv.*"):
                    shutil.copy(file, folder)
                (Path(folder) / "participants.json").write_text(json.dumps(participants), encoding="utf-8")
                result = subprocess.run(command, shell=True, cwd=folder, timeout=120,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
                self.assertEqual(result.returncode, 0, result.stdout.decode(errors="replace"))
                data = (Path(folder) / "participants.csv").read_bytes()
                self.assertTrue(data.startswith(b"\xef\xbb\xbf"), "Excel needs the byte order mark")
                text = data.decode("utf-8-sig").replace("\r\n", "\n")
                check(list(csv.DictReader(text.splitlines(keepends=True))))

    def check_questions(self, people, expected):
        """Convert people with these question_responses, and compare each person's answers by column."""
        participants = [{"id": n, **({} if questions is None else {"question_responses": questions})}
                        for n, questions in enumerate(people)]
        prefix = "question_responses."
        self.convert(participants, lambda rows: self.assertEqual(
            [{name[len(prefix):]: value for name, value in row.items() if name.startswith(prefix)} for row in rows], expected))

    def test_readme_has_every_converter(self):
        self.assertEqual(len(COMMANDS), 4, COMMANDS)

    def test_sample(self):
        def check(rows):
            grades = [(row["user.first_name"], row["question_responses.Q2 Grade"]) for row in rows]
            self.assertEqual(grades, [("Ana", "10th"), ("Ben", ""), ("Zoë", "9th"), ("Sam", "")])

        self.convert(json.loads((EXAMPLES / "participants.sample.json").read_text(encoding="utf-8")), check)

    def test_other_values(self):
        self.convert([{"id": 1, "bib": None, "paid": True, "fee": 1.5, "user": {"name": 'Zoë "Z", Jr.', "city": "東京"}},
                      {"id": 2, "bib": 7, "paid": False, "fee": 0, "user": {"name": "Two\nlines"}, "addons": [{"name": "Shirt"}]}],
                     lambda rows: self.assertEqual(rows, [
                         {"id": "1", "bib": "", "paid": "true", "fee": "1.5", "user.name": 'Zoë "Z", Jr.', "user.city": "東京",
                          "addons.0.name": ""},
                         {"id": "2", "bib": "7", "paid": "false", "fee": "0", "user.name": "Two\nlines", "user.city": "",
                          "addons.0.name": "Shirt"}]))

    def test_question_with_one_answer(self):
        self.check_questions([[one(1, "School", "High")]], [{"Q1 School": "High"}])

    def test_question_with_several_answers(self):
        self.check_questions([[several(1, "Shirts", "S", "M, tall")]], [{"Q1 Shirts": "S; M, tall"}])

    def test_question_with_one_answer_in_a_list(self):
        self.check_questions([[several(2, "Grade", "10th")]], [{"Q2 Grade": "10th"}])

    def test_same_question_as_response_and_responses(self):
        self.check_questions([[one(1, "School", "High")], [several(1, "School", "High", "Middle")]],
                             [{"Q1 School": "High"}, {"Q1 School": "High; Middle"}])

    def test_skipped_question_does_not_shift_the_others(self):
        self.check_questions([[one(1, "School", "High"), several(2, "Grade", "10th"), one(3, "Staff", "No")],
                              [one(1, "School", "None"), one(3, "Staff", "Yes")]],
                             [{"Q1 School": "High", "Q2 Grade": "10th", "Q3 Staff": "No"},
                              {"Q1 School": "None", "Q2 Grade": "", "Q3 Staff": "Yes"}])

    def test_questions_in_a_different_order(self):
        self.check_questions([[one(1, "School", "High"), one(3, "Staff", "No")],
                              [one(3, "Staff", "Yes"), one(1, "School", "None")]],
                             [{"Q1 School": "High", "Q3 Staff": "No"}, {"Q1 School": "None", "Q3 Staff": "Yes"}])

    def test_question_that_only_a_later_person_was_asked(self):
        self.check_questions([[one(1, "School", "None")], [one(1, "School", "High"), one(2, "Grade", "9th")]],
                             [{"Q1 School": "None", "Q2 Grade": ""}, {"Q1 School": "High", "Q2 Grade": "9th"}])

    def test_people_without_questions(self):
        self.check_questions([None, [], [one(1, "School", "High")]],
                             [{"Q1 School": ""}, {"Q1 School": ""}, {"Q1 School": "High"}])

    def test_race_without_questions(self):
        self.check_questions([None, []], [{}, {}])

    def test_six_questions(self):
        self.check_questions([[one(n, f"Question {n}", f"Answer {n}") for n in range(1, 7)]],
                             [{f"Q{n} Question {n}": f"Answer {n}" for n in range(1, 7)}])

    def test_two_questions_with_the_same_text(self):
        self.check_questions([[one(1, "Name", "Ana"), one(2, "Name", "Ben")]], [{"Q1 Name": "Ana", "Q2 Name": "Ben"}])

    def test_special_characters_in_questions_and_answers(self):
        self.check_questions([[one(1, 'School, or "none"?', 'Zoë\'s "best", 東京\nline 2')]],
                             [{'Q1 School, or "none"?': 'Zoë\'s "best", 東京\nline 2'}])

    def test_empty_answers(self):
        self.check_questions([[one(1, "School", ""), one(2, "Grade", None), several(3, "Shirts")]],
                             [{"Q1 School": "", "Q2 Grade": "", "Q3 Shirts": ""}])


if __name__ == "__main__":
    unittest.main()
