"""Tests for scripts/roadmap-links.py (isthmos/.github#135).

Run: python3 -m unittest discover -s tests/roadmap-links

The script runs as a subprocess against fake_gh.py, put first on PATH as `gh`. All issues are
invented.
"""

import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parents[1] / "scripts" / "roadmap-links.py"
REPO_A, REPO_B = "sample-owner/repo-a", "sample-owner/repo-b"
A = f"https://github.com/{REPO_A}/issues/"
B = f"https://github.com/{REPO_B}/issues/"
OUTSIDE = "https://github.com/other-owner/repo-c/issues/9"


def issue(url, parent=None, blocked_by=(), state="OPEN"):
    return {"url": url, "state": state, "parent": parent, "blocked_by": list(blocked_by)}


def file_issue(url, parent=None, blocked_by=()):
    return {"url": url, "parent": parent, "blocked_by": list(blocked_by)}


def sample():
    """Two repositories, not in URL order, with links across them and to a third one."""
    return {REPO_B: [issue(B + "1", parent=A + "1")],
            REPO_A: [issue(A + "3", parent=OUTSIDE, blocked_by=[OUTSIDE]),
                     issue(A + "2", parent=A + "1", blocked_by=[B + "1", A + "3"]),
                     issue(A + "1", state="CLOSED")]}


class RoadmapLinksTest(unittest.TestCase):

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.state_path = self.temp / "state.json"
        self.file = self.temp / "links.json"
        gh = self.temp / "bin" / "gh"
        gh.parent.mkdir()
        gh.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} "
                      f"{shlex.quote(str(HERE / 'fake_gh.py'))} \"$@\"\n", encoding="utf-8")
        gh.chmod(0o755)
        self.env = {**os.environ, "FAKE_GH_STATE": str(self.state_path),
                    "PATH": f"{gh.parent}{os.pathsep}{os.environ['PATH']}"}
        self.set_repos(sample())

    # ---------------------------------------------------------------- helpers

    def set_repos(self, repos, **faults):
        self.state = {"repos": repos, "page_size": 2, "fail_call": None,
                      "hidden_issues": 0, "hidden_blockers": 0, **faults}

    def write_file(self, *issues):
        self.file.write_text(json.dumps({"repos": [REPO_A], "issues": issues}), encoding="utf-8")

    def run_script(self, command, repos, *args):
        """Runs the script, keeps its calls in `calls` and checks that none is a write call."""
        self.state_path.write_text(json.dumps({**self.state, "calls": []}), encoding="utf-8")
        repo_args = [arg for repo in repos for arg in ("--repo", repo)]
        result = subprocess.run([sys.executable, str(SCRIPT), command, *repo_args, *args],
                                env=self.env, capture_output=True, text=True)
        self.calls = json.loads(self.state_path.read_text(encoding="utf-8"))["calls"]
        for call in self.calls:
            self.assertEqual(call[:2], ["api", "graphql"])
            self.assertNotIn("mutation", " ".join(call))
        return result

    def export(self, repos=(REPO_B, REPO_A)):
        return self.run_script("export", repos, "--out", str(self.file))

    def check(self, *args, repos=(REPO_B, REPO_A)):
        return self.run_script("check", repos, "--in", str(self.file), *args)

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def assert_no_differences(self, result):
        self.assert_ok(result)
        self.assertEqual(result.stdout, "no differences\n")

    def assert_differences(self, result, *lines):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(sorted(result.stdout.splitlines()), sorted(lines))

    def assert_rejected(self, result, message):
        """A handled error: non-zero exit and a message, not a traceback."""
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    # ----------------------------------------------------------------- export

    def test_ac1_export_writes_the_links_ordered_by_url(self):
        self.assert_ok(self.export())
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), {
            "repos": [REPO_B, REPO_A],
            "issues": [file_issue(A + "1"),
                       file_issue(A + "2", A + "1", [A + "3", B + "1"]),
                       file_issue(A + "3", OUTSIDE, [OUTSIDE]),
                       file_issue(B + "1", A + "1")]})
        self.assertEqual(len(self.calls), 3)  # two pages of repo-a and one of repo-b

    def test_ac1_export_twice_writes_the_same_file(self):
        self.assert_ok(self.export())
        first = self.file.read_bytes()
        self.assert_ok(self.export())
        self.assertEqual(self.file.read_bytes(), first)

    def test_ac5_a_failed_read_writes_no_file(self):
        for number in (1, 2, 3):
            with self.subTest(failed_call=number):
                self.set_repos(sample(), fail_call=number)
                self.assert_rejected(self.export(), "simulated failure")
                self.assertFalse(self.file.exists())

    def test_ac5_an_incomplete_list_writes_no_file(self):
        for fault, message in {"hidden_issues": f"{REPO_B}: read 1 of 2 issues",
                               "hidden_blockers": f"{B}1: read 0 of 1 blocked-by links"}.items():
            with self.subTest(fault):
                self.set_repos(sample(), **{fault: 1})
                self.assert_rejected(self.export(), message)
                self.assertFalse(self.file.exists())

    def test_a_repo_that_is_not_owner_name_stops_before_any_call(self):
        for repo in ("repo-a", "a/b/c", "/repo-a", "sample-owner/"):
            with self.subTest(repo):
                self.assert_rejected(self.export([REPO_A, repo]), "OWNER/NAME")
                self.assertEqual(self.calls, [])

    # ------------------------------------------------------------------ check

    def test_ac2_check_of_the_same_state_has_no_differences(self):
        self.assert_ok(self.export())
        self.assert_no_differences(self.check())

    def test_ac3_check_reports_each_difference_on_its_own_line(self):
        self.assert_ok(self.export())
        self.set_repos({
            REPO_A: [issue(A + "1"),
                     issue(A + "2", blocked_by=[A + "3", OUTSIDE]),
                     issue(A + "3", parent=A + "1", blocked_by=[OUTSIDE]),
                     issue(A + "4")],
            REPO_B: []})
        self.assert_differences(
            self.check(),
            f"missing issue: {B}1",
            f"issue not in the file: {A}4",
            f"parent differs: {A}2: {A}1 in the file, none on GitHub",
            f"parent differs: {A}3: {OUTSIDE} in the file, {A}1 on GitHub",
            f"blocked-by link removed: {A}2 blocked by {B}1",
            f"blocked-by link added: {A}2 blocked by {OUTSIDE}")

    def test_ac4_map_uses_the_longest_match(self):
        # The literal URLs of AC-4; no data of the real issues.
        def links(language, spec):
            language, spec = (f"https://github.com/{repo}/issues/" for repo in (language, spec))
            return [issue(language + "1", parent=spec + "2"),
                    issue(spec + "2", blocked_by=[language + "1", OUTSIDE])]

        self.write_file(*links("isthmos/isthmos", "isthmos/spec"))
        repos = ("barvak-lang/barvak", "barvak-lang/spec")
        self.set_repos({repo: [entry] for repo, entry in zip(repos, links(*repos))})
        pairs = ["--map", "isthmos=barvak-lang", "--map", "isthmos/isthmos=barvak-lang/barvak"]
        for args in (pairs, pairs[2:] + pairs[:2]):
            with self.subTest(args=args):
                self.assert_no_differences(self.check(*args, repos=repos))

    def test_ac4_map_errors_stop_before_any_call(self):
        self.write_file(file_issue(A + "1"))
        for pairs in (["old=new/repo"], ["old/repo=new"], ["old=new", "old=other"],
                      ["old"], ["=new"], ["old="], ["a/b/c=d/e/f"]):
            with self.subTest(pairs=pairs):
                result = self.check(*(arg for pair in pairs for arg in ("--map", pair)))
                self.assert_rejected(result, "--map")
                self.assertEqual(self.calls, [])

    def test_check_rejects_an_invalid_file_before_any_call(self):
        contents = {
            "not JSON": "{",
            "no issues": "{}",
            "missing key": json.dumps({"issues": [{"url": A + "1", "parent": None}]}),
            "repeated url": json.dumps({"issues": [file_issue(A + "1"), file_issue(A + "1")]}),
        }
        for name, content in contents.items():
            with self.subTest(name):
                self.file.write_text(content, encoding="utf-8")
                self.assert_rejected(self.check(), "error: ")
                self.assertEqual(self.calls, [])

    def test_check_stops_on_a_failed_read(self):
        self.assert_ok(self.export())
        self.set_repos(sample(), fail_call=2)
        result = self.check()
        self.assert_rejected(result, "simulated failure")
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
