"""Tests for protected_paths.py (barvak-lang/.github#26).

Run: python3 -m unittest discover -s tests/protocol-check

Each test builds a throwaway git repository: a base commit, a branch with the pull request's
changes, and a merge commit whose first parent is the base, as the checkout of a pull request
in GitHub Actions has.
"""

import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import protected_paths

LIST = protected_paths.LIST_PATH
GIT_ENV = {
    **os.environ,
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Sample Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Sample Author",
    "GIT_COMMITTER_EMAIL": "author@example.invalid",
}


class ProtectedPaths(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "caller"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "develop")

    def git(self, *args):
        subprocess.run(
            ["git", *args], cwd=self.repo, env=GIT_ENV, check=True, capture_output=True
        )

    def write(self, relative, text="sample\n"):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def base(self, protected_list=None, files=("src/app.py", "tests/golden/case.txt")):
        """Commit the base side: the list (None for no list) and some files."""
        if protected_list is not None:
            self.write(LIST, protected_list)
        for relative in files:
            self.write(relative)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def pull_request(self, change):
        """Commit `change()` on a branch and merge it into the base with a merge commit."""
        self.git("checkout", "-q", "-b", "feature")
        change()
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change")
        self.git("checkout", "-q", "develop")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "feature")

    def run_check(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = protected_paths.main(["--caller", str(self.repo)])
        return code, output.getvalue()

    def test_protected_mixed_change_fails(self):
        self.base("tests/golden/**\n")
        self.pull_request(lambda: (self.write("tests/golden/case.txt", "new\n"),
                                   self.write("src/app.py", "new\n")))
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn("AGENTS.md §5", output)
        self.assertIn("protected tests", output)
        self.assertIn("tests/golden/case.txt", output)
        self.assertIn("src/app.py", output)

    def test_protected_paths_only_pass(self):
        self.base("tests/golden/**\ntests/conformance/**\n")
        self.pull_request(lambda: (self.write("tests/golden/case.txt", "new\n"),
                                   self.write("tests/conformance/deep/new.txt")))
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_protected_unprotected_paths_only_pass(self):
        self.base("tests/golden/**\n")
        self.pull_request(lambda: (self.write("src/app.py", "new\n"),
                                   self.write("tests/goldenish/x.txt")))
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_protected_list_file_with_other_path_fails(self):
        self.base("tests/golden/**\n")
        self.pull_request(lambda: (self.write(LIST, "tests/golden/**\nsrc/**\n"),
                                   self.write("src/app.py", "new\n")))
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn(LIST, output)
        self.assertIn("src/app.py", output)

    def test_protected_list_file_without_list_on_base_is_protected(self):
        self.base(None)
        self.pull_request(lambda: (self.write(LIST, "tests/golden/**\n"),
                                   self.write("src/app.py", "new\n")))
        code, output = self.run_check()
        self.assertEqual(code, 1, output)

    def test_protected_rename_to_unprotected_path_fails(self):
        self.base("tests/golden/**\n")
        self.pull_request(lambda: self.git("mv", "tests/golden/case.txt", "src/case.txt"))
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn("tests/golden/case.txt", output)
        self.assertIn("src/case.txt", output)

    def test_protected_missing_list_passes(self):
        self.base(None)
        self.pull_request(lambda: (self.write("tests/golden/case.txt", "new\n"),
                                   self.write("src/app.py", "new\n")))
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_protected_comments_and_blank_lines_ignored(self):
        self.base("# Protected tests\n\n   \ntests/golden/**\n# src/**\n")
        self.pull_request(lambda: (self.write("tests/golden/case.txt", "new\n"),
                                   self.write("src/app.py", "new\n")))
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertNotIn("Invalid", output)

    def test_protected_invalid_pattern_exits_2(self):
        for line in ("tests/*/**", "/tests/**", "./tests/**", "../x/**", "a//b/**",
                     "tests/golden", "tests/golden/*", " tests/**", "a b/**", "**"):
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    protected_paths.parse_list(f"{line}\n")
        self.base("tests/*/**\n")
        self.pull_request(lambda: self.write("src/app.py", "new\n"))
        code, output = self.run_check()
        self.assertEqual(code, 2, output)

    def test_protected_missing_base_parent_exits_2(self):
        self.base("tests/golden/**\n")
        code, output = self.run_check()  # HEAD is the root commit: HEAD^1 does not exist.
        self.assertEqual(code, 2, output)

    def test_protected_missing_caller_exits_2(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = protected_paths.main(["--caller", str(self.repo / "absent")])
        self.assertEqual(code, 2, output.getvalue())


if __name__ == "__main__":
    unittest.main()
