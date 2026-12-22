"""Protected paths check (barvak-lang/.github#26, AGENTS.md §5, protected tests).

A pull request that touches a protected path cannot touch any other path. The protected
paths are the patterns in .github/protected-paths.txt, read from the base side of the pull
request (HEAD^1 of its merge commit), plus that file itself. Each pattern is `<dir>/**`;
blank lines and lines that start with `#` are ignored. A missing list means no protected
paths. The changed paths come from `git diff --name-only --no-renames HEAD^1 HEAD` in the
checkout of the calling repository (--caller, default .caller), so a rename touches both
the old and the new path.

Python 3 standard library only.

Exit codes: 0 the rule holds, 1 the rule is broken, 2 invalid input (an invalid pattern,
a missing directory or HEAD^1, or a failing git command).
"""

import argparse
import subprocess
import sys
from pathlib import Path

LIST_PATH = ".github/protected-paths.txt"
RULE = "AGENTS.md §5, protected tests"
FORBIDDEN = set("*?[\\") | {" "}


class InputError(Exception):
    """Invalid input: the check exits with code 2."""


def parse_list(text):
    """Directories protected by the list text; raises ValueError on an invalid line."""
    directories = []
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.startswith("#"):
            continue
        directory = line[:-3] if line.endswith("/**") else None
        segments = directory.split("/") if directory else []
        if (
            not segments
            or any(segment in ("", ".", "..") for segment in segments)
            or any(char in FORBIDDEN or char.isspace() for char in directory)
        ):
            raise ValueError(f"line {number}: {line!r} is not of the form <dir>/**")
        directories.append(directory)
    return directories


def is_protected(path, directories):
    return path == LIST_PATH or any(path.startswith(f"{d}/") for d in directories)


def git(caller, *args):
    result = subprocess.run(["git", "-C", str(caller), *args], capture_output=True)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise InputError(f"git {' '.join(args)} failed: {message}")
    return result.stdout


def read_list(caller):
    """Text of the list at HEAD^1, or None when the list is absent there."""
    if not git(caller, "ls-tree", "--name-only", "HEAD^1", "--", LIST_PATH).strip():
        return None
    return git(caller, "show", f"HEAD^1:{LIST_PATH}").decode("utf-8")


def changed_paths(caller):
    output = git(caller, "diff", "--name-only", "--no-renames", "-z", "HEAD^1", "HEAD")
    return sorted({p for p in output.decode("utf-8", errors="surrogateescape").split("\0") if p})


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--caller", default=".caller", help="calling repository checkout")
    args = parser.parse_args(argv)  # Exits 2 on wrong arguments.

    caller = Path(args.caller)
    if not caller.is_dir():
        print(f"::error::Directory {caller} (--caller) does not exist.")
        return 2
    try:
        git(caller, "rev-parse", "--verify", "--quiet", "HEAD^1^{commit}")
        text = read_list(caller)
        directories = parse_list(text) if text is not None else []
        paths = changed_paths(caller)
    except InputError as error:
        print(f"::error::{error}")
        return 2
    except ValueError as error:
        print(f"::error::Invalid {LIST_PATH} at HEAD^1: {error}")
        return 2

    protected = [p for p in paths if is_protected(p, directories)]
    unprotected = [p for p in paths if not is_protected(p, directories)]
    if protected and unprotected:
        print(
            f"::error::This pull request touches protected paths and other paths ({RULE}): "
            "a pull request that touches a protected test cannot touch any other path."
        )
        print("Protected paths touched:")
        for path in protected:
            print(f"  {path}")
        print("Other paths touched:")
        for path in unprotected:
            print(f"  {path}")
        print("Fix: split the change into a pull request with only the protected paths "
              "and another with the rest.")
        return 1
    print(f"Protected paths check ({RULE}): the rule holds.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
