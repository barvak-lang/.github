"""Tests for protocol_check.py (barvak-lang/.github#23).

Run: python3 -m unittest discover -s tests/protocol-check
"""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import protocol_check

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"
SCRIPT = HERE / "protocol_check.py"

VALID = [
    "Closes barvak-lang/spec#12",
    "closes barvak-lang/spec#12",
    "CLOSES barvak-lang/spec#12",
    "Closes barvak-lang/.github#23",
    "Closes Barvak-lang/.github#23",
    "Closes barvak-lang/spec#12.",
]

INVALID = [
    "This body has no linking keyword at all.",
    "Fixes barvak-lang/spec#12",
    "Resolves barvak-lang/spec#12",
    "Encloses barvak-lang/spec#12",
    "Closes #12",
    "Closes spec#12",
    "Closes barvak-lang/sp@c#12",
    "Closes barvak-lang/spec#",
    "Closes barvak-lang/spec#12abc",
    "Closes barvak-lang/spec#12x",
    "Closes barvak-lang/<repo>#<number>",
]


class FindClosedIssue(unittest.TestCase):
    def test_valid_bodies(self):
        for body in VALID:
            with self.subTest(body=body):
                self.assertIsNotNone(protocol_check.find_closed_issue(body))

    def test_invalid_bodies(self):
        for body in INVALID:
            with self.subTest(body=body):
                self.assertIsNone(protocol_check.find_closed_issue(body))

    def test_number_is_read_whole(self):
        self.assertEqual(
            protocol_check.find_closed_issue("Closes barvak-lang/.github#234"),
            (".github", 234),
        )

    def test_reference_inside_a_longer_body(self):
        body = "## Linked issue\r\n\r\nCloses barvak-lang/spec#12\r\n\r\n## Summary\r\n"
        self.assertEqual(protocol_check.find_closed_issue(body), ("spec", 12))

    def test_shell_syntax_is_plain_text(self):
        body = "$(id) `whoami` Closes barvak-lang/spec#$(id)"
        self.assertIsNone(protocol_check.find_closed_issue(body))
        self.assertEqual(
            protocol_check.find_closed_issue("`x` $(y) Closes barvak-lang/spec#7"),
            ("spec", 7),
        )


class RunCheck(unittest.TestCase):
    """Behaviour seen in the workflow log: exit code and message."""

    def run_main(self, event_path):
        out = io.StringIO()
        with redirect_stdout(out):
            code = protocol_check.main({"GITHUB_EVENT_PATH": str(event_path)})
        return code, out.getvalue()

    def test_valid_event_passes(self):
        code, out = self.run_main(SAMPLES / "valid-template-crlf.json")
        self.assertEqual(code, 0)
        self.assertIn("barvak-lang/spec#12", out)

    def test_unfilled_template_fails_citing_the_rule(self):
        code, out = self.run_main(SAMPLES / "unfilled-template.json")
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md §3.6", out)

    def test_null_body_fails_citing_the_rule(self):
        code, out = self.run_main(SAMPLES / "null-body.json")
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md §3.6", out)

    def test_missing_event_path_fails_citing_the_rule(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = protocol_check.main({})
        self.assertEqual(code, 2)
        self.assertIn("AGENTS.md §3.6", out.getvalue())

    def test_shell_injection_body_runs_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "pwned"
            body = f"$(touch {marker}) `touch {marker}`"
            event = Path(tmp) / "event.json"
            event.write_text(
                '{"pull_request": {"body": %s}}' % json.dumps(body),
                encoding="utf-8",
            )
            result = subprocess.run(
                [sys.executable, str(SCRIPT)],
                env={**os.environ, "GITHUB_EVENT_PATH": str(event)},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("AGENTS.md §3.6", result.stdout)
            self.assertFalse(marker.exists())

    def test_shell_injection_sample_fails(self):
        code, out = self.run_main(SAMPLES / "shell-injection.json")
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md §3.6", out)


if __name__ == "__main__":
    unittest.main()
