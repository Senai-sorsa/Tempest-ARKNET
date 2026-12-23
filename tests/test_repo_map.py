"""V3 0wi (N1): every tracked top-level folder and root file is listed in REPO_MAP.md, and every path in its
"Where is X" table exists, so the map cannot silently fall behind the repo."""
import os
import re
import shutil
import subprocess

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP = open(os.path.join(ROOT, "REPO_MAP.md"), encoding="utf-8").read()


def tracked_top():
    if not shutil.which("git"):
        pytest.skip("git not on PATH")
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        pytest.skip("not a git checkout")
    names = set()
    for line in out.stdout.splitlines():
        head, sep, _ = line.partition("/")
        names.add(head + "/" if sep else head)
    return names


def test_every_top_level_entry_is_mapped():
    skip = {".gitignore", ".gitattributes"}
    missing = sorted(n for n in tracked_top() - skip if f"`{n}" not in MAP)
    assert not missing, f"add these to REPO_MAP.md: {missing}"


def test_where_is_paths_exist():
    table = MAP.split("## Where is X", 1)[1].split("\n## ", 1)[0]
    for path in re.findall(r"`([\w./-]+\.(?:py|md|toml|jsonl))`", table):
        if path.startswith("data/") or "<" in path or path.endswith("runs.jsonl"):
            continue  # data/ is not in git
        assert os.path.exists(os.path.join(ROOT, path)), path
