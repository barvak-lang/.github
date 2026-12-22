"""Fake `gh` for the roadmap links tests (isthmos/.github#135).

Implements only `gh api graphql` with the query the script sends: one page of the issues of a
repository with their links, in the shape of the real API. The issues live in the JSON file
named by FAKE_GH_STATE:
  repos            issues by `owner/name`, each with url, state, parent and blocked_by
  page_size        most issues returned in one page
  calls            every call received, in order
  fail_call        number of the call that fails (1 is the first), or null
  hidden_issues    issues counted in totalCount but never returned
  hidden_blockers  the same for the blocked-by links of every issue
"""

import json
import os
import re
import sys
from pathlib import Path


def parse(argv):
    """The variables of the call, `query` included."""
    if argv[:2] != ["api", "graphql"] or len(argv) % 2 or set(argv[2::2]) != {"-f"}:
        sys.exit("fake gh: only `gh api graphql -f key=value ...` is supported")
    return dict(value.split("=", 1) for value in argv[3::2])


def page_of_issues(state, variables):
    query = variables["query"]
    states = re.search(r"states: \[([A-Z, ]+)\]", query)[1].split(", ")
    issues = [issue for issue in state["repos"][f"{variables['owner']}/{variables['name']}"]
              if issue["state"] in states]
    start = int(variables.get("after", 0))
    end = start + min(state["page_size"], int(re.search(r"issues\(first: (\d+)", query)[1]))
    blockers = int(re.search(r"blockedBy\(first: (\d+)", query)[1])
    return {
        "totalCount": len(issues) + state["hidden_issues"],
        "pageInfo": {"hasNextPage": end < len(issues), "endCursor": str(end)},
        "nodes": [{
            "url": issue["url"],
            "parent": issue["parent"] and {"url": issue["parent"]},
            "blockedBy": {"totalCount": len(issue["blocked_by"]) + state["hidden_blockers"],
                          "nodes": [{"url": url} for url in issue["blocked_by"][:blockers]]},
        } for issue in issues[start:end]],
    }


def main():
    path = Path(os.environ["FAKE_GH_STATE"])
    state = json.loads(path.read_text(encoding="utf-8"))
    state["calls"].append(sys.argv[1:])
    path.write_text(json.dumps(state), encoding="utf-8")
    variables = parse(sys.argv[1:])
    if len(state["calls"]) == state["fail_call"]:
        sys.exit("fake gh: simulated failure")
    if f"{variables['owner']}/{variables['name']}" not in state["repos"]:
        sys.exit("fake gh: Could not resolve to a Repository")
    print(json.dumps({"data": {"repository": {"issues": page_of_issues(state, variables)}}}))


main()
