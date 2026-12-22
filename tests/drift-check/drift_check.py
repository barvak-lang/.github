"""Drift check for the files synced from barvak-lang/.github (barvak-lang/.github#25).

Compares the calling repository, checked out in `.caller`, with the barvak-lang/.github files
checked out in `.protocol` (the ref the reusable workflow was called with):

- AGENTS.md starts with the begin marker line, and the text between it and the end marker
  line equals the whole AGENTS.md of barvak-lang/.github; the text after the end marker is free.
- Every synced file of barvak-lang/.github exists in the calling repository with the same
  content and the same executable bit. Extra files in the synced folders are accepted.
- .github/workflows/protocol.yml equals tests/drift-check/protocol-caller.yml.

Python 3 standard library only.

Exit codes: 0 nothing differs, 1 something differs, 2 a directory is missing or the
arguments are wrong.
"""

import argparse
import difflib
import stat
import sys
from pathlib import Path

BEGIN = "<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->"
END = "<!-- END barvak contract -->"

# Synced files, as glob patterns relative to the repository root (FR-1 (b)).
SYNCED = [
    "CLAUDE.md",
    ".github/ISSUE_TEMPLATE/*",
    ".github/pull_request_template.md",
    ".githooks/pre-push",
    ".claude/settings.json",
    ".claude/hooks/*",
    "agents/roles/*.md",
    ".claude/agents/*.md",
]

# Files that SYNCED matches but that stay only in barvak-lang/.github, as exact paths relative
# to the repository root (barvak-lang/.github#80).
NOT_SYNCED = {
    "agents/roles/README.md",
}

CALLER_SOURCE = "tests/drift-check/protocol-caller.yml"
CALLER_TARGET = ".github/workflows/protocol.yml"

FIX = (
    "Fix: copy the file from barvak-lang/.github in a pull request to this repository, "
    "and change it only in barvak-lang/.github."
)


class Drift:
    """One difference: the path in the calling repository and the lines that explain it."""

    def __init__(self, path, message, details=()):
        self.path = path
        self.message = message
        self.details = list(details)


def synced_files(protocol):
    """Relative paths of the synced files present in barvak-lang/.github, sorted."""
    found = set()
    for pattern in SYNCED:
        for path in protocol.glob(pattern):
            if path.is_file():
                found.add(path.relative_to(protocol).as_posix())
    return sorted(found - NOT_SYNCED)


def _is_executable(path):
    return bool(path.stat().st_mode & stat.S_IXUSR)


def _text(data):
    return data.decode("utf-8", errors="replace").splitlines(keepends=True)


def _diff(expected, actual, path):
    return [
        line.rstrip("\n")
        for line in difflib.unified_diff(
            _text(expected),
            _text(actual),
            fromfile=f"barvak-lang/.github: {path}",
            tofile=f"this repository: {path}",
        )
    ]


def compare_file(protocol, caller, source, target):
    """Drift for one copied file, or None when it matches."""
    expected = protocol / source
    actual = caller / target
    if not actual.is_file():
        return Drift(target, f"missing (copy of barvak-lang/.github {source})")
    expected_data = expected.read_bytes()
    actual_data = actual.read_bytes()
    if expected_data != actual_data:
        return Drift(
            target,
            f"differs from barvak-lang/.github {source}",
            _diff(expected_data, actual_data, target),
        )
    if _is_executable(expected) != _is_executable(actual):
        want = "executable" if _is_executable(expected) else "not executable"
        return Drift(target, f"executable bit differs: it must be {want}")
    return None


def compare_agents(protocol, caller):
    """Drift for the common block of AGENTS.md, or None when it matches."""
    actual = caller / "AGENTS.md"
    if not actual.is_file():
        return Drift("AGENTS.md", "missing")
    lines = actual.read_bytes().splitlines(keepends=True)
    if not lines or lines[0].rstrip(b"\r\n") != BEGIN.encode():
        return Drift("AGENTS.md", f"does not start with the line {BEGIN}")
    for index, line in enumerate(lines[1:], start=1):
        if line.rstrip(b"\r\n") == END.encode():
            block = b"".join(lines[1:index])
            break
    else:
        return Drift("AGENTS.md", f"lacks the line {END}")
    expected = (protocol / "AGENTS.md").read_bytes()
    if block != expected:
        return Drift(
            "AGENTS.md",
            "the block between the markers differs from barvak-lang/.github AGENTS.md",
            _diff(expected, block, "AGENTS.md"),
        )
    return None


def find_drift(protocol, caller):
    """Every difference between the calling repository and barvak-lang/.github."""
    results = [compare_agents(protocol, caller)]
    for path in synced_files(protocol):
        results.append(compare_file(protocol, caller, path, path))
    results.append(compare_file(protocol, caller, CALLER_SOURCE, CALLER_TARGET))
    return [drift for drift in results if drift is not None]


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--protocol", default=".protocol", help="barvak-lang/.github checkout")
    parser.add_argument("--caller", default=".caller", help="calling repository checkout")
    args = parser.parse_args(argv)  # Exits 2 on wrong arguments.

    protocol = Path(args.protocol)
    caller = Path(args.caller)
    for name, directory in (("--protocol", protocol), ("--caller", caller)):
        if not directory.is_dir():
            print(f"::error::Directory {directory} ({name}) does not exist.")
            return 2
    for needed in ("AGENTS.md", CALLER_SOURCE):
        if not (protocol / needed).is_file():
            print(f"::error::{protocol / needed} does not exist; is {protocol} barvak-lang/.github?")
            return 2

    drifts = find_drift(protocol, caller)
    if not drifts:
        print("Drift check: every synced file matches barvak-lang/.github.")
        return 0
    for drift in drifts:
        print(f"::error::{drift.path}: {drift.message}")
        for line in drift.details:
            print(line)
    print(f"Drift check: {len(drifts)} file(s) differ from barvak-lang/.github.")
    print(FIX)
    if any(drift.path == "AGENTS.md" for drift in drifts):
        print(
            f"For AGENTS.md, the file must start with the line {BEGIN}, followed by the whole "
            f"AGENTS.md of barvak-lang/.github and the line {END}; this repository's own text goes "
            "after it."
        )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
