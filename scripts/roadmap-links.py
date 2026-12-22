#!/usr/bin/env python3
"""
Roadmap issue links — export and check.

`export` writes the parent (sub-issue) link and the blocked-by links of every issue of the given
repositories, open and closed, to a JSON file. `check` compares that file with the links on
GitHub and prints every difference. Both only read from GitHub.

Requirements: gh logged in with read access to the repositories.
Usage:
  python3 roadmap-links.py export --repo OWNER/NAME [--repo OWNER/NAME ...] --out FILE
  python3 roadmap-links.py check --repo OWNER/NAME [--repo OWNER/NAME ...] --in FILE \\
      [--map OLD=NEW ...]

--map rewrites the URLs of the file from OLD to NEW, each an `owner` or an `owner/repo`; the
longest match wins. `check` exits 0 with no differences and 1 otherwise, errors included.
"""

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("migrate", HERE / "roadmap-project-migrate.py")
migrate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(migrate)

MigrationError, gh, parse_map, map_url = (migrate.MigrationError, migrate.gh,
                                          migrate.parse_map, migrate.map_url)

# GitHub allows at most 50 blocked-by links per issue, so one page of 100 holds them all
# (https://github.blog/changelog/2025-08-21-dependencies-on-issues/); complete() stops the
# script if that ever changes.
QUERY = """
query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    issues(first: 100, after: $after, states: [OPEN, CLOSED],
           orderBy: {field: CREATED_AT, direction: ASC}) {
      totalCount
      pageInfo { hasNextPage endCursor }
      nodes { url parent { url } blockedBy(first: 100) { totalCount nodes { url } } }
    }
  }
}
"""


# ----------------------------------------------------------------- reading

def complete(nodes, total, where, what):
    """The nodes read from GitHub; an incomplete list is an error."""
    if len(nodes) != total:
        raise MigrationError(f"{where}: read {len(nodes)} of {total} {what}")
    return nodes


def read_repo(repo):
    """Every issue node of a repository."""
    owner, name = repo.split("/")
    nodes, after = [], []
    while True:
        answer = json.loads(gh("api", "graphql", "-f", f"owner={owner}", "-f", f"name={name}",
                               *after, "-f", f"query={QUERY}"))
        page = answer["data"]["repository"]["issues"]
        nodes += page["nodes"]
        if not page["pageInfo"]["hasNextPage"]:
            return complete(nodes, page["totalCount"], repo, "issues")
        after = ["-f", f"after={page['pageInfo']['endCursor']}"]


def read_links(repos):
    """The links on GitHub by issue URL: {"parent": URL or None, "blocked_by": sorted URLs}."""
    links = {}
    for repo in repos:
        for node in read_repo(repo):
            blockers = complete(node["blockedBy"]["nodes"], node["blockedBy"]["totalCount"],
                                node["url"], "blocked-by links")
            links[node["url"]] = {"parent": node["parent"] and node["parent"]["url"],
                                  "blocked_by": sorted(blocker["url"] for blocker in blockers)}
    return links


def read_file(path, mapping):
    """The links of the file by issue URL, already mapped."""
    links = {}
    try:
        for issue in json.loads(Path(path).read_text(encoding="utf-8"))["issues"]:
            url = map_url(issue["url"], mapping)
            if url in links:
                raise MigrationError(f"{url} appears twice in the file")
            links[url] = {"parent": issue["parent"] and map_url(issue["parent"], mapping),
                          "blocked_by": [map_url(blocker, mapping)
                                         for blocker in issue["blocked_by"]]}
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise MigrationError(f"{path} is not a file written by export: {error!r}") from error
    return links


# ---------------------------------------------------------------- commands

def export_links(repos, path):
    links = read_links(repos)
    backup = {"repos": repos, "issues": [{"url": url, **links[url]} for url in sorted(links)]}
    Path(path).write_text(json.dumps(backup, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
    print(f"exported {len(links)} issues")


def differences(wanted, current):
    """One line for each difference between the links of the file and those on GitHub."""
    lines = []
    for url in sorted(wanted.keys() | current.keys()):
        if url not in current:
            lines.append(f"missing issue: {url}")
            continue
        if url not in wanted:
            lines.append(f"issue not in the file: {url}")
            continue
        before, after = wanted[url], current[url]
        if before["parent"] != after["parent"]:
            lines.append(f"parent differs: {url}: {before['parent'] or 'none'} in the file, "
                         f"{after['parent'] or 'none'} on GitHub")
        old, new = set(before["blocked_by"]), set(after["blocked_by"])
        lines += [f"blocked-by link removed: {url} blocked by {link}" for link in sorted(old - new)]
        lines += [f"blocked-by link added: {url} blocked by {link}" for link in sorted(new - old)]
    return lines


def check_links(repos, path, pairs):
    """Prints the differences and returns the exit code."""
    wanted = read_file(path, parse_map(pairs))
    lines = differences(wanted, read_links(repos))
    print("\n".join(lines) or "no differences")
    return 1 if lines else 0


def repository(value):
    if not re.fullmatch(r"[^/\s]+/[^/\s]+", value):
        raise argparse.ArgumentTypeError(f"{value}: use OWNER/NAME")
    return value


def main():
    parser = argparse.ArgumentParser(description="Export and check the links of GitHub issues.")
    commands = parser.add_subparsers(dest="command", required=True)
    export_parser = commands.add_parser("export", help="write the links to a file")
    check_parser = commands.add_parser("check", help="compare a file with the links on GitHub")
    for command in (export_parser, check_parser):
        command.add_argument("--repo", required=True, action="append", type=repository,
                             metavar="OWNER/NAME", dest="repos")
    export_parser.add_argument("--out", required=True, metavar="FILE")
    check_parser.add_argument("--in", required=True, metavar="FILE", dest="file")
    check_parser.add_argument("--map", action="append", default=[], metavar="OLD=NEW")
    args = parser.parse_args()
    try:
        if args.command == "export":
            export_links(args.repos, args.out)
        else:
            sys.exit(check_links(args.repos, args.file, args.map))
    except (MigrationError, OSError) as error:
        sys.exit(f"error: {error}")


if __name__ == "__main__":
    main()
