"""Tests for scripts/roadmap-project-migrate.py (isthmos/.github#128).

Run: python3 -m unittest discover -s tests/project-migrate

The script runs as a subprocess against fake_gh.py, put first on PATH as `gh`. All board data
is invented.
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
SCRIPT = HERE.parents[1] / "scripts" / "roadmap-project-migrate.py"
OWNER = "sample-owner"
URL = f"https://github.com/{OWNER}/sample-repo/issues/"
WRITES = {"item-add", "item-edit"}
OPTIONS = {
    "Status": ["Backlog", "Ready", "Done"],
    "Executor": ["Agent", "Human"],
    "Size": ["S", "M"],
    "Priority": ["High", "Low"],
}
FIELDS = [
    {"id": "FIELD_Title", "name": "Title", "type": "ProjectV2Field"},
    *({"id": f"FIELD_{name}", "name": name, "type": "ProjectV2SingleSelectField",
       "options": [{"id": f"OPTION_{name}_{option}", "name": option} for option in options]}
      for name, options in OPTIONS.items()),
    {"id": "FIELD_Start", "name": "Start date", "type": "ProjectV2Field"},
    {"id": "FIELD_Target", "name": "Target date", "type": "ProjectV2Field"},
]
EMPTY = {"status": None, "executor": None, "size": None, "priority": None,
         "start_date": None, "target_date": None}


def file_item(url, **values):
    """An item as the backup file holds it."""
    return {"url": url, **EMPTY, **values}


def board_item(url, **values):
    """An item as `gh project item-list` returns it: lowercase names, empty fields left out."""
    return {"id": f"ITEM_{url}", "content": {"type": "Issue", "url": url}, "title": "Sample",
            **{key.replace("_", " "): value for key, value in values.items()}}


FULL = {"status": "Ready", "executor": "Agent", "size": "S", "priority": "High",
        "start_date": "2030-01-07", "target_date": "2030-01-11"}


class ProjectMigrate(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.state_path = self.temp / "state.json"
        self.file = self.temp / "backup.json"
        gh = self.temp / "bin" / "gh"
        gh.parent.mkdir()
        gh.write_text(f"#!/bin/sh\nexec {shlex.quote(sys.executable)} "
                      f"{shlex.quote(str(HERE / 'fake_gh.py'))} \"$@\"\n", encoding="utf-8")
        gh.chmod(0o755)
        self.env = {**os.environ, "FAKE_GH_STATE": str(self.state_path),
                    "PATH": f"{gh.parent}{os.pathsep}{os.environ['PATH']}"}
        self.set_board([])

    # ---------------------------------------------------------------- helpers

    def set_board(self, items, fields=FIELDS, fail_write=None):
        self.save({"fields": fields, "items": items, "calls": [], "fail_write": fail_write})

    def save(self, state):
        self.state_path.write_text(json.dumps(state), encoding="utf-8")

    def state(self):
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def write_file(self, *items):
        self.file.write_text(json.dumps({"owner": OWNER, "project": 1, "items": items}),
                             encoding="utf-8")

    def run_script(self, *args):
        """Runs the script and returns its result; `calls` then holds only this run's calls."""
        self.save({**self.state(), "calls": []})
        result = subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env,
                                capture_output=True, text=True)
        self.calls = self.state()["calls"]
        self.writes = [call for call in self.calls if call[1] in WRITES]
        return result

    def export(self):
        return self.run_script("export", "--owner", OWNER, "--project", "1",
                               "--out", str(self.file))

    def import_(self, *args):
        return self.run_script("import", "--owner", OWNER, "--project", "1",
                               "--in", str(self.file), *args)

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)

    def assert_counts(self, result, added, changed, unchanged):
        self.assert_ok(result)
        self.assertEqual(result.stdout.strip(),
                         f"added {added}, changed {changed}, unchanged {unchanged}")

    def assert_rejected(self, result, message):
        """A handled error: non-zero exit and a message, not a traceback."""
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(message, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    # ----------------------------------------------------------------- export

    def test_ac1_export_writes_the_board_ordered_by_url(self):
        self.set_board([board_item(URL + "2", status="Backlog"), board_item(URL + "1", **FULL)])
        self.assert_ok(self.export())
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), {
            "owner": OWNER, "project": 1,
            "items": [file_item(URL + "1", **FULL), file_item(URL + "2", status="Backlog")]})
        self.assertEqual(self.writes, [])

    def test_ac1_export_twice_writes_the_same_file(self):
        self.set_board([board_item(URL + "2"), board_item(URL + "1", **FULL)])
        self.assert_ok(self.export())
        first = self.file.read_bytes()
        self.assert_ok(self.export())
        self.assertEqual(self.file.read_bytes(), first)

    def test_ac1_export_stops_on_a_draft_issue(self):
        draft = {"id": "ITEM_draft", "content": {"type": "DraftIssue", "title": "Sample draft"}}
        self.set_board([board_item(URL + "1"), draft])
        self.assert_rejected(self.export(), "draft")
        self.assertFalse(self.file.exists())

    def test_export_reads_more_items_than_the_default_limit(self):
        self.set_board([board_item(f"{URL}{number}") for number in range(1, 200)])
        self.assert_ok(self.export())
        self.assertEqual(len(json.loads(self.file.read_text(encoding="utf-8"))["items"]), 199)

    def test_export_stops_when_the_board_exceeds_the_limit(self):
        self.set_board([board_item(f"{URL}{number}") for number in range(1, 502)])
        self.assert_rejected(self.export(), "501")
        self.assertFalse(self.file.exists())

    def test_export_stops_when_the_board_lacks_a_field(self):
        self.set_board([], [field for field in FIELDS if field["name"] != "Size"])
        self.assert_rejected(self.export(), "Size")
        self.assertFalse(self.file.exists())

    # ----------------------------------------------------------------- import

    def test_ac2_import_fills_an_empty_board(self):
        self.write_file(file_item(URL + "1", **FULL), file_item(URL + "2", status="Backlog"))
        self.assert_counts(self.import_(), 2, 0, 0)
        self.assertEqual(self.state()["items"], [
            {"id": f"ITEM_{URL}1", "content": {"type": "Issue", "url": URL + "1"},
             "status": "Ready", "executor": "Agent", "size": "S", "priority": "High",
             "start date": "2030-01-07", "target date": "2030-01-11"},
            {"id": f"ITEM_{URL}2", "content": {"type": "Issue", "url": URL + "2"},
             "status": "Backlog"}])

    def test_ac3_second_import_makes_no_write_call(self):
        self.write_file(file_item(URL + "1", **FULL), file_item(URL + "2"))
        self.assert_ok(self.import_())
        self.assert_counts(self.import_(), 0, 0, 2)
        self.assertEqual(self.writes, [])

    def test_import_edits_only_the_fields_that_differ(self):
        extra = board_item(URL + "9", status="Done")
        self.set_board([extra, board_item(URL + "1", **{**FULL, "status": "Backlog"}),
                        board_item(URL + "2", **FULL)])
        self.write_file(file_item(URL + "1", **FULL), file_item(URL + "2", **FULL),
                        file_item(URL + "3"))
        self.assert_counts(self.import_(), 1, 1, 1)
        self.assertEqual([call[1] for call in self.writes], ["item-edit", "item-add"])
        self.assertEqual(self.state()["items"][0], extra)

    def test_ac4_import_rejects_an_unknown_option(self):
        for key in ("status", "executor", "size", "priority"):
            with self.subTest(key=key):
                self.write_file(file_item(URL + "1", **FULL),
                                file_item(URL + "2", **{key: "Unknown option"}))
                self.assert_rejected(self.import_(), "Unknown option")
                self.assertEqual(self.writes, [])

    def test_import_rejects_a_board_without_a_field(self):
        self.write_file(file_item(URL + "1"))
        for name in (*OPTIONS, "Start date", "Target date"):
            with self.subTest(field=name):
                self.set_board([], [field for field in FIELDS if field["name"] != name])
                self.assert_rejected(self.import_(), name)
                self.assertEqual(self.writes, [])

    def test_import_rejects_an_invalid_file_before_any_call(self):
        without_size = file_item(URL + "1")
        del without_size["size"]
        for name, items in {
            "missing key": [without_size],
            "invalid date": [file_item(URL + "1", start_date="2030-02-30")],
            "repeated url": [file_item(URL + "1"), file_item(URL + "1")],
        }.items():
            with self.subTest(name):
                self.write_file(*items)
                self.assert_rejected(self.import_(), URL + "1")
                self.assertEqual(self.calls, [])

    def test_ac5_map_uses_the_longest_match(self):
        # The literal URLs of AC-5; no board data.
        self.write_file(file_item("https://github.com/isthmos/isthmos/issues/1"),
                        file_item("https://github.com/isthmos/spec/issues/2"),
                        file_item("https://github.com/isthmos-other/spec/issues/3"))
        pairs = ["--map", "isthmos=barvak-lang", "--map", "isthmos/isthmos=barvak-lang/barvak"]
        for args in (pairs, pairs[2:] + pairs[:2]):
            with self.subTest(args=args):
                self.set_board([])
                self.assert_counts(self.import_(*args), 3, 0, 0)
                self.assertEqual([item["content"]["url"] for item in self.state()["items"]], [
                    "https://github.com/barvak-lang/barvak/issues/1",
                    "https://github.com/barvak-lang/spec/issues/2",
                    "https://github.com/isthmos-other/spec/issues/3"])

    def test_ac5_map_errors_stop_before_any_call(self):
        self.write_file(file_item(URL + "1"))
        for pairs in (["old=new/repo"], ["old/repo=new"], ["old=new", "old=other"],
                      ["old"], ["=new"], ["old="], ["a/b/c=d/e/f"]):
            with self.subTest(pairs=pairs):
                result = self.import_(*(arg for pair in pairs for arg in ("--map", pair)))
                self.assert_rejected(result, "--map")
                self.assertEqual(self.calls, [])

    def test_ac8_null_clears_a_set_field(self):
        self.set_board([board_item(URL + "1", **FULL)])
        self.write_file(file_item(URL + "1", **{**FULL, "size": None, "start_date": None}))
        self.assert_counts(self.import_(), 0, 1, 0)
        self.assertEqual([call[1] for call in self.writes], ["item-edit", "item-edit"])
        self.assertTrue(all("--clear" in call for call in self.writes))
        self.assertEqual({call[call.index("--field-id") + 1] for call in self.writes},
                         {"FIELD_Size", "FIELD_Start"})
        self.assert_counts(self.import_(), 0, 0, 1)
        self.assertEqual(self.writes, [])

    def test_ac9_import_recovers_from_a_failed_write(self):
        start = [board_item(URL + "1", status="Backlog", size="M")]
        self.write_file(file_item(URL + "1", status="Done"),
                        file_item(URL + "2", status="Ready", start_date="2030-01-07"))
        self.set_board(start)
        self.assert_ok(self.import_())
        clean, total = self.state()["items"], len(self.writes)
        self.assertEqual(total, 5)
        for number in range(1, total + 1):
            with self.subTest(failed_write=number):
                self.set_board(start, fail_write=number)
                self.assert_rejected(self.import_(), "simulated failure")
                self.assertEqual(len(self.writes), number)
                self.save({**self.state(), "fail_write": None})
                self.assert_ok(self.import_())
                self.assertEqual(self.state()["items"], clean)
                self.assert_counts(self.import_(), 0, 0, 2)
                self.assertEqual(self.writes, [])


if __name__ == "__main__":
    unittest.main()
