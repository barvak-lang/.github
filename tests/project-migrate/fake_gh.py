"""Fake `gh` for the project migration tests (isthmos/.github#128).

Implements only the `gh project` subcommands the script uses, with the same flags and output
shape as the real one. The board lives in the JSON file named by FAKE_GH_STATE:
  fields      field list, as `gh project field-list` returns it
  items       item list, as `gh project item-list` returns it
  calls       every call received, in order
  fail_write  number of the write call that fails (1 is the first), or null
"""

import argparse
import json
import os
import sys
from pathlib import Path

PROJECT_ID = "PROJECT_SAMPLE"
WRITES = {"item-add", "item-edit"}


def parse(argv):
    parser = argparse.ArgumentParser(prog="gh project", allow_abbrev=False)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("view", "field-list", "item-list", "item-add"):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("number", type=int)
        command.add_argument("--owner", required=True)
        command.add_argument("--format", choices=["json"], required=True)
        if name == "view":
            command.add_argument("--jq", choices=[".id"], required=True)
        elif name == "item-add":
            command.add_argument("--url", required=True)
        else:
            command.add_argument("--limit", type=int, default=30)  # the default of the real gh
    edit = commands.add_parser("item-edit", allow_abbrev=False)
    for flag in ("--id", "--project-id", "--field-id"):
        edit.add_argument(flag, required=True)
    value = edit.add_mutually_exclusive_group(required=True)
    value.add_argument("--single-select-option-id")
    value.add_argument("--date")
    value.add_argument("--clear", action="store_true")
    return parser.parse_args(argv)


def item_edit(state, args):
    if args.project_id != PROJECT_ID:
        sys.exit("fake gh: unknown project id")
    item = next(item for item in state["items"] if item["id"] == args.id)
    field = next(field for field in state["fields"] if field["id"] == args.field_id)
    key = field["name"].lower()
    if args.clear:
        item.pop(key, None)
    elif args.date:
        item[key] = args.date
    else:
        item[key] = next(option["name"] for option in field["options"]
                         if option["id"] == args.single_select_option_id)


def main():
    path = Path(os.environ["FAKE_GH_STATE"])
    state = json.loads(path.read_text(encoding="utf-8"))
    argv = sys.argv[1:]
    state["calls"].append(argv)
    path.write_text(json.dumps(state), encoding="utf-8")
    if argv[:1] != ["project"]:
        sys.exit("fake gh: only `gh project` is supported")
    args = parse(argv[1:])

    writes = sum(call[1] in WRITES for call in state["calls"])
    if args.command in WRITES and writes == state["fail_write"]:
        sys.exit("fake gh: simulated failure")

    if args.command == "view":
        print(PROJECT_ID)
    elif args.command == "field-list":
        print(json.dumps({"fields": state["fields"][:args.limit],
                          "totalCount": len(state["fields"])}))
    elif args.command == "item-list":
        print(json.dumps({"items": state["items"][:args.limit],
                          "totalCount": len(state["items"])}))
    elif args.command == "item-add":
        item = {"id": f"ITEM_{args.url}", "content": {"type": "Issue", "url": args.url}}
        state["items"].append(item)
        print(json.dumps({"id": item["id"], "url": args.url}))
    else:
        item_edit(state, args)
    path.write_text(json.dumps(state), encoding="utf-8")


main()
