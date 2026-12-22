"""Protocol check for pull requests in the barvak-lang organization (barvak-lang/.github#23).

Reads the pull request body from the event JSON at $GITHUB_EVENT_PATH and checks that it
links its issue as AGENTS.md §3.6 requires. The body is untrusted input: it is only read
as text, never passed to a shell. Python 3 standard library only.

Exit codes: 0 pass, 1 rule violated, 2 the event could not be read.
"""

import json
import os
import re
import sys
import unicodedata

RULE_CLOSES = "AGENTS.md §3.6"

# `Closes` as a whole word (case-insensitive), one space, owner `barvak-lang`
# (case-insensitive), `/`, repo of letters, digits, `.`, `-`, `_`, `#`, digits.
# What may follow the digits is checked in _ends_cleanly.
_CLOSES = re.compile(
    r"(?<![A-Za-z0-9_])closes barvak-lang/([A-Za-z0-9._-]+)#([0-9]+)",
    re.IGNORECASE | re.ASCII,
)


def _ends_cleanly(line, end):
    """The digits are followed by the end of the line, a space or a punctuation mark."""
    if end == len(line):
        return True
    char = line[end]
    if char == " ":
        return True
    if char.isascii():
        return not char.isalnum() and char.isprintable()
    return unicodedata.category(char).startswith("P")


def find_closed_issue(body):
    """Return (repo, number) of the first valid `Closes barvak-lang/<repo>#<number>`, else None."""
    for line in (body or "").splitlines():
        for match in _CLOSES.finditer(line):
            if _ends_cleanly(line, match.end()):
                return match.group(1), int(match.group(2))
    return None


def main(environ):
    path = environ.get("GITHUB_EVENT_PATH")
    try:
        with open(path, encoding="utf-8") as event_file:
            event = json.load(event_file)
        body = (event.get("pull_request") or {}).get("body") or ""
    except (TypeError, OSError, ValueError, AttributeError) as error:
        print(
            f"::error::Cannot read the pull request body from GITHUB_EVENT_PATH "
            f"({type(error).__name__}), so {RULE_CLOSES} cannot be checked."
        )
        return 2

    found = find_closed_issue(body)
    if found is None:
        print(
            f"::error::The pull request body must contain `Closes barvak-lang/<repo>#<number>` "
            f"with a real repository and issue number ({RULE_CLOSES})."
        )
        return 1

    repo, number = found
    print(f"{RULE_CLOSES}: the pull request closes barvak-lang/{repo}#{number}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(os.environ))
