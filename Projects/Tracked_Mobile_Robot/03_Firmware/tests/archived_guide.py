"""Read historical Markdown against its local Git revision, including renamed sources."""
from functools import lru_cache
from pathlib import Path
import re
import subprocess

PROJECT = Path(__file__).resolve().parents[2]
PIN = re.compile(
    r"https://github\.com/pr0ved99/TIL/blob/([0-9a-f]{40})/"
    r"Projects/Tracked_Mobile_Robot/([^#)]+)"
)


@lru_cache(None)
def source_at(commit, name):
    return subprocess.check_output(
        ["git", "show", f"{commit}:./{name}"], cwd=PROJECT, text=True, timeout=10
    )


def read_guide(path, revision, prefix="../../"):
    """Validate the links and present the original paths to the block parsers."""
    def resolve(match):
        target = match.group(1)
        pinned = PIN.fullmatch(target)
        if not pinned:
            assert (path.parent / target).is_file(), target
            return match.group()
        commit, module = pinned.groups()
        source_at(commit, module)
        if not commit.startswith(revision):
            return match.group()  # Keep previous-version references intact.
        return "](" + prefix + module.removeprefix("03_Firmware/")

    return re.sub(r"\]\(([^#)]+)", resolve, path.read_text())
