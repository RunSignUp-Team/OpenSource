"""Reads the commands to test from README.md, so that the instructions are tested too."""
import os
import re
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parent.parent
WINDOWS = os.name == "nt"


def readme_commands():
    """Return the commands in the README's section for this system."""
    text = (EXAMPLES / "README.md").read_text(encoding="utf-8")
    section = text.split(f"<summary><b>{'Windows' if WINDOWS else 'macOS and Linux'}</b></summary>")[1].split("</details>")[0]
    return [line for block in re.findall(r"```\w+\n(.*?)```", section, flags=re.S) for line in block.splitlines()]


COMMANDS = readme_commands()
SETUP = [command for command in COMMANDS if command.startswith(("cp ", "copy ", "chmod "))]
CURL = [command for command in COMMANDS if command.startswith("curl")]
DOWNLOAD = [command for command in COMMANDS if re.search(r"participants\.(mjs|py|php|sh|ps1) ", command)]
