#!/usr/bin/env python3
"""
Roadmap project board — export and import.

`export` writes the items of a GitHub project board and their fields to a JSON file.
`import` brings another board to the state of that file: it adds the missing items and
edits only the fields that differ, so running it again makes no change and running it after
a failure finishes the work. Items of the board that are not in the file are left alone.

Requirements: gh logged in with the project scope (gh auth refresh -s project).
Usage:
  python3 roadmap-project-migrate.py export --owner OWNER --project NUMBER --out FILE
  python3 roadmap-project-migrate.py import --owner OWNER --project NUMBER --in FILE \\
      [--map OLD=NEW ...]

--map rewrites the item URLs from OLD to NEW, each an `owner` or an `owner/repo`; the longest
match wins.
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

GITHUB = "https://github.com/"
SELECT_FIELDS = {"status": "Status", "executor": "Executor", "size": "Size", "priority": "Priority"}
DATE_FIELDS = {"start_date": "Start date", "target_date": "Target date"}
FIELDS = {**SELECT_FIELDS, **DATE_FIELDS}


class MigrationError(Exception):
    """A problem to report to the person running the script."""


# ---------------------------------------------------------------------- gh

def gh(*args):
    result = subprocess.run(["gh", *args], capture_output=True, text=True)
    if result.returncode != 0:
        raise MigrationError(f"gh {' '.join(args[:4])} …\n{result.stderr.strip()}")
    return result.stdout.strip()


def gh_list(command, key, limit, owner, number):
    """Every entry of a `gh project` list; an incomplete list is an error."""
    listing = json.loads(gh("project", command, str(number), "--owner", owner,
                            "--format", "json", "--limit", str(limit)))
    if listing["totalCount"] > len(listing[key]):
        raise MigrationError(f"{command} returned {len(listing[key])} of "
                             f"{listing['totalCount']} {key}: raise the limit in this script")
    return listing[key]


def read_fields(owner, number):
    """The board fields of FIELDS by name; a missing one is an error."""
    fields = {field["name"]: field for field in gh_list("field-list", "fields", 100, owner, number)}
    missing = [name for name in FIELDS.values() if name not in fields]
    if missing:
        raise MigrationError(f"fields missing on the board: {', '.join(missing)}")
    return fields


def read_items(owner, number):
    return gh_list("item-list", "items", 500, owner, number)


def field_values(entry):
    """The fields of a board item, under the keys of the file (gh returns lowercase names)."""
    return {key: entry.get(name.lower()) or None for key, name in FIELDS.items()}


# ------------------------------------------------------------------ export

def export_board(owner, number, path):
    read_fields(owner, number)
    items = []
    for entry in read_items(owner, number):
        content = entry.get("content") or {}
        if content.get("type") == "DraftIssue" or not content.get("url"):
            raise MigrationError(f"item {entry['id']} is a draft issue or has no URL: "
                                 "it cannot be exported")
        items.append({"url": content["url"], **field_values(entry)})
    items.sort(key=lambda item: item["url"])
    board = {"owner": owner, "project": number, "items": items}
    Path(path).write_text(json.dumps(board, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"exported {len(items)} items")


# ------------------------------------------------------------------ import

def parse_map(pairs):
    mapping = {}
    for pair in pairs:
        match = re.fullmatch(r"([^/=\s]+(/[^/=\s]+)?)=([^/=\s]+(/[^/=\s]+)?)", pair)
        if not match or bool(match[2]) != bool(match[4]):
            raise MigrationError(f"--map {pair}: use owner=owner or owner/repo=owner/repo")
        if match[1] in mapping:
            raise MigrationError(f"--map {pair}: {match[1]} is given twice")
        mapping[match[1]] = match[3]
    return mapping


def map_url(url, mapping):
    for old in sorted(mapping, key=len, reverse=True):
        prefix = f"{GITHUB}{old}/"
        if url.startswith(prefix):
            return f"{GITHUB}{mapping[old]}/{url[len(prefix):]}"
    return url


def is_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except (TypeError, ValueError):
        return False


def read_file(path, mapping):
    """The wanted field values by item URL, already mapped."""
    wanted = {}
    for item in json.loads(Path(path).read_text(encoding="utf-8"))["items"]:
        url = map_url(item["url"], mapping)
        if url in wanted:
            raise MigrationError(f"{url} appears twice in the file")
        missing = [key for key in FIELDS if key not in item]
        if missing:
            raise MigrationError(f"{url} has no {', '.join(missing)} in the file")
        for key in DATE_FIELDS:
            if item[key] is not None and not is_date(item[key]):
                raise MigrationError(f"{url}: {key} is not a YYYY-MM-DD date: {item[key]}")
        wanted[url] = {key: item[key] for key in FIELDS}
    return wanted


def check_options(wanted, options):
    unknown = sorted({f"{SELECT_FIELDS[key]}: {values[key]}"
                      for values in wanted.values() for key in SELECT_FIELDS
                      if values[key] is not None and values[key] not in options[key]})
    if unknown:
        raise MigrationError(f"options missing on the board: {'; '.join(unknown)}")


def import_board(owner, number, path, pairs):
    wanted = read_file(path, parse_map(pairs))
    fields = read_fields(owner, number)
    options = {key: {option["name"]: option["id"] for option in fields[name].get("options", [])}
               for key, name in SELECT_FIELDS.items()}
    check_options(wanted, options)
    project_id = gh("project", "view", str(number), "--owner", owner, "--format", "json",
                    "--jq", ".id")
    # Draft issues have no URL; like any item that is not in the file, they are left alone.
    board = {entry["content"]["url"]: entry for entry in read_items(owner, number)
             if (entry.get("content") or {}).get("url")}

    added = changed = unchanged = 0
    for url, values in wanted.items():
        entry = board.get(url)
        if entry is None:
            entry = json.loads(gh("project", "item-add", str(number), "--owner", owner,
                                  "--url", url, "--format", "json"))
            current = dict.fromkeys(FIELDS)
            added += 1
        else:
            current = field_values(entry)
            if current == values:
                unchanged += 1
            else:
                changed += 1
        for key, value in values.items():
            if value == current[key]:
                continue
            if value is None:
                change = ["--clear"]
            elif key in DATE_FIELDS:
                change = ["--date", value]
            else:
                change = ["--single-select-option-id", options[key][value]]
            gh("project", "item-edit", "--id", entry["id"], "--project-id", project_id,
               "--field-id", fields[FIELDS[key]]["id"], *change)
    print(f"added {added}, changed {changed}, unchanged {unchanged}")


def main():
    parser = argparse.ArgumentParser(description="Export and import a GitHub project board.")
    commands = parser.add_subparsers(dest="command", required=True)
    export_parser = commands.add_parser("export", help="write a board to a file")
    import_parser = commands.add_parser("import", help="bring a board to the state of a file")
    for command in (export_parser, import_parser):
        command.add_argument("--owner", required=True)
        command.add_argument("--project", required=True, type=int, metavar="NUMBER")
    export_parser.add_argument("--out", required=True, metavar="FILE")
    import_parser.add_argument("--in", required=True, metavar="FILE", dest="file")
    import_parser.add_argument("--map", action="append", default=[], metavar="OLD=NEW")
    args = parser.parse_args()
    try:
        if args.command == "export":
            export_board(args.owner, args.project, args.out)
        else:
            import_board(args.owner, args.project, args.file, args.map)
    except (MigrationError, OSError) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()
