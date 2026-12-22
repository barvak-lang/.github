"""Tests for drift_check.py (barvak-lang/.github#25).

Run: python3 -m unittest discover -s tests/drift-check

The sample trees are built in a temporary directory at run time: no sample AGENTS.md or
CLAUDE.md is committed, because agents would load it as instructions in this folder.
"""

import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import drift_check

SCRIPT = Path(__file__).resolve().parent / "drift_check.py"

# Synthetic contents; only their equality matters.
AGENTS = "# Sample contract\n\nRule one.\nRule two.\n"
LOCAL = "\n# Repository section\n\nLocal text.\n"
FILES = {
    "CLAUDE.md": "Sample: follow AGENTS.md.\n",
    ".github/ISSUE_TEMPLATE/task.yml": "name: Sample task\n",
    ".github/ISSUE_TEMPLATE/config.yml": "blank_issues_enabled: false\n",
    ".github/pull_request_template.md": "Sample template\n",
    ".githooks/pre-push": "#!/bin/sh\nexit 0\n",
    ".claude/settings.json": "{}\n",
    ".claude/hooks/sample-hook.sh": "#!/bin/sh\nexit 0\n",
    "agents/roles/sample-role.md": "Sample role\n",
    ".claude/agents/sample-agent.md": "Sample agent\n",
    drift_check.CALLER_SOURCE: "name: Protocol\n",
}
EXECUTABLE = {".githooks/pre-push", ".claude/hooks/sample-hook.sh"}


def write(root, relative, text, executable=False):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="")
    os.chmod(path, 0o755 if executable else 0o644)
    return path


class DriftCheck(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.protocol = Path(temp.name) / "protocol"
        self.caller = Path(temp.name) / "caller"
        write(self.protocol, "AGENTS.md", AGENTS)
        write(self.caller, "AGENTS.md", f"{drift_check.BEGIN}\n{AGENTS}{drift_check.END}\n{LOCAL}")
        for relative, text in FILES.items():
            write(self.protocol, relative, text, relative in EXECUTABLE)
            if relative != drift_check.CALLER_SOURCE:
                write(self.caller, relative, text, relative in EXECUTABLE)
        write(self.caller, drift_check.CALLER_TARGET, FILES[drift_check.CALLER_SOURCE])

    def run_check(self, protocol=None, caller=None):
        args = ["--protocol", str(protocol or self.protocol), "--caller", str(caller or self.caller)]
        output = io.StringIO()
        with redirect_stdout(output):
            code = drift_check.main(args)
        return code, output.getvalue()

    def assert_fails_on(self, path):
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn(f"::error::{path}:", output)
        return output

    def test_identical_copy_passes(self):
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_edited_line_in_common_block_fails(self):
        agents = self.caller / "AGENTS.md"
        agents.write_text(agents.read_text().replace("Rule two.", "Rule 2."))
        output = self.assert_fails_on("AGENTS.md")
        self.assertIn("-Rule two.", output)
        self.assertIn("+Rule 2.", output)

    def test_missing_begin_marker_fails(self):
        write(self.caller, "AGENTS.md", f"{AGENTS}{drift_check.END}\n")
        self.assertIn("does not start", self.assert_fails_on("AGENTS.md"))

    def test_text_before_begin_marker_fails(self):
        write(self.caller, "AGENTS.md", f"Intro\n{drift_check.BEGIN}\n{AGENTS}{drift_check.END}\n")
        self.assertIn("does not start", self.assert_fails_on("AGENTS.md"))

    def test_missing_end_marker_fails(self):
        write(self.caller, "AGENTS.md", f"{drift_check.BEGIN}\n{AGENTS}")
        self.assertIn("lacks", self.assert_fails_on("AGENTS.md"))

    def test_missing_agents_fails(self):
        (self.caller / "AGENTS.md").unlink()
        self.assert_fails_on("AGENTS.md")

    def test_text_after_end_marker_is_not_compared(self):
        write(self.caller, "AGENTS.md", f"{drift_check.BEGIN}\n{AGENTS}{drift_check.END}\nOther text.\n")
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_missing_synced_file_fails(self):
        for relative in FILES:
            if relative == drift_check.CALLER_SOURCE:
                continue
            with self.subTest(path=relative):
                target = self.caller / relative
                target.unlink()
                self.assertIn("missing", self.assert_fails_on(relative))
                write(self.caller, relative, FILES[relative], relative in EXECUTABLE)

    def test_different_synced_file_fails(self):
        for relative in FILES:
            if relative == drift_check.CALLER_SOURCE:
                continue
            with self.subTest(path=relative):
                write(self.caller, relative, "changed\n", relative in EXECUTABLE)
                self.assertIn("differs", self.assert_fails_on(relative))
                write(self.caller, relative, FILES[relative], relative in EXECUTABLE)

    def test_role_only_in_protocol_fails(self):
        write(self.protocol, "agents/roles/new-role.md", "New role\n")
        self.assertIn("missing", self.assert_fails_on("agents/roles/new-role.md"))

    def test_roles_readme_missing_is_not_reported(self):
        write(self.protocol, "agents/roles/README.md", "# Sample roles index\n")
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("agents/roles/README.md", output)

    def test_roles_readme_different_is_not_reported(self):
        write(self.protocol, "agents/roles/README.md", "# Sample roles index\n")
        write(self.caller, "agents/roles/README.md", "# Other index\n")
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertNotIn("agents/roles/README.md", output)

    def test_roles_readme_keeps_other_files_synced(self):
        write(self.protocol, "agents/roles/README.md", "# Sample roles index\n")
        write(self.protocol, "agents/roles/FORMAT.md", "Sample format\n")
        write(self.protocol, ".claude/agents/README.md", "Sample agents index\n")
        code, output = self.run_check()
        self.assertEqual(code, 1, output)
        self.assertIn("::error::agents/roles/FORMAT.md: missing", output)
        self.assertIn("::error::.claude/agents/README.md: missing", output)
        self.assertNotIn("agents/roles/README.md", output)

    def test_different_executable_bit_fails(self):
        os.chmod(self.caller / ".githooks/pre-push", 0o644)
        self.assertIn("executable bit", self.assert_fails_on(".githooks/pre-push"))
        os.chmod(self.caller / ".githooks/pre-push", 0o755)
        os.chmod(self.caller / "CLAUDE.md", 0o755)
        self.assertIn("executable bit", self.assert_fails_on("CLAUDE.md"))

    def test_extra_files_in_synced_folders_pass(self):
        for relative in (
            ".github/ISSUE_TEMPLATE/extra.yml",
            ".claude/hooks/extra.sh",
            "agents/roles/extra.md",
            ".claude/agents/extra.md",
        ):
            write(self.caller, relative, "extra\n")
        code, output = self.run_check()
        self.assertEqual(code, 0, output)

    def test_different_caller_fails(self):
        write(self.caller, drift_check.CALLER_TARGET, "name: Other\n")
        self.assert_fails_on(drift_check.CALLER_TARGET)

    def test_missing_caller_fails(self):
        (self.caller / drift_check.CALLER_TARGET).unlink()
        self.assert_fails_on(drift_check.CALLER_TARGET)

    def test_every_differing_path_is_named(self):
        write(self.caller, "CLAUDE.md", "changed\n")
        write(self.caller, ".claude/settings.json", "changed\n")
        output = self.assert_fails_on("CLAUDE.md")
        self.assertIn("::error::.claude/settings.json:", output)
        self.assertIn("2 file(s) differ", output)

    def test_missing_directory_exits_2(self):
        missing = self.protocol.parent / "missing"
        self.assertEqual(self.run_check(protocol=missing)[0], 2)
        self.assertEqual(self.run_check(caller=missing)[0], 2)

    def test_wrong_arguments_exit_2(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--unknown"], capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 2)

    def test_defaults_are_relative_to_working_directory(self):
        work = self.protocol.parent
        self.protocol.rename(work / ".protocol")
        self.caller.rename(work / ".caller")
        result = subprocess.run(
            [sys.executable, str(SCRIPT)], cwd=work, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0, result.stdout)


if __name__ == "__main__":
    unittest.main()
