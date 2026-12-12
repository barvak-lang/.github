#!/usr/bin/env python3
"""
Isthmos — roadmap schedule.

Spreads the roadmap tasks defined in isthmos-roadmap-setup.py over time and
writes the result to GitHub:
  * project date fields "Start date" and "Target date" on every open item
    (epics span their tasks)
  * milestone due dates in every repository (the Friday of the week in which
    the milestone's last task ends)

Planning model (change the constants here and re-run):
  * Pace, not windows: every milestone has a fixed pace (business days per
    size unit, PACE). A milestone starts on its planned start (EARLIEST) or the
    Monday after the previous milestone ends, whichever is later, and ends when
    its last task ends. Work is never compressed to fit a date; late work moves
    the following milestones.
  * Agents: at most LANES agent tasks in flight at the same time.
  * The human: HUMAN_SLOTS_PER_WEEK slots a week (about 5 hours). Reviewing an
    agent pull request takes REVIEW_SLOTS (RFC pull requests take more), and a
    Human task takes HUMAN_TASK_SLOTS by size. An agent task ends on the day its
    review fits; a Human task ends on the Friday of the week its last slot fits.
  * DECISION_MARGIN: business days for the human decision after the review of
    an RFC on the critical path; dependents wait for it.
  * Items already Done in the project are left out: they take no lane and no
    slot, keep their dates, and never block anything.
  * FIRST: what blocks the compiler work, and the critical path to the type
    system chapter, takes the lanes before the rest, always after its blockers.
  * START_EARLY: tasks that start as soon as their blockers are done, before their
    milestone begins, without extending the milestone in which they run.
  * SCHEDULE_IN: an epic's tasks are scheduled with an earlier milestone while
    keeping their own milestone.
  * TASK_SCHEDULE_IN: like SCHEDULE_IN, for a single task.
  * NOT_BEFORE: tasks that cannot start before a given date.
  * Durations are business days; a task starts the business day after every
    task that blocks it ends.

Usage
  python3 isthmos-roadmap-schedule.py               # print the plan only (reads GitHub)
  python3 isthmos-roadmap-schedule.py --apply       # write it to GitHub
  python3 isthmos-roadmap-schedule.py --slots 4 --margin 3   # try other values

Safe to re-run: every value is set, never appended.
"""

import datetime as dt
import importlib.util
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("roadmap", HERE / "isthmos-roadmap-setup.py")
roadmap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(roadmap)

ORG, REPOS, ITEMS, gh, gh_json = (roadmap.ORG, roadmap.REPOS, roadmap.ITEMS,
                                  roadmap.gh, roadmap.gh_json)

DAY = dt.date.fromisoformat
LANES = 2
SIZE_WEIGHT = {"XS": 0.5, "S": 1, "M": 3, "L": 6}

MILESTONES = ["Foundations", "v0.1.0-alpha", "v0.2.0-alpha", "v0.3.0-alpha", "v0.4.0-alpha", "v0.5.0-alpha"]

# Planned first day of each milestone; the actual start can only be later.
EARLIEST = {
    "Foundations": DAY("2026-12-14"),
    "v0.1.0-alpha": DAY("2027-03-08"),
    "v0.2.0-alpha": DAY("2027-08-02"),
    "v0.3.0-alpha": DAY("2027-09-27"),
    "v0.4.0-alpha": DAY("2028-01-17"),
    "v0.5.0-alpha": DAY("2028-01-17"),
}

# Business days per size unit (M = 3 units, L = 6).
PACE = {"Foundations": 2.0, "v0.1.0-alpha": 2.1, "v0.2.0-alpha": 2.1, "v0.3.0-alpha": 3.0,
        "v0.4.0-alpha": 3.0, "v0.5.0-alpha": 3.0}

# The human's weekly capacity, in slots of about 1.5 to 2 hours (5 hours a week).
HUMAN_SLOTS_PER_WEEK = 3
REVIEW_SLOTS = {"default": 1, "type:rfc": 2}          # per agent pull request
HUMAN_TASK_SLOTS = {"XS": 1, "S": 2, "M": 3, "L": 6}  # per Human task

# Weeks (by their Monday) with a different capacity (decision of 2026-12-11:
# 1 slot a week from 2026-12-21 to 2027-01-03).
HUMAN_SLOTS_IN_WEEK = {DAY("2026-12-21"): 1, DAY("2026-12-28"): 1}

# Business days for the human decision after the review of a critical-path RFC.
DECISION_MARGIN = {"R-PROCESS": 5, "R-COMPLANG": 5, "R-RUSTV01": 5, "R-HEALTHPRIM": 5,
                   "R-RUSTV02": 5, "R-VIEWAPI": 5, "R-RUSTAPI": 5, "R-REACT": 5, "R-FHIRVER": 5}

# Scheduled first inside their milestone, in this order (decision of 2026-12-09):
# the RFC chain and the Rust RFCs, then agent roles, protocol check, hooks,
# distribution, test protection and the role files the compiler needs first;
# the health-primitives RFC gates chapter 02. Everything else follows in ITEMS order.
FIRST = [
    "F-AGENTS", "S-OUTLINE", "S-MVP", "R-PROCESS", "R-BACKFILL", "S-TYPES",
    "R-COMPLANG", "R-RUSTV01", "C-SCAFFOLD", "C-CI", "C-INDENT",
    "A-ROLES", "A-PROTOCHECK", "A-PUSHGUARD", "A-DISTRIB", "A-QAGUARD",
    "A-ROLE-ORCH", "A-ROLE-GRAMMAR", "A-RECAL", "A-ADVISORS", "R-HEALTHPRIM",
]

# Epic -> milestone its tasks are scheduled with (their milestone does not change).
# The health specification (isthmos/spec#29) must be finished before the FHIR
# implementation (isthmos/isthmos#57) starts.
SCHEDULE_IN = {"E-SPEC03": "v0.2.0-alpha"}

# Task -> milestone it is scheduled with (decision of 2026-12-11: local FHIR servers
# need only the CLI, so they are built in the v0.2 window and free a lane in v0.3).
TASK_SCHEDULE_IN = {"H-SERVICES": "v0.2.0-alpha"}

# Tasks that start as soon as their blockers are done, even before their milestone
# begins (decision of 2026-12-10: validate Langium, significant indentation and Rust
# generation early, while the specification can still change). They keep their
# milestone and its pace, and they do not extend the milestone in which they run.
START_EARLY = ["C-SCAFFOLD", "C-CI", "S-LEX", "C-INDENT", "X-SKELETON"]

# Tasks that cannot start before a date (decision of 2026-12-10: recalibrate the
# schedule after 6 weeks of Foundations; decision of 2026-12-11: Foundations starts on
# 2026-12-14 and the two holiday weeks do not count, so 2027-02-08).
NOT_BEFORE = {"A-RECAL": DAY("2027-02-08")}

DATE_FIELDS = ["Start date", "Target date"]

# ---------------------------------------------------------------- planning

def next_business_day(day):
    day += dt.timedelta(days=1)
    while day.weekday() >= 5:
        day += dt.timedelta(days=1)
    return day


def add_business_days(start, days):
    """Last business day of a task that starts on `start` and lasts `days` business days."""
    end = start
    for _ in range(days - 1):
        end = next_business_day(end)
    return end


def monday(day):
    return day - dt.timedelta(days=day.weekday())


def friday(day):
    return monday(day) + dt.timedelta(days=4)


def week(day):
    return day.isocalendar()[:2]


class Human:
    """Weekly slot ledger for the one human who reviews and decides."""

    def __init__(self, slots_per_week):
        self.slots_per_week = slots_per_week
        self.used = {}
        self.capacity = {}

    def capacity_of(self, day):
        return HUMAN_SLOTS_IN_WEEK.get(monday(day), self.slots_per_week)

    def take(self, day, slots):
        """Take `slots` from the week of `day` onwards; return the day the last one is taken
        (`day` itself in its own week, a Monday in a later week)."""
        last = day
        while slots > 0:
            self.capacity[week(day)] = self.capacity_of(day)
            free = self.capacity[week(day)] - self.used.get(week(day), 0)
            if free > 0:
                taken = min(free, slots)
                self.used[week(day)] = self.used.get(week(day), 0) + taken
                slots -= taken
                last = day
            if slots > 0:
                day = monday(day) + dt.timedelta(days=7)
        return last


def window_of(item):
    """Milestone with which a task is scheduled."""
    if item["key"] in START_EARLY:
        return MILESTONES[0]
    if item["key"] in TASK_SCHEDULE_IN:
        return TASK_SCHEDULE_IN[item["key"]]
    return SCHEDULE_IN.get(item.get("parent"), item["milestone"])


def span_of(item):
    """Milestone whose start and end a task counts for."""
    return item["milestone"] if item["key"] in START_EARLY else window_of(item)


def priority_order(items):
    """Topological order that prefers FIRST (in its order), then the order of ITEMS."""
    index = {item["key"]: item for item in items}
    rank = {item["key"]: (0, FIRST.index(item["key"])) if item["key"] in FIRST else (1, n)
            for n, item in enumerate(items)}
    left, done, order = list(items), set(), []
    while left:
        ready = [item for item in left
                 if all(key in done or index[key]["kind"] == "epic" for key in item["blocked_by"])]
        if not ready:
            sys.exit("dependency cycle among: " + ", ".join(item["key"] for item in left))
        chosen = min(ready, key=lambda item: rank[item["key"]])
        order.append(chosen)
        done.add(chosen["key"])
        left.remove(chosen)
    return order


def review_slots(item):
    return REVIEW_SLOTS["type:rfc"] if "type:rfc" in item["labels"] else REVIEW_SLOTS["default"]


def schedule(done_keys):
    """Place every open task; fill item['start'] and item['end'] and return milestone spans."""
    index = {item["key"]: item for item in ITEMS}
    tasks = [item for item in priority_order(ITEMS)
             if item["kind"] != "epic" and item["key"] not in done_keys]
    human = Human(HUMAN_SLOTS_PER_WEEK)
    spans, previous_end = {}, None
    lanes = [EARLIEST[MILESTONES[0]]] * LANES
    for milestone in MILESTONES:
        first = EARLIEST[milestone]
        if previous_end:
            first = max(first, monday(previous_end) + dt.timedelta(days=7))
        lanes = [max(lane, first) for lane in lanes]      # early tasks may still hold a lane
        group = [task for task in tasks if window_of(task) == milestone]
        for task in group:                                # topological order
            ready = max(first, NOT_BEFORE.get(task["key"], first))
            for key in task["blocked_by"]:
                blocker = index[key]
                if blocker["kind"] != "epic" and key not in done_keys:
                    ready = max(ready, next_business_day(blocker["end"]))
            if task["executor"] == "Human":
                start = ready
                end = friday(human.take(start, HUMAN_TASK_SLOTS[task["size"]]))
            else:
                lane = min(range(LANES), key=lambda n: max(lanes[n], ready))
                start = max(lanes[lane], ready)
                pace = PACE[span_of(task)] if task["key"] in START_EARLY else PACE[milestone]
                days = max(2, round(SIZE_WEIGHT[task["size"]] * pace))
                work_end = add_business_days(start, days)
                lanes[lane] = next_business_day(work_end)
                end = max(work_end, human.take(work_end, review_slots(task)))
            margin = DECISION_MARGIN.get(task["key"], 0)
            if margin:
                end = add_business_days(next_business_day(end), margin)
            task["start"], task["end"] = start, end
        counted = [task for task in tasks if span_of(task) == milestone and task.get("end")]
        previous_end = max(task["end"] for task in counted)
        spans[milestone] = (min([first] + [task["start"] for task in counted]), previous_end)
    for item in ITEMS:
        if item["kind"] == "epic":
            children = [task for task in tasks if task.get("parent") == item["key"]]
            if children:
                item["start"] = min(task["start"] for task in children)
                item["end"] = max(task["end"] for task in children)
    return spans, human


def done_items():
    """Keys whose project Status is Done (read from GitHub)."""
    existing = roadmap.existing_issues()
    by_issue = {issue: key for key, issue in existing.items()}
    projects = gh_json("project", "list", "--owner", ORG, "--format", "json")["projects"]
    project = next(p for p in projects if p["title"] == roadmap.PROJECT)
    listing = gh_json("project", "item-list", str(project["number"]), "--owner", ORG,
                      "--format", "json", "--limit", "500")["items"]
    done = set()
    for entry in listing:
        content = entry.get("content") or {}
        repo = (content.get("repository") or "").split("/")[-1]
        key = by_issue.get((repo, content.get("number")))
        if key and entry.get("status") == "Done":
            done.add(key)
    return done


def print_plan(spans, human, done_keys):
    print(f"Done, left out: {', '.join(sorted(done_keys)) or 'none'}")
    for milestone in MILESTONES:
        first, last = spans[milestone]
        print(f"\n{milestone}: {first} → {last} (due {friday(last)}), "
              f"pace {PACE[milestone]} days per size unit")
        group = [item for item in ITEMS if item["kind"] != "epic" and item.get("start")
                 and span_of(item) == milestone]
        for item in sorted(group, key=lambda entry: (entry["start"], entry["key"])):
            who = "H" if item["executor"] == "Human" else " "
            note = "" if item["milestone"] == milestone else f"  [milestone {item['milestone']}]"
            note += "  [starts early]" if item["key"] in START_EARLY else ""
            print(f"  {item['start']} → {item['end']}  {item['size']:>2} {who} "
                  f"{item['key']:<16} {item['title']}{note}")
    full = sum(1 for wk, used in human.used.items() if used >= human.capacity[wk])
    print(f"\nHuman: {len(human.used)} weeks with work, {full} of them at full capacity "
          f"({HUMAN_SLOTS_PER_WEEK} slots a week; {len(HUMAN_SLOTS_IN_WEEK)} weeks with their own capacity)")

# ------------------------------------------------------------------ apply

def apply(spans, done_keys):
    print("==> Milestone due dates")
    for repo in REPOS:
        milestones = gh_json("api", f"repos/{ORG}/{repo}/milestones?state=all&per_page=100")
        for milestone in milestones:
            span = spans.get(milestone["title"])
            if span:
                gh("api", "-X", "PATCH", f"repos/{ORG}/{repo}/milestones/{milestone['number']}",
                   "-f", f"due_on={friday(span[1]).isoformat()}T23:59:59Z", "--silent")
        print(f"    {repo} ok")

    print("==> Project date fields")
    projects = gh_json("project", "list", "--owner", ORG, "--format", "json")["projects"]
    project = next(p for p in projects if p["title"] == roadmap.PROJECT)
    number, project_id = str(project["number"]), project["id"]
    fields = gh_json("project", "field-list", number, "--owner", ORG, "--format", "json",
                     "--limit", "100")["fields"]
    names = {field["name"] for field in fields}
    for name in DATE_FIELDS:
        if name not in names:
            gh("project", "field-create", number, "--owner", ORG, "--name", name, "--data-type", "DATE")
    fields = gh_json("project", "field-list", number, "--owner", ORG, "--format", "json",
                     "--limit", "100")["fields"]
    field_id = {field["name"]: field["id"] for field in fields}

    print("==> Item dates")
    listing = gh_json("project", "item-list", number, "--owner", ORG, "--format", "json",
                      "--limit", "500")["items"]
    item_id = {}
    for entry in listing:
        content = entry.get("content") or {}
        repo = (content.get("repository") or "").split("/")[-1]
        item_id[(repo, content.get("number"))] = entry["id"]

    existing = roadmap.existing_issues()
    dated = skipped = 0
    for item in ITEMS:
        if item["key"] in done_keys or not item.get("start"):
            skipped += 1
            continue
        repo_number = existing.get(item["key"])
        project_item = item_id.get(repo_number) if repo_number else None
        if not project_item:
            roadmap.warn(f"{item['key']} not found in the project; skipped")
            skipped += 1
            continue
        for name, value in (("Start date", item["start"]), ("Target date", item["end"])):
            gh("project", "item-edit", "--id", project_item, "--project-id", project_id,
               "--field-id", field_id[name], "--date", value.isoformat())
        dated += 1
    print(f"    ok ({dated} items dated, {skipped} skipped: Done or not in the project)")

    known = set(existing.values())
    for entry in listing:
        content = entry.get("content") or {}
        repo = (content.get("repository") or "").split("/")[-1]
        if (content.get("type") == "Issue" and (repo, content.get("number")) not in known
                and not (entry.get("start date") and entry.get("target date"))):
            roadmap.warn(f"{content.get('repository')}#{content.get('number')} is in the project "
                         "without dates and is not defined in isthmos-roadmap-setup.py; date it by hand")


def option(name):
    if name in sys.argv:
        position = sys.argv.index(name)
        if position + 1 >= len(sys.argv):
            sys.exit(f"{name} needs a number")
        return int(sys.argv[position + 1])
    return None


if __name__ == "__main__":
    if option("--slots") is not None:
        HUMAN_SLOTS_PER_WEEK = option("--slots")
    if option("--margin") is not None:
        DECISION_MARGIN = {key: option("--margin") for key in DECISION_MARGIN}
    done = done_items()
    plan_spans, plan_human = schedule(done)
    print_plan(plan_spans, plan_human, done)
    if "--apply" in sys.argv:
        apply(plan_spans, done)
