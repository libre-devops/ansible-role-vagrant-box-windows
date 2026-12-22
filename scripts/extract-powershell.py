#!/usr/bin/env python3
"""Writes the PowerShell in the role's tasks and templates to a folder, a file each, to be linted.

Usage: extract-powershell.py FOLDER
"""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
from test_templates import render  # noqa: E402

folder = Path(sys.argv[1])
(folder / "Open-Remoting.ps1").write_text(render("Open-Remoting.ps1"))
for path in sorted((ROOT / "tasks").glob("*.yml")):
    for task in yaml.safe_load(path.read_text()):
        script = task.get("ansible.windows.win_powershell", {}).get("script")
        if script:
            name = "".join(word.capitalize() for word in task["name"].split())
            (folder / f"{path.stem}-{''.join(filter(str.isalnum, name))}.ps1").write_text(script)
print(f"{len(list(folder.glob('*.ps1')))} scripts")
