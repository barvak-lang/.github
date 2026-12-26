#!/usr/bin/env python3
"""
Barvak — agent-ready roadmap setup.

Creates, in the GitHub organization "barvak-lang":
  * labels (type, area, coordination) in every repository
  * milestones in every repository
  * native organization issue types (Epic, Task) on every issue; the project's
    built-in Type field shows them ("Type" is reserved for issue types)
  * Project fields: Executor, Size, Priority
  * Epics and Tasks as issues, each task written as a complete, verifiable
    specification an agent can execute without outside context
  * native sub-issue links (epic -> task) and "blocked by" dependencies
  * every issue added to the "Barvak Roadmap" project with its fields set

Everything the agents need lives in the issues. Nothing is kept outside them.

Requirements
  * gh CLI authenticated with the "project" scope:   gh auth refresh -s project
  * "admin:org" scope too, only if the Epic issue type must be created:
      gh auth refresh -s admin:org
  * repositories .github, spec, rfcs, barvak already created
  * project "Barvak Roadmap" already created in the organization
  * recommended: in the project UI, set the Status options to
      Backlog, Ready, In progress, In review, Blocked, Done
    (new issues are set to Backlog when that option exists)

Safe to re-run: every issue carries a hidden key; existing ones are skipped.

Usage
  python3 barvak-roadmap-setup.py                      # create what is missing
  python3 barvak-roadmap-setup.py --update KEY[,KEY…]  # re-render existing issues

--update rewrites the title, body and milestone of the named issues from ITEMS
(ALL = every existing issue), sets Executor, Size and Priority (never Status),
adds missing "blocked by" links and removes links to other keyed issues that
ITEMS no longer lists. Use it after changing an existing item here.
"""

import json
import subprocess
import sys

ORG = "barvak-lang"
PROJECT = "Barvak Roadmap"
REPOS = [".github", "spec", "rfcs", "barvak"]

# ----------------------------------------------------------------- helpers

def gh(*args, check=True, input_text=None):
    result = subprocess.run(["gh", *args], capture_output=True, text=True, input=input_text)
    if check and result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:4])} …\n{result.stderr.strip()}")
    return result.stdout.strip()


def gh_json(*args):
    out = gh(*args)
    return json.loads(out) if out else None


def warn(message):
    print(f"    ! {message}", file=sys.stderr)

# ------------------------------------------------------------------ labels

LABELS = [
    ("type:epic", "0F1B3D", "Capability grouping several tasks"),
    ("type:feature", "1E3A8A", "New capability"),
    ("type:spec", "3B82F6", "Language specification work"),
    ("type:rfc", "6366F1", "Design proposal or decision record"),
    ("type:chore", "94A3B8", "Setup, tooling, maintenance"),
    ("type:bug", "DC2626", "Something is not working"),
    ("type:docs", "0EA5E9", "Documentation"),
    ("area:grammar", "F59E0B", "Parser, lexer, syntax"),
    ("area:types", "D97706", "Type system"),
    ("area:validation", "B45309", "Semantic checks"),
    ("area:runtime", "0891B2", "Code generation and execution"),
    ("area:stdlib", "0E7490", "Standard library"),
    ("area:concurrency", "0369A1", "Async, tasks, parallelism"),
    ("area:fhir", "EA580C", "HL7 FHIR namespace"),
    ("area:terminology", "C2410C", "SNOMED, LOINC, ICD, ValueSets"),
    ("area:openehr", "16A34A", "openEHR archetypes, templates and AQL"),
    ("area:api", "BE185D", "api declarations, Rust backend and generated contract"),
    ("area:view", "DB2777", "view declarations, React generation and clinical components"),
    ("area:cli", "0F766E", "barvak command"),
    ("area:lsp", "0D9488", "Language server and editors"),
    ("area:packages", "14B8A6", "Package manager and registry"),
    ("area:security", "7C3AED", "Security, audit, consent, auth"),
    ("area:governance", "64748B", "License, community, process"),
    ("area:ci", "475569", "Continuous integration"),
    ("agent:working", "22D3EE", "An agent is working on this issue"),
    ("needs:human-decision", "E11D48", "Blocked until a human answers in the issue"),
    ("needs:review", "A855F7", "Pull request ready for human review"),
    ("good first issue", "22C55E", "Good for newcomers"),
]

MILESTONES = [
    ("Foundations", "Repositories, license, community files, agent protocol, spec outline and MVP scope"),
    ("v0.1.0-alpha", "Executable sequential core: operators, control flow, loops, collections, functions, errors, modules, tests, barvak run"),
    ("v0.2.0-alpha", "Classes and concurrency: classes and modifiers, async / await with Task[T], structured parallelism"),
    ("v0.3.0-alpha", "First health capabilities: fhir namespace (R5 default, R4 supported), Code[ValueSet], barvak services, tested against HAPI FHIR, Firely Server and Microsoft FHIR Server"),
    ("v0.4.0-alpha", "api: Rust backend with api handlers, OpenAPI contract and generated TypeScript client, SMART on FHIR / Keycloak authorization and audit by default"),
    ("v0.5.0-alpha", "view: generation to React and TypeScript, minimal clinical component library and escape hatch; radiology pilot built with Barvak, front and back"),
]

ISSUE_TYPES = {
    "Epic": ("Capability grouping several tasks", "purple"),
    "Task": ("A specific piece of work", "yellow"),
}

PROJECT_FIELDS = {
    "Executor": ["Agent", "Human"],
    "Size": ["XS", "S", "M", "L"],
    "Priority": ["High", "Medium", "Low"],
}

# --------------------------------------------------- shared requirements

COMMON_DOD = [
    "Pull request references this issue with `Closes <issue>` and changes nothing outside the scope of this issue.",
    "Every ambiguity was raised as a comment on this issue with the `needs:human-decision` label; nothing was guessed.",
    "No real patient data anywhere (code, tests, fixtures, examples): synthetic data only.",
    "Progress notes and decisions are recorded as comments on this issue.",
]

# Requirements, verification and definition of done depend on the kind of task
# (decision of 2026-12-11), not on the repository.
# Code tasks name their stacks with `stack=`; a task that touches both the compiler
# and Rust lists both and gets both verifications.
STACKS = {
    "ts": dict(  # compiler and LSP code (RFC 0009, barvak-lang/rfcs#7)
        nfr=["TypeScript strict mode with pnpm on Node.js, at the versions that `.node-version` and the root `package.json` pin (C-SCAFFOLD, barvak-lang/barvak#28; RFC 0009, barvak-lang/rfcs#7).",
             "Diagnostics include file, line and column, and suggest a fix when one is known.",
             "Output is deterministic: the same input always produces the same output."],
        dod=["`pnpm build`, `pnpm lint` and `pnpm test` pass locally and in CI."],
        verify="pnpm install && pnpm build && pnpm lint && pnpm test"),
    "rust": dict(  # generated Rust and the barvak-runtime crate
        nfr=["Rust 1.100.1, the stable toolchain that `rust-toolchain.toml` pins, and edition 2024 (RFC 0010, barvak-lang/rfcs#9); no warnings under `cargo clippy --all-targets -- -D warnings`."],
        dod=["`cargo build`, `cargo test` and `cargo clippy --all-targets -- -D warnings` pass locally and in CI."],
        verify="# at the repository root for the barvak-runtime crate, and at the root of the generated workspace for generated code (RFC 0010)\ncargo build && cargo test && cargo clippy --all-targets -- -D warnings"),
    "react": dict(  # React frontend code
        nfr=["TypeScript strict mode with pnpm."],
        dod=["`pnpm build`, `pnpm lint` and `pnpm test` pass for the frontend code locally and in CI."],
        verify="pnpm install && pnpm build && pnpm lint && pnpm test"),
}

CODE_DOD = [
    "New behavior is covered by tests (parser, validator, runtime or end-to-end as relevant).",
    "No new runtime dependency (npm or Cargo) without an accepted RFC.",
    "CHANGELOG.md has an entry under Unreleased.",
]

# Documentation tasks (Agent tasks in .github, spec and rfcs): no build requirements, no CHANGELOG.
# Their default Verification lints only the Markdown files of the task's Interfaces (docs_lint)
# and ends with the reviewer line (decisions of 2026-12-16, barvak-lang/.github#70).
DOCS_REVIEW = "# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub and every link."
DOCS = {
    ".github": dict(nfr=[], dod=["Files render correctly on GitHub and every link resolves."],
                    verify=DOCS_REVIEW),
    "spec": dict(nfr=["NFR-1: Written in English; normative statements use the BCP 14 key words (MUST, SHOULD, MAY; RFC 2119 and RFC 8174)."],
                 dod=["Every chapter or document the task creates is linked from the specification README.",
                      "Every code example is fully and explicitly typed, uses descriptive identifiers and a `barvak` code block, and is marked illustrative.",
                      "Open questions are filed as new issues, not left as TODOs in the text."],
                 verify=DOCS_REVIEW),
    "rfcs": dict(nfr=[], dod=["RFC follows the template, has a status, and is listed in the RFC index."],
                 verify=DOCS_REVIEW),
}


def docs_lint(item):
    """Lint line for the Markdown paths of a documentation task's Interfaces, or "" if it has none.
    `ls -d` fails first when a path is missing, because markdownlint alone exits 0 on no files.
    `NNNN` becomes a four-digit glob: the RFC process gives the file its number (barvak-lang/rfcs#5)."""
    paths = [entry.split(" (")[0].replace("NNNN", "[0-9][0-9][0-9][0-9]") for entry in item["interfaces"]]
    paths = " ".join(path for path in paths if path.endswith(".md"))
    if not paths:
        return ""
    return (f'ls -d {paths} >/dev/null && npx markdownlint-cli2@0.24.2 {paths}; echo "exit=$?"'
            '   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0\n')

# Agent tasks that change no code and write no chapter or RFC: they use the .github documentation
# profile (decision of 2026-12-12: the copies of the synced files).
NO_CODE_TASKS = {"A-COPY-SPEC", "A-COPY-RFCS", "A-COPY-ISTHMOS", "A-SYNC-SPEC", "A-SYNC-RFCS", "A-SYNC-ISTHMOS", "A-SYNC2-SPEC", "A-SYNC2-RFCS", "A-SYNC2-ISTHMOS", "A-PROTPATHS", "A-SYNCADV-SPEC", "A-SYNCADV-RFCS", "A-SYNCADV-ISTHMOS", "A-SYNC3-SPEC", "A-SYNC3-RFCS", "A-SYNC3-ISTHMOS", "A-PKGAGENTS"}

# Human tasks: no build requirements, no CHANGELOG, no pull request.
HUMAN_VERIFY = "Read the decision recorded on this issue."
HUMAN_DOD = [
    "The decision or result is recorded as a comment on this issue.",
    "No real patient data anywhere: synthetic data only.",
    "A person closes this issue.",
]


# Per-task adjustments of the shared stack text (human decisions of 2026-12-17 on the Ready review of
# barvak-lang/barvak#29, M1 and B5): shared NFRs that do not apply are dropped, DoD items are reworded.
PROFILE_OVERRIDES = {
    "C-CI": dict(drop_nfr=[STACKS["ts"]["nfr"][1], STACKS["ts"]["nfr"][2]],
                 dod={STACKS["rust"]["dod"][0]: "`cargo build --locked`, `cargo test --locked`, `cargo clippy --locked --all-targets -- -D warnings` and `cargo fmt --check` pass in the throwaway run of AC-3.",
                      CODE_DOD[0]: "AC-1 and AC-3 are the tests of this task."}),
    # Human decisions of 2026-12-19 on the Ready review of barvak-lang/barvak#64 (M1, M2, M3, B5).
    "X-SKELETON": dict(drop_nfr=[STACKS["ts"]["nfr"][1], STACKS["ts"]["nfr"][2]],
                       dod={STACKS["rust"]["dod"][0]: "`cargo build --locked`, `cargo test --locked`, `cargo clippy --locked --all-targets -- -D warnings` and `cargo fmt --check` pass at the repository root locally and in CI; in the generated workspace, `cargo build`, `cargo test`, `cargo clippy --all-targets -- -D warnings` and `cargo fmt --check` pass without `--locked` (FR-8).",
                            CODE_DOD[0]: "New behavior is covered by tests; the Vitest tests of this task (snapshot, runtime copy, CLI) do not run cargo: the end-to-end run is in the Verification and in the job of FR-8.",
                            CODE_DOD[1]: "No new runtime dependency (npm or Cargo) without an accepted RFC; workspace packages (`@barvak/codegen-rust`, `@barvak/language`) and packages already in `pnpm-lock.yaml` (`langium`, `vitest`) are not new dependencies."}),
}
CHANGELOG_INTERFACE = "CHANGELOG.md (an entry under Unreleased)"


def profile(item):
    """NFR, definition of done and verification for a task, from its kind."""
    if item["executor"] == "Human":
        return [], HUMAN_DOD, item["verify"] or HUMAN_VERIFY
    if item["stack"]:
        nfr, dod, cmds = [], [], []
        for name in item["stack"]:
            nfr += STACKS[name]["nfr"]; dod += STACKS[name]["dod"]
            if STACKS[name]["verify"] not in cmds:
                cmds.append(STACKS[name]["verify"])
        o = PROFILE_OVERRIDES.get(item["key"], {})
        nfr = [line for line in nfr if line not in o.get("drop_nfr", [])]
        dod = [o.get("dod", {}).get(line, line) for line in COMMON_DOD + dod + CODE_DOD]
        return nfr, dod, item["verify"] or "\n".join(cmds)
    docs = DOCS[".github" if item["key"] in NO_CODE_TASKS else item["repo"]]
    return docs["nfr"], COMMON_DOD + docs["dod"], item["verify"] or docs_lint(item) + docs["verify"]

# ------------------------------------------------------------------ issues
# Each item: key, kind (epic|task), repo, milestone, title, labels,
# executor, size, priority, parent (epic key), blocked_by (keys),
# and the specification sections.

ITEMS = []
# The keys of the tasks copied to each repository keep the suffix they had when their issues were created (N-ISSUES, B1).
KEY_SUFFIX = {"spec": "SPEC", "rfcs": "RFCS", "barvak": "ISTHMOS"}


def epic(key, repo, milestone, title, labels, goal, scope, exit_criteria, priority="High"):
    ITEMS.append(dict(key=key, kind="epic", repo=repo, milestone=milestone, title=title,
                      labels=["type:epic", *labels], executor="Human", size=None,
                      priority=priority, parent=None, blocked_by=[],
                      goal=goal, scope=scope, exit_criteria=exit_criteria))


def task(key, repo, milestone, parent, title, labels, *, context, fr, ac,
         nfr=(), scope_in=(), scope_out=(), interfaces=(), blocked_by=(),
         executor="Agent", size="M", priority="Medium", verify=None, stack=()):
    ITEMS.append(dict(key=key, kind="task", repo=repo, milestone=milestone, title=title,
                      labels=list(labels), executor=executor, size=size, priority=priority,
                      parent=parent, blocked_by=list(blocked_by), context=context,
                      fr=list(fr), nfr=list(nfr), ac=list(ac), scope_in=list(scope_in),
                      scope_out=list(scope_out), interfaces=list(interfaces), verify=verify,
                      stack=list(stack)))


# ===================================================== Foundations

# Agent specialization comes first: its tier-1 tasks block the compiler work,
# and F-BOARD, S-OUTLINE and R-PROCESS depend on them (decisions of 2026-12-09).

epic("E-AGENTSPEC", ".github", "Foundations",
     "Epic: Agent specialization and learning loop", ["area:governance"],
     goal="Agents work in specialized roles with role-specific instructions, independent tests and cross-model review, and every lesson learned becomes a CI check, a test or a rule.",
     scope=["Agent roles and the `Agent role` project field",
            "Distribution of AGENTS.md, CLAUDE.md, issue forms, PR template and hooks to every repository, guarded by a CI drift check",
            "Role instructions and Claude Code subagents",
            "Local push guards and CI enforcement (the Free plan has no branch protection on private repositories)",
            "Protection of conformance tests, cross-model review, stage contracts, learning and pruning loop"],
     exit_criteria=["Every active role has an instruction file and a subagent",
                    "Every repository carries the synced contract and CI fails on drift",
                    "CI rejects a PR that breaks an automatable protocol rule",
                    "A first lesson has gone through the loop end to end"])

task("A-ROLES", ".github", "Foundations", "E-AGENTSPEC",
     "Define agent roles in agents/roles/README.md", ["type:chore", "area:governance"],
     size="S", priority="High", blocked_by=["A-ROLESYNC"],
     context="All agents are generalists today; Executor only separates Agent from Human. Roles per compiler stage let each agent load only the instructions, references and tests of its stage. Decisions of 2026-12-09: active roles orchestrator, grammar-parser, semantics-types, execution, qa-conformance and reviewer; advisory roles fhir and terminology (RFC drafts and reviews only, activated by barvak-lang/.github#31 for the health primitives RFC); planned tooling-lsp and package-manager. Human decisions of 2026-12-16 (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786649816): this task only writes the README; the `Agent role` project field moved to barvak-lang/.github#78, which derives it from the README; ownership is by stage and the exact paths of the stage roles are added by barvak-lang/.github#81; frontend-react (decision of 2026-12-11) and openehr are planned; the reviewer and orchestrator rules and Role: none are as in FR-3 to FR-5. Human decisions of 2026-12-16 on the Ready review (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786919446): barvak-lang/.github#80 stops syncing the README in the drift check and blocks this task; the only statuses are active and planned, advisory is a kind, and fhir and terminology start as planned (barvak-lang/.github#31 makes them active, as barvak-lang/.github#40 does for frontend-react); orchestrator has the kind coordinator; the README format is fixed (FR-1) because barvak-lang/.github#31, #40 and #78 read it. The minor findings of its second Ready review (https://github.com/barvak-lang/.github/issues/22#issuecomment-7787685620) were applied on 2026-12-16 by human decision, with FR-2 aligned to the advisory write scope of barvak-lang/.github#31; the review is not repeated. The grouping of the board by role is part of barvak-lang/.github#78.",
     fr=["FR-1: `agents/roles/README.md` has one H2 per role, the H2 being the role name, each followed by exactly these plain-text bullets in this order: `- Kind:`, `- Purpose:`, `- Owns:`, `- Never:`, `- Status:` (no bold, no table, so lines stay within markdownlint's default of 80 characters; this repository has no markdownlint configuration yet). Kind is implementer, reviewer, advisory or coordinator; Status is active or planned. Roles, with kind and status: orchestrator (coordinator, active); grammar-parser, semantics-types, execution and qa-conformance (implementer, active); reviewer (reviewer, active); fhir and terminology (advisory, planned); tooling-lsp, package-manager and frontend-react (implementer, planned); openehr (advisory, planned). The bullets form one list with no blank lines between them; a bullet longer than 80 characters continues on lines indented by two spaces. No other H2: the text of FR-5 and FR-7 goes between the H1 and the first role.",
         "FR-2: `Owns:` lines. grammar-parser owns the grammar, the AST and syntax errors; semantics-types scoping, the type system and validations; execution code generation to Rust, the runtime and the standard library; their exact paths are added by barvak-lang/.github#81 once the compiler packages exist. qa-conformance owns `tests/golden/**` and `tests/conformance/**` in barvak-lang/barvak, the protected paths of barvak-lang/.github#26 declared by barvak-lang/barvak#99; unit and snapshot tests under `packages/**` belong to the role of their stage and are not protected. orchestrator and reviewer: `none`. fhir and terminology: what barvak-lang/.github#31 gives them (RFC drafts under `text/**` of barvak-lang/rfcs with status Proposed, the row of their own RFC in the index of `README.md` of barvak-lang/rfcs, and pull request review comments). tooling-lsp, package-manager, frontend-react and openehr: `none until active`.",
         "FR-3: reviewer does the Ready review of issues and the review of pull requests, only comments and never owns paths; the reviewing session never worked on that task (AGENTS.md §2). The human review stays with the human.",
         "FR-4: orchestrator creates Tasks only in Backlog; launches agents on Ready tasks, at most two at a time and never two in the same repository; cleans up after merges; records lessons learned. It never moves a task to Ready and never merges. It proposes no process improvement unless an agent stopped or failed because of it, and then it first explains what happened.",
         "FR-5: Tasks with no stage (governance, documentation, RFCs, specification chapters) have no role; their pull requests declare `Role: none`.",
         "FR-6: The `Never:` line of each role copies only rules that already exist in AGENTS.md or in the human decisions recorded on this issue; it adds no new rule.",
         "FR-7: The README says that the `Agent role` project field and its values are derived from the README by barvak-lang/.github#78, never set by hand."],
     nfr=["NFR-1: Written in English (AGENTS.md §6.5).", "NFR-2: Roles are added, removed or activated only through `agents/roles/README.md`, never by hand on the board."],
     ac=["AC-1: `agents/roles/README.md` has one H2 per role of FR-1, each with the five plain-text bullets of FR-1 in order, and the kind and status of FR-1.",
         "AC-2: The README contains the fixed paths and references of FR-2, FR-5 and FR-7: `tests/golden/**`, `tests/conformance/**`, `packages/**`, `barvak-lang/barvak#99`, `barvak-lang/.github#81`, `barvak-lang/.github#78`, `Role: none` and `Agent role`.",
         "AC-3: The `Owns:`, `Never:` and `Purpose:` lines say what FR-2 to FR-6 say, and no `Never:` rule is new; checked by the person who reviews the pull request.",
         "AC-4: markdownlint passes on the README."],
     scope_out=["Role instruction files (A-ROLE-* tasks)", "Board views (barvak-lang/.github#10)", "The `Agent role` project field (barvak-lang/.github#78)", "The exact owned paths of the stage roles (barvak-lang/.github#81)", "The drift check (barvak-lang/.github#80)"],
     interfaces=["agents/roles/README.md (new)"],
     verify="""ls -d agents/roles/README.md >/dev/null && npx markdownlint-cli2@0.24.2 agents/roles/README.md; echo "exit=$?"   # AC-4: "Linting: 1 file", "Summary: 0 issues", exit=0
python3 - <<'PY'   # AC-1: prints []
import re
expected = {"orchestrator": ("coordinator", "active"), "grammar-parser": ("implementer", "active"), "semantics-types": ("implementer", "active"), "execution": ("implementer", "active"), "qa-conformance": ("implementer", "active"), "reviewer": ("reviewer", "active"), "fhir": ("advisory", "planned"), "terminology": ("advisory", "planned"), "tooling-lsp": ("implementer", "planned"), "package-manager": ("implementer", "planned"), "frontend-react": ("implementer", "planned"), "openehr": ("advisory", "planned")}
text = open("agents/roles/README.md").read()
sections = dict(re.findall(r"^## (\\S+)\\n\\n((?:(?:- |  ).*\\n?)+)", text, re.M))
bad = []
for role, (kind, status) in expected.items():
    bullets = [l.split(":", 1) for l in sections.get(role, "").splitlines() if l.startswith("- ")]
    if [k for k, v in bullets] != ["- Kind", "- Purpose", "- Owns", "- Never", "- Status"] or dict(bullets).get("- Kind", "").strip() != kind or dict(bullets).get("- Status", "").strip() != status:
        bad.append(role)
bad += sorted(set(re.findall(r"^## (.*)$", text, re.M)) - set(expected))
print(bad)
PY
for t in 'tests/golden/**' 'tests/conformance/**' 'packages/**' 'barvak-lang/barvak#99' 'barvak-lang/.github#81' 'barvak-lang/.github#78' 'Role: none' 'Agent role'; do grep -qF -- "$t" agents/roles/README.md || echo "MISSING $t"; done   # AC-2: prints nothing
# AC-3: reviewed by the person who reviews the pull request: the Owns, Never and Purpose lines against FR-2 to FR-6, no new Never rule, the rendered Markdown on GitHub and every link.""")

task("A-ROLEFIELD", ".github", "Foundations", "E-AGENTSPEC",
     "Add the Agent role project field and set it from the setup script", ["type:chore", "area:governance"],
     size="S", priority="Medium", blocked_by=["F-SETUPSCOPE", "A-ROLES"],
     context="Split from barvak-lang/.github#22 by human decision of 2026-12-16 (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786649816): the roles are defined in `agents/roles/README.md` (#22); this task adds the project field and sets a role per Task from the setup script. It waits for barvak-lang/.github#71, so the setup script no longer writes to existing issues in creation mode. The agent writes the code of the script and its tests; the person who reviews the pull request runs the script that creates the field and sets the roles (AGENTS.md §2, §7.3).",
     fr=["FR-1: `scripts/barvak-roadmap-setup.py` declares the single-select project field `Agent role` with one option per role of `agents/roles/README.md` whose status is active, read from the README on each run, so the field always follows the README and a role activated later gets its option on the next run without a step in its own task (human decision of 2026-12-16).",
         "FR-2: The script declares a role per Task (none for tasks with no stage, decision 7 of barvak-lang/.github#22) and sets the field idempotently.",
         "FR-3: The agent does not run the script against GitHub; the person who reviews the pull request runs it after reading the change.",
         "FR-4: After running the script, the person who reviews the pull request groups the Agent queue view of the project by the `Agent role` field (moved from barvak-lang/.github#10 by human decision of 2026-12-16)."],
     nfr=["NFR-1: Roles are added, removed or activated only through `agents/roles/README.md`, never by hand on the board.", "NFR-2: The tests use only the Python standard library and the fake `gh` of barvak-lang/.github#71; they never call GitHub."],
     ac=["AC-1: With the fake `gh` and a README with roles in each status, a run creates the field with one option per active role and sets each Task's role; a second run makes no write call; a role whose status changes to active in the README gets its option on the next run.",
         "AC-2: After the person runs the script, `gh project field-list 1 --owner barvak-lang` shows `Agent role` with exactly the active roles of the README, running it again changes nothing, and the Agent queue view is grouped by the field (FR-4); checked by the person who reviews the pull request."],
     scope_out=["Defining the roles (barvak-lang/.github#22)", "Board views other than the grouping of FR-4 (barvak-lang/.github#10)", "Running the script against GitHub as the agent"],
     interfaces=["scripts/barvak-roadmap-setup.py (the field and the role per Task)", "tests/setup-script/ (tests of the field)", "Project 1: the `Agent role` field and the grouping of the Agent queue view (by the person, FR-3 and FR-4)"],
     verify="""python3 -m unittest discover -s tests/setup-script -v   # AC-1: every test ok
# AC-2: run by the person who reviews the pull request, after reading the change: python3 scripts/barvak-roadmap-setup.py, then gh project field-list 1 --owner barvak-lang --format json --jq '.fields[] | select(.name=="Agent role") | .options[].name' prints exactly the active roles of agents/roles/README.md; a second run changes nothing; then the person groups the Agent queue view by Agent role (FR-4) and checks it on the board.""")

task("A-ROLESYNC", ".github", "Foundations", "E-AGENTSPEC",
     "Drift check: stop syncing agents/roles/README.md", ["type:chore", "area:ci"],
     size="XS", priority="High",
     context="Human decision of 2026-12-16 on the Ready review of barvak-lang/.github#22 (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786919446, B1 option a): `agents/roles/README.md` is a coordination index kept only in barvak-lang/.github, not role instructions that agents load in every repository. The drift check syncs `agents/roles/*.md`, so once #22 adds the README every pull request of spec, rfcs and barvak would fail (the review reproduced it with spec as the calling repository). This task excludes the README before #22 adds it. It is a correction, not a new process improvement (human decision of 2026-12-16). `drift_check.py` lives only in barvak-lang/.github and the other repositories call it at `@develop`, so no copy or sync task is needed. Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/.github/issues/80#issuecomment-7787593372): B1 option (a), a separate set of exact paths, because a glob cannot exclude a file and a narrower glob or a name filter stops syncing other files; minors 1 to 3. The minor findings of its second Ready review (https://github.com/barvak-lang/.github/issues/80#issuecomment-7787801291) were applied on 2026-12-16 by human decision: AC-4 and a guarded end to end check harden the Verification so that it enforces FR-1; the review is not repeated.",
     fr=["FR-1: In `tests/drift-check/drift_check.py`, a new constant `NOT_SYNCED`, a set of exact paths relative to the repository root, contains only `agents/roles/README.md`; `synced_files()` leaves out every path in it; `SYNCED` does not change, and every other file that `agents/roles/*.md` matches is still synced.",
         "FR-2: Three new tests in `tests/drift-check/test_drift_check.py`, each named `test_roles_readme_...`: (1) the README exists only in barvak-lang/.github: the check exits 0 and its output does not contain `agents/roles/README.md`; (2) the README differs between the two repositories: same result; (3) the README exists only in barvak-lang/.github, and `agents/roles/FORMAT.md` and `.claude/agents/README.md` exist in barvak-lang/.github but are missing in the calling repository: the check exits 1 and names both missing files, but not `agents/roles/README.md`."],
     nfr=["NFR-1: Python standard library only; the existing tests keep passing."],
     ac=["AC-1: `python3 -m unittest discover -s tests/drift-check` passes and runs the three tests of FR-2.",
         "AC-2: The diff against `develop` touches only `tests/drift-check/drift_check.py` and `tests/drift-check/test_drift_check.py`.",
         "AC-3: On this task's own pull request, `protocol / Protocol check` and `Protocol check tests` pass.",
         "AC-4: `NOT_SYNCED` is exactly `{\"agents/roles/README.md\"}` and `SYNCED` still contains `agents/roles/*.md` and has 8 entries."],
     scope_out=["Adding the README (barvak-lang/.github#22)", "Other changes to the synced files"],
     interfaces=["tests/drift-check/drift_check.py (`SYNCED`, new `NOT_SYNCED`, `synced_files`)", "tests/drift-check/test_drift_check.py"],
     verify="""python3 -m unittest discover -s tests/drift-check 2>&1 | grep -E '^(OK|FAILED)'   # AC-1: prints OK
python3 -m unittest discover -s tests/drift-check -k '.test_roles_readme_' 2>&1 | grep -E '^Ran [0-9]+ tests?'   # AC-1: prints Ran 3 tests
t=$(mktemp -d) && mkdir "$t/protocol" && git archive HEAD | tar -x -C "$t/protocol" && git clone -q --depth 1 --branch develop https://github.com/barvak-lang/spec.git "$t/caller" && mkdir -p "$t/protocol/agents/roles" && printf '# Roles\\n' > "$t/protocol/agents/roles/README.md" && python3 "$t/protocol/tests/drift-check/drift_check.py" --protocol "$t/protocol" --caller "$t/caller" > "$t/out"; grep -q '^Drift check: ' "$t/out" && { grep -F 'agents/roles/README.md' "$t/out" || echo "README NOT REPORTED"; } || echo "CHECK DID NOT RUN"   # AC-1, after committing, with spec as the calling repository: prints README NOT REPORTED
python3 -c 'import sys; sys.path.insert(0, "tests/drift-check"); import drift_check as d; print(d.NOT_SYNCED == {"agents/roles/README.md"}, "agents/roles/*.md" in d.SYNCED, len(d.SYNCED))'   # AC-4: prints True True 8
git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2, after committing: prints the two files of Interfaces
gh pr checks <pr> -R barvak-lang/.github   # AC-3: protocol / Protocol check and Protocol check tests pass""")

task("A-ROLEPATHS", ".github", "v0.1.0-alpha", "E-AGENTSPEC",
     "Complete the exact owned paths of the stage roles in agents/roles/README.md", ["type:docs", "area:governance"],
     size="XS", priority="Medium", blocked_by=["C-SCAFFOLD", "X-SKELETON"],
     context="Human decision of 2026-12-16 on the Ready review of barvak-lang/.github#22 (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786919446, B5 option a): the stage roles own their stage in `agents/roles/README.md` (#22), and their exact paths are known only once the compiler packages exist. C-SCAFFOLD (barvak-lang/barvak#28) creates the packages `language`, `cli`, `lsp` and `vscode-extension`; X-SKELETON creates the code generation package and the `barvak-runtime` crate. This task writes those paths into the README.",
     fr=["FR-1: In `agents/roles/README.md`, the `Owns:` line of grammar-parser, semantics-types and execution lists the exact paths in barvak-lang/barvak that hold their stage, as they exist on barvak-lang/barvak `develop`: grammar-parser the grammar, the AST and syntax errors; semantics-types scoping, the type system and validations; execution code generation to Rust, the runtime and the standard library. When one package holds more than one stage, the paths name its subfolders; if the split is not clear from the layout, apply the stop rule (AGENTS.md §5).",
         "FR-2: Nothing else in the README changes."],
     nfr=["NFR-1: Written in English (AGENTS.md §6.5)."],
     ac=["AC-1: The `Owns:` lines of the three roles name paths that exist on barvak-lang/barvak `develop` and match FR-1; checked by the person who reviews the pull request against the packages.",
         "AC-2: The diff of the README against `develop` changes only the `Owns:` bullets of the three roles, including their continuation lines, and markdownlint passes on the README."],
     scope_out=["Other roles and other README content", "Changes in barvak-lang/barvak"],
     interfaces=["agents/roles/README.md (the `Owns:` lines of grammar-parser, semantics-types and execution)"],
     verify="""ls -d agents/roles/README.md >/dev/null && npx markdownlint-cli2@0.24.2 agents/roles/README.md; echo "exit=$?"   # AC-2: "Linting: 1 file", "Summary: 0 issues", exit=0
for r in grammar-parser semantics-types execution; do sed -n "/^## $r$/,/^## /p" agents/roles/README.md | sed -n '/^- Owns:/,/^- Never:/p' | sed '$d'; done   # AC-1: the three Owns bullets with exact paths
git fetch origin && git diff origin/develop -- agents/roles/README.md   # AC-2: only the three Owns bullets
# AC-1: reviewed by the person who reviews the pull request: each path exists on barvak-lang/barvak develop and holds the stage of FR-1.""")

task("A-PKGAGENTS", "barvak", "v0.1.0-alpha", "E-AGENTSPEC",
     "Add nested AGENTS.md files for packages owned by a single role", ["type:docs", "area:governance"],
     size="S", priority="Medium", blocked_by=["A-ROLEPATHS", "A-SYNC3-ISTHMOS"],
     context="Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27 (M1, https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157) and later the same day: nested per-package AGENTS.md files are created by this task in barvak-lang/barvak, blocked by A-ROLEPATHS (barvak-lang/.github#81), which writes the exact owned paths into `agents/roles/README.md`; #81 works in barvak-lang/.github and its Scope Out excludes changes in barvak-lang/barvak. It also waits for A-SYNC3-ISTHMOS, which copies `agents/roles/FORMAT.md` and the role files to this repository.",
     fr=["FR-1: For each package of barvak-lang/barvak whose paths, by the `Owns:` lines of `agents/roles/README.md` in barvak-lang/.github, belong to exactly one role, add `<package>/AGENTS.md`, following `agents/roles/FORMAT.md`, and `<package>/CLAUDE.md` holding only the line `@AGENTS.md`. No other package gets them.",
         "FR-2: Each nested AGENTS.md holds only what is specific to that package for its role, links to `agents/roles/<role>.md`, and repeats no rule of the common AGENTS.md or of the role file."],
     nfr=["NFR-1: Each nested AGENTS.md has at most 80 lines."],
     ac=["AC-1: Every package owned by exactly one role has the two files of FR-1 and no other package has them; checked by the person who reviews the pull request against the `Owns:` lines of `agents/roles/README.md` in barvak-lang/.github.",
         "AC-2: Each `CLAUDE.md` of FR-1 holds only `@AGENTS.md`, and NFR-1 holds.",
         "AC-3: The pull request changes only the files of FR-1, and markdownlint passes on the new AGENTS.md files."],
     scope_out=["Changes to `agents/roles/README.md` or to the role files (barvak-lang/.github)", "Packages owned by more than one role"],
     interfaces=["`<package>/AGENTS.md` and `<package>/CLAUDE.md` (new), for the packages of FR-1"],
     verify=r'''for c in $(git ls-files '*/CLAUDE.md' | grep -v '^CLAUDE.md$'); do d=$(dirname "$c"); [ "$(cat "$c")" = "@AGENTS.md" ] || echo "BAD $c"; [ -e "$d/AGENTS.md" ] || echo "MISSING $d/AGENTS.md"; n=$(wc -l < "$d/AGENTS.md"); [ "$n" -le 80 ] || echo "OVER $d/AGENTS.md $n"; done   # AC-2: prints nothing
git fetch origin && git diff --name-only origin/develop...HEAD   # AC-3: prints only <package>/AGENTS.md and <package>/CLAUDE.md files
npx markdownlint-cli2@0.24.2 $(git diff --name-only origin/develop...HEAD | grep '/AGENTS.md$'); echo "exit=$?"   # AC-3: "Summary: 0 issues", exit=0
# AC-1: the person who reviews the pull request checks, against the Owns lines of agents/roles/README.md in barvak-lang/.github, that every package owned by exactly one role has the two files and no other package has them.''')

task("A-PROTOCHECK", ".github", "Foundations", "E-AGENTSPEC",
     "Enforce protocol rules in CI with a reusable workflow", ["type:chore", "area:ci"],
     size="M", priority="High",
     context="The organization is on the Free plan: private repositories have no branch protection or rulesets (the API answers 403), so CI is the only automated guard (decision of 2026-12-09). One reusable workflow serves every repository instead of one copy per check. Decisions of 2026-12-11: this task creates the reusable workflow and its caller in barvak-lang/.github only; A-DISTRIB copies the caller to spec, rfcs and barvak (decision D2), where it calls the workflow at `@develop`, marked as provisional, until A-PROTOPIN pins it to a tag created by a person. The check will grow with the drift check (A-DISTRIB) and the protected paths (A-QAGUARD), which need the files of barvak-lang/.github, so the workflow checks them out.",
     fr=["FR-1: Reusable workflow `.github/workflows/protocol-check.yml` (`on: workflow_call`, input `protocol-ref` with default `develop`) in barvak-lang/.github, and its caller `.github/workflows/protocol.yml` in barvak-lang/.github, which calls it by local path (`./.github/workflows/protocol-check.yml`) on `pull_request` with the types `opened`, `edited`, `synchronize`, `reopened` and `ready_for_review`, and passes `protocol-ref: ${{ github.event.pull_request.head.sha }}`.",
         "FR-2: Core check: the PR body contains `Closes barvak-lang/<repo>#<number>`, exactly the format of AGENTS.md §3.6: the keyword `Closes` as a whole word, case-insensitive; one space; the owner `barvak-lang`, case-insensitive; `/`; `<repo>` made of letters, digits, `.`, `-` and `_`; `#`; one or more digits, followed by the end of the line, a space or a punctuation mark, never a digit or a letter. `Fixes`, `Resolves` and any other form do not satisfy it. Further checks are added by the tasks that need them: drift (A-DISTRIB), protected paths (A-QAGUARD), advisory-role paths (A-ADVISORS), and the Agents and Lessons learned sections (A-PROTOMATURE, after A-XREVIEW and A-LEARN add them to the template).",
         "FR-3: The check logic is a Python 3 script that uses only the standard library, with its tests in `tests/protocol-check/` (`unittest`). The script reads the PR body from the event JSON at `$GITHUB_EVENT_PATH`. `protocol-check.yml` runs the script from the checkout (`.protocol/tests/protocol-check/`), not from the caller's tree.",
         "FR-4: The job checks out barvak-lang/.github with `actions/checkout` into the path `.protocol`, at `job.workflow_sha` of `job.workflow_repository` (the GitHub contexts reference documents them as the commit and repository of the workflow file that defines the current job, that is, the called workflow). If they are empty in a run, it checks out the `protocol-ref` input instead: `develop` by default, the PR head SHA in barvak-lang/.github.",
         "FR-5: The workflow has a separate step for the drift check, empty, that A-DISTRIB completes.",
         "FR-6: Each failure names the AGENTS.md rule it enforces.",
         "FR-7: A separate workflow `.github/workflows/protocol-check-tests.yml` in barvak-lang/.github runs `python3 -m unittest discover -s tests/protocol-check` on `pull_request`, only when the pull request changes `tests/protocol-check/**` or `.github/workflows/protocol-check*.yml` (paths filter). `protocol-check.yml` does not run the tests, and C-CI does not either."],
     nfr=["NFR-1: The jobs of `protocol-check.yml` and `protocol-check-tests.yml` set `timeout-minutes: 2` and `permissions: contents: read`.",
          "NFR-2: No third-party actions, in either workflow. `actions/checkout`, published by GitHub, is allowed, pinned by commit SHA.",
          "NFR-3: The PR body is untrusted input: it is never interpolated with `${{ }}` in a `run:` step, nor passed through the shell."],
     ac=["AC-1: A PR whose body lacks `Closes barvak-lang/<repo>#<number>` fails with a message citing AGENTS.md §3.6.",
         "AC-2: The pull request documents that calling the workflow from a private repository of the organization on the Free plan is verified in A-DISTRIB, with plan B: if a private repository cannot call it, each repository carries a copy of `protocol-check.yml`, kept identical by the drift check of A-DISTRIB.",
         "AC-3: `python3 -m unittest discover -s tests/protocol-check` passes with valid bodies (`Closes barvak-lang/spec#12`, `closes barvak-lang/spec#12`, `CLOSES barvak-lang/spec#12`, `Closes barvak-lang/.github#23`, `Closes Barvak-lang/.github#23`, `Closes barvak-lang/spec#12.`, and `Closes barvak-lang/.github#234`, read as issue 234, not 23) and invalid ones (no keyword, `Fixes barvak-lang/spec#12`, `Resolves barvak-lang/spec#12`, `Encloses barvak-lang/spec#12`, `Closes #12`, `Closes spec#12`, `Closes barvak-lang/sp@c#12` (invalid repo name), `Closes barvak-lang/spec#` (missing number), `Closes barvak-lang/spec#12abc` and `Closes barvak-lang/spec#12x` (a letter after the number), the unfilled template line `Closes barvak-lang/<repo>#<number>`), and a body containing `$(...)` and backticks, which is read as plain text.",
         "AC-4: The duration of one run of the check, from a test PR in barvak-lang/.github, is recorded on this issue.",
         "AC-5: The workflow has the separate, empty drift step.",
         "AC-6: The pull request records which ref the checkout used (`job.workflow_sha` or `protocol-ref`) and links the run that shows it.",
         "AC-7: Reading the files shows: `protocol.yml` lists exactly the five event types, calls the workflow by local path and passes `protocol-ref`; `protocol-check.yml` sets `timeout-minutes: 2` and `permissions: contents: read`, uses no action other than `actions/checkout@<40-character SHA>`, and every failure message names its AGENTS.md rule; `protocol-check-tests.yml` sets `timeout-minutes: 2` and `permissions: contents: read` and uses no action other than `actions/checkout@<40-character SHA>`; no `run:` step in either workflow interpolates `github.event.pull_request.body` or any other `${{ github.event.* }}` text field.",
         "AC-8: This task's own pull request, whose body has `Closes barvak-lang/.github#23`, passes the check.",
         "AC-9: `protocol-check-tests.yml` has a `pull_request` paths filter limited to `tests/protocol-check/**` and `.github/workflows/protocol-check*.yml`, and it ran and passed on this task's own pull request."],
     scope_out=["Build and test CI (C-CI)", "Running the check's tests inside `protocol-check.yml` or C-CI", "Callers in spec, rfcs and barvak (A-DISTRIB)", "Pinning the callers to a tag (A-PROTOPIN)"],
     interfaces=[".github/workflows/protocol-check.yml", ".github/workflows/protocol.yml (barvak-lang/.github only)", "tests/protocol-check/ (check script, its tests and sample PR bodies)", ".github/workflows/protocol-check-tests.yml (runs the tests when tests/protocol-check/ or the protocol-check workflows change)"],
     verify="python3 -m unittest discover -s tests/protocol-check\n# then, from a branch based on the feature branch, open a throwaway draft PR in barvak-lang/.github with the feature branch as its base and no `Closes` in its body on purpose; check the failure with `gh pr checks <throwaway-pr>`, record the run duration on this issue, close the throwaway PR and delete its branch\n# AC-8 and AC-9: `gh pr checks <pr>` on this task's own pull request")

task("A-PUSHGUARD", ".github", "Foundations", "E-AGENTSPEC",
     "Block pushes to develop and main with a Claude Code hook and a git pre-push hook", ["type:chore", "area:ci", "area:security"],
     size="M", priority="High",
     context="Without branch protection, nothing enforces AGENTS.md §7.1 (never push to main or develop). Decision of 2026-12-09: a Claude Code PreToolUse hook stops Claude before the command runs; a git pre-push hook stops any agent (Codex included) and any human.",
     fr=["FR-1: `.githooks/pre-push` rejects a push when any remote ref received on stdin is `refs/heads/develop` or `refs/heads/main` (covers deletion, force push and `HEAD:develop`), citing AGENTS.md §7.1.",
         "FR-2: `.claude/settings.json` (project settings, committed) runs `.claude/hooks/block-protected-push.sh` on PreToolUse for Bash and denies: pushes to develop or main (explicit, or without refspec while on those branches); `git push --all` or `--mirror`; `--no-verify`; any change to `core.hooksPath` except setting it to exactly `.githooks` (another value, `--unset` or removing the key is denied).",
         "FR-3: The same hook denies `gh pr merge` and merges through `gh api`, because agents never merge (AGENTS.md §3.9).",
         "FR-4: Setup step documented in a new README.md at the repository root and in AGENTS.md §3: `git config core.hooksPath .githooks`; the Claude Code hook warns when it is not set.",
         "FR-5: This task leaves both hooks ready to be synced to the other repositories; distributing them is the work of A-DISTRIB, which already depends on this task.",
         "FR-6: The README and AGENTS.md document the known limit: agents other than Claude Code (Codex included) can skip the git pre-push hook with `git push --no-verify`; only the Claude Code hook blocks that flag, so for those agents the rule rests on AGENTS.md §7.1 and human review."],
     nfr=["NFR-1: POSIX sh and git only; `jq` only if the Claude Code hook input requires it, documented as a prerequisite.",
          "NFR-2: No bypass variable an agent could set; humans push releases through merged PRs on GitHub."],
     ac=["AC-1: `tests/hooks/test-pre-push.sh` passes: push to develop, push to main and deleting develop are rejected; push to `feature/issue-1-x` is allowed.",
         "AC-2: `tests/hooks/test-claude-hook.sh` passes with sample hook input for every FR-2 and FR-3 case, the allowed `git config core.hooksPath .githooks` and an allowed feature-branch push.",
         "AC-3: In a real Claude Code session, `git push origin develop` is denied with the §7.1 message."],
     scope_out=["Server-side protection (not available on the Free plan)", "Detecting direct pushes after the fact"],
     interfaces=[".githooks/pre-push", ".claude/settings.json", ".claude/hooks/block-protected-push.sh", "tests/hooks/*", "README.md (new, repository root)", "AGENTS.md (setup step in §3)"],
     verify="sh tests/hooks/test-pre-push.sh && sh tests/hooks/test-claude-hook.sh\n# AC-3 needs a real Claude Code session: a person verifies it during the PR review.")

task("A-PUSHHARDEN", ".github", "Foundations", "E-AGENTSPEC",
     "Harden the Claude Code push guard: literal push commands and `pr merge` in any position", ["type:chore", "area:ci", "area:security"],
     size="XS", priority="Medium", blocked_by=["A-PUSHGUARD"],
     context="The hook added by A-PUSHGUARD reads command words literally. A `git push` whose arguments come from a shell variable or a command substitution (`git push origin \"$BRANCH\"`, `git push origin $(git branch --show-current)`) can reach develop or main without the hook seeing the branch name; only the git pre-push hook stops it, and that hook can be skipped. `gh pr merge` is detected only when `pr merge` follows `gh` directly. Approved on 2026-12-11 from the [MINE] proposal on barvak-lang/.github#24, with option A (backticks included).",
     fr=["FR-1: `.claude/hooks/block-protected-push.sh` splits the command into segments at `;`, `&&`, `||`, `|` and newlines (not at parentheses or backticks) and denies a segment that contains `git push` and also `$` or a backtick, asking for literal arguments and citing AGENTS.md §7.1. Other segments are not affected by this rule.",
         "FR-2: The hook detects `pr` followed by `merge` in any position after `gh`, with flags between them (for example `gh -R owner/repo pr merge 5` or `gh pr --repo owner/repo merge 5`), citing AGENTS.md §3.9."],
     nfr=["NFR-1: POSIX sh, git and jq only, as in A-PUSHGUARD.",
          "NFR-2: No bypass variable."],
     ac=["AC-1: `tests/hooks/test-claude-hook.sh` passes with denied cases for `git push origin $R`, `git push origin $BRANCH`, `git push origin \"${BRANCH}\"`, `git push origin $(git branch --show-current)` and ``git push origin `git branch --show-current` ``, and the allowed case `git push origin feature/x && gh pr create --body \"$(cat body.md)\"`; the denial message asks for literal arguments.",
         "AC-2: `tests/hooks/test-claude-hook.sh` passes with denied cases for `gh -R owner/repo pr merge 5` and `gh pr --repo owner/repo merge 5`, and allowed cases for `gh pr view 5` and `gh pr create --base develop`.",
         "AC-3: Every existing case of `tests/hooks/test-claude-hook.sh` still passes.",
         "AC-4: If the pull request changes a synced file (the block of AGENTS.md or `.claude/hooks/block-protected-push.sh`), it also creates the sync tasks for spec, rfcs and barvak, blocked by this task (decision of 2026-12-14, lesson learned #10)."],
     scope_out=["A full shell parser", "Git aliases", "Direct edits of `.git/config`"],
     interfaces=[".claude/hooks/block-protected-push.sh", "tests/hooks/test-claude-hook.sh", "README.md (Push guards table: the new denial)", "scripts/barvak-roadmap-setup.py (only for the sync tasks of AC-4)"],
     verify="""sh tests/hooks/test-claude-hook.sh && sh tests/hooks/test-pre-push.sh
git fetch origin && git diff --name-only origin/develop...HEAD | grep -qx -e AGENTS.md -e .claude/hooks/block-protected-push.sh && gh api repos/barvak-lang/.github/issues/48/dependencies/blocking --jq '.[] | "\\(.repository_url | split("/") | last)#\\(.number) \\(.title)"'   # AC-4: if a synced file changed, prints the sync tasks of spec, rfcs and barvak; otherwise nothing""")

task("A-DISTRIB", ".github", "Foundations", "E-AGENTSPEC",
     "Drift check for the files synced from barvak-lang/.github", ["type:chore", "area:governance", "area:ci"],
     size="M", priority="High", blocked_by=["A-PROTOCHECK", "A-PUSHGUARD"],
     context="Claude Code and Codex read the instructions of the repository they work in, and the private repositories do not inherit the organization's issue forms. Decision of 2026-12-09: no GitHub App and no secrets; copies are updated by normal pull requests and a CI drift check detects differences. Decisions of 2026-12-12, after the first Ready review (https://github.com/barvak-lang/.github/issues/25#issuecomment-7658066784): this task is split. It keeps, in barvak-lang/.github, the drift check and its steps in the protocol check; A-COPY-SPEC, A-COPY-RFCS and A-COPY-ISTHMOS copy the files to each repository, each blocked by this task. The drift check compares against the barvak-lang/.github files checked out in `.protocol/`, that is, the ref the workflow was called with (`develop` today, the tag of A-PROTOPIN later). There is no plan B: if a private repository cannot call the reusable workflow, A-COPY-SPEC applies the stop rule. The drift steps are skipped in barvak-lang/.github, so they first run for real in the copy pull requests. This task also removes the `.pyc` files committed with A-PROTOCHECK. Decisions of 2026-12-12, after the second Ready review (https://github.com/barvak-lang/.github/issues/25#issuecomment-7658420492): extra files are accepted, the executable bit is compared, and the drift steps run even when an earlier step failed (but not after a cancellation). Decisions of 2026-12-12, after the third Ready review (https://github.com/barvak-lang/.github/issues/25#issuecomment-7658605771): the tests build their sample trees at run time, and the expected caller does not pass `protocol-ref` for now.",
     fr=["FR-1: `tests/drift-check/drift_check.py`, a Python 3 script that uses only the standard library, checks the calling repository against barvak-lang/.github and fails when a synced file is missing or differs, printing the diff and how to fix it: (a) the calling repository's AGENTS.md starts with the line `<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->`, and the text between that line and the line `<!-- END barvak contract -->` equals the whole AGENTS.md of `.protocol/`; the text after the end marker is not compared; (b) every file of `.protocol/` among `CLAUDE.md`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md`, `.githooks/pre-push`, `.claude/settings.json`, `.claude/hooks/*`, `agents/roles/*.md` and `.claude/agents/*.md` exists in the calling repository with the same content and the same executable bit; (c) extra files of the calling repository in those folders are accepted.",
         "FR-2: `tests/drift-check/protocol-caller.yml` is the expected `.github/workflows/protocol.yml` of spec, rfcs and barvak: it calls `barvak-lang/.github/.github/workflows/protocol-check.yml@develop` on the five event types of A-PROTOCHECK, with a comment marking that reference as provisional until A-PROTOPIN. It does not pass `protocol-ref` for now; A-PROTOPIN decides it when it pins the tag. The script fails when the caller of the calling repository differs from it.",
         "FR-3: Without arguments the script reads `.protocol` and `.caller` relative to the working directory; `--protocol <dir>` and `--caller <dir>` override them, for the tests. Exit codes: 0 when nothing differs, 1 when something differs, 2 when a directory is missing or the arguments are wrong.",
         "FR-4: The drift check in `.github/workflows/protocol-check.yml` is two steps that replace the empty `Drift check` step: one checks out the calling repository with `actions/checkout` pinned by SHA (`persist-credentials: false`) into the path `.caller`, and one runs `python3 .protocol/tests/drift-check/drift_check.py`. Both steps have `if: ${{ !cancelled() && github.repository != 'barvak-lang/.github' }}`: they run even when the link check failed, but not after a cancellation, and barvak-lang/.github, the source, skips them.",
         "FR-5: Tests in `tests/drift-check/` (`unittest`) build their sample trees in a temporary directory at run time; no sample AGENTS.md or CLAUDE.md is committed to the repository, because Claude Code and Codex would load it as instructions when working in that folder. `.github/workflows/protocol-check-tests.yml` also runs them: its paths filter adds `tests/drift-check/**` and it runs `python3 -m unittest discover -s tests/drift-check`.",
         "FR-6: `__pycache__/` replaces `scripts/__pycache__/` in `.gitignore`, which it covers, and the `.pyc` files in `tests/protocol-check/__pycache__/` are deleted."],
     nfr=["NFR-1: No secrets and no GitHub App; the check reads only what the two checkouts bring.",
          "NFR-2: The NFRs of A-PROTOCHECK still hold for the job: `timeout-minutes: 2`, `permissions: contents: read`, no action other than `actions/checkout` pinned by SHA, and no `${{ github.event.* }}` text interpolated in a `run:` step."],
     ac=["AC-1: `python3 -m unittest discover -s tests/drift-check` passes with these cases: an identical copy passes (exit 0); an edited line inside the common block fails (exit 1); an AGENTS.md that does not start with the begin marker, or lacks the end marker, fails; a missing or different file of FR-1 (b) fails, including a role file present only in barvak-lang/.github; a different executable bit fails; an extra file in a synced folder passes; a caller different from `protocol-caller.yml` fails; the text after the end marker is not compared; a missing directory exits 2; the output of a failure names the path of each file that differs.",
         "AC-2: Reading `protocol-check.yml` shows the two steps of FR-4, each with its `if:`, the checkout into `.caller`, and NFR-2.",
         "AC-3: On this task's own pull request in barvak-lang/.github, the protocol check passes and its run shows the two drift steps as skipped; `Protocol check tests` ran and passed.",
         "AC-4: `.gitignore` has the line `__pycache__/` and not `scripts/__pycache__/`, no `.pyc` file is tracked, and no AGENTS.md or CLAUDE.md is tracked under `tests/drift-check/`."],
     scope_out=["Copying the files to spec, rfcs and barvak (A-COPY-SPEC, A-COPY-RFCS, A-COPY-ISTHMOS)", "A plan B for private repositories (removed; A-COPY-SPEC applies the stop rule if the call fails)", "Pinning the callers to a tag (A-PROTOPIN)", "Automatic synchronization", "Links in AGENTS.md to files that exist only in barvak-lang/.github (accepted, decision of 2026-12-12)", "Running the drift check on events other than pull requests"],
     interfaces=["tests/drift-check/ (drift_check.py, its tests, sample trees, protocol-caller.yml)", ".github/workflows/protocol-check.yml (the two drift steps, replacing the empty one)", ".github/workflows/protocol-check-tests.yml (paths filter and drift tests)", ".gitignore", "tests/protocol-check/__pycache__/ (deleted)"],
     verify="""python3 -m unittest discover -s tests/drift-check   # AC-1
for p in "github.repository != 'barvak-lang/.github'" '!cancelled()' 'path: .caller' 'drift_check.py'; do grep -qF "$p" .github/workflows/protocol-check.yml || echo "MISSING $p"; done   # AC-2: prints nothing; then read the two steps
gh pr checks <pr> -R barvak-lang/.github   # AC-3: protocol / Protocol check and Protocol check tests pass
gh run view "$(gh run list -R barvak-lang/.github --branch <branch> --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')" -R barvak-lang/.github --json jobs --jq '.jobs[].steps[] | "\\(.name) \\(.conclusion)"'   # AC-3: the two drift steps show skipped
for p in 'tests/drift-check/**' 'unittest discover -s tests/drift-check'; do grep -qF "$p" .github/workflows/protocol-check-tests.yml || echo "MISSING $p"; done   # AC-3: prints nothing
grep -qx '__pycache__/' .gitignore || echo "MISSING __pycache__/ in .gitignore"; grep -qx 'scripts/__pycache__/' .gitignore && echo "scripts/__pycache__/ STILL IN .gitignore"; git ls-files '*.pyc' | wc -l   # AC-4: prints 0 and nothing else
git ls-files tests/drift-check | grep -E '(^|/)(AGENTS|CLAUDE)[.]md$'   # AC-4: prints nothing""")

_COPY_FILES = ["CLAUDE.md", ".github/ISSUE_TEMPLATE/bug.yml", ".github/ISSUE_TEMPLATE/config.yml",
               ".github/ISSUE_TEMPLATE/epic.yml", ".github/ISSUE_TEMPLATE/rfc.yml", ".github/ISSUE_TEMPLATE/task.yml",
               ".github/pull_request_template.md", ".githooks/pre-push", ".claude/settings.json",
               ".claude/hooks/block-protected-push.sh"]
_COPY_CHECK = (
    "rm -rf ../barvak-github-ref && git clone --depth 1 --branch develop https://github.com/barvak-lang/.github.git ../barvak-github-ref\n"
    "for f in " + " ".join(_COPY_FILES) + "; do cmp -s \"../barvak-github-ref/$f\" \"$f\" || echo \"DIFF $f\"; done   # AC-1: prints nothing\n"
    "for f in " + " ".join(_COPY_FILES) + "; do [ \"$(git ls-files -s \"$f\" | cut -c1-6)\" = \"$(git -C ../barvak-github-ref ls-files -s \"$f\" | cut -c1-6)\" ] || echo \"MODE $f\"; done   # AC-1, after committing: prints nothing (same file mode, executable bit included)\n"
    "[ \"$(head -1 AGENTS.md)\" = '<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->' ] || echo \"AGENTS.md DOES NOT START WITH THE BEGIN MARKER\"   # AC-1: prints nothing\n"
    "cmp -s ../barvak-github-ref/tests/drift-check/protocol-caller.yml .github/workflows/protocol.yml || echo \"DIFF .github/workflows/protocol.yml\"   # AC-2: prints nothing\n"
    "sed -n '/^<!-- BEGIN barvak contract: synced from barvak-lang\\/.github, do not edit -->$/,/^<!-- END barvak contract -->$/p' AGENTS.md | sed '1d;$d' | cmp -s - ../barvak-github-ref/AGENTS.md || echo \"DIFF AGENTS.md common block\"   # AC-1: prints nothing\n"
    "awk 'f && NF {print; if (++n == 2) exit} /^<!-- END barvak contract -->$/ {f=1}' AGENTS.md   # AC-1: prints the heading of FR-1 and None yet.\n"
    "gh pr checks <pr> -R barvak-lang/{repo}   # AC-3: protocol / Protocol check passes\n"
    "gh run view \"$(gh run list -R barvak-lang/{repo} --branch <branch> --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')\" -R barvak-lang/{repo} --json jobs --jq '.jobs[].steps[] | \"\\(.name) \\(.conclusion)\"'   # AC-3: the two drift steps show success\n"
    "# AC-4: from a branch based on the feature branch, open a throwaway draft pull request with the feature branch as its base, a body that contains `Closes barvak-lang/{repo}#<this issue>` (so the link check passes; the base is not the default branch, so nothing is closed), and one changed line inside the common block of AGENTS.md; the run of the throwaway pull request (same `gh run view` command, with its branch) shows the drift step failing; close the throwaway pull request and delete its branch.\n"
    "# AC-5 is verified by a person in the pull request review: in a Claude Code session in this repository, /memory shows AGENTS.md loaded through CLAUDE.md.")
for _repo, _key, _next, _blockers in [("spec", "A-COPY-SPEC", "S-OUTLINE", ["A-DISTRIB"]),
                                      ("rfcs", "A-COPY-RFCS", "R-PROCESS", ["A-DISTRIB", "A-COPY-SPEC"]),
                                      ("barvak", "A-COPY-ISTHMOS", "C-SCAFFOLD", ["A-DISTRIB", "A-COPY-SPEC"])]:
    _fr = [f"FR-1: AGENTS.md is the line `<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->`, then the whole AGENTS.md of barvak-lang/.github@develop unchanged, then the line `<!-- END barvak contract -->`; after the end marker comes the section specific to barvak-lang/{_repo}: the heading `## Rules specific to barvak-lang/{_repo}` followed by the line `None yet.`",
           "FR-2: These files are identical copies of those of barvak-lang/.github@develop, with the same executable bit: " + ", ".join(f"`{f}`" for f in _COPY_FILES) + ".",
           "FR-3: `.github/workflows/protocol.yml` is an identical copy of `tests/drift-check/protocol-caller.yml` of barvak-lang/.github@develop: it calls the protocol check at `@develop`, marked as provisional until A-PROTOPIN."]
    _ac = ["AC-1: AGENTS.md and the files of FR-2 match barvak-lang/.github@develop as FR-1 and FR-2 say.",
           "AC-2: `.github/workflows/protocol.yml` matches `protocol-caller.yml` (FR-3).",
           "AC-3: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift step included.",
           "AC-4: A throwaway pull request that edits one line inside the common block of AGENTS.md makes the drift step fail.",
           "AC-5: In a Claude Code session in this repository, AGENTS.md is loaded through CLAUDE.md (verified by a person in the pull request review)."]
    _ifaces = ["AGENTS.md"] + _COPY_FILES + [".github/workflows/protocol.yml"]
    _context = (f"Decisions of 2026-12-12: A-DISTRIB was split; this task copies the synced files of barvak-lang/.github to barvak-lang/{_repo}, after A-DISTRIB adds the drift check that compares them. "
                f"It replaces the copy requirements formerly in {_next}, which is now blocked by this task. "
                "The common block of AGENTS.md names files that exist only in barvak-lang/.github (the README and the setup script); this is accepted. "
                "Once a person merges the pull request, GraphQL `issueTemplates` lists the forms of this repository.")
    _verify = _COPY_CHECK.replace("{repo}", _repo)
    if _repo == "spec":
        _context += " barvak-lang/spec is private, and the organization is on the Free plan: this task is the first to call the reusable workflow of the public barvak-lang/.github from a private repository (AC-2 of A-PROTOCHECK). There is no plan B (decision of 2026-12-12): if the call fails, the agent applies the stop rule and a person decides with the real result. A-COPY-RFCS and A-COPY-ISTHMOS wait for this task."
        _fr.append("FR-4: The agent records on this issue the run of the protocol check on this task's pull request, whether the call from this private repository worked or not. If it failed, the agent applies the stop rule (AGENTS.md §5); it does not change the caller or copy the workflow.")
        _ac.append("AC-6: The result of the call from this private repository is recorded on this issue with a link to the run (`https://github.com/barvak-lang/spec/actions/runs/...`).")
        _verify += "\ngh api repos/barvak-lang/spec/issues/39/comments --jq '.[].body' | grep -c 'https://github.com/barvak-lang/spec/actions/runs/'   # AC-6: 1 or more; the reviewer opens the link and confirms it is the run of this pull request"
    else:
        _context += " It waits for A-COPY-SPEC, which is the first to call the reusable workflow from a private repository."
    task(_key, _repo, "Foundations", "E-AGENTSPEC",
         f"Copy the barvak contract, forms, hooks and protocol caller to {_repo}", ["type:chore", "area:governance", "area:ci"],
         size="S", priority="High", blocked_by=_blockers, context=_context, fr=_fr,
         nfr=["NFR-1: Copies only; no file of FR-1 to FR-3 is edited by hand."],
         ac=_ac, scope_out=["Changing the synced files (they change in barvak-lang/.github)", "Rules specific to this repository beyond `None yet.`", "Pinning the caller (A-PROTOPIN)"],
         interfaces=_ifaces, verify=_verify)

task("A-PROTOPIN", ".github", "Foundations", "E-AGENTSPEC",
     "Pin the protocol check to a tag in every repository", ["type:chore", "area:ci"],
     size="XS", priority="Medium", blocked_by=["A-COPY-SPEC", "A-COPY-RFCS", "A-COPY-ISTHMOS"],
     context="During Foundations, spec, rfcs and barvak call the reusable protocol check at `@develop`, as a provisional reference (decision of 2026-12-11). The callers do not pass `protocol-ref` (A-DISTRIB, decision of 2026-12-12); when pinning, this task decides whether they pass `protocol-ref: protocol-v1`, because otherwise the fallback checkout of the protocol check takes `develop`. Before v0.1 the reference is pinned to a tag created by a person, because only humans create tags (AGENTS.md §4.2).",
     fr=["FR-1: A person creates the tag `protocol-v1` on barvak-lang/.github; the agent asks for it in a comment on this issue and waits until it exists.",
         "FR-2: The callers `.github/workflows/protocol.yml` in spec, rfcs and barvak call the workflow at `@protocol-v1`, without the provisional comment; `tests/drift-check/protocol-caller.yml` changes to match."],
     ac=["AC-1: The callers in spec, rfcs and barvak reference `@protocol-v1`.",
         "AC-2: The protocol check and its drift step pass on a pull request in each of the three repositories."],
     scope_out=["Creating the tag (a person does it)", "Changing the checks themselves"],
     interfaces=[".github/workflows/protocol.yml in spec, rfcs and barvak", "tests/drift-check/protocol-caller.yml in barvak-lang/.github (expected caller content)"],
     verify="for r in spec rfcs barvak; do gh api repos/barvak-lang/$r/contents/.github/workflows/protocol.yml --jq .content | base64 -d | grep -n 'protocol-check.yml@'; done")

task("A-QAGUARD", ".github", "Foundations", "E-AGENTSPEC",
     "Protect conformance tests from implementing agents", ["type:chore", "area:ci"],
     size="M", priority="High", blocked_by=["A-PROTOCHECK", "A-DISTRIB"],
     context="An agent that can edit the tests can make them pass by changing them. Only qa-conformance writes golden and conformance tests. Without branch protection the guard is a CI check, and since every agent and the human share one GitHub account, a declared role or an approval label cannot be verified. The rule is therefore structural: tests and implementation never travel in the same pull request, so every change to a protected test is reviewed on its own. Human decisions of 2026-12-16 on the second Ready review (https://github.com/barvak-lang/.github/issues/26#issuecomment-7786007535): the exemption of release and back-merge pull requests in FR-3 and FR-5, and its minor findings (FR-1 `<dir>`, `--caller` and exit 2 in FR-2, the AC-1 count, FR-8 and AC-6). Human decisions of 2026-12-16 on the first Ready review (https://github.com/barvak-lang/.github/issues/26#issuecomment-7784700788), all as recommended: the design of FR-1 to FR-3; unit and snapshot tests written by implementers under `packages/**` (for example those of barvak-lang/barvak#43, #47, #58, #64 and #81) are not protected, only the paths a repository declares are; barvak-lang/barvak declares `tests/golden/**` and `tests/conformance/**` and runs the end-to-end check in its own task (A-PROTPATHS), which blocks barvak-lang/barvak#28; the change to AGENTS.md goes together with barvak-lang/.github#69, and the sync tasks of spec, rfcs and barvak (A-SYNC2-*) wait for both. The step reuses the checkout of the calling repository added by barvak-lang/.github#25.",
     fr=["FR-1: A repository may declare its protected paths in `.github/protected-paths.txt`: one pattern per line, only in the form `<dir>/**` (every path under `<dir>/`), where `<dir>` is one or more segments separated by `/`, none empty, `.` or `..`, with no `*`, `?`, `[`, `\\` or space and no leading `/`; blank lines and lines that start with `#` are ignored; any other line makes the check exit with code 2. A missing file means the repository has no protected paths. `.github/protected-paths.txt` itself is always a protected path, whether the file exists or not.",
         "FR-2: A new script, `tests/protocol-check/protected_paths.py` (Python standard library only; exit 0 passes, 1 breaks the rule, 2 invalid input), fails when a pull request touches a protected path and any path outside the protected paths. The script has no exceptions; FR-3 decides for which pull requests the step runs. It reads the list from the base side (`HEAD^1`), never from the pull request's own copy, and takes the changed paths from `git diff --name-only --no-renames HEAD^1 HEAD` in the checkout of the calling repository, given by `--caller` (default `.caller`, as `drift_check.py`); a list absent at `HEAD^1` is a missing list (FR-1); if `HEAD^1` is missing or any other git command fails, it exits with code 2, never as a missing list; a rename counts as touching both the old and the new path, and a deletion counts as touching the path. On failure it lists the protected and the unprotected paths found.",
         "FR-3: In `.github/workflows/protocol-check.yml`, the checkout of the calling repository (`.caller`) gets `fetch-depth: 2`, so it holds the merge commit of the pull request and its base parent, and a new step named `Protected paths (AGENTS.md §5)`, after that checkout, runs the script with exactly `if: ${{ !cancelled() && github.repository != 'barvak-lang/.github' && !(startsWith(github.head_ref, 'release/') && github.base_ref == 'main') && !(github.head_ref == 'main' && github.base_ref == 'develop') }}`: the condition of the drift steps, except for pull requests from a `release/*` branch into `main` and from `main` into `develop` (exempt by FR-5); a `hotfix/*` pull request is not exempt.",
         "FR-4: In the typical triggers of AGENTS.md §5, the item `- the task would touch files outside its Interfaces section.` ends with `;` instead of `.`, and the list gains, as its last item: `- a protected test looks wrong: never edit it; the question names the test and why it looks wrong, and a qa-conformance task fixes it.`",
         "FR-5: AGENTS.md §5 ends, after the typical triggers, with the paragraph: `` Protected tests: a pull request that touches a path listed in `.github/protected-paths.txt`, or that file itself, cannot touch any other path. Two kinds of pull request are exempt, because their changes already passed this rule in their own pull requests: from a `release/*` branch into `main`, and from `main` into `develop`. A `hotfix/*` pull request into `main` is not exempt: a fix that needs a test change is split into two pull requests. Known limit: the rule separates test changes from implementation changes; whether a tests-only pull request is legitimate is decided in human review; commits pushed directly to a `release/*` branch are not checked, and the person who merges the release reviews them. ``",
         "FR-6: The two `.pyc` files tracked under `tests/protocol-check/__pycache__/` are removed from the repository; `.gitignore` already lists `__pycache__/`.",
         "FR-7: Nothing else in AGENTS.md changes.",
         "FR-8: This task creates no tasks: the sync tasks for spec, rfcs and barvak (A-SYNC2-SPEC, A-SYNC2-RFCS, A-SYNC2-ISTHMOS) already exist, blocked by this task and by barvak-lang/.github#69."],
     nfr=["NFR-1: No paid GitHub features.",
          "NFR-2: The job keeps `timeout-minutes: 2` and `permissions: contents: read`; no action other than `actions/checkout`, pinned by SHA; no `${{ github.event.* }}` text in a `run:` step.",
          "NFR-3: The failure message names the AGENTS.md rule it enforces (§5, protected tests)."],
     ac=["AC-1: `python3 -m unittest discover -s tests/protocol-check -v` passes, with one test per case, each named `test_protected_...`: a mixed change fails with exit 1 and the output names the rule and the paths; protected paths only pass; unprotected paths only pass; a change to `.github/protected-paths.txt` together with another path fails; a rename from a protected to an unprotected path fails; a missing list passes; comments and blank lines are ignored; an invalid pattern exits with 2.",
         "AC-2: `protocol-check.yml` has the step of FR-3 with exactly its `if:`, which exempts only `release/*` into `main` and `main` into `develop` and names no `hotfix/*` branch; the `.caller` checkout has `fetch-depth: 2`; `timeout-minutes: 2` and `permissions: contents: read` are unchanged.",
         "AC-3: AGENTS.md §5 contains the trigger of FR-4 and the paragraph of FR-5 once each, and the diff of AGENTS.md against `develop` has only those; checked by reading the diff, and the pull request says so.",
         "AC-4: No `.pyc` file is tracked.",
         "AC-5: On this task's own pull request, `protocol / Protocol check` and `Protocol check tests` pass.",
         "AC-6: This task blocks the sync tasks for spec, rfcs and barvak (A-SYNC2-*)."],
     scope_out=["Writing or fixing the tests", "Declaring the protected paths of barvak-lang/barvak and the end-to-end check with throwaway pull requests (A-PROTPATHS)", "The copies of AGENTS.md in spec, rfcs and barvak (A-SYNC2-SPEC, A-SYNC2-RFCS, A-SYNC2-ISTHMOS, blocked by this task and by barvak-lang/.github#69)", "Unit and snapshot tests under `packages/**`, which are not protected"],
     interfaces=["tests/protocol-check/protected_paths.py (new)", "tests/protocol-check/test_protected_paths.py (new)", ".github/workflows/protocol-check.yml (the `.caller` checkout and the new step)", "AGENTS.md (§5)", "tests/protocol-check/__pycache__/ (the two tracked `.pyc` files, removed)"],
     verify="""python3 -m unittest discover -s tests/protocol-check 2>&1 | grep -E '^(OK|FAILED)'   # AC-1: prints OK
python3 -m unittest discover -s tests/protocol-check -k '.test_protected_' 2>&1 | grep -E '^Ran [0-9]+ tests?'   # AC-1: prints Ran 8 tests or more
grep -cF 'name: Protected paths (AGENTS.md §5)' .github/workflows/protocol-check.yml   # AC-2: prints 1
grep -cF 'protected_paths.py' .github/workflows/protocol-check.yml   # AC-2: prints 1
grep -cF 'fetch-depth: 2' .github/workflows/protocol-check.yml   # AC-2: prints 1
grep -cF "github.repository != 'barvak-lang/.github'" .github/workflows/protocol-check.yml   # AC-2: prints 3 (the .caller checkout, the drift check and the new step)
set +H; grep -cF "!cancelled() && github.repository != 'barvak-lang/.github' && !(startsWith(github.head_ref, 'release/') && github.base_ref == 'main') && !(github.head_ref == 'main' && github.base_ref == 'develop') }}" .github/workflows/protocol-check.yml   # AC-2: prints 1 (exempts release/* into main and main into develop only)
grep -c 'hotfix' .github/workflows/protocol-check.yml   # AC-2: prints 0 (hotfix/* pull requests are not exempt)
grep -cE '^ +(timeout-minutes: 2|contents: read)$' .github/workflows/protocol-check.yml   # AC-2: prints 2
tr '\\n' ' ' < AGENTS.md | tr -s ' ' | grep -oF -- '- a protected test looks wrong: never edit it; the question names the test and why it looks wrong, and a qa-conformance task fixes it.' | wc -l   # AC-3: prints 1
tr '\\n' ' ' < AGENTS.md | tr -s ' ' | grep -oF -- 'Protected tests: a pull request that touches a path listed in `.github/protected-paths.txt`, or that file itself, cannot touch any other path. Two kinds of pull request are exempt, because their changes already passed this rule in their own pull requests: from a `release/*` branch into `main`, and from `main` into `develop`. A `hotfix/*` pull request into `main` is not exempt: a fix that needs a test change is split into two pull requests. Known limit: the rule separates test changes from implementation changes; whether a tests-only pull request is legitimate is decided in human review; commits pushed directly to a `release/*` branch are not checked, and the person who merges the release reviews them.' | wc -l   # AC-3: prints 1
git fetch origin && git diff origin/develop -- AGENTS.md   # AC-3: only the lines of FR-4 and FR-5, in §5
git ls-files '*.pyc' | wc -l   # AC-4: prints 0
gh pr checks <pr> -R barvak-lang/.github   # AC-5: protocol / Protocol check and Protocol check tests pass
gh api repos/barvak-lang/.github/issues/26/dependencies/blocking --jq '.[] | "\\(.repository_url | split("/") | last)#\\(.number) \\(.title)"'   # AC-6: includes the three sync tasks of spec, rfcs and barvak (barvak-lang/barvak#28 and #99 appear too)""")

task("A-PROTPATHS", "barvak", "Foundations", "E-AGENTSPEC",
     "Declare the protected test paths of barvak and check the rule end to end", ["type:chore", "area:ci"],
     size="S", priority="High", blocked_by=["A-QAGUARD", "A-SYNC2-ISTHMOS"],
     context="Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#26 (https://github.com/barvak-lang/.github/issues/26#issuecomment-7784700788, B3 and B4): this repository declares its protected test paths in its own task, and the end-to-end check of the rule runs here. The check reads the list from the base side of a pull request, so the list must be on `develop` before the first golden or conformance test arrives, and the end-to-end check uses throwaway pull requests whose base is this task's branch, where the list already exists. It waits for the sync of AGENTS.md (A-SYNC2-ISTHMOS) so the drift check passes, and C-SCAFFOLD (barvak-lang/barvak#28) waits for it. Human decisions of 2026-12-16 on the Ready review of this task (https://github.com/barvak-lang/barvak/issues/99#issuecomment-7789575330): minors 1 to 4 and 6 applied, and minor 5 option (a): the throwaway pull requests have no `Closes` line, so their job fails at the step of AGENTS.md §3.6 and only the protected-paths step is read.",
     fr=["FR-1: Add `.github/protected-paths.txt` with exactly two lines, in this order, `tests/conformance/**` then `tests/golden/**`, each ending with a newline, in the format of barvak-lang/.github#26 FR-1.",
         "FR-2: This task's pull request changes only `.github/protected-paths.txt`, as the rule requires for a change to the list.",
         "FR-3: After pushing the branch of FR-1, open three throwaway draft pull requests whose base is that branch, from the branches `feature/issue-99-e2e-mixed` (adds `tests/golden/e2e-check.txt` and `packages/e2e-check.txt`), `feature/issue-99-e2e-tests` (adds only `tests/golden/e2e-check.txt`) and `feature/issue-99-e2e-packages` (adds only `packages/e2e-check.txt`), each created from the branch of FR-1; each file holds the line `e2e check`. Each is titled `e2e check (<mixed|tests|packages>), do not merge` and its body is `Throwaway end-to-end check for barvak-lang/barvak#99 (FR-3). Never merged.`, with no `Closes` line, so its job fails at the step of AGENTS.md §3.6; only the step `Protected paths (AGENTS.md §5)` is read. Record the conclusion of that step for each in a comment on this issue and in the Verification of this task's pull request, then close the three pull requests and delete their branches."],
     nfr=["NFR-1: The throwaway files hold only the line `e2e check` and are never merged."],
     ac=["AC-1: `.github/protected-paths.txt` has exactly the two lines of FR-1.",
         "AC-2: The step `Protected paths (AGENTS.md §5)` fails on the mixed pull request and passes on the other two.",
         "AC-3: The three throwaway pull requests are closed and their branches deleted.",
         "AC-4: On this task's own pull request, the protocol check passes, the step `Protected paths (AGENTS.md §5)` included."],
     scope_out=["Writing golden or conformance tests", "Changes to the check itself (barvak-lang/.github#26)"],
     interfaces=[".github/protected-paths.txt (new)", "three throwaway draft pull requests and their branches, which add `tests/golden/e2e-check.txt` and `packages/e2e-check.txt` (FR-3; never merged, closed and deleted)"],
     verify="""printf 'tests/conformance/**\\ntests/golden/**\\n' | cmp - .github/protected-paths.txt && echo OK   # AC-1: prints OK
for b in e2e-mixed e2e-tests e2e-packages; do gh run view "$(gh run list -R barvak-lang/barvak --branch "feature/issue-99-$b" --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')" -R barvak-lang/barvak --json jobs --jq ".jobs[].steps[] | select(.name == \\"Protected paths (AGENTS.md §5)\\") | \\"$b \\(.conclusion)\\""; done   # AC-2: e2e-mixed failure, e2e-tests success, e2e-packages success
git ls-remote --heads origin 'feature/issue-99-e2e-*' | wc -l   # AC-3: prints 0
gh pr list -R barvak-lang/barvak --state open --json headRefName --jq '[.[] | select(.headRefName | contains("-e2e-"))] | length'   # AC-3: prints 0
gh pr list -R barvak-lang/barvak --state merged --search 'head:feature/issue-99-e2e' --json number --jq length   # NFR-1: prints 0
gh pr checks <pr> -R barvak-lang/barvak   # AC-4: protocol / Protocol check passes
gh run view "$(gh run list -R barvak-lang/barvak --branch <branch> --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')" -R barvak-lang/barvak --json jobs --jq '.jobs[].steps[] | select(.name == \"Protected paths (AGENTS.md §5)\") | .conclusion'   # AC-4: prints success""")

ROLE_FORMAT = ("Format fixed in the registry (human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27, "
               "https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157): `agents/roles/<role>.md` has the H1 "
               "`# <role>` and exactly these H2 sections, in this order and no others: `## Purpose`, `## Reference material`, "
               "`## Owns`, `## Must pass`, `## Never`, `## Stop triggers`; a section with nothing to say holds only `None.`. "
               "`agents/roles/README.md` is the source of Kind, Purpose, Owns, Never and Status: Purpose, Owns and Never each "
               "start with the line `See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#<role>).`, an absolute link so that it resolves in every "
               "repository the file is synced to, followed only by role-specific detail found in neither the README nor AGENTS.md. Reference material lists pinned versions and documents; Must pass lists "
               "commands; Stop triggers lists role-specific triggers not in AGENTS.md §5. The Claude Code subagent "
               "`.claude/agents/<role>.md` has frontmatter with exactly `name: <role>`, `description:` (the README Purpose in "
               "one line, without link references or the clause that names the task that made the role active, with a capital "
               "first letter) and `tools:`, a comma-separated list fixed by the role's Kind in the README (human decisions of 2026-12-16): "
               "coordinator and implementer `Bash, Read, Grep, Glob, Edit, Write`; reviewer `Bash, Read, Grep, Glob`; advisory "
               "`Bash, Read, Grep, Glob, Edit, Write, WebFetch`. The body is one line: "
               "`Read agents/roles/<role>.md and AGENTS.md and follow them.`")
_BATCH_ORDER = ("Merge order (human decisions of 2026-12-16): the pull requests of A-SYNCADV-SPEC, A-SYNCADV-RFCS and "
                "A-SYNCADV-ISTHMOS are merged before the batch, because a batch merged first makes their drift check fail. "
                "A-ROLE-EXEC (barvak-lang/.github#36) stays in the batch: barvak-lang/rfcs#9 was accepted on 2026-12-16.")
KIND_TOOLS = {"coordinator": "Bash, Read, Grep, Glob, Edit, Write", "implementer": "Bash, Read, Grep, Glob, Edit, Write",
              "reviewer": "Bash, Read, Grep, Glob", "advisory": "Bash, Read, Grep, Glob, Edit, Write, WebFetch"}
ROLE_KIND = {"orchestrator": "coordinator", "grammar-parser": "implementer", "semantics-types": "implementer",
             "execution": "implementer", "qa-conformance": "implementer", "tooling-lsp": "implementer",
             "package-manager": "implementer", "frontend-react": "implementer", "reviewer": "reviewer",
             "fhir": "advisory", "terminology": "advisory", "openehr": "advisory"}
ROLE_LIMIT = ("Every `.md` file under `agents/roles/` except `README.md`, and every wrapper `.claude/agents/*.md`, has at most "
              "80 lines (human decision of 2026-12-16 on the Ready review of barvak-lang/.github#27, M2).")


def _role_check(role):
    return r'''f=agents/roles/{role}.md; w=.claude/agents/{role}.md; ls "$f" "$w" >/dev/null || echo MISSING   # FR-1: prints nothing
[ "$(sed -n 1p "$f")" = "# {role}" ] || echo "BAD H1 $f"   # FR-1: prints nothing
diff <(grep '^## ' "$f") <(printf '## %s\n' Purpose 'Reference material' Owns 'Must pass' Never 'Stop triggers') >/dev/null || echo "BAD SECTIONS $f"   # FR-1: prints nothing
for s in Purpose Owns Never; do sed -n "/^## $s\$/,/^## /p" "$f" | grep -qxF 'See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#{role}).' || echo "NO LINK $s $f"; done   # FR-1: prints nothing
[ "$(sed -n 1p "$w")" = "---" ] && sed -n '2,/^---$/p' "$w" | grep -qx 'name: {role}' && [ "$(sed -n '2,/^---$/p' "$w" | grep -cE '^(name|description|tools):')" = 3 ] || echo "BAD FRONTMATTER $w"   # FR-1: prints nothing
grep -qxF 'Read agents/roles/{role}.md and AGENTS.md and follow them.' "$w" || echo "BAD BODY $w"   # FR-1: prints nothing
grep -qxF 'tools: {tools}' "$w" || echo "BAD TOOLS $w"   # FR-1: prints nothing
[ "$(sed -n '2,/^---$/p' "$w" | grep -vc '^---$')" = 3 ] || echo "EXTRA FRONTMATTER $w"   # FR-1: prints nothing
[ "$(awk 'n >= 2 && NF; /^---$/ {n++}' "$w")" = 'Read agents/roles/{role}.md and AGENTS.md and follow them.' ] || echo "BODY NOT ONE LINE $w"   # FR-1: prints nothing
d=$(sed -n '/^## {role}$/,/^## /p' agents/roles/README.md | sed -n '/^- Purpose:/,/^- Owns:/p' | sed '$d' | tr '\n' ' ' | tr -s ' ' | sed -E 's/^- Purpose: //; s/ $//; s/; made active by .*\.$/./; s/\[([^]]*)\]\[[^]]*\]/\1/g; s/^(.)/\U\1/'); grep -qxF "description: $d" "$w" || echo "BAD DESCRIPTION $w"   # FR-1: prints nothing
for x in "$f" "$w"; do n=$(wc -l < "$x"); [ "$n" -le 80 ] || echo "OVER $x $n"; done   # NFR-1: prints nothing'''.replace("{role}", role).replace("{tools}", KIND_TOOLS[ROLE_KIND[role]])

task("A-ROLE-ORCH", ".github", "Foundations", "E-AGENTSPEC",
     "Role instructions: orchestrator (and the role file format)", ["type:docs", "area:governance"],
     size="S", priority="High", blocked_by=["A-ROLES", "A-DISTRIB", "A-COPY-SPEC", "A-COPY-RFCS", "A-COPY-ISTHMOS"],
     context="A role exists only once it has instructions: reference material, owned files, tests it must pass and what it never does. Instructions are tool-neutral; the Claude Code subagent is a thin wrapper. This task also writes `agents/roles/FORMAT.md`, the reference for the role file format fixed in the registry. The orchestrator's purpose is the one in `agents/roles/README.md`: it creates Tasks only in Backlog, launches agents on Ready tasks, at most two at a time and never two in the same repository, cleans up after merges and records lessons learned. Human decisions of 2026-12-16 on the Ready review of this task (https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157): B1 option (a), no line limit for AGENTS.md in this task; B2, the reviewer's verification; B3, corrected the same day: no copy tasks per role task; this task and the role tasks barvak-lang/.github#34 to #38 form one batch, not blocked by each other, whose pull requests are reviewed as they arrive and merged together once the batch is complete, after which A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS copy the files to spec, rfcs and barvak, launched together; B4 option (a), the README is the source of Purpose, Owns and Never and the role file links to its section; the format, the orchestrator's content and its tools are human decisions; the orchestrator owns the entries of the roadmap registry, since creating Tasks means editing it; M1: nested per-package AGENTS.md files are created by A-PKGAGENTS (barvak-lang/barvak#103), blocked by A-ROLEPATHS (barvak-lang/.github#81), a later decision of the same day that replaces option (b); M2 to M4 applied. Human decisions of 2026-12-16 on the second Ready review (https://github.com/barvak-lang/.github/issues/27#issuecomment-7791632244): B1, M1 (the frontmatter, body and description checks go to every role check), M2 and M3 option (a) applied without a new review. " + _BATCH_ORDER,
     fr=["FR-1: `agents/roles/orchestrator.md` and `.claude/agents/orchestrator.md`. " + ROLE_FORMAT + " Content of the orchestrator: Purpose, Owns and Never hold only the link line; Reference material and Must pass hold only `None.`; Stop triggers holds exactly three bullets: `An agent's log has no final result and its process is gone.`, `A launch would exceed two agents at a time or put two agents in the same repository.` and `The task to launch is not in Ready or has no Ready review comment.`. The wrapper's frontmatter has `tools: Bash, Read, Grep, Glob, Edit, Write`.",
         "FR-2: `agents/roles/FORMAT.md` describes the format of FR-1, the line limit of NFR-1, and how nested per-package AGENTS.md files (with a CLAUDE.md importing them) are used for packages owned by a single role; it says that A-PKGAGENTS (barvak-lang/barvak#103) creates them once the packages exist, with at most 80 lines each.",
         "FR-3: In `agents/roles/README.md`, the `Owns:` bullet of orchestrator says, instead of `none`, \"the entries of the roadmap registry in `scripts/barvak-roadmap-setup.py`\", with no final period, wrapped like the other bullets; nothing else in the README changes."],
     nfr=["NFR-1: " + ROLE_LIMIT,
          "NFR-2: No rule appears in both the common contract and a role file."],
     ac=["AC-1: The orchestrator subagent appears in Claude Code `/agents` in a checkout of the branch; checked by the person who reviews the pull request.",
         "AC-2: `agents/roles/FORMAT.md`, `agents/roles/orchestrator.md` and `.claude/agents/orchestrator.md` exist, the two orchestrator files follow the format and the content of FR-1, and NFR-1 holds.",
         "AC-3: Whether Codex has an equivalent of subagents is checked against current Codex documentation; a comment on this issue gives the link to the page consulted, the date it was read and the finding; checked by the person who reviews the pull request.",
         "AC-4: The diff of `agents/roles/README.md` against `develop` changes only the `Owns:` bullet of orchestrator, including its continuation lines, and markdownlint passes on `agents/roles/FORMAT.md`, `agents/roles/orchestrator.md` and `agents/roles/README.md`."],
     scope_out=["Copying the files to spec, rfcs and barvak (A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS, after the batch is merged)",
                "A line limit for AGENTS.md (B1, human decision of 2026-12-16)",
                "Creating nested per-package AGENTS.md files (A-PKGAGENTS, barvak-lang/barvak#103, blocked by barvak-lang/.github#81)",
                "The role files of the other roles (barvak-lang/.github#31, #34 to #38 and #40)"],
     interfaces=["agents/roles/FORMAT.md (new)", "agents/roles/orchestrator.md (new)", ".claude/agents/orchestrator.md (new)", "agents/roles/README.md (the `Owns:` bullet of orchestrator)"],
     verify="ls agents/roles/FORMAT.md >/dev/null || echo MISSING   # FR-2: prints nothing\n" + _role_check("orchestrator") + "\n" + r'''for s in 'Reference material' 'Must pass'; do [ "$(sed -n "/^## $s\$/,/^## /p" agents/roles/orchestrator.md | grep -vE '^(## |$)')" = "None." ] || echo "NOT NONE $s"; done   # FR-1: prints nothing
for s in Purpose Owns Never; do [ "$(sed -n "/^## $s\$/,/^## /p" agents/roles/orchestrator.md | grep -vE '^(## |$)')" = 'See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#orchestrator).' ] || echo "NOT ONLY LINK $s"; done   # FR-1: prints nothing
t=$(sed -n '/^## Stop triggers$/,$p' agents/roles/orchestrator.md | sed 1d | tr '\n' ' ' | tr -s ' '); for b in "An agent's log has no final result and its process is gone." 'A launch would exceed two agents at a time or put two agents in the same repository.' 'The task to launch is not in Ready or has no Ready review comment.'; do case "$t" in *"- $b "*) ;; *) echo "NO TRIGGER $b";; esac; done   # FR-1: prints nothing
n=$(wc -l < agents/roles/FORMAT.md); [ "$n" -le 80 ] || echo "OVER agents/roles/FORMAT.md $n"   # NFR-1: prints nothing
sed -n '/^## Stop triggers$/,$p' agents/roles/orchestrator.md | grep -c '^- '   # FR-1: prints 3
sed -n '/^## orchestrator$/,/^## /p' agents/roles/README.md | tr '\n' ' ' | tr -s ' ' | grep -qF 'Owns: the entries of the roadmap registry in `scripts/barvak-roadmap-setup.py` - Never:' || echo "BAD OWNS"   # FR-3: prints nothing
git fetch origin && git diff -U0 origin/develop...HEAD -- agents/roles/README.md | grep -E '^[-+]' | grep -vE '^(\+\+\+|---) '   # AC-4: prints only the old and new lines of the Owns bullet of orchestrator
npx markdownlint-cli2@0.24.2 agents/roles/FORMAT.md agents/roles/orchestrator.md agents/roles/README.md; echo "exit=$?"   # AC-4: "Summary: 0 issues", exit=0
# AC-1: the person who reviews the pull request opens /agents in Claude Code in a checkout of the branch and sees orchestrator.
# AC-3: the person who reviews the pull request checks the comment on this issue: the link to the Codex page consulted, the date it was read and the finding.''')

epic("E-FOUND", ".github", "Foundations",
     "Epic: Project foundations and agent protocol", ["area:governance"],
     goal="Give humans and agents one shared, written way of working before any code is written.",
     scope=["License and community health files", "Agent protocol, issue forms and PR template",
            "Project board configuration", "Governance and legal home"],
     exit_criteria=["Every repository has a license, AGENTS.md and issue forms",
                    "Project board has the agreed statuses and fields",
                    "An agent can pick a Ready task and deliver a PR following the protocol"])

# One license task per repository (human decision of 2026-12-23): one issue cannot be closed by four pull requests.
_LICENSE_SHA = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
_LANGIUM_SHA = "599bf70b4e55f06250571d103dbd8441e0c47cb7f858c0147ca312ce38e9ef2a"
_LICENSE_CTX = ('Apache-2.0 is chosen for its explicit patent grant, common in health and institutional settings. One issue cannot be closed by four pull requests, '
                'so each repository has its own task (human decision of 2026-12-23). The copyright holder is "The Barvak Authors".')
_LICENSE_FR1 = (f"FR-1: `LICENSE` at the repository root is the official text, unchanged: https://www.apache.org/licenses/LICENSE-2.0.txt, "
                f"downloaded on 2026-12-23, SHA-256 `{_LICENSE_SHA}`.")
_LICENSE_AC = ["AC-1: The SHA-256 of `LICENSE` is the one of FR-1.",
               "AC-2: `README.md` ends with the section of FR-2 and has no more markdownlint errors than on `develop`.",
               "AC-3: `LICENSE` is the same file (git blob) that GitHub detects as Apache-2.0 in `kubernetes/kubernetes`."]
_LICENSE_OUT = ["Contributor License Agreement (separate decision)", "a NOTICE file", "license headers in source files"]
_LICENSE_IFACES = ["LICENSE", 'README.md (section "License")']


def _license_fr2(tail):
    """FR-2 of a license task: the README section, whose last sentence ends with `tail`."""
    text = "## License\n\nCopyright 2026 The Barvak Authors.\n\nLicensed under the [Apache License, Version 2.0](LICENSE)" + tail
    block = "\n".join(f"  {line}" if line else "" for line in text.split("\n"))
    return f"FR-2: `README.md` ends with this section:\n\n  ```markdown\n{block}\n  ```"


def _license_verify(errors, lines):
    """AC-1 to AC-3 of a license task."""
    return f"""echo "{_LICENSE_SHA}  LICENSE" | sha256sum -c   # AC-1: LICENSE: OK
tail -n {lines} README.md   # AC-2: the section of FR-2
npx markdownlint-cli2@0.24.2 README.md 2>&1 | grep -c ' error '   # AC-2: not greater than on develop ({errors} on 2026-12-23)
[ "$(gh api repos/kubernetes/kubernetes/license --jq '.license.spdx_id + " " + .sha')" = "Apache-2.0 $(git hash-object LICENSE)" ] && echo "AC-3: OK"   # AC-3: AC-3: OK"""


task("F-LICENSE", ".github", "Foundations", "E-FOUND",
     "Add the Apache-2.0 license to .github", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context=_LICENSE_CTX + " The images in `brand/` are excepted because `brand/README.md` asks not to modify the logo, and Apache-2.0 allows modification.",
     fr=[_LICENSE_FR1,
         _license_fr2(", except the images in\n[`brand/`](brand/README.md), which follow the terms of that folder.")],
     ac=_LICENSE_AC,
     scope_out=[*_LICENSE_OUT, "`brand/README.md`"],
     interfaces=_LICENSE_IFACES,
     verify=_license_verify(11, 6))

for _repo, _key in (("spec", "F-LICENSE-SPEC"), ("rfcs", "F-LICENSE-RFCS")):
    task(_key, _repo, "Foundations", "E-FOUND",
         f"Add the Apache-2.0 license to {_repo}", ["type:chore", "area:governance"],
         size="XS", priority="High",
         context=_LICENSE_CTX,
         fr=[_LICENSE_FR1, _license_fr2(".")],
         ac=_LICENSE_AC,
         scope_out=_LICENSE_OUT + (["any change to `reference/`"] if _repo == "rfcs" else []),
         interfaces=_LICENSE_IFACES,
         verify=_license_verify(0, 5))
NO_CODE_TASKS |= {"F-LICENSE-SPEC", "F-LICENSE-RFCS"}

task("F-LICENSE-BARVAK", "barvak", "Foundations", "E-FOUND",
     "Add the Apache-2.0 license to barvak", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["N-BRAND-VSCODE"], stack=["ts"],
     context=_LICENSE_CTX + " The icons of the VS Code extension are excepted because the terms of the logo ask not to modify it, and Apache-2.0 allows modification. pnpm adds the root LICENSE to the packages it packs, except `@barvak/codegen-rust`, because its build already contains the LICENSE of the runtime crate. The runtime crate, which is copied into every generated workspace, and the VS Code extension do not get it either, so the three have their own copy. The workspace was generated with generator-langium 4.5.0 (MIT), and parts of its templates remain, so its notice is kept.",
     fr=[_LICENSE_FR1,
         _license_fr2(", except the images in\n`packages/vscode-extension/icons/`, which follow the\n[terms of the Barvak logo](https://github.com/barvak-lang/.github/blob/develop/brand/README.md).\nThird-party code is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)."),
         "FR-3: The six `package.json` files (the root and the five packages) and `crates/barvak-runtime/Cargo.toml` declare the license `Apache-2.0`. The `Cargo.toml` files that the compiler generates declare none, because that code belongs to the user.",
         "FR-4: `crates/barvak-runtime/LICENSE`, `packages/codegen-rust/LICENSE` and `packages/vscode-extension/LICENSE` are identical to the root `LICENSE`.",
         f"FR-5: `THIRD_PARTY_NOTICES.md` says that parts of the repository were generated with generator-langium 4.5.0 and has, unchanged in a `text` code block, the text of https://github.com/eclipse-langium/langium/blob/861c65a1da20e59a21670044f44bc80e9236c2bf/LICENSE, read on 2026-12-23, SHA-256 `{_LANGIUM_SHA}`."],
     ac=["AC-1: The SHA-256 of the four LICENSE files is the one of FR-1.", *_LICENSE_AC[1:],
         "AC-4: The seven manifests declare Apache-2.0, and build, lint and test pass.",
         "AC-5: The workspace that `barvak run` generates has `barvak-runtime/LICENSE`.",
         "AC-6: The license text in `THIRD_PARTY_NOTICES.md` has the SHA-256 of FR-5."],
     scope_out=[*_LICENSE_OUT, "third-party notices inside the packed packages and the extension, including the dependencies bundled in it (before they are published)"],
     interfaces=["LICENSE, crates/barvak-runtime/LICENSE, packages/codegen-rust/LICENSE and packages/vscode-extension/LICENSE", "THIRD_PARTY_NOTICES.md", 'README.md (section "License")',
                 "package.json, packages/*/package.json and crates/barvak-runtime/Cargo.toml (license field)", "CHANGELOG.md (one entry)"],
     verify=_license_verify(17, 8).replace(f'echo "{_LICENSE_SHA}  LICENSE" | sha256sum -c   # AC-1: LICENSE: OK',
         "sha256sum LICENSE crates/barvak-runtime/LICENSE packages/codegen-rust/LICENSE packages/vscode-extension/LICENSE   # AC-1: four times the SHA-256 of FR-1") + r"""
grep -H '"license"' package.json packages/*/package.json; grep -H '^license' crates/barvak-runtime/Cargo.toml   # AC-4: seven lines with Apache-2.0
pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-4: exit=0
node packages/cli/bin/cli.js run examples/hello/hello.bvk && cmp LICENSE examples/hello/.barvak/build/rust/barvak-runtime/LICENSE; echo "cmp=$?"   # AC-5: cmp=0
sed -n '/^```text$/,/^```$/p' THIRD_PARTY_NOTICES.md | sed '1d;$d' | sha256sum   # AC-6: the SHA-256 of FR-5""")

task("F-COMMUNITY", ".github", "Foundations", "E-FOUND",
     "Add CONTRIBUTING, CODE_OF_CONDUCT and SECURITY policies", ["type:docs", "area:governance"],
     size="S", priority="High", blocked_by=["F-LICENSE", "F-DOCVERIFY"],
     context="Organization-wide community health files live in the .github repository and apply to every repository that has none of its own. Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/8#issuecomment-7962017677): B1 option (a), one private reporting channel, in barvak-lang/.github; B2 option (a), the commit rule is the one of AGENTS.md; M1 to M5 as the review proposed; the contact address may be at a public mail provider if the account belongs to the project.",
     fr=["FR-1: CONTRIBUTING.md explains: requirements come only from the issue and its comments, its parent epic and accepted RFCs (AGENTS.md §1), and no work starts without an issue; the Status flow (Backlog → Ready → In progress → In review → Done; Blocked while a claimed task waits for a human decision; only humans move a task to Ready and merge); the Gitflow branching model (`main`, `develop`, `feature/issue-<number>-<slug>`, `release/*`, `hotfix/*`); the commit rule of AGENTS.md §6.6 (small commits that say what changed, why, and how it was verified); and that every PR closes an issue.",
         "FR-2: CODE_OF_CONDUCT.md uses Contributor Covenant 2.1 with the contact address that the human gives in a comment on this issue before the task is launched. The address is not on a domain that the project does not control, such as `barvak.dev`, except a public mail provider, which is accepted if the account belongs to the project and is not personal. Without that comment, the stop rule applies. Lines are wrapped at 80 characters and the address is written as `<address>`, so the lint passes; the wording does not change.",
         "FR-3: SECURITY.md asks for private vulnerability reports for every Barvak repository through GitHub Security Advisories of barvak-lang/.github, linking `https://github.com/barvak-lang/.github/security/advisories/new`, says not to report vulnerabilities in public issues, and forbids real patient data (PHI) in issues, PRs, logs and vulnerability reports. A human enables private vulnerability reporting on barvak-lang/.github before the task is launched; if it is not enabled, the stop rule applies."],
     ac=["AC-1: The three files exist at the root of the .github repository.",
         "AC-2: CONTRIBUTING.md links to AGENTS.md, and names the Barvak Roadmap board without a link and says that it is not public yet. The three files do not link to spec, rfcs or barvak while they are private.",
         "AC-3: CONTRIBUTING.md covers every item of FR-1 and agrees with AGENTS.md.",
         "AC-4: CODE_OF_CONDUCT.md has the wording of Contributor Covenant 2.1, with its attribution; the only change of wording is the contact address given on this issue, and no placeholder is left.",
         "AC-5: SECURITY.md meets FR-3."],
     interfaces=["CONTRIBUTING.md", "CODE_OF_CONDUCT.md", "SECURITY.md"],
     verify="""ls -d CONTRIBUTING.md CODE_OF_CONDUCT.md SECURITY.md >/dev/null && npx markdownlint-cli2@0.24.2 CONTRIBUTING.md CODE_OF_CONDUCT.md SECURITY.md; echo "exit=$?"   # AC-1 and lint: "Linting: 3 files", "Summary: 0 issues", exit=0
gh api repos/barvak-lang/.github/private-vulnerability-reporting --jq .enabled   # FR-3: prints true
grep -c 'INSERT CONTACT METHOD' CODE_OF_CONDUCT.md   # AC-4: prints 0
# AC-2 to AC-5, the rendered Markdown on GitHub and every link: checked by the person who reviews the pull request.""")

task("F-AGENTS", ".github", "Foundations", "E-FOUND",
     "Write the agent protocol (AGENTS.md), issue forms and PR template", ["type:docs", "area:governance"],
     size="M", priority="High",
     context="Agents work only from issues. This document is the contract every agent follows and is copied into each repository by that repository's first task.",
     fr=["FR-1: AGENTS.md defines the work loop: pick a Task with Status=Ready, Executor=Agent and no open blockers; add label `agent:working`; set Status=In progress; create branch `feature/issue-<number>-<slug>` from `develop` (Gitflow); implement only the issue scope; open a PR into `develop` with `Closes <issue>`; set Status=In review and label `needs:review`.",
         "FR-2: AGENTS.md defines the stop rule: on any ambiguity or missing requirement the agent comments a precise question on the issue, adds `needs:human-decision`, sets Status=Blocked and stops.",
         "FR-3: AGENTS.md states that requirements come only from the issue body and comments, its parent epic and accepted RFCs; nothing else is authoritative.",
         "FR-4: AGENTS.md lists the mandatory sections of a Task (Context, Functional requirements, Non-functional requirements, Acceptance criteria, Scope, Interfaces, Dependencies, Verification, Definition of done).",
         "FR-5: CLAUDE.md contains a single line pointing to AGENTS.md.",
         "FR-6: Issue forms in .github/ISSUE_TEMPLATE: `task.yml` (all Task sections as required fields), `epic.yml`, `rfc.yml`, `bug.yml`; `config.yml` disables blank issues.",
         "FR-7: Default pull request template with: linked issue, summary, acceptance criteria checklist copied from the issue, verification output."],
     nfr=["NFR-1: AGENTS.md is under 300 lines and written as imperative rules, not prose."],
     ac=["AC-1: Opening a new issue in any repository offers only the four forms.",
         "AC-2: A Task created from `task.yml` contains every section listed in FR-4.",
         "AC-3: AGENTS.md covers the work loop, the stop rule and the source-of-truth rule."],
     interfaces=["AGENTS.md", "CLAUDE.md", ".github/ISSUE_TEMPLATE/*.yml", ".github/pull_request_template.md"])

task("F-BOARD", ".github", "Foundations", "E-FOUND",
     "Configure the Barvak Roadmap project board", ["type:chore", "area:governance"],
     executor="Human", size="S", priority="High",
     context="The project is the work queue for agents and humans.",
     fr=["FR-1: Status options: Backlog, Ready, In progress, In review, Blocked, Done.",
         "FR-2: Views: Board by Status (Tasks only), Table grouped by Milestone, Roadmap by Milestone, 'Agent queue' filtered to Status=Ready and Executor=Agent.",
         "FR-3: Workflows: item closed sets Status=Done; pull request merged sets Status=Done.",
         "FR-4: The Roadmap view uses the Start date and Target date fields."],
     ac=["AC-1: The four views exist and the Agent queue shows only Ready agent tasks."])

task("F-GOVERNANCE", ".github", "Foundations", "E-FOUND",
     "Record the governance model of Barvak", ["type:rfc", "area:governance"],
     size="S", priority="Medium", blocked_by=["F-LICENSE"],
     context="Proposed on 2026-12-23, pending the written agreement of Meddyg: the main maintainer of Barvak is Meddyg, through Alejandro Benavides, creator and lead maintainer; Meddyg manages the name and the logo; Meddyg receives and manages sponsorship funds and publishes a yearly summary of their use, and sponsorship gives no right to decide the design or the priorities. Decided: the copyright holder in the license texts stays \"The Barvak Authors\"; community contributions are open and the maintainers review them; Barvak accepts sponsorship. The availability of \"Barvak\" as a trademark is checked in F-TRADEMARK. This task stays in Backlog until the human confirms that Meddyg agrees.",
     fr=["FR-1: `GOVERNANCE.md` has the text approved by the human in a comment on this issue, unchanged.",
         "FR-2: In section 1 of `docs/CONTEXT.md`, the \"Legal home\" line becomes the line approved in the same comment.",
         "FR-3: `profile/README.md` ends with the line approved in the same comment."],
     ac=["AC-1: The three texts are equal to the approved ones.",
         "AC-2: The changed files have no more markdownlint errors than on `develop`.",
         "AC-3: Every link in `GOVERNANCE.md` and `profile/README.md` opens without signing in."],
     scope_out=["Trademark search or registration (F-TRADEMARK)", "CONTRIBUTING.md (F-COMMUNITY)", "the license texts", "the Sponsor button and `.github/FUNDING.yml` (a later task)"],
     interfaces=["GOVERNANCE.md", "docs/CONTEXT.md (the \"Legal home\" line)", "profile/README.md (last line)"],
     verify="""echo "0e4f3e8fc2313bc4f092e1fc1668ce4810476f3139eb026d14dce726a38582c1  GOVERNANCE.md" | sha256sum -c   # AC-1: GOVERNANCE.md: OK
git fetch -q origin && git diff origin/develop...HEAD -- docs/CONTEXT.md profile/README.md   # AC-1: one line replaced in docs/CONTEXT.md; an empty line and one line added to profile/README.md, equal to the approved ones
for f in GOVERNANCE.md docs/CONTEXT.md profile/README.md; do echo "$f $(npx markdownlint-cli2@0.24.2 $f 2>&1 | grep -c ' error ')"; done   # AC-2: 0, not greater than on develop (130 on 2026-12-23), 0
for f in AGENTS.md brand/README.md GOVERNANCE.md; do curl -s -o /dev/null -w "$f %{http_code}\\n" "https://github.com/barvak-lang/.github/blob/<branch>/$f"; done   # AC-3: 200 three times (curl sends no session); the link of the profile to `develop` works after the merge""")

task("F-TRADEMARK", ".github", "Foundations", "E-FOUND",
     "Check the trademark availability of \"Barvak\"", ["type:chore", "area:governance"],
     executor="Human", size="XS", priority="Medium",
     context="F-GOVERNANCE asked for this check. The draft texts of F-GOVERNANCE, which wait for the written agreement of Meddyg, say only who manages the name and the logo, not who owns them.",
     fr=["FR-1: A comment on this issue records the trademark registers consulted, the countries, the classes, the date and the result for \"Barvak\".",
         "FR-2: The same comment says whether the public documents may state who owns the name and the logo."],
     ac=["AC-1: The comment has every item of FR-1 and FR-2."],
     scope_out=["Registering the trademark", "Changing any document"],
     interfaces=["This issue (comment)"])

task("F-PROFILE", ".github", "Foundations", "E-FOUND",
     "Write organization profile README", ["type:docs", "area:governance"],
     size="XS", priority="Low", blocked_by=["F-AGENTS", "F-DOCVERIFY", "N-REFS", "N-BRAND"],
     context="profile/README.md is shown on github.com/barvak-lang, because barvak-lang/.github is public. The default branch of the repository is `develop`; GitHub is expected to take the profile from it, which its documentation does not say, so the human confirms it on the organization page after the merge. The repositories spec, rfcs and barvak and the Barvak Roadmap board are private, so links to them do not work for the public (human decision of 2026-12-22: no links to them until they are public). N-BRAND adds the logo. The human lifted the freeze of this file only for this task (2026-12-22).",
     fr=["FR-1: profile/README.md has the title, the logo, the one-line pitch \"A programming language for health interoperability\" and the status (pre-beta). It says that the specification, the RFCs, the compiler and the roadmap are not public yet, and does not link to them.",
         "FR-2: The logo is `brand/logo-light.png`, or `brand/logo-dark.png` when the reader uses a dark theme, with alternative text and with absolute URLs to the default branch of barvak-lang/.github: `https://raw.githubusercontent.com/barvak-lang/.github/develop/brand/logo-light.png` and `https://raw.githubusercontent.com/barvak-lang/.github/develop/brand/logo-dark.png`. The markdownlint rules MD013 and MD033 may be disabled only around the logo."],
     ac=["AC-1: Renders correctly in the repository view, in the light and the dark theme of GitHub.",
         "AC-2: Every link opens without signing in, and the two URLs of FR-2 answer 200 without signing in.",
         "AC-3: profile/README.md contains everything FR-1 asks for and has no link to spec, rfcs, barvak or the board."],
     scope_out=["Links to the private repositories and the board", "The files of `brand/` (N-BRAND)"],
     interfaces=["profile/README.md"],
     verify="""ls -d profile/README.md >/dev/null && npx markdownlint-cli2@0.24.2 profile/README.md; echo "exit=$?"   # lint: "Linting: 1 file", "Summary: 0 issues", exit=0
gh api repos/barvak-lang/.github --jq .default_branch   # FR-2: develop, the branch of the two URLs
for f in logo-light logo-dark; do u="https://raw.githubusercontent.com/barvak-lang/.github/develop/brand/$f.png"; grep -c "$u" profile/README.md; curl -s -o /dev/null -w '%{http_code}\\n' "$u"; done   # AC-2: a count of 1 or more and then 200, for each logo (curl sends no session)
# AC-1, AC-3 and the rest of AC-2: reviewed by the person who reviews the pull request.""")

epic("E-SPECBASE", "spec", "Foundations",
     "Epic: Specification structure and MVP scope", ["type:spec"],
     goal="Have a specification skeleton and an agreed v0.1 scope that every later task can reference.",
     scope=["Specification layout and writing conventions", "Definition of the v0.1 language subset"],
     exit_criteria=["README table of contents with all chapters", "Merged MVP scope document"])

task("S-OUTLINE", "spec", "Foundations", "E-SPECBASE",
     "Create specification structure and conventions", ["type:spec"],
     size="S", priority="High", blocked_by=["F-AGENTS", "A-COPY-SPEC"],
     context="The specification is the output of issues, one Markdown file per chapter. AGENTS.md and CLAUDE.md were copied to this repository by barvak-lang/spec#39. The Ready review (https://github.com/barvak-lang/spec/issues/16#issuecomment-7783170723) led to the human decisions of 2026-12-16 recorded on this issue (https://github.com/barvak-lang/spec/issues/16#issuecomment-7783363913, https://github.com/barvak-lang/spec/issues/16#issuecomment-7783484988, and https://github.com/barvak-lang/spec/issues/16#issuecomment-7783926669 after the second review, https://github.com/barvak-lang/spec/issues/16#issuecomment-7783772090); the minor findings of the third review (https://github.com/barvak-lang/spec/issues/16#issuecomment-7784100845) were applied afterwards.",
     fr=["FR-1: README.md has the H1 `# Barvak Language Specification`, the line `Status: Draft` right after it as a paragraph of its own, a short paragraph with the purpose of the specification, a table of contents that links the 17 chapter files of FR-2 in order, and a link to CONVENTIONS.md.",
         "FR-2: The 17 chapter files are outlines: each has the H1 given here, the line `Status: Draft` right after it as a paragraph of its own, then one H2 per functional requirement of its chapter task, with a short heading in the words of that requirement, and no body text. Files: `chapters/01-lexical-structure.md` with the H1 `# Chapter 01: lexical structure and syntax`; `chapters/02-types.md` with the H1 `# Chapter 02: type system (v0.1 subset)`; `chapters/03-operators-and-control-flow.md` with the H1 `# Chapter 03: operators and control flow`; `chapters/04-functions.md` with the H1 `# Chapter 04: functions`; `chapters/05-errors-and-contracts.md` with the H1 `# Chapter 05: errors and contracts`; `chapters/06-modules.md` with the H1 `# Chapter 06: modules and imports`; `chapters/07-testing.md` with the H1 `# Chapter 07: testing`; `chapters/08-classes.md` with the H1 `# Chapter 08: classes and modifiers`; `chapters/09-concurrency.md` with the H1 `# Chapter 09: async, Task[T] and structured parallelism`; `chapters/10-standard-namespaces.md` with the H1 `# Chapter 10: built-in standard namespaces`; `chapters/11-audit-provenance-consent.md` with the H1 `# Chapter 11: audit, provenance and consent`; `chapters/12-packages.md` with the H1 `# Chapter 12: packages and supply-chain security`; `chapters/13-authorization.md` with the H1 `# Chapter 13: authorization and scopes`; `chapters/14-data-access.md` with the H1 `# Chapter 14: data access (db, SQL on FHIR)`; `chapters/15-api.md` with the H1 `# Chapter 15: api declarations`; `chapters/16-view.md` with the H1 `# Chapter 16: view, components and extension points`; `chapters/17-profiles.md` with the H1 `# Chapter 17: profiles`.",
         "FR-3: CONVENTIONS.md has the H1 `# Specification conventions` and states these rules, each with the words in quotes: code examples are \"fully typed\"; no \"single-letter\" identifiers; \"English keywords\"; normative statements use the \"BCP 14\" key words, with this sentence of RFC 8174 section 2, whose line breaks may change: `The key words \"MUST\", \"MUST NOT\", \"REQUIRED\", \"SHALL\", \"SHALL NOT\", \"SHOULD\", \"SHOULD NOT\", \"RECOMMENDED\", \"NOT RECOMMENDED\", \"MAY\", and \"OPTIONAL\" in this document are to be interpreted as described in BCP 14 [RFC2119] [RFC8174] when, and only when, they appear in all capitals, as shown here.`; Barvak code blocks use the info string `barvak`; examples are \"illustrative\" and not normative until the syntax RFCs are accepted; a chapter has one of two states, Draft and Accepted, written as `Status: Draft` or `Status: Accepted` right after its H1 as a paragraph of its own.",
         "FR-4: `.markdownlint-cli2.jsonc` (new, at the repository root) sets `\"config\": { \"MD013\": { \"line_length\": 100, \"tables\": false, \"code_blocks\": false } }` (markdownlint-cli2 reads rules only under `config`) and nothing else (decision of 2026-12-16)."],
     ac=["AC-1: The 17 chapter files exist with the H1 of FR-2, `Status: Draft` on the third line, one H2 per functional requirement of their chapter task and no body text, and README.md links them in order.",
         "AC-2: README.md has the H1 of FR-1, `Status: Draft` on its third line and a link to CONVENTIONS.md; its purpose paragraph is checked by the person who reviews the pull request (FR-1).",
         "AC-3: CONVENTIONS.md has the H1 of FR-3 and every rule of FR-3, the BCP 14 sentence word for word.",
         "AC-4: The files are in English, every normative statement in CONVENTIONS.md uses a BCP 14 key word in capitals (NFR-1), each H2 corresponds to its functional requirement and each rule of CONVENTIONS.md to FR-3; checked by the person who reviews the pull request.",
         "AC-5: markdownlint passes on README.md, CONVENTIONS.md and the 17 chapter files.",
         "AC-6: `.markdownlint-cli2.jsonc` has the MD013 rule of FR-4 and nothing else."],
     scope_out=["Chapter content beyond the outline (each chapter task)", "MVP.md (barvak-lang/spec#17)"],
     interfaces=["README.md", "CONVENTIONS.md", "chapters/*.md", ".markdownlint-cli2.jsonc (new)"],
     verify="""ls -d README.md CONVENTIONS.md chapters/*.md >/dev/null && npx markdownlint-cli2@0.24.2 README.md CONVENTIONS.md chapters/*.md; echo "exit=$?"   # AC-5: Linting: 19 files, Summary: 0 issues, exit=0
python3 - <<'PY'   # AC-1, AC-2: prints nothing
import os
expected = [("chapters/01-lexical-structure.md", "Chapter 01: lexical structure and syntax", 6), ("chapters/02-types.md", "Chapter 02: type system (v0.1 subset)", 3), ("chapters/03-operators-and-control-flow.md", "Chapter 03: operators and control flow", 2), ("chapters/04-functions.md", "Chapter 04: functions", 2), ("chapters/05-errors-and-contracts.md", "Chapter 05: errors and contracts", 2), ("chapters/06-modules.md", "Chapter 06: modules and imports", 1), ("chapters/07-testing.md", "Chapter 07: testing", 1), ("chapters/08-classes.md", "Chapter 08: classes and modifiers", 2), ("chapters/09-concurrency.md", "Chapter 09: async, Task[T] and structured parallelism", 2), ("chapters/10-standard-namespaces.md", "Chapter 10: built-in standard namespaces", 3), ("chapters/11-audit-provenance-consent.md", "Chapter 11: audit, provenance and consent", 2), ("chapters/12-packages.md", "Chapter 12: packages and supply-chain security", 2), ("chapters/13-authorization.md", "Chapter 13: authorization and scopes", 2), ("chapters/14-data-access.md", "Chapter 14: data access (db, SQL on FHIR)", 3), ("chapters/15-api.md", "Chapter 15: api declarations", 3), ("chapters/16-view.md", "Chapter 16: view, components and extension points", 3), ("chapters/17-profiles.md", "Chapter 17: profiles", 5)]
for path, title, sections in expected:
    if not os.path.exists(path):
        print("MISSING", path); continue
    lines = open(path).read().splitlines()
    if lines[:3] != ["# " + title, "", "Status: Draft"]: print("HEAD", path)
    if sum(l.startswith("## ") for l in lines) != sections: print("H2 COUNT", path, "expected", sections)
    if [l for l in lines[3:] if l.strip() and not l.startswith("#")]: print("BODY TEXT", path)
if not os.path.exists("README.md"):
    print("MISSING README.md")
else:
    readme = open("README.md").read(); rl = readme.splitlines()
    if rl[:3] != ["# Barvak Language Specification", "", "Status: Draft"]: print("README HEAD")
    positions = [max(readme.find("(" + path + ")"), readme.find("(./" + path + ")")) for path, title, sections in expected]
    if -1 in positions or positions != sorted(positions): print("README LINKS", positions)
    if "(CONVENTIONS.md)" not in readme: print("README NO CONVENTIONS LINK")
PY
python3 - <<'PY'   # AC-3: prints nothing
import os
if not os.path.exists("CONVENTIONS.md"):
    print("MISSING CONVENTIONS.md")
else:
    text = open("CONVENTIONS.md").read()
    flat = " ".join(" ".join(l[1:] if l.startswith(">") else l for l in text.splitlines()).split())
    if not text.startswith("# Specification conventions\\n"): print("CONVENTIONS HEAD")
    for t in ["fully typed", "single-letter", "English keywords", "BCP 14", "illustrative", "Status: Draft", "Status: Accepted", "The key words \\"MUST\\", \\"MUST NOT\\", \\"REQUIRED\\", \\"SHALL\\", \\"SHALL NOT\\", \\"SHOULD\\", \\"SHOULD NOT\\", \\"RECOMMENDED\\", \\"NOT RECOMMENDED\\", \\"MAY\\", and \\"OPTIONAL\\" in this document are to be interpreted as described in BCP 14 [RFC2119] [RFC8174] when, and only when, they appear in all capitals, as shown here."]:
        if t not in flat: print("MISSING", t[:40])
    if "`barvak`" not in text and not any(l.lstrip().startswith(("```barvak", "~~~barvak")) for l in text.splitlines()): print("MISSING barvak info string")
PY
python3 - <<'PY'   # AC-6: prints config ok
import json, os, re
text = "\\n".join(l for l in open(".markdownlint-cli2.jsonc").read().splitlines() if not l.strip().startswith("//")) if os.path.exists(".markdownlint-cli2.jsonc") else "{}"
print("config ok" if json.loads(re.sub(r",\\s*([}\\]])", r"\\1", text)) == {"config": {"MD013": {"line_length": 100, "tables": False, "code_blocks": False}}} else "config differs")
PY
# AC-2, AC-4: verified by the person who reviews the pull request: each H2 corresponds to the functional requirement of its chapter task, each rule of CONVENTIONS.md corresponds to FR-3, the purpose paragraph of README.md, English, BCP 14 key words in capitals, the rendered Markdown on GitHub and every link.""")

task("S-MVP", "spec", "Foundations", "E-SPECBASE",
     "Define the v0.1.0-alpha language subset", ["type:spec"],
     size="S", priority="High", blocked_by=["S-OUTLINE", "F-DOCVERIFY"],
     context="v0.1 is an executable, sequential core. Classes and concurrency come in v0.2, health namespaces in v0.3. The findings of its Ready review (https://github.com/barvak-lang/spec/issues/17#issuecomment-8001358373) and of the second one (https://github.com/barvak-lang/spec/issues/17#issuecomment-8004296443) are applied by human decision of 2026-12-23: the VS Code extension is in scope and external Rust functions are not planned yet. The syntax that barvak-lang/rfcs#48 decides is listed as pending, so this task does not wait for that RFC.",
     fr=["FR-1: MVP.md has a section `## In scope` with one table row per item, the first column `Item` and the second `Tasks`, in four groups:\n  - Language: lexical structure (indentation, comments, literals, identifiers, reserved keywords); `let` / `const` with explicit types; no single-letter identifiers (RFC 0002); the basic types that chapter 02 defines, including `date`, `instant`, `partial_date` and `partial_datetime` (RFC 0014; `float` only if barvak-lang/rfcs#48 or chapter 02 adds it); `T?`, `list[T]`, `nonempty[T]`, `map[K, V]`, `set[T]`, with their literals and indexing; `valueset` declarations of enumerated value sets and `Code[ValueSet]`, checked without a terminology source (RFC 0014, \"Coded values\"); arithmetic, comparison, logical (`and` / `or` / `not`), membership (`in`) and string operators; `if` / `elif` / `else`; `match` as a statement (exhaustive over a closed set of cases); `for … in`, `while`, `break`, `continue`, `return`; functions with typed parameters and return type, default values, named arguments, `-> none` and typed anonymous functions; `error` / `raises` / `try` / `except` / `finally` / `raise`; `require` / `ensure`; `import` between files; `test` blocks with `expect`.\n  - Pending RFC: integer division (`//`); compound assignment (`+=`, `-=`, `*=`, `/=`); `match` as an expression. Each row links barvak-lang/rfcs#48 and the group starts with this paragraph: `These items are in scope only if barvak-lang/rfcs#48 is accepted, and in the form that RFC decides. That RFC also decides the keyword that declares a function, division and remainder, arithmetic between int and float, how to check for an absent value, whether match has a wildcard case, and whether a match over a Code[ValueSet] must cover every code; this document does not fix them.`\n  - Standard library: text, math, dates, console output.\n  - Tools: `barvak check`, `barvak run`, `barvak test`; the VS Code extension.",
         "FR-2: MVP.md has a section `## Out of scope` with a table of the columns `Item` and `Target version`, and exactly these items. The versions are the milestones of the roadmap; those of v0.4.0-alpha and v0.5.0-alpha are marked provisional.\n  - v0.2.0-alpha: classes and interfaces; `async` / `await` with `Task[T]`; structured parallelism; files, JSON, CSV, command-line arguments and environment variables.\n  - v0.3.0-alpha: the standard namespaces of chapter 10; `Id[T]`, `Ref[T]` and `PHI[T]`; `Quantity[dimension]` with UCUM; coded values that need a terminology source or an installed package; FHIR R5 and R4 types and client; profiles of installed implementation guides and `conforms`; audit, provenance and consent; packages; authorization and scopes; data access (`db`, SQL on FHIR); `barvak services`.\n  - v0.4.0-alpha (provisional): `profile` declarations and their FSH export; `api`; `barvak build`.\n  - v0.5.0-alpha (provisional): `view`, clinical components and `extern component`.\n  - Not planned yet: external Rust functions declared with `extern` (RFC 0010 maps them; no Task implements their syntax); the content of the namespaces `atc`, `whodrug`, `meddra`, `dicom`, `hl7v2` and `gs1`; AQL for openEHR; FHIR R6; conversion between FHIR R4 and R5; CQL/ELM; every other reserved keyword of chapter 01 that no item above covers.",
         "FR-3: MVP.md has the H1 `# Barvak v0.1.0-alpha language subset` and no `Status:` line (it is not a chapter). README.md gets this section between \"Contents\" and \"Conventions\", and the list of chapters does not change: `## Scope of v0.1.0-alpha`, then the paragraph `The v0.1.0-alpha language subset is defined in [MVP.md](MVP.md).`"],
     ac=["AC-1: Every in-scope item maps to at least one Task in milestone v0.1.0-alpha (full issue URLs; an epic does not count).",
         "AC-2: `## Out of scope` has exactly the items of FR-2, each with its target version or \"Not planned yet\"; checked by the person who reviews the pull request.",
         "AC-3: README.md links MVP.md as FR-3 says.",
         "AC-4: `## In scope` has exactly the items of FR-1 in its four groups, and the group \"Pending RFC\" starts with the paragraph of FR-1; checked by the person who reviews the pull request."],
     interfaces=["MVP.md", "README.md (link to MVP.md)"],
     verify="""ls -d MVP.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 MVP.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
awk '/^## In scope/{on=1;next} /^## /{on=0} on' MVP.md | grep -oE 'barvak-lang/[a-z.]+/issues/[0-9]+' | sort -u | while read -r issue; do gh api "repos/$issue" --jq 'if .milestone.title == "v0.1.0-alpha" and (.labels | any(.name == "type:epic") | not) then "ok" else "WRONG" end + " " + .html_url'; done   # AC-1: only "ok" lines
awk '/^## In scope/{on=1;next} /^## /{on=0} on' MVP.md | grep -E '^\\| ' | grep -vE '^\\| (Item|---)' | grep -v '/issues/'   # AC-1: prints nothing (no row without a link)
grep -cxF 'The v0.1.0-alpha language subset is defined in [MVP.md](MVP.md).' README.md   # AC-3: prints 1
# Reviewed by the person who reviews the pull request: AC-2, AC-4, the place of the README section (AC-3), the rendered Markdown on GitHub and every link.""")

task("D-FHIRVER", ".github", "Foundations", "E-FOUND",
     "Record the FHIR version support decision", ["type:docs", "area:fhir"],
     size="XS", priority="Medium",
     context="Decision of 2026-12-11: Barvak supports FHIR R5 by default, also R4, and is ready for R6. The roadmap was changed accordingly (FHIR version support RFC, R4 types, epics for R6 and for explicit conversion); this task records it in the working context and the decisions record.",
     fr=["FR-1: docs/CONTEXT.md states the decision and the roadmap changes.",
         "FR-2: docs/decisions/ gets a section with the decision.",
         "FR-3: The roadmap scripts carry the changes already applied on GitHub."],
     ac=["AC-1: docs/CONTEXT.md and the decisions record mention R5 default, R4, R6 experimental and explicit conversion.",
         "AC-2: The scripts match the issues on GitHub (blocked-by links compared)."],
     interfaces=["docs/CONTEXT.md", "docs/decisions/2026-12-09-agent-specialization-and-rust-target.md", "scripts/barvak-roadmap-setup.py", "scripts/barvak-roadmap-schedule.py"],
     verify="Compare the blocked-by links on GitHub with the scripts; review the rendered Markdown.")

task("D-TASKKINDS", ".github", "Foundations", "E-FOUND",
     "Roadmap scripts: requirements by task kind, defined Interfaces, one file per decision", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Decision of 2026-12-11: non-functional requirements, verification and definition of done depended on the repository, so Human tasks in barvak-lang/barvak asked for pnpm and CHANGELOG, and Rust tasks had no cargo checks. Several tasks had no Interfaces. It is done now and blocks the monorepo scaffold (barvak-lang/barvak#28) and the walking skeleton (barvak-lang/barvak#64), the first Rust code.",
     fr=["FR-1: Requirements, verification and definition of done depend on the task kind: compiler and LSP code (TypeScript strict and pnpm until barvak-lang/rfcs#7 decides), Rust code generated or in the `barvak-runtime` crate (`cargo build`, `cargo test`, `cargo clippy -- -D warnings`), React frontend (TypeScript strict and pnpm), Human or documentation tasks (no build requirements, no CHANGELOG). A task that touches several kinds carries every verification.",
         "FR-2: Every task has its Interfaces defined; the setup script refuses a task without them.",
         "FR-3: AGENTS.md: a task whose Interfaces are not defined cannot move to Ready.",
         "FR-5: Human tasks need no pull request: they are done when the decision is recorded as a comment on the issue and a person closes it.",
         "FR-6: The Rust verification states that cargo runs from the root of the Rust workspace defined by barvak-lang/rfcs#9.",
         "FR-4: docs/decisions/ has one file per decision: agent specialization and Rust target, design vision review, FHIR version support; references point to the new files."],
     ac=["AC-1: The walking skeleton (barvak-lang/barvak#64) shows both the pnpm and the cargo verification.",
         "AC-2: No task body on GitHub says 'To be determined'; no Human task asks for pnpm or CHANGELOG.",
         "AC-3: The scripts match the issues on GitHub (blocked-by links compared)."],
     interfaces=["scripts/barvak-roadmap-setup.py", "AGENTS.md", "docs/decisions/*.md"],
     verify="python3 scripts/barvak-roadmap-setup.py --update ALL; compare the blocked-by links with the scripts; read the rendered bodies of #64, #59 and #84.")

task("D-SCHEDSTART", ".github", "Foundations", "E-FOUND",
     "Start Foundations on 2026-12-14 with reduced holiday capacity", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Decision of 2026-12-11: Foundations starts on Monday 2026-12-14 instead of 2027-01-04. From 2026-12-21 to 2027-01-03 the human reviewer has 1 slot a week instead of 3. The recalibration (A-RECAL) keeps its rule of six weeks of Foundations, not counting the two holiday weeks.",
     fr=["FR-1: The schedule script starts Foundations on 2026-12-14.",
         "FR-2: The schedule script gives the weeks that start on 2026-12-21 and 2026-12-28 a capacity of 1 slot; every other week keeps 3.",
         "FR-3: A-RECAL cannot start before 2027-02-08.",
         "FR-4: The schedule summary counts a week as full against that week's own capacity.",
         "FR-5: docs/CONTEXT.md shows the new milestone dates and the recalibration date."],
     ac=["AC-1: The simulation (`python3 scripts/barvak-roadmap-schedule.py`) starts Foundations on 2026-12-14 and takes at most 1 review slot in each holiday week.",
         "AC-2: After a person approves the simulated dates, `--apply` sets the same milestone due dates in the four repositories."],
     interfaces=["scripts/barvak-roadmap-schedule.py", "scripts/barvak-roadmap-setup.py (this task)", "docs/CONTEXT.md"],
     verify="python3 scripts/barvak-roadmap-schedule.py   # simulation, shown to a person before --apply")

task("D-READYREVIEW", ".github", "Foundations", "E-FOUND",
     "Add the Ready review rule to AGENTS.md §2", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Lesson learned #2 (barvak-lang/.github#29, 2026-12-11): a fresh session reviewed barvak-lang/.github#24 before it moved to Ready and found four defects (Interfaces missing files that the FRs document, FR-2 contradicting FR-4, FR-5 depending on a task that depends on #24, AC-3 not verifiable by the agent). Decision of 2026-12-11: the same task adds the rule that each agent session works in its own git worktree.",
     fr=["FR-1: The setup script fixes A-PUSHGUARD (#24): Interfaces list the new root README.md and AGENTS.md §3; FR-2 allows exactly `core.hooksPath` = `.githooks` and denies any other value or its removal; FR-5 leaves distribution to A-DISTRIB with no new dependency; AC-2 names the allowed `.githooks` case; Verification says a person verifies AC-3 in the PR review.",
         "FR-2: AGENTS.md §2: before a Task moves to Ready, a fresh session reviews it against §2 without implementing anything (complete sections, FRs consistent with each other and with Interfaces, complete and acyclic dependencies, ACs verifiable by the agent or assigned to a person in Verification), and records the review as a comment on the issue.",
         "FR-3: AGENTS.md §3: each agent session works in its own git worktree, in its own folder, never in another session's clone; §8 shows the command."],
     ac=["AC-1: The body of #24 on GitHub matches the script after `--update A-PUSHGUARD`.",
         "AC-2: AGENTS.md §2 contains the Ready review rule.",
         "AC-3: AGENTS.md §3 contains the worktree rule and §8 the worktree command."],
     interfaces=["scripts/barvak-roadmap-setup.py", "AGENTS.md"],
     verify="python3 scripts/barvak-roadmap-setup.py --update A-PUSHGUARD; read the rendered body of #24 and AGENTS.md §2, §3 and §8 on GitHub.")

task("D-PROTOFIX", ".github", "Foundations", "E-FOUND",
     "Roadmap scripts: push guard hardening task and protocol check corrections", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Decisions of 2026-12-11. The protocol check task (barvak-lang/.github#23) is the next agent task and must pass the Ready review of AGENTS.md §2 first; the hardening of the Claude Code push guard was proposed as [MINE] on barvak-lang/.github#24 and approved with option A.",
     fr=["FR-1: New task A-PUSHHARDEN, blocked by A-PUSHGUARD (#24): deny the `git push` segment of a command (split at `;`, `&&`, `||`, `|` and newlines) when it contains `$` or a backtick; detect `pr … merge` in any position after `gh`.",
         "FR-2: A-PROTOCHECK (#23) only creates the reusable workflow and its caller in barvak-lang/.github (caller by local path); events opened, edited, synchronize, reopened, ready_for_review; `Closes barvak-lang/<repo>#<number>` as in AGENTS.md §3.6, case-insensitive, Fixes and Resolves rejected; logic as a script with tests in `tests/protocol-check/`; checkout of barvak-lang/.github with `actions/checkout` pinned by SHA at the ref the workflow was called with; `timeout-minutes: 2` and the duration of one run recorded; a separate, empty drift step; AC-1 cites §3.6; AC-2 documents the plan B verified in A-DISTRIB. After the first Ready review: Python 3 standard library script reading the body from `$GITHUB_EVENT_PATH`, tested with `unittest`; the caller in barvak-lang/.github passes the PR head SHA in `protocol-ref`; exact repo-name format with tests; the review's minor findings; a separate workflow runs the check's tests only when `tests/protocol-check/` changes. After the second Ready review: owner case-insensitive; only the end of the line, a space or a punctuation mark may follow the number, with tests (`#23` vs `#234`, `Barvak-lang/.github`); the paths filter also covers `.github/workflows/protocol-check*.yml`; the script runs from `.protocol/`; the tests workflow follows NFR-1 and NFR-2; AC-7 checks that no `run:` step interpolates event text; Verification names the throwaway PR's base, `gh pr checks` and deleting the throwaway branch.",
         "FR-3: A-DISTRIB (#25) copies the caller (`@develop`, provisional), completes the drift step and verifies the call from a private repository, with plan B.",
         "FR-4: New task A-PROTOPIN, blocked by A-DISTRIB: pin the callers to a tag created by a person before v0.1."],
     ac=["AC-1: The bodies of #23 and #25 on GitHub match the script after `--update`, and the two new tasks exist with their blocked-by links.",
         "AC-2: A fresh session has reviewed #23 against AGENTS.md §2 and recorded the review as a comment on #23."],
     interfaces=["scripts/barvak-roadmap-setup.py"],
     verify="python3 scripts/barvak-roadmap-setup.py --update A-PROTOCHECK,A-DISTRIB; read the rendered bodies of #23, #25 and the two new tasks; read the Ready review comment on #23.")

task("D-REFRULE", ".github", "Foundations", "E-FOUND",
     "Allow edits to reference/ files listed in an issue's Interfaces", ["type:chore", "area:governance"],
     size="XS", priority="Medium",
     context="Decisions of 2026-12-11. AGENTS.md §6 rule 7 forbids any edit under `reference/`, so not even an issue can ask for one. The same task records two lessons learned on barvak-lang/.github#29: #3 (values a session chooses for the setup script are [MINE]) and #4 (`gh pr edit` fails; labels go through the REST API). Decisions of 2026-12-12, after the two Ready reviews: the wording of FR-1 to FR-3 equals the AGENTS.md text, the §7.3 clarification (FR-5), a Verification made of `grep` commands, and markdownlint moved to its own task (F-MDLINT).",
     fr=["FR-1: AGENTS.md §6 rule 7 says that files under `reference/` are never edited, \"unless the issue you are working on lists the file by name in its Interfaces. A folder or a glob does not count. Even then, the file is not translated and keeps its original language.\"",
         "FR-2: AGENTS.md §3.4 says: \"This includes the values you choose when you create issues with the setup script, project fields included: propose them before you run the script, because it applies them on GitHub when it creates the issue.\"",
         "FR-3: AGENTS.md §8 has the comment \"Labels on a pull request or an issue. `gh pr edit` and `gh issue view` fail: they query the retired classic Projects API. Read and edit issues and pull requests with `gh api`.\" followed by the commands `gh api -X POST repos/barvak-lang/<repo>/issues/<number>/labels -f \"labels[]=needs:review\"` and `gh api repos/barvak-lang/<repo>/issues/<number> --jq .body`.",
         "FR-4: The setup script records this task (D-REFRULE) and the new task F-MDLINT.",
         "FR-5: AGENTS.md §7.3 adds: \"Setting fields when the setup script creates an issue is not a change of fields; those values follow §3.4.\""],
     ac=["AC-1: AGENTS.md §6 rule 7 states FR-1.",
         "AC-2: AGENTS.md §3.4 states FR-2.",
         "AC-3: AGENTS.md §8 states FR-3.",
         "AC-4: The setup script has the D-REFRULE and F-MDLINT entries (FR-4).",
         "AC-5: AGENTS.md §7.3 states FR-5."],
     scope_out=["markdownlint configuration and fixes (F-MDLINT)"],
     interfaces=["AGENTS.md (§3.4, §6 rule 7, §7.3, §8)", "scripts/barvak-roadmap-setup.py (records D-REFRULE and F-MDLINT)"],
     verify="""# each phrase must sit on one line of AGENTS.md
grep -cF -e 'unless the issue you are working on lists the file by name in its Interfaces.' -e 'A folder or a glob does not count.' -e 'Even then, the file is not translated and keeps its original language.' AGENTS.md   # AC-1: prints 3
grep -cF -e 'This includes the values you choose when you create issues with the setup script,' -e 'project fields included: propose them before you run the script' AGENTS.md   # AC-2: prints 2
grep -cF -e '`gh pr edit` and `gh issue view` fail: they query' -e 'the retired classic Projects API. Read and edit issues and pull requests with `gh api`.' -e 'gh api -X POST repos/barvak-lang/<repo>/issues/<number>/labels -f "labels[]=needs:review"' -e 'gh api repos/barvak-lang/<repo>/issues/<number> --jq .body' AGENTS.md   # AC-3: prints 4
grep -c -e '^task("D-REFRULE"' -e '^task("F-MDLINT"' scripts/barvak-roadmap-setup.py   # AC-4: prints 2 (entries at the start of a line)
grep -cF -e 'Setting fields when the setup script creates an issue is not a change of fields;' -e 'those values follow §3.4.' AGENTS.md   # AC-5: prints 2""")

task("D-MDLINTFIX", ".github", "Foundations", "E-FOUND",
     "Roadmap scripts: correct the markdownlint task and add the Verification-run rule", ["type:chore", "area:governance"],
     size="XS", priority="Medium",
     context="Decisions of 2026-12-12. The first Ready review of barvak-lang/.github#57 (F-MDLINT) found five blocking problems, among them a Verification command that lints nothing (https://github.com/barvak-lang/.github/issues/57#issuecomment-7656442535). Lesson learned #6 on barvak-lang/.github#29: the session that writes a task runs each Verification command once before it creates the issue.",
     fr=["FR-1: The F-MDLINT entry of the setup script states the configuration (`.markdownlint-cli2.jsonc`, MD013 at 120 without code blocks or tables, MD060 off, `**/reference/**` and `CLAUDE.md` ignored), the `markdownlint-disable-file` comment for MD041 and MD033 in the pull request template only, the files where the remaining errors are fixed, the version pinned in the command without `package.json`, the blocked-by link to barvak-lang/.github#51, the label `area:governance` instead of `area:ci`, and a Verification that runs `npx markdownlint-cli2@0.24.2 \"**/*.md\"`.",
         "FR-2: AGENTS.md §2 says, just before the Ready review paragraph: \"The session that writes a Task runs each Verification command once before it creates the issue, and confirms that the command does what it says.\"",
         "FR-3: The setup script records this task (D-MDLINTFIX)."],
     ac=["AC-1: The body of barvak-lang/.github#57 on GitHub matches the F-MDLINT entry after `--update F-MDLINT`, it is blocked by barvak-lang/.github#51, and its labels are `type:chore` and `area:governance`.",
         "AC-2: AGENTS.md §2 states FR-2.",
         "AC-3: The setup script has the D-MDLINTFIX entry (FR-3).",
         "AC-4: A fresh session has reviewed barvak-lang/.github#57 against AGENTS.md §2 and recorded the review as a comment on it."],
     scope_out=["Implementing F-MDLINT (the configuration and the file fixes)"],
     interfaces=["scripts/barvak-roadmap-setup.py (F-MDLINT and D-MDLINTFIX entries)", "AGENTS.md (§2)"],
     verify="""grep -cF -e 'The session that writes a Task runs each Verification command once before it creates the issue,' -e 'and confirms that the command does what it says.' AGENTS.md   # AC-2: prints 2
grep -c -e '^task("D-MDLINTFIX"' scripts/barvak-roadmap-setup.py   # AC-3: prints 1
gh api repos/barvak-lang/.github/issues/57 --jq '[.labels[].name] | sort | join(",")'   # AC-1: area:governance,type:chore
gh api repos/barvak-lang/.github/issues/57/dependencies/blocked_by --jq '.[].number'   # AC-1: 51""")

task("F-MDLINT", ".github", "Foundations", "E-FOUND",
     "Add a markdownlint configuration to .github and fix the existing errors", ["type:chore", "area:governance"],
     size="XS", priority="Low", blocked_by=["D-SCHEDSTART"],
     context="Decisions of 2026-12-12, after the first Ready review of this task. barvak-lang/.github has no markdownlint configuration: `npx markdownlint-cli2@0.24.2 \"**/*.md\"` with the default rules reports 260 issues in 8 files on `develop` at 8f182a3 (2026-12-12), most of them MD013 (line length, 202) and MD060 (table column style, 34). With the configuration of FR-1, 26 remain in 7 linted files: 1 MD041 and 2 MD033 (FR-2), 3 MD013 (FR-4), and 20 MD032, MD022 and MD012 (FR-3). Applying FR-1 to FR-4 on a copy of that commit gave `Summary: 0 issues in 0 files` with exit code 0, and the words of `docs/CONTEXT.md` did not change. `CLAUDE.md` is excluded instead of edited because A-DISTRIB copies it to every repository as a single line (decision of 2026-12-12, after the second Ready review). AGENTS.md §6 rule 7 excludes `reference/` from the format check. barvak-lang/.github#51 changed `docs/CONTEXT.md` and is listed as a dependency.",
     fr=["FR-1: `.markdownlint-cli2.jsonc` at the repository root sets MD013 to `line_length: 120` with `code_blocks: false` and `tables: false`, disables MD060, and has `**/reference/**` and `CLAUDE.md` in `ignores`. No other rule is changed in the configuration.",
         "FR-2: MD041 and MD033 are disabled only in `.github/pull_request_template.md`, with the new first line `<!-- markdownlint-disable-file MD041 MD033 -->` (markdownlint-cli2 has no per-file setting in the configuration). This comment will open the raw body of every new pull request; it is hidden when the body is rendered. `CLAUDE.md` is not edited.",
         "FR-3: The MD032, MD022 and MD012 errors are fixed in the files (blank lines around lists and headings, no repeated blank lines), without changing their wording.",
         "FR-4: Lines longer than 120 characters outside code blocks and tables are wrapped, without changing their wording: three on `develop` at 8f182a3, one in `.github/pull_request_template.md` and two in `docs/CONTEXT.md`.",
         "FR-5: The dated records in `docs/decisions/` may be reflowed (FR-3, FR-4) but their content does not change."],
     nfr=["NFR-1: The markdownlint-cli2 version is pinned in the command (`markdownlint-cli2@0.24.2`); no `package.json` is added."],
     ac=["AC-1: `npx markdownlint-cli2@0.24.2 \"**/*.md\"` at the repository root exits with code 0 and prints `Summary: 0 issues in 0 files`, after merging the current `develop` into the branch.",
         "AC-2: A temporary `reference/x.md` with a known error is not linted: the command still prints `Summary: 0 issues in 0 files` and the file count does not change. The temporary file is not committed.",
         "AC-3: `.markdownlint-cli2.jsonc` matches FR-1, only `.github/pull_request_template.md` has a `markdownlint-disable-file` comment, as in FR-2, and `CLAUDE.md` is unchanged.",
         "AC-4: If the pull request changes a synced file (the block of AGENTS.md or `.claude/hooks/block-protected-push.sh`), it also creates the sync tasks for spec, rfcs and barvak, blocked by this task (decision of 2026-12-14, lesson learned #10)."],
     scope_out=["Running markdownlint in CI", "Files under `reference/`", "Other repositories", "Non-Markdown files such as `.github/ISSUE_TEMPLATE/*.yml`"],
     interfaces=[".markdownlint-cli2.jsonc (new, repository root)", "AGENTS.md (only if the lint after merging develop flags it)", "README.md (only if the lint after merging develop flags it)", "docs/CONTEXT.md", ".github/pull_request_template.md", "docs/decisions/2026-12-09-agent-specialization-and-rust-target.md (only if the lint after merging develop flags it)", "docs/decisions/2026-12-11-design-vision-review.md (only if the lint after merging develop flags it)", "docs/decisions/2026-12-11-fhir-version-support.md (only if the lint after merging develop flags it)", "scripts/barvak-roadmap-setup.py (only for the sync tasks of AC-4)"],
     verify="""git fetch origin && git merge origin/develop
npx markdownlint-cli2@0.24.2 "**/*.md"; echo "exit=$?"   # AC-1: Summary: 0 issues in 0 files, exit=0
mkdir -p reference && printf 'x\\n\\n\\n# bad\\n' > reference/x.md
npx markdownlint-cli2@0.24.2 "**/*.md"; echo "exit=$?"   # AC-2: same file count, Summary: 0 issues in 0 files, exit=0
rm -r reference
cat .markdownlint-cli2.jsonc; grep -rl 'markdownlint-disable-file' --include='*.md' .; git diff --quiet origin/develop -- CLAUDE.md && echo "CLAUDE.md unchanged"   # AC-3: only .github/pull_request_template.md, and CLAUDE.md unchanged
git fetch origin && git diff --name-only origin/develop...HEAD | grep -qx -e AGENTS.md -e .claude/hooks/block-protected-push.sh && gh api repos/barvak-lang/.github/issues/57/dependencies/blocking --jq '.[] | "\\(.repository_url | split("/") | last)#\\(.number) \\(.title)"'   # AC-4: if a synced file changed, prints the sync tasks of spec, rfcs and barvak; otherwise nothing""")

task("D-DISTSPLIT", ".github", "Foundations", "E-FOUND",
     "Roadmap scripts: split the distribution task by repository", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Decisions of 2026-12-12, after the first Ready review of barvak-lang/.github#25 (Not ready, https://github.com/barvak-lang/.github/issues/25#issuecomment-7658066784): one issue across four repositories cannot be closed by one pull request, and most of its ACs could only be checked after a person merged. Further decisions of 2026-12-12 after the second round of reviews (#25, spec#39, rfcs#19, barvak#93): no plan B, copies in `NO_CODE_TASKS`, extra files accepted, executable bit compared, drift steps with `if: always()`, #27 blocked by the three copies, a heading for the repository section.",
     fr=["FR-1: A-DISTRIB (#25) keeps, in barvak-lang/.github, the drift check script with its tests, the drift steps of the protocol check (skipped in barvak-lang/.github), the removal of the committed `.pyc` files and `__pycache__/` in `.gitignore`. There is no plan B and no exception for the protocol workflows in the drift check.",
         "FR-2: New tasks A-COPY-SPEC, A-COPY-RFCS and A-COPY-ISTHMOS, one in each repository (Foundations, epic E-AGENTSPEC, the labels of A-DISTRIB, size S, priority High, Executor Agent), each blocked by A-DISTRIB; A-COPY-SPEC verifies the call from a private repository and applies the stop rule if it fails; A-COPY-RFCS and A-COPY-ISTHMOS are also blocked by A-COPY-SPEC.",
         "FR-3: S-OUTLINE, R-PROCESS and C-SCAFFOLD are blocked by the copy task of their repository instead of A-DISTRIB, and their Context names it; A-PROTOPIN and A-ROLE-ORCH are blocked by the three copy tasks; A-ROLE-ORCH stays blocked by A-DISTRIB too.",
         "FR-4: The three copy tasks change no code and write no chapter or RFC, so they use the documentation profile of barvak-lang/.github (`NO_CODE_TASKS`).",
         "FR-5: The setup script records this task (D-DISTSPLIT)."],
     ac=["AC-1: The bodies of #25, the three copy tasks, A-PROTOPIN, S-OUTLINE, R-PROCESS and C-SCAFFOLD on GitHub match the script after `--update`.",
         "AC-2: The blocked-by links match FR-2 and FR-3.",
         "AC-3: A fresh session has reviewed #25 and the three copy tasks against AGENTS.md §2 and recorded each review as a comment on the issue."],
     scope_out=["Implementing the drift check or the copies"],
     interfaces=["scripts/barvak-roadmap-setup.py"],
     verify="""for i in .github/27 .github/49 spec/16 rfcs/5 barvak/28 spec/39 rfcs/19 barvak/93; do echo "$i <- $(gh api repos/barvak-lang/${i%/*}/issues/${i#*/}/dependencies/blocked_by --jq '[.[] | "\\(.repository_url | split("/") | last)#\\(.number)"] | sort | join(" ")')"; done   # AC-2
gh api repos/barvak-lang/.github/issues/25/dependencies/blocking --jq '[.[] | "\\(.repository_url | split("/") | last)#\\(.number)"] | sort | join(" ")'   # AC-2: .github#27 and the three copy tasks
grep -c -e '^task("D-DISTSPLIT"' scripts/barvak-roadmap-setup.py   # FR-5: prints 1""")
task("F-WTNOTRACK", ".github", "Foundations", "E-FOUND",
     "AGENTS.md: worktrees without upstream tracking, and the stop rule only for claimed tasks", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Lesson learned #7 (https://github.com/barvak-lang/.github/issues/29#issuecomment-7675845214): the worktree command of AGENTS.md §8 creates the feature branch tracking `origin/develop`, so a `git push` without arguments could target `develop`. With `--no-track` the branch has no upstream until its first push. Lesson learned #8 (https://github.com/barvak-lang/.github/issues/29#issuecomment-7675940554): two agents reacted differently to a task that did not meet §3.1; one only reported it, the other applied the stop rule and moved it to Blocked. Decision of 2026-12-14: the report goes to the person running the session, not to the issue. Both changes go in one task so they reach the copies of AGENTS.md in spec, rfcs and barvak at once. Decisions of 2026-12-13.",
     fr=["FR-1: The worktree command in AGENTS.md §8 becomes `git worktree add --no-track ../<repo>-issue-<number> -b feature/issue-<number>-<slug> origin/develop`.",
         "FR-2: AGENTS.md §5 gets this text after the numbered steps, before the typical triggers: `The stop rule applies to a task already claimed (§3.2). If a task does not meet the conditions of §3.1, the agent reports it to the person running the session, without commenting on the issue and without changing its status or its labels.`",
         "FR-3: Nothing else in AGENTS.md changes."],
     ac=["AC-1: AGENTS.md has exactly one `git worktree add` command, and it is the command of FR-1.",
         "AC-2: In a clone of barvak-lang/.github, the command of FR-1 creates a branch with no upstream.",
         "AC-3: AGENTS.md §5 has the text of FR-2 between the numbered steps and the typical triggers, and the diff of AGENTS.md against `develop` has only the changes of FR-1 and FR-2."],
     scope_out=["The copies of AGENTS.md in spec, rfcs and barvak", "Other changes to AGENTS.md", "Other repositories"],
     interfaces=["AGENTS.md (§5, the text of FR-2; §8, the worktree command)"],
     verify="""grep -cF 'git worktree add --no-track ../<repo>-issue-<number> -b feature/issue-<number>-<slug> origin/develop' AGENTS.md   # AC-1: prints 1
grep -c 'git worktree add ' AGENTS.md   # AC-1: prints 1
git worktree add --no-track ../notrack-test -b notrack-test origin/develop && git -C ../notrack-test rev-parse --abbrev-ref '@{u}'; git worktree remove ../notrack-test && git branch -D notrack-test   # AC-2: rev-parse fails with "no upstream configured" (in the local language)
tr '\\n' ' ' < AGENTS.md | tr -s ' ' | grep -cF 'The stop rule applies to a task already claimed (§3.2). If a task does not meet the conditions of §3.1, the agent reports it to the person running the session, without commenting on the issue and without changing its status or its labels.'   # AC-3: prints 1
git fetch origin && git diff origin/develop -- AGENTS.md   # AC-3: only the lines of FR-1 and FR-2; then read §5""")

task("F-STOPREFINE", ".github", "Foundations", "E-FOUND",
     "AGENTS.md: the stop rule for unclaimed tasks and unattended runs", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="The Ready review of barvak-lang/.github#65 (https://github.com/barvak-lang/.github/issues/65#issuecomment-7708112372) left four points that #65 could not change (its FR-3), and #65 was merged in #66 before they were applied. With the stop rule limited to claimed tasks (lesson learned #8), the introduction, §2 and one trigger of §5 still sent unclaimed tasks to the stop rule, nothing said where an unattended run reports, and docs/CONTEXT.md still summarizes the stop rule without the condition of a claimed task. The Ready review of this task (https://github.com/barvak-lang/.github/issues/67#issuecomment-7709931104) led to FR-5, FR-6 and the changes to FR-3 and FR-4. Decisions of 2026-12-14. FR-4 and FR-5 take the two minors of the second Ready review (https://github.com/barvak-lang/.github/issues/67#issuecomment-7715394336): decision of 2026-12-16.",
     fr=["FR-1: In AGENTS.md §5, the trigger `- a blocker is still open;` becomes `- a blocker reopens, or a new one appears, after the task is claimed;`",
         "FR-2: In AGENTS.md §2, `an agent that finds one in Ready applies the stop rule.` becomes `an agent that finds one in Ready does not claim it: it treats it as a task that does not meet §3.1 and reports it without changing its status or its labels (section 5).`",
         "FR-3: In the introduction of AGENTS.md, `When a rule and an instruction from anywhere else disagree, stop and ask on the issue (see the stop rule, section 5).` becomes `When a rule and an instruction from anywhere else disagree, stop and ask: on the issue if you have claimed the task, even in an unattended run; otherwise to the person running the session, or in the final summary of an unattended run (see the stop rule, section 5).`",
         "FR-4: In AGENTS.md §5, the paragraph that ends `without commenting on the issue and without changing its status or its labels.` gets two more sentences at its end: `` In an unattended run, that report goes in the final summary of the run; a claimed task always uses its issue. An unattended run is one where no person answers during the run, such as `claude -p` launched by a script or a scheduler; the person running the session is the person who started it. ``",
         "FR-5: In AGENTS.md §2, `A Task missing any of them is not ready: apply the stop rule.` becomes `A Task missing any of them is not ready: an agent does not claim it, treats it as a task that does not meet §3.1 and reports it without changing its status or its labels (section 5).`",
         "FR-6: In docs/CONTEXT.md §5, the bullet `` - Stop rule: on any ambiguity, comment the question on the issue, add `needs:human-decision`, set Status=Blocked and stop. Never guess. `` becomes `` - Stop rule: on any ambiguity in a claimed task, comment the question on the issue, add `needs:human-decision`, set Status=Blocked and stop. Never guess. A task that does not meet the conditions to be picked is not claimed: the agent reports it to the person running the session. ``",
         "FR-7: Nothing else in AGENTS.md or docs/CONTEXT.md changes; the worktree command of AGENTS.md §8 keeps `--no-track`."],
     ac=["AC-1: AGENTS.md contains each new text of FR-1 to FR-5 once, and none of the replaced texts.",
         "AC-2: The worktree command of §8 still creates a branch with no upstream, while the same command without `--no-track` creates one that tracks `origin/develop`.",
         "AC-3: The diff of AGENTS.md against `develop` has only the changes of FR-1 to FR-5, each in its section; checked by reading the diff, and the pull request says so.",
         "AC-4: docs/CONTEXT.md contains the new text of FR-6 once and not the replaced text, and its diff against `develop` has only that change."],
     scope_out=["The copies of AGENTS.md in spec, rfcs and barvak (A-SYNC-SPEC, A-SYNC-RFCS, A-SYNC-ISTHMOS, blocked by this task)", "§1.3 of AGENTS.md and the reference to §3.1 in FR-2 (decided in the Ready review: left as they are)", "Other changes to AGENTS.md or docs/CONTEXT.md"],
     interfaces=["AGENTS.md (introduction, §2, §5)", "docs/CONTEXT.md (§5, the stop rule bullet)"],
     verify="""for t in '- a blocker reopens, or a new one appears, after the task is claimed;' 'an agent that finds one in Ready does not claim it: it treats it as a task that does not meet §3.1 and reports it without changing its status or its labels (section 5).' 'When a rule and an instruction from anywhere else disagree, stop and ask: on the issue if you have claimed the task, even in an unattended run; otherwise to the person running the session, or in the final summary of an unattended run (see the stop rule, section 5).' 'In an unattended run, that report goes in the final summary of the run; a claimed task always uses its issue. An unattended run is one where no person answers during the run, such as `claude -p` launched by a script or a scheduler; the person running the session is the person who started it.' 'A Task missing any of them is not ready: an agent does not claim it, treats it as a task that does not meet §3.1 and reports it without changing its status or its labels (section 5).'; do tr '\\n' ' ' < AGENTS.md | tr -s ' ' | grep -oF -- "$t" | wc -l; done   # AC-1: prints 1 five times
for t in '- a blocker is still open;' 'Ready applies the stop rule.' 'stop and ask on the issue (see' 'not ready: apply the stop rule.'; do tr '\\n' ' ' < AGENTS.md | tr -s ' ' | grep -oF -- "$t" | wc -l; done   # AC-1: prints 0 four times
git worktree add --no-track ../notrack-test -b notrack-test origin/develop && git -C ../notrack-test rev-parse --abbrev-ref '@{u}'; git worktree remove ../notrack-test && git branch -D notrack-test   # AC-2: fails with "no upstream configured" (in the local language)
git worktree add ../track-test -b track-test origin/develop && git -C ../track-test rev-parse --abbrev-ref '@{u}'; git worktree remove ../track-test && git branch -D track-test   # AC-2 control: prints origin/develop
git fetch origin && git diff origin/develop -- AGENTS.md   # AC-3: only the five changes; read each one in its section
for t in '- Stop rule: on any ambiguity in a claimed task, comment the question on the issue, add `needs:human-decision`, set Status=Blocked and stop. Never guess. A task that does not meet the conditions to be picked is not claimed: the agent reports it to the person running the session.' '- Stop rule: on any ambiguity, comment'; do tr '\\n' ' ' < docs/CONTEXT.md | tr -s ' ' | grep -oF -- "$t" | wc -l; done   # AC-4: prints 1, then 0
git diff origin/develop -- docs/CONTEXT.md   # AC-4: only the stop rule bullet""")

task("F-REREVIEW", ".github", "Foundations", "E-FOUND",
     "AGENTS.md: when an edit after the Ready review requires a new review", ["type:chore", "area:governance"],
     size="XS", priority="Medium",
     context="The agents of the sync tasks barvak-lang/rfcs#22, barvak-lang/spec#42 and barvak-lang/barvak#96 found that their issue bodies had been edited after their Ready reviews, and AGENTS.md §2 does not say whether such an edit requires a new review. A human decided it for those three issues (https://github.com/barvak-lang/rfcs/issues/22#issuecomment-7781916165); this task writes the rule into §2. Decisions of 2026-12-16. This task changes the synced block of AGENTS.md, so it goes together with the next change to AGENTS.md, to avoid syncing spec, rfcs and barvak again only for this. Human decision of 2026-12-16: it goes together with barvak-lang/.github#26; the sync tasks A-SYNC2-SPEC, A-SYNC2-RFCS and A-SYNC2-ISTHMOS already exist and wait for both. Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/.github/issues/69#issuecomment-7787966448): M1 option (A), the rule names the parts whose change of meaning needs a new review and the exemption wins; m1 of its second Ready review (https://github.com/barvak-lang/.github/issues/69#issuecomment-7788169398), option (A): any other edit, including a change to Context, does not need one; M2 and M3 applied; merge order #79 first, then this task (merging `develop` before its final verification), then the three sync tasks together; barvak-lang/.github#48 stays out of this sync.",
     fr=["FR-1: In AGENTS.md §2, after `The review is recorded as a comment on the issue.`, add, as new lines right after that sentence, in the same paragraph, wrapped at 100 columns like the rest of the file (that line does not change): `An edit after the Ready review that changes the meaning of an FR, an NFR, an AC, Scope, Interfaces, Dependencies or what a Verification command proves requires a new review, unless it only applies what the review asked for. Any other edit, such as one that only fixes wording, applies what the review asked for, changes Context, or adjusts a Verification command without changing what it proves, does not; note it on the issue.`",
         "FR-2: This task creates no tasks: the sync tasks for spec, rfcs and barvak (A-SYNC2-SPEC, A-SYNC2-RFCS, A-SYNC2-ISTHMOS) already exist, blocked by this task and by barvak-lang/.github#26 (lesson learned #10).",
         "FR-3: Nothing else in AGENTS.md changes."],
     ac=["AC-1: §2 of AGENTS.md contains the text of FR-1 once.",
         "AC-2: The diff of AGENTS.md against `develop` has only the text of FR-1, in §2; checked by reading the diff, and the pull request says so.",
         "AC-3: The pull request changes only AGENTS.md.",
         "AC-4: This task blocks the sync tasks for spec, rfcs and barvak (A-SYNC2-*)."],
     scope_out=["Implementing the sync tasks (each one is its own task in its repository)", "Other changes to AGENTS.md"],
     interfaces=["AGENTS.md (§2)"],
     verify="""t='An edit after the Ready review that changes the meaning of an FR, an NFR, an AC, Scope, Interfaces, Dependencies or what a Verification command proves requires a new review, unless it only applies what the review asked for. Any other edit, such as one that only fixes wording, applies what the review asked for, changes Context, or adjusts a Verification command without changing what it proves, does not; note it on the issue.'
sed -n '/^## 2\\./,/^## 3\\./p' AGENTS.md | tr '\\n' ' ' | tr -s ' ' | grep -oF -- "$t" | wc -l   # AC-1: prints 1
git fetch origin && git diff origin/develop...HEAD -- AGENTS.md   # AC-2, after committing: only the text of FR-1, in §2
git diff --name-only origin/develop...HEAD   # AC-3, after committing: prints only AGENTS.md
gh api repos/barvak-lang/.github/issues/69/dependencies/blocking --jq '.[] | "\\(.repository_url | split("/") | last)#\\(.number) \\(.title)"'   # AC-4: prints the three sync tasks of spec, rfcs and barvak""")

task("F-DOCVERIFY", ".github", "Foundations", "E-FOUND",
     "Setup script: a default Verification for documentation tasks that can pass", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1216", "F-REGISTRY1216B"],
     context="The Ready reviews of barvak-lang/rfcs#5 (https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783163102) and barvak-lang/spec#16 (https://github.com/barvak-lang/spec/issues/16#issuecomment-7783170723) found that the default Verification of documentation tasks cannot pass: `npx markdownlint-cli2 \"**/*.md\"` reports 67 errors on develop, all in synced files outside any task's Interfaces (AGENTS.md, CLAUDE.md, the pull request template), and \"Review the rendered Markdown on GitHub\" names no person (AGENTS.md §2). The same default is used by every documentation task of spec and rfcs. Decisions of 2026-12-16. The Ready review of this task (https://github.com/barvak-lang/.github/issues/70#issuecomment-7784715115) led to the `NNNN` rule of FR-1, \"as the last line\" in FR-2, the key list and the read-only check of FR-4, AC-2 written out, AC-5, the guard in the AC-3 command and the two registry tasks in Dependencies (human decisions of 2026-12-16); the Interfaces entry of R-BACKFILL (barvak-lang/rfcs#6) was split into one path per RFC by the second of those tasks, so its lint line can pass. Until both registry tasks are merged, running `--update` from `develop` would write old text back (lesson learned #11).",
     fr=["FR-1: In `DOCS` of scripts/barvak-roadmap-setup.py (the documentation profiles of .github, spec and rfcs), the default Verification lints only the Markdown files of the task: `npx markdownlint-cli2@0.24.2` followed by the Markdown paths of its Interfaces (the text of each entry before ` (`, kept when it ends in `.md`), then `; echo \"exit=$?\"`, with the comment `# lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0`. In a path, `NNNN` becomes `[0-9][0-9][0-9][0-9]`, because the RFC process gives the file its number (barvak-lang/rfcs#5). A task with no Markdown path in its Interfaces gets no lint line. `\"**/*.md\"` no longer appears in any default.",
         "FR-2: In the three profiles, the manual check is the line `# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub and every link.`, as the last line of the Verification.",
         "FR-3: Tasks that have their own Verification do not change.",
         "FR-4: The open issues that use the default Verification are updated on GitHub with `--update` and these keys: F-COMMUNITY, F-PROFILE, S-MVP, R-BACKFILL, R-COMPLANG, R-RUSTV01, R-DIAG, R-VIEWAPI, R-HEALTHPRIM, S-LEX, S-TYPES, S-FLOW, S-FUNC, S-ERR, S-MOD, S-TEST, S-CLASS, S-ASYNC, R-RUSTV02, R-STDIO, R-FHIRVER, S-NS, S-AUDIT, S-PKG, S-AUTH, S-DATA, S-PROFILE, S-API, R-RUSTAPI, R-REACT, S-VIEW. Before running it, the agent checks read-only that title, milestone, Executor, Size and Priority on GitHub match the script for those keys, and applies the stop rule (AGENTS.md §5) if any differs, because `--update` also writes them.",
         "FR-5: Before markdownlint, the same line checks that every path of FR-1 exists: `ls -d <paths> >/dev/null && ` in front of `npx markdownlint-cli2@0.24.2 <paths>`, so a missing file makes the line fail (decision of 2026-12-16: markdownlint alone reports `Linting: 0 files` and exit 0 when a file is missing)."],
     ac=["AC-1: No Agent documentation task that uses the default Verification renders `**/*.md`, an unpinned `markdownlint-cli2`, or a Verification without the reviewer line of FR-2.",
         "AC-2: The Verification of S-LEX (barvak-lang/spec, chapter 01) renders exactly these two lines: `ls -d chapters/01-lexical-structure.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/01-lexical-structure.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0` and `# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub and every link.`",
         "AC-3: The body of every open issue that uses the default Verification is equal on GitHub to what the script renders.",
         "AC-4: Run in a folder where its files do not exist, the lint line of S-LEX fails: `ls` reports the missing files and the line prints an exit code other than 0.",
         "AC-5: The lint line of R-RUSTV01 (barvak-lang/rfcs#9) is `ls -d text/[0-9][0-9][0-9][0-9]-rust-target-v0-1.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-rust-target-v0-1.md README.md; echo \"exit=$?\"` followed by the comment of FR-1."],
     scope_out=["The Verification of tasks that have their own (for example barvak-lang/rfcs#5 and barvak-lang/spec#16, which get their own in this change of their records)", "A markdownlint configuration for spec and rfcs"],
     interfaces=["scripts/barvak-roadmap-setup.py (`DOCS`, `profile()`)", "GitHub issue bodies of the tasks of FR-4 (through `--update`)"],
     verify="""python3 - <<'PY'   # AC-1: prints []
src = open("scripts/barvak-roadmap-setup.py").read().replace('if __name__ == "__main__":', 'if False:'); g = {"__name__": "x"}; exec(src, g)
docs = [i for i in g["ITEMS"] if i["kind"] == "task" and i["executor"] == "Agent" and not i["stack"] and not i["verify"]]
print([i["key"] for i in docs if "**/*.md" in g["profile"](i)[2] or "markdownlint-cli2 " in g["profile"](i)[2] or "# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub and every link." not in g["profile"](i)[2]])
PY
python3 - <<'PY'   # AC-2: prints the line of FR-5 and FR-1 for chapters/01-lexical-structure.md README.md, then the reviewer line
src = open("scripts/barvak-roadmap-setup.py").read().replace('if __name__ == "__main__":', 'if False:'); g = {"__name__": "x"}; exec(src, g)
print(g["profile"]([i for i in g["ITEMS"] if i["key"] == "S-LEX"][0])[2])
PY
python3 - <<'PY'   # AC-3: prints [] (needs gh; reads every repository)
import json, subprocess
src = open("scripts/barvak-roadmap-setup.py").read().replace('if __name__ == "__main__":', 'if False:'); g = {"__name__": "x"}; exec(src, g)
index = {i["key"]: i for i in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
docs = [i for i in g["ITEMS"] if i["kind"] == "task" and i["executor"] == "Agent" and not i["stack"] and not i["verify"] and "number" in i]
live = {i["key"]: json.loads(subprocess.run(["gh", "api", f"repos/barvak-lang/{i['repo']}/issues/{i['number']}"], capture_output=True, text=True).stdout) for i in docs}
print([k for k, v in live.items() if v["state"] == "open" and v["body"].strip() != g["render"](index[k], index).strip()])
PY
line=$(python3 - <<'PY'
src = open("scripts/barvak-roadmap-setup.py").read().replace('if __name__ == "__main__":', 'if False:'); g = {"__name__": "x"}; exec(src, g)
print(g["profile"]([i for i in g["ITEMS"] if i["key"] == "S-LEX"][0])[2].splitlines()[0])
PY
); d=$(mktemp -d); (cd "$d" && bash -c "$line"); rm -rf "$d"   # AC-4: ls reports the two missing files and the line prints exit=2 (before the change it prints `command not found` and no exit= line)
python3 - <<'PY'   # AC-5: prints the line of AC-5 with the comment of FR-1
src = open("scripts/barvak-roadmap-setup.py").read().replace('if __name__ == "__main__":', 'if False:'); g = {"__name__": "x"}; exec(src, g)
print(g["profile"]([i for i in g["ITEMS"] if i["key"] == "R-RUSTV01"][0])[2].splitlines()[0])
PY""")

task("F-SETUPSCOPE", ".github", "Foundations", "E-FOUND",
     "Setup script: in creation mode, touch only the issues that are missing", ["type:chore", "area:governance"],
     size="S", priority="Medium",
     context="Creating barvak-lang/.github#69 with the setup script took more than ten minutes and wrote to issues that already existed: creation mode looks up the id of every issue, sets the issue type of every issue (`set_issue_types`) and recreates every label with `--force`, so an issue type or a label changed by hand goes back to the value in the script. Sub-issue links, dependencies and project fields are already written only for new issues. Until this task is merged, new issues are created by hand with `gh api` and then `--update`. Decisions of 2026-12-16.",
     fr=["FR-1: In creation mode (without `--update`), the script looks up ids, sets the issue type, links the parent and the blockers, and adds to the project only the issues it creates; from an existing issue it reads only what a new issue needs (its number and, when it is the parent or a blocker of a new issue, its id).",
         "FR-2: A label is created only when it is missing in a repository, without `--force`; an existing label keeps its color and description.",
         "FR-3: `--update` does not change."],
     nfr=["NFR-1: The tests use only the Python standard library (`unittest`) and a fake `gh` executable on `PATH` that records every call; they never call GitHub."],
     ac=["AC-1: With the fake `gh` reporting every key as existing except one, every write call (issue creation, issue PATCH, sub-issue link, dependency link, project item-add and item-edit, label creation) refers to the new issue, or to a label that was missing.",
         "AC-2: An existing issue whose issue type and project Priority the fake `gh` reports as changed by hand receives no PATCH and no item-edit in that run, so the manual values are not overwritten.",
         "AC-3: When the missing key has a parent and a blocker that already exist, the run links the new issue to both.",
         "AC-4: An existing label is not created or edited again; `--force` is gone from the script.",
         "AC-5: The tests pass, one per AC-1 to AC-4, each named `test_ac<n>_...`."],
     scope_out=["Changes to `--update`", "Running the script in creation mode against GitHub as part of this task", "Adding the tests to a workflow"],
     interfaces=["scripts/barvak-roadmap-setup.py (creation mode: `setup_labels`, `create_issues`, `set_issue_types`, `link_relations`, `add_to_project`)", "tests/setup-script/ (new)"],
     verify="""python3 -m unittest discover -s tests/setup-script -v   # AC-1 to AC-5: every test ok
python3 -m unittest discover -s tests/setup-script -v 2>&1 | grep -cE '^test_ac[1-4]_.* ok$'   # AC-5: prints 4 or more
grep -c -- '--force' scripts/barvak-roadmap-setup.py   # AC-4: prints 0""")

task("F-REGISTRY1216", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-16", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="On 2026-12-16 about 25 issue bodies were rewritten on GitHub from `scripts/barvak-roadmap-setup.py` in a branch with no pull request: the records of barvak-lang/.github#69, #70 and #71 and the human decisions applied to barvak-lang/rfcs#5, barvak-lang/spec#16, barvak-lang/spec#17, barvak-lang/spec#37, the chapter tasks and barvak-lang/.github#31. Until that registry reaches `develop`, running `--update` from `develop` would rewrite those bodies with the old text (lesson learned #11, https://github.com/barvak-lang/.github/issues/29#issuecomment-7784001744). This task brings the registry to `develop` in its own pull request. It implements none of #69, #70 and #71; each is implemented later in its own branch from `develop`. Decisions of 2026-12-16.",
     fr=["FR-1: `develop` gets the registry of the setup script as applied on GitHub on 2026-12-16: the entries F-REREVIEW (#69), F-DOCVERIFY (#70), F-SETUPSCOPE (#71) and this task, and the changes to R-PROCESS, S-OUTLINE, S-MVP, T-SYNTAX, A-ADVISORS, the documentation profile of spec and the chapter tasks.",
         "FR-2: The pull request changes only the registry: no profile logic, no creation mode and no AGENTS.md; it does not implement #69, #70 or #71, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and does not implement #69, #70 or #71."],
     scope_out=["Implementing barvak-lang/.github#69, #70 or #71", "Changes to F-MDLINT (#57), whose decision of 2026-12-16 is recorded as a comment and applied when that task is next updated"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries only)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["F-REREVIEW", "F-DOCVERIFY", "F-SETUPSCOPE", "F-REGISTRY1216", "R-PROCESS", "S-OUTLINE", "S-MVP", "T-SYNTAX", "A-ADVISORS", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-ERR", "S-MOD", "S-TEST", "S-CLASS", "S-ASYNC", "S-NS", "S-AUDIT", "S-PKG", "S-AUTH", "S-DATA", "S-PROFILE", "S-API", "S-VIEW"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, no implementation of #69, #70 or #71.""")

task("F-REGISTRY1216B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry corrections of 2026-12-16 (second round)", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="After barvak-lang/.github#72 was merged, the human decisions of 2026-12-16 on the Ready reviews of barvak-lang/.github#26 (https://github.com/barvak-lang/.github/issues/26#issuecomment-7784700788) and #70 (https://github.com/barvak-lang/.github/issues/70#issuecomment-7784715115), and the pending alignment of barvak-lang/rfcs#6, #7, #8, #9, #12 and #18 with the RFC process of barvak-lang/rfcs#5, were applied to the registry of the setup script and to GitHub with `--update` from this task's branch. Correcting the records of existing tasks is allowed while new process improvements stay frozen (human decision of 2026-12-16). This task brings those changes to `develop` in its own pull request, the same day (lesson learned #11). It implements none of the tasks it changes.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-QAGUARD (#26), F-DOCVERIFY (#70), F-REREVIEW (#69), R-BACKFILL, R-COMPLANG, R-RUSTV01, R-VIEWAPI, R-HEALTHPRIM and R-FHIRVER (barvak-lang/rfcs#6, #7, #9, #12, #8 and #18), A-ROLES (#22) and A-ROLE-QA (#37) for the owned test paths, the blockers of C-SCAFFOLD (barvak-lang/barvak#28), the blocker F-DOCVERIFY (#70) of S-MVP (barvak-lang/spec#17), F-COMMUNITY and F-PROFILE, and the new entries A-SYNC2-SPEC, A-SYNC2-RFCS, A-SYNC2-ISTHMOS, A-PROTPATHS and this task.",
         "FR-2: The pull request changes only the registry: no profile logic, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries only)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["A-QAGUARD", "F-DOCVERIFY", "F-REREVIEW", "R-BACKFILL", "R-COMPLANG", "R-RUSTV01", "R-VIEWAPI", "R-HEALTHPRIM", "R-FHIRVER", "A-ROLES", "A-ROLE-QA", "C-SCAFFOLD", "S-MVP", "F-COMMUNITY", "F-PROFILE", "A-SYNC2-SPEC", "A-SYNC2-RFCS", "A-SYNC2-ISTHMOS", "A-PROTPATHS", "F-REGISTRY1216B"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""")

task("F-REGISTRY1216C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-16 (roles)", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="The human decisions of 2026-12-16 on the roles (https://github.com/barvak-lang/.github/issues/22#issuecomment-7786649816) split barvak-lang/.github#22: it now only writes `agents/roles/README.md`, with Executor Agent, and the `Agent role` field moves to the new task A-ROLEFIELD, blocked by barvak-lang/.github#71. The roles live in the README and the role files; the field follows the README, so no other task waits for it. These changes were applied on GitHub with `--update` from this task's branch; this task brings them to `develop` the same day (lesson learned #11). It implements none of the tasks it changes.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-ROLES (#22), the new entries A-ROLEFIELD and this task, and the changes that make F-BOARD (#10), A-ADVISORS (#31) and A-ROLE-FRONTEND (#40) rely on the README instead of the field: FR-5 of F-BOARD moves to A-ROLEFIELD, and the field steps of A-ADVISORS and A-ROLE-FRONTEND become README statuses, and F-BOARD is no longer blocked by A-ROLES; and the decisions on the Ready review of #22: A-ROLES (#22) rewritten and blocked by the new A-ROLESYNC (#80), the new A-ROLEPATHS (#81), and the statuses and wording of A-ADVISORS (#31), A-ROLE-FRONTEND (#40), A-ROLE-REVIEWER (#38) and A-ROLEFIELD (#78); and the decisions of 2026-12-16 on the Ready reviews of A-ROLESYNC (#80), barvak-lang/rfcs#6, #7, #8 and #9, with the advisory write scope of A-ADVISORS (#31); the second reviews of A-ROLESYNC (#80) and A-ROLES (#22), with A-ROLE-FRONTEND (#40) and A-ROLEPATHS (#81); barvak-lang/rfcs#12 and #18; and the new R-TERMSRC; and the decisions on the Ready review of F-REREVIEW (#69).",
         "FR-2: The pull request changes only the registry: no profile logic, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries only)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["A-ROLES", "A-ROLEFIELD", "F-REGISTRY1216C", "F-BOARD", "F-REREVIEW", "A-ADVISORS", "A-ROLE-FRONTEND", "A-ROLESYNC", "A-ROLEPATHS", "A-ROLE-REVIEWER", "R-BACKFILL", "R-COMPLANG", "R-RUSTV01", "R-HEALTHPRIM", "R-VIEWAPI", "R-FHIRVER", "R-TERMSRC"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""")

_SYNC_CHECK = (
    "rm -rf ../barvak-github-ref-{repo} && git clone --depth 1 --branch develop https://github.com/barvak-lang/.github.git ../barvak-github-ref-{repo}\n"
    "sed -n '/^<!-- BEGIN barvak contract: synced from barvak-lang\\/.github, do not edit -->$/,/^<!-- END barvak contract -->$/p' AGENTS.md | sed '1d;$d' | cmp -s - ../barvak-github-ref-{repo}/AGENTS.md || echo \"DIFF AGENTS.md common block\"   # AC-1: prints nothing\n"
    "[ \"$(head -1 AGENTS.md)\" = '<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->' ] || echo \"AGENTS.md DOES NOT START WITH THE BEGIN MARKER\"   # AC-1: prints nothing\n"
    "git fetch origin && diff <(sed -n '/^<!-- END barvak contract -->$/,$p' AGENTS.md) <(git show origin/develop:AGENTS.md | sed -n '/^<!-- END barvak contract -->$/,$p')   # AC-1: prints nothing\n"
    "for f in " + " ".join(_COPY_FILES) + "; do cmp -s \"../barvak-github-ref-{repo}/$f\" \"$f\" || echo \"DIFF $f\"; done   # AC-2: prints nothing\n"
    "cmp -s ../barvak-github-ref-{repo}/tests/drift-check/protocol-caller.yml .github/workflows/protocol.yml || echo \"DIFF .github/workflows/protocol.yml\"   # AC-2: prints nothing\n"
    "git diff --name-only origin/develop...HEAD   # AC-2, after committing: prints only AGENTS.md\n"
    "gh pr checks <pr> -R barvak-lang/{repo}   # AC-3: protocol / Protocol check passes\n"
    "gh run view \"$(gh run list -R barvak-lang/{repo} --branch <branch> --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')\" -R barvak-lang/{repo} --json jobs --jq '.jobs[].steps[] | \"\\(.name) \\(.conclusion)\"'   # AC-3: the two drift steps show success")
for _repo in ["spec", "rfcs", "barvak"]:
    task(f"A-SYNC-{KEY_SUFFIX[_repo]}", _repo, "Foundations", "E-AGENTSPEC",
         f"Sync AGENTS.md from barvak-lang/.github to {_repo}", ["type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["F-STOPREFINE"],
         context=f"barvak-lang/.github#65 changed AGENTS.md after the copy to barvak-lang/{_repo} was merged, so the drift check fails on every pull request of this repository until the copy is synced. The task in Dependencies changes AGENTS.md again; this task waits for it, so each repository is synced once. Decisions of 2026-12-14: one sync task per repository, with the verification of the copy tasks except the throwaway pull request and the manual CLAUDE.md check, which the copy tasks already proved.",
         fr=["FR-1: The text between the lines `<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->` and `<!-- END barvak contract -->` of AGENTS.md becomes the whole AGENTS.md of barvak-lang/.github@develop, unchanged; the markers and the text after the end marker do not change.",
             "FR-2: No other file changes. These files and `.github/workflows/protocol.yml` already match barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _COPY_FILES) + "."],
         ac=["AC-1: The text between the markers of AGENTS.md equals the AGENTS.md of barvak-lang/.github@develop; AGENTS.md starts with the begin marker, and the text from the end marker on is unchanged.",
             "AC-2: The files listed in FR-2 match barvak-lang/.github@develop, `.github/workflows/protocol.yml` matches `protocol-caller.yml`, and the pull request changes only AGENTS.md.",
             "AC-3: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."],
         nfr=["NFR-1: Copies only; the common block of AGENTS.md is not edited by hand."],
         scope_out=["Changing AGENTS.md itself (it changes in barvak-lang/.github)", "Rules specific to this repository", "The files listed in FR-2: if the verification shows that one differs, apply the stop rule"],
         interfaces=["AGENTS.md"],
         verify=_SYNC_CHECK.replace("{repo}", _repo))

for _repo in ["spec", "rfcs", "barvak"]:
    task(f"A-SYNC2-{KEY_SUFFIX[_repo]}", _repo, "Foundations", "E-AGENTSPEC",
         f"Sync AGENTS.md from barvak-lang/.github to {_repo} (after #26 and #69)", ["type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["A-QAGUARD", "F-REREVIEW"],
         context=f"barvak-lang/.github#26 and #69 change the synced block of AGENTS.md, so once they are merged the drift check fails on every pull request of barvak-lang/{_repo} until the copy is synced. Human decision of 2026-12-16 (lesson learned #10): one sync task per repository that waits for both tasks, so each repository is synced once, with the verification of the earlier sync tasks.",
         fr=["FR-1: The text between the lines `<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->` and `<!-- END barvak contract -->` of AGENTS.md becomes the whole AGENTS.md of barvak-lang/.github@develop, unchanged; the markers and the text after the end marker do not change.",
             "FR-2: No other file changes. These files and `.github/workflows/protocol.yml` already match barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _COPY_FILES) + "."],
         ac=["AC-1: The text between the markers of AGENTS.md equals the AGENTS.md of barvak-lang/.github@develop; AGENTS.md starts with the begin marker, and the text from the end marker on is unchanged.",
             "AC-2: The files listed in FR-2 match barvak-lang/.github@develop, `.github/workflows/protocol.yml` matches `protocol-caller.yml`, and the pull request changes only AGENTS.md.",
             "AC-3: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."],
         nfr=["NFR-1: Copies only; the common block of AGENTS.md is not edited by hand."],
         scope_out=["Changing AGENTS.md itself (it changes in barvak-lang/.github)", "Rules specific to this repository", "The files listed in FR-2: if the verification shows that one differs, apply the stop rule"],
         interfaces=["AGENTS.md"],
         verify=_SYNC_CHECK.replace("{repo}", _repo))

_BATCH_ROLES = ["orchestrator", "grammar-parser", "semantics-types", "execution", "qa-conformance", "reviewer"]
_BATCH_FILES = ["agents/roles/FORMAT.md"] + [p for _r in _BATCH_ROLES for p in (f"agents/roles/{_r}.md", f".claude/agents/{_r}.md")]
_ADV_FILES = [p for _r in ["fhir", "terminology"] for p in (f"agents/roles/{_r}.md", f".claude/agents/{_r}.md")]
_ADV_WRAPPERS = [".claude/agents/fhir.md", ".claude/agents/terminology.md"]
_ADV_ROLEFILES = [f for f in _ADV_FILES if f not in _ADV_WRAPPERS]
_SC = _SYNC_CHECK.split("\n")


def _files_cmp(files, ac):
    return "for f in " + " ".join(files) + "; do cmp -s \"../barvak-github-ref-{repo}/$f\" \"$f\" || echo \"DIFF $f\"; done   # " + ac + ": prints nothing"


_ADVSYNC_CHECK = "\n".join([_SC[0], _SC[1], _SC[2], _SC[3], _files_cmp(_ADV_FILES, "AC-2"),
                            _SC[4].replace("# AC-2:", "# AC-3:"), _SC[5].replace("# AC-2:", "# AC-3:"),
                            "git diff --name-only origin/develop...HEAD   # AC-3, after committing: prints only AGENTS.md and the four files of FR-2",
                            _SC[7].replace("# AC-3:", "# AC-4:"), _SC[8].replace("# AC-3:", "# AC-4:")])
_ROLESYNC_CHECK = "\n".join([_SC[0], _files_cmp(_BATCH_FILES + _ADV_WRAPPERS, "AC-1"), _SC[1].replace("# AC-1:", "# AC-2:"),
                             _files_cmp(_COPY_FILES + _ADV_ROLEFILES, "AC-2"), _SC[5],
                             "git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2, after committing: prints only the 15 files of FR-1",
                             _SC[7], _SC[8]])

for _repo in ["spec", "rfcs", "barvak"]:
    task(f"A-SYNCADV-{KEY_SUFFIX[_repo]}", _repo, "v0.1.0-alpha", "E-AGENTSPEC",
         f"Sync the advisory role files and AGENTS.md from barvak-lang/.github to {_repo} (after barvak-lang/.github#31)", ["type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["A-ADVISORS", f"A-SYNC2-{KEY_SUFFIX[_repo]}"] + (["A-SYNCADV-SPEC"] if _repo == "barvak" else []),
         context=f"Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27 (B3, corrected the same day): A-ADVISORS (barvak-lang/.github#31) comes before the role batch and gets its own sync round, so barvak-lang/rfcs#8, #18 and #26 do not wait for the batch. It adds the role files of fhir and terminology and writes the known limit of its FR-7 into AGENTS.md, so once it is merged the drift check fails on every pull request of barvak-lang/{_repo} until this copy is merged. `agents/roles/README.md` is not synced (barvak-lang/.github#80).",
         fr=["FR-1: The text between the lines `<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->` and `<!-- END barvak contract -->` of AGENTS.md becomes the whole AGENTS.md of barvak-lang/.github@develop, unchanged; the markers and the text after the end marker do not change.",
             "FR-2: Copy unchanged from barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _ADV_FILES) + ".",
             "FR-3: No other file changes. These files and `.github/workflows/protocol.yml` already match barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _COPY_FILES) + "."],
         ac=["AC-1: The text between the markers of AGENTS.md equals the AGENTS.md of barvak-lang/.github@develop; AGENTS.md starts with the begin marker, and the text from the end marker on is unchanged.",
             "AC-2: The files of FR-2 equal those of barvak-lang/.github@develop.",
             "AC-3: The files listed in FR-3 match barvak-lang/.github@develop, `.github/workflows/protocol.yml` matches `protocol-caller.yml`, and the pull request changes only AGENTS.md and the files of FR-2.",
             "AC-4: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."],
         nfr=["NFR-1: Copies only; nothing is edited by hand."],
         scope_out=["Changing the copied files (they change in barvak-lang/.github)", "`agents/roles/README.md`, which is not synced (barvak-lang/.github#80)", "Rules specific to this repository", "The files listed in FR-3: if the verification shows that one differs, apply the stop rule", "Any other synced file of barvak-lang/.github@develop (for example a role file of the batch, merged out of order): if the drift check reports one, apply the stop rule; do not copy it (human decision of 2026-12-17, M1 of the Ready review of barvak-lang/rfcs#31)"],
         interfaces=["AGENTS.md"] + [f"{f} (new)" for f in _ADV_FILES],
         verify=_ADVSYNC_CHECK.replace("{repo}", _repo))

for _repo in ["spec", "rfcs", "barvak"]:
    task(f"A-SYNC3-{KEY_SUFFIX[_repo]}", _repo, "Foundations", "E-AGENTSPEC",
         f"Sync role files from barvak-lang/.github to {_repo} (after the role batch)", ["type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["A-ROLE-ORCH", "A-ROLE-GRAMMAR", "A-ROLE-SEMANTICS", "A-ROLE-EXEC", "A-ROLE-QA", "A-ROLE-REVIEWER", f"A-SYNCADV-{KEY_SUFFIX[_repo]}", "A-ROLEPURPOSE"],
         context=f"Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27 (B3, corrected the same day): the role tasks barvak-lang/.github#27 and #34 to #38 form one batch, merged together, and then one sync round copies their files to each repository, so the drift check fails on pull requests of barvak-lang/{_repo} only between that merge and this copy. The three sync tasks are launched together. A-SYNCADV-* (after barvak-lang/.github#31) come before this round, and each A-SYNC3 task is blocked by the A-SYNCADV task of its repository (human decision of 2026-12-16). `agents/roles/README.md` is not synced (barvak-lang/.github#80).",
         fr=["FR-1: Copy unchanged from barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _BATCH_FILES + _ADV_WRAPPERS) + ". The two advisory wrappers already exist here and get the `description:` line of A-ROLEPURPOSE (human decision of 2026-12-17).",
             "FR-2: No other file changes. The common block of AGENTS.md, these files and `.github/workflows/protocol.yml` already match barvak-lang/.github@develop: " + ", ".join(f"`{f}`" for f in _COPY_FILES + _ADV_ROLEFILES) + "."],
         ac=["AC-1: The files of FR-1 equal those of barvak-lang/.github@develop.",
             "AC-2: The common block of AGENTS.md and the files listed in FR-2 match barvak-lang/.github@develop, `.github/workflows/protocol.yml` matches `protocol-caller.yml`, and the pull request changes only the files of FR-1.",
             "AC-3: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."],
         nfr=["NFR-1: Copies only; nothing is edited by hand."],
         scope_out=["Changing the copied files (they change in barvak-lang/.github)", "`agents/roles/README.md`, which is not synced (barvak-lang/.github#80)", "Rules specific to this repository", "The files listed in FR-2: if the verification shows that one differs, apply the stop rule", "Any other synced file of barvak-lang/.github@develop (for example a file of barvak-lang/.github#40, merged before this task's pull request): if the drift check reports one, apply the stop rule; do not copy it (human decision of 2026-12-19, from the Ready reviews of barvak-lang/rfcs#32 and barvak-lang/barvak#102)"],
         interfaces=[f"{f} (new)" for f in _BATCH_FILES] + [f"{f} (the `description:` line)" for f in _ADV_WRAPPERS],
         verify=_ROLESYNC_CHECK.replace("{repo}", _repo).replace("# AC-3: the two drift steps show success", '# AC-3: "Check out the calling repository for the drift check success" and "Drift check success"'))

epic("E-RFC", "rfcs", "Foundations",
     "Epic: RFC process and recorded decisions", ["type:rfc", "area:governance"],
     goal="Every design decision is written down with its reasoning so humans and agents can rely on it.",
     scope=["RFC process and template", "Backfill of decisions already taken"],
     exit_criteria=["RFC 0000 accepted", "Existing decisions recorded as accepted RFCs"])

task("F-REGISTRY1216D", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-16, fourth round", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="The registry changes of 2026-12-16 up to the second Ready reviews were merged with barvak-lang/.github#82 (barvak-lang/.github#77). The minor findings of the second Ready reviews of barvak-lang/rfcs#8, #9, #12 and #18 and of barvak-lang/.github#69 were decided by the human on 2026-12-16, after that merge, so they need a new branch and this task (lesson learned #11). They were applied on GitHub with `--update` from this task's branch; this task brings them to `develop` the same day. It implements none of the tasks it changes.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: R-HEALTHPRIM (barvak-lang/rfcs#8, codes and units marked unverified while barvak-lang/rfcs#26 is open), R-RUSTV01 (barvak-lang/rfcs#9, lexical structure and NFR-3 on versions), R-VIEWAPI (barvak-lang/rfcs#12, not blocked by barvak-lang/rfcs#9, and its reviewer line), R-FHIRVER (barvak-lang/rfcs#18, the `fhir review:` comment and its reviewer line), the fence-aware structure check in those four tasks and in R-TERMSRC (barvak-lang/rfcs#26), F-REREVIEW (#69, m1 option (A)), and this task.",
         "FR-2: The pull request changes only the registry: no profile logic, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice (human decision of 2026-12-16, after a copied block duplicated `_SYNC_CHECK` and the sync loops on this branch)."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries only)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["R-HEALTHPRIM", "R-RUSTV01", "R-VIEWAPI", "R-FHIRVER", "R-TERMSRC", "F-REREVIEW", "F-REGISTRY1216D"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""")


task("F-REGISTRY1216E", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-16, fifth round", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="The registry changes of 2026-12-16 up to the fourth round were merged with barvak-lang/.github#85 (barvak-lang/.github#84). The human decisions of 2026-12-16 on the Ready reviews of barvak-lang/barvak#99 (https://github.com/barvak-lang/barvak/issues/99#issuecomment-7789575330) and barvak-lang/.github#27 (https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157), including the corrected B3 (one batch of role tasks merged together and one sync round, with its own round for barvak-lang/.github#31), came after that merge, so they need a new branch and this task (lesson learned #11). The human decisions of 2026-12-17 on the second Ready review of barvak-lang/.github#31 and the changes RFC 0010 (barvak-lang/rfcs#9, accepted on 2026-12-16) asks for in its FR-5 were added to this branch before its pull request was merged (human decision of 2026-12-17). They are applied on GitHub with `--update` from this task's branch; this task brings them to `develop`. It implements none of the tasks it changes.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-PROTPATHS (barvak-lang/barvak#99, minors 1 to 4 and 6, and minor 5 option (a)); the role file format, its line limit and the `tools:` list of each Kind of role in the registry; A-ROLE-ORCH (barvak-lang/.github#27, B1 to B4 with B3 as corrected, M1 to M4, the orchestrator content, tools and `Owns:`, and B1, M1 to M4 and the merge order of its second Ready review); the frontmatter, body and description checks in every role check; A-ADVISORS (barvak-lang/.github#31: B1 option (b), B2, B3 option (a), B4, M2 and M3 of its Ready review); A-SYNCADV-* also blocked by the A-SYNC2 task of their repository; the new task A-PKGAGENTS (barvak-lang/barvak#103); the new task A-ADVPATHS (barvak-lang/.github#91, advisory-role paths in the protocol check); the `description:` rule (README Purpose without link references or the activation clause, capital first letter) and its check; the known limit of A-ADVISORS FR-7 that holds before and after A-ADVPATHS; A-ROLE-ORCH names A-PKGAGENTS for nested AGENTS.md files; A-ROLE-GRAMMAR, A-ROLE-SEMANTICS, A-ROLE-EXEC, A-ROLE-QA and A-ROLE-REVIEWER (barvak-lang/.github#34 to #38, in the batch, not blocked by #27, no copies); A-ADVISORS (barvak-lang/.github#31, not blocked by #27, its own sync round); A-ROLE-FRONTEND (barvak-lang/.github#40, no copies); the new sync tasks A-SYNCADV-SPEC, A-SYNCADV-RFCS, A-SYNCADV-ISTHMOS, A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS, each A-SYNC3 task blocked by the A-SYNCADV task of its repository; the new task F-SETUPARGS (unknown options of the setup script, an exception to the freeze); B1 option (a) and M1 to M4 of the second Ready review of barvak-lang/.github#31 (the absolute link to the role registry in the role file format and every role check, the decision record by absolute URL, the place of the known limit, the fhir Reference material check, the terminology Never bullet, markdownlint); the FR-5 changes of RFC 0010 in C-CI (barvak-lang/barvak#29), X-SKELETON (barvak-lang/barvak#64), X-CODEGEN (barvak-lang/barvak#47) and X-STDLIB (barvak-lang/barvak#48, with the decision on local time needed before Ready), and its notes for R-VIEWAPI (barvak-lang/rfcs#12, `dist/backend` is a cargo workspace) and R-HEALTHPRIM (barvak-lang/rfcs#8, the Rust types of `T?`, `list[T]` and `nonempty[T]`); the shared requirements of the `ts` and `rust` task kinds without \"until barvak-lang/rfcs#7 decides\" and with the toolchain, edition and lint gate of RFC 0010, in every task of those kinds; the FR-5 notes of RFC 0010 for R-DIAG (barvak-lang/rfcs#11), S-TYPES (barvak-lang/spec#20) and A-ROLE-EXEC (barvak-lang/.github#36); C-SCAFFOLD (barvak-lang/barvak#28: npm names, exact versions, complete Interfaces, a named test for AC-2, and its Context); and this task.",
         "FR-2: The pull request changes only the registry: no profile logic, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries only)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["A-PROTPATHS", "A-ROLE-ORCH", "A-ROLE-GRAMMAR", "A-ROLE-SEMANTICS", "A-ROLE-EXEC", "A-ROLE-QA", "A-ROLE-REVIEWER", "A-ADVISORS", "A-ROLE-FRONTEND", "A-SYNCADV-SPEC", "A-SYNCADV-RFCS", "A-SYNCADV-ISTHMOS", "A-SYNC3-SPEC", "A-SYNC3-RFCS", "A-SYNC3-ISTHMOS", "F-SETUPARGS", "A-PKGAGENTS", "A-ADVPATHS", "C-CI", "X-SKELETON", "X-CODEGEN", "X-STDLIB", "R-VIEWAPI", "R-HEALTHPRIM", "C-SCAFFOLD", "C-INDENT", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-ERR", "G-MOD", "G-TEST", "V-TYPES", "V-RULES", "V-RAISES", "V-MATCH", "X-CLI", "X-EXAMPLES", "L-VSCODE", "I-CLASS", "I-ASYNC", "I-PARALLEL", "I-STDIO", "H-TYPES", "H-TYPESR4", "H-CLIENT", "H-VALUESET", "H-PROFIMPORT", "H-SERVICES", "H-E2E", "H-INTEROP", "P-PROFDECL", "P-CONTRACT", "P-VALID", "P-SERVER", "P-AUTH", "P-AUDIT", "P-CLIENT", "P-BUILD", "P-E2E", "U-UILIB", "U-CODEPICK", "U-SDC", "U-CODEGEN", "U-AUTH", "U-EXTERN", "U-PILOT", "R-DIAG", "S-TYPES", "F-REGISTRY1216E"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""")

task("F-REGISTRY1217", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-17: barvak-lang/barvak#28 and numbered shared requirements", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="The registry changes up to 2026-12-17 were merged with barvak-lang/.github#90 (barvak-lang/.github#88). The human decisions of 2026-12-17 on the Ready review of barvak-lang/barvak#28 (https://github.com/barvak-lang/barvak/issues/28#issuecomment-7809811281) came after that merge; every registry correction now goes in a new branch with its own task (human decision of 2026-12-17). They are applied on GitHub with `--update` from this task's branch; this task brings them to `develop`. It implements none of the tasks it changes.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: C-SCAFFOLD (barvak-lang/barvak#28: B1 option (a), B2 option (a), B3, M1 to M8 of its Ready review as decided on 2026-12-17, pnpm's strict engine mode, and M1 option (a) and M2 to M5 of its second Ready review); the shared requirements of the `ts`, `rust` and `react` task kinds numbered `NFR-n` after the task's own (M9), in every task of those kinds; and this task.",
         "FR-2: The pull request changes only the registry: no profile logic other than the numbering of FR-1, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries and the numbering of shared requirements)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m)
g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for key, (repo, number) in g["existing_issues"]().items():
    if key in index: index[key]["number"] = number
keys = ["C-SCAFFOLD", "C-CI", "C-INDENT", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-ERR", "G-MOD", "G-TEST", "V-TYPES", "V-RULES", "V-RAISES", "V-MATCH", "X-SKELETON", "X-CODEGEN", "X-STDLIB", "X-CLI", "X-EXAMPLES", "L-VSCODE", "I-CLASS", "I-ASYNC", "I-PARALLEL", "I-STDIO", "H-TYPES", "H-TYPESR4", "H-CLIENT", "H-VALUESET", "H-PROFIMPORT", "H-SERVICES", "H-E2E", "H-INTEROP", "P-PROFDECL", "P-CONTRACT", "P-VALID", "P-SERVER", "P-AUTH", "P-AUDIT", "P-CLIENT", "P-BUILD", "P-E2E", "U-UILIB", "U-CODEPICK", "U-SDC", "U-CODEGEN", "U-AUTH", "U-EXTERN", "U-PILOT", "F-REGISTRY1217"]
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""")
task("F-REGISTRY1217B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-17: the role batch and the scaffold follow-ups", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-17 on the Ready reviews of the role batch: B1 option (a) of barvak-lang/.github#34 (https://github.com/barvak-lang/.github/issues/34#issuecomment-7811750129) and #35 (https://github.com/barvak-lang/.github/issues/35#issuecomment-7811737491), applied to #34, #35, #37 and #38; their M1 (the batch context no longer waits for barvak-lang/rfcs#9), the missing markdownlint checks and the reviewer clause of FR-2, also in #27 (Context only); B1 option (a) and M1 of the Ready review of #36 (https://github.com/barvak-lang/.github/issues/36#issuecomment-7811870702), with its M2 and M3 left as they are. These apply what the reviews asked for, so the reviews of #34, #35 and #36 are not repeated (AGENTS.md §2). Follow-ups of the merge of C-SCAFFOLD (barvak-lang/barvak#28, pull request barvak-lang/barvak#108), human decisions of the same day: X-SKELETON (barvak-lang/barvak#64) renames the CLI binary to `barvak`; C-INDENT (barvak-lang/barvak#30) replaces the example grammar of the Langium generator; C-CI (barvak-lang/barvak#29) pins `@types/node` to 26.6.12.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-ROLE-ORCH (Context), A-ROLE-GRAMMAR, A-ROLE-SEMANTICS, A-ROLE-EXEC, A-ROLE-QA and A-ROLE-REVIEWER (the decisions in Context), X-SKELETON (the CLI binary `barvak`), C-INDENT (the example grammar replaced) and C-CI (`@types/node` 26.6.12), and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["A-ROLE-ORCH", "A-ROLE-GRAMMAR", "A-ROLE-SEMANTICS", "A-ROLE-EXEC", "A-ROLE-QA", "A-ROLE-REVIEWER", "C-CI", "C-INDENT", "X-SKELETON", "F-REGISTRY1217B"]'))
task("F-REGISTRY1217C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-17: minor findings of the role batch reviews and the decisions on barvak-lang/barvak#29", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready reviews of barvak-lang/.github#37 (https://github.com/barvak-lang/.github/issues/37#issuecomment-7812268044) and #38 (https://github.com/barvak-lang/.github/issues/38#issuecomment-7812266288) found the tasks Ready, with minor findings. Human decisions of 2026-12-17: the expected markdownlint output of the role tasks names `Linting: 1 file` (M1 of #37, M2 of #38), for #34 to #38; the content that comes later is named for the reviewer role (M1 of #38, option (a)) and for qa-conformance, whose Scope Out no longer points to A-ROLEPATHS (M3 of #37); the Context of #37 uses the README wording of the role (M2 of #37, option (a)). These only apply what the reviews asked for, or change Context or the expected output of a check, so no review is repeated (AGENTS.md §2). Human decisions of the same day on the Ready review of C-CI (barvak-lang/barvak#29, https://github.com/barvak-lang/barvak/issues/29#issuecomment-7812471178), recorded in its Context and applied without a new review: B1 to B5 and M1 to M5; B5 makes the registry list `CHANGELOG.md` in Interfaces in every task whose Definition of done asks for a CHANGELOG entry; C-CI blocks X-SKELETON (barvak-lang/barvak#64) and C-INDENT (barvak-lang/barvak#30), and `ci.yml` enters the Interfaces of X-SKELETON. M1 of the Ready review of barvak-lang/rfcs#31 (https://github.com/barvak-lang/rfcs/issues/31#issuecomment-7812691234), human decision of the same day: the three A-SYNCADV tasks (barvak-lang/spec#47, barvak-lang/rfcs#31, barvak-lang/barvak#101) say in Scope Out what to do with another synced file; applied without new reviews.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-ROLE-GRAMMAR, A-ROLE-SEMANTICS, A-ROLE-EXEC, A-ROLE-QA and A-ROLE-REVIEWER (the decisions in Context); C-CI, C-INDENT and X-SKELETON (the decisions on barvak-lang/barvak#29); A-SYNCADV-SPEC, A-SYNCADV-RFCS and A-SYNCADV-ISTHMOS (M1 of barvak-lang/rfcs#31); `CHANGELOG.md` in the Interfaces of every task whose Definition of done asks for it, and the per-task adjustments of the shared stack text (`PROFILE_OVERRIDES`, used by C-CI); and the entry of this task.",
         "FR-2: The pull request changes only the registry: the registry entries, `CHANGELOG.md` in Interfaces and `PROFILE_OVERRIDES` of FR-1, no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries, `CHANGELOG.md` in Interfaces in `render`, `PROFILE_OVERRIDES` in `profile`)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["A-ROLE-GRAMMAR", "A-ROLE-SEMANTICS", "A-ROLE-EXEC", "A-ROLE-QA", "A-ROLE-REVIEWER", "C-CI", "C-INDENT", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-ERR", "G-MOD", "G-TEST", "V-TYPES", "V-RULES", "V-RAISES", "V-MATCH", "X-SKELETON", "X-CODEGEN", "X-STDLIB", "X-CLI", "X-EXAMPLES", "L-VSCODE", "I-CLASS", "I-ASYNC", "I-PARALLEL", "I-STDIO", "H-TYPES", "H-TYPESR4", "H-CLIENT", "H-VALUESET", "H-PROFIMPORT", "H-SERVICES", "H-E2E", "H-INTEROP", "P-PROFDECL", "P-CONTRACT", "P-VALID", "P-SERVER", "P-AUTH", "P-AUDIT", "P-CLIENT", "P-BUILD", "P-E2E", "U-UILIB", "U-CODEPICK", "U-SDC", "U-CODEGEN", "U-AUTH", "U-EXTERN", "U-PILOT", "A-SYNCADV-SPEC", "A-SYNCADV-RFCS", "A-SYNCADV-ISTHMOS", "F-REGISTRY1217C"]'))
task("F-REGISTRY1217D", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-17: the decisions on barvak-lang/rfcs#26 and barvak-lang/rfcs#18", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-17 on the Ready review of barvak-lang/rfcs#26 (https://github.com/barvak-lang/rfcs/issues/26#issuecomment-7814458860): B1 option (a), recorded in the Context of barvak-lang/rfcs#26 and also of barvak-lang/rfcs#18, because both roles are limited to the health primitives RFC; M1, M2, M4 and M6 as proposed; M3 option (a); M5 option (a), barvak-lang/spec#30 blocked by barvak-lang/rfcs#26. Also human decisions of 2026-12-17: the new tasks F-PRCHANGES (how an agent addresses changes requested on its pull request) and A-ROLEPURPOSE (the Purpose of fhir and terminology, in the role batch, blocking the A-SYNC3 tasks, which also copy the two updated wrappers). The edits to existing tasks only apply what the review asked for, or change Context, so no review is repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: R-TERMSRC and R-FHIRVER (the decisions in Context), S-NS (blocked by R-TERMSRC), the new tasks F-PRCHANGES and A-ROLEPURPOSE, A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS (blocked by A-ROLEPURPOSE, also copying the two advisory wrappers), and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["R-TERMSRC", "R-FHIRVER", "S-NS", "F-PRCHANGES", "A-ROLEPURPOSE", "A-SYNC3-SPEC", "A-SYNC3-RFCS", "A-SYNC3-ISTHMOS", "F-REGISTRY1217D"]'))
task("F-REGISTRY1217E", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-17: the Ready review minors of barvak-lang/.github#107", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-17 on the Ready review of barvak-lang/.github#107 (https://github.com/barvak-lang/.github/issues/107#issuecomment-7815097296): M1 option (a), a Verification line that prints any line over 80 characters in the fhir and terminology sections of the README; M2, NFR-1 with the role file line limit. These only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-ROLEPURPOSE (M1 option (a) and M2 of its Ready review) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["A-ROLEPURPOSE", "F-REGISTRY1217E"]'))
task("F-REGISTRY1219", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: chapter 10 after RFC 0013", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). RFC 0013 (terminology sources and editions) was accepted on 2026-12-19 (https://github.com/barvak-lang/rfcs/pull/36#issuecomment-7873330083); its section \"Consequences for chapter 10 (barvak-lang/spec#30)\" leaves applying them to that issue for a person. Human decisions of 2026-12-19: atc, whodrug and meddra leave v0.3.0-alpha and are reserved as predeclared names without content, whose use is a compile error that says they are not supported in v0.3.0-alpha; icd is split into icd10 and icd11; the positions on UCUM recorded with the decision go in FR-2 of S-NS; every code in the examples of the chapter stays unverified unless the chapter names its source (NFR-2 of S-NS).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-NS (FR-1, FR-2, the new FR-4, NFR-2 and Context, after RFC 0013) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["S-NS", "F-REGISTRY1219"]'))
task("F-REGISTRY1219B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: Ready reviews of the A-SYNC3 tasks", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready reviews of 2026-12-19 of barvak-lang/spec#48 (https://github.com/barvak-lang/spec/issues/48#issuecomment-7873915023), barvak-lang/rfcs#32 (https://github.com/barvak-lang/rfcs/issues/32#issuecomment-7873928547) and barvak-lang/barvak#102 (https://github.com/barvak-lang/barvak/issues/102#issuecomment-7873968590) found them Ready, with minor findings in the shared A-SYNC3 loop. Human decisions of 2026-12-19: Scope Out gets the rule for any other synced file that the drift check reports (stop rule, do not copy it), as in the A-SYNCADV tasks; the AC-3 line of the Verification names the two drift steps; option (a) of M1 of barvak-lang/barvak#102: A-SYNC3-ISTHMOS is no longer blocked by A-SYNC3-SPEC, which had no recorded reason, and the Context stays as it is. These only apply what the reviews asked for, so they are not repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS (the Scope Out rule for another synced file, the AC-3 line naming the two drift steps, and A-SYNC3-ISTHMOS no longer blocked by A-SYNC3-SPEC, also removed on GitHub) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["A-SYNC3-SPEC", "A-SYNC3-RFCS", "A-SYNC3-ISTHMOS", "F-REGISTRY1219B"]'))
task("F-REGISTRY1219C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: S-TYPES and S-NS after RFC 0014", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). RFC 0014 (health primitives in the core type system) was accepted on 2026-12-19 (https://github.com/barvak-lang/rfcs/pull/37#issuecomment-7875365097); its section \"Changes this RFC requires in S-TYPES and S-NS\" leaves applying them to the issues for a person. Human decisions of 2026-12-19: the FRs refer to the sections of RFC 0014 instead of copying its table, and copy word for word only the positions recorded with the decision; in S-NS, coded values and quantities move from FR-2 to the new FR-5 and FR-6, and the Context of S-NS points to FR-6 for the UCUM position.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-TYPES (Context, FR-2, FR-4 and the new FR-5 to FR-7, after RFC 0014), S-NS (Context, FR-1, FR-2 and the new FR-5 and FR-6, after RFC 0014) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["S-TYPES", "S-NS", "F-REGISTRY1219C"]'))
task("F-REGISTRY1219F", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: X-SKELETON after its Ready review", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready review of X-SKELETON (barvak-lang/barvak#64, https://github.com/barvak-lang/barvak/issues/64#issuecomment-7875683490) found it not ready. Human decisions of 2026-12-19 apply what the review proposed: B1 (example `examples/hello/hello.bvk`, `print` adds a newline, AC-1 compares the exact output; also recorded in X-STDLIB), B4 option (a) (a separate `generated-workspace` job, without `--locked` in the generated workspace and without a generated `Cargo.lock`, which comes with `barvak-cargo.lock` of X-CODEGEN as RFC 0010 sets out), M7 (size M), and B2, B3, B5, B6 and M1 to M6 as the review proposed, including `examples/**` in the Interfaces of X-EXAMPLES. Since the edits only apply what the review asked for, the review of X-SKELETON is not repeated (AGENTS.md §2); X-STDLIB and X-EXAMPLES have not had a Ready review.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: X-SKELETON (size, Context, FR-1 to FR-8, NFR, AC, Scope, Interfaces, Verification and Definition of done), X-STDLIB (FR-1, the newline of `print`), X-EXAMPLES (Interfaces) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["X-SKELETON", "X-STDLIB", "X-EXAMPLES", "F-REGISTRY1219F"]'))

task("F-REGISTRY1221A", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-21: the rename to Barvak, reservations and RFC", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-20 and 2026-12-21: the language is renamed from Isthmos to Barvak. This task adds only the first two tasks of the rename: N-RESERVE (barvak-lang/.github#125, the human reserves the names) and N-RFC (barvak-lang/rfcs#39, the RFC that fixes the names and the order of the change). The tasks that change code, documents, the organization and the open issues are added by a later registry task, after the RFC is accepted, because their text depends on the names it fixes. The Ready review of N-RFC (https://github.com/barvak-lang/rfcs/issues/39#issuecomment-7927065147) found it not ready; the human decisions of 2026-12-21 on it are applied to N-RFC in this branch without a new review (AGENTS.md §2). N-RESERVE is executed by the human.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new tasks N-RESERVE (barvak-lang/.github#125) and N-RFC (barvak-lang/rfcs#39, with the human decisions on its Ready review applied), and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "The rename tasks that follow the RFC (a later registry task)"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["N-RESERVE", "N-RFC", "F-REGISTRY1221A"]'))

task("N-RESERVE", ".github", "Foundations", "E-FOUND",
     "Reserve the Barvak names", ["type:chore", "area:governance"],
     executor="Human", size="XS", priority="High",
     context="Human decisions of 2026-12-20 and 2026-12-21: the language is renamed from Isthmos to Barvak. Before the rename RFC (barvak-lang/rfcs#39) is accepted, the human reserves the public names it fixes, so the RFC does not name anything that is taken. The GitHub organization name `barvak-lang` was free on 2026-12-20 (the API returned 404); the human created the organization `barvak-lang` on 2026-12-21, and the repositories are transferred to it later (human decision of 2026-12-21), so it is not reserved here.",
     fr=["FR-1: The human reserves, or confirms as free and held: the domain `barvak.dev`; the subdomain `registry.barvak.dev`, reserved for a future package registry with no service; the npm scope `@barvak`; the VS Code Marketplace publisher `barvak`; and the crate name `barvak-runtime` on crates.io, only if the crate is going to be published.",
         "FR-2: If a name cannot be obtained, the human records it on this issue before barvak-lang/rfcs#39 is accepted, so the RFC changes first."],
     ac=["AC-1: A comment on this issue lists each name of FR-1 with its state (reserved, held, not needed) and the date."],
     scope_out=["Transferring the repositories to `barvak-lang` (a later rename task)", "Running any service on `registry.barvak.dev`"],
     interfaces=["This issue (comment with the state of each name)", "Domain registrar, npm, VS Code Marketplace and crates.io accounts of the project"])

task("N-RFC", "rfcs", "Foundations", "E-RFC",
     "RFC: Rename the language to Barvak", ["type:rfc", "area:governance"],
     size="S", priority="High",
     context="Human decisions of 2026-12-20 and 2026-12-21: the language, its tools and its GitHub organization are renamed from Isthmos to Barvak. This RFC records the names and the order of the change; it changes no syntax and no semantics. The names, the rules and the rollout below are decided: the RFC writes them down, it does not reopen them. The motivation and the alternatives are the human's own text and are copied unchanged (FR-5). The human writes the decision comment on the pull request only after closing barvak-lang/.github#125 (human decision of 2026-12-21), so the RFC names nothing that could not be reserved; this task is not blocked by barvak-lang/.github#125, so the RFC can be drafted and reviewed meanwhile. The tasks that apply the rename (language names in the compiler code, documents and synced files, the transfer window, the open issues and local tools) are added to the registry after this RFC is accepted. Expected to be RFC 0015 (human decision of 2026-12-20); if that number is taken when the pull request opens, the number of the RFC process applies. Human decisions of 2026-12-21 on its Ready review (https://github.com/barvak-lang/rfcs/issues/39#issuecomment-7927065147): B1 and M1 to M7 as the review proposed, applied without a new review (AGENTS.md §2); B2 options (a) and (b) together; M2 option (b), changed from (a) by human decision of 2026-12-21: the window covers only the references that GitHub or a tool resolves or runs, and text references in comments are renewed with the text by the later rename tasks; M4 with the update of the local git remotes moved into the window, right after the rename and before any push; M5, the repositories `.github`, `rfcs` and `spec` keep their names; M7 with the texts of FR-5 as plain paragraphs. Human decision of 2026-12-21, after that review: the human created the organization `barvak-lang`, so `isthmos` can no longer be renamed to it; the four repositories are transferred to `barvak-lang` instead, and the organization `isthmos` is kept. FR-1, FR-3, FR-4 and NFR-1 change meaning, so the Ready review is repeated (AGENTS.md §2); where the decisions above say rename, the transfer applies. The project board is migrated with the script of barvak-lang/.github#128. Human decisions of 2026-12-21 on its second Ready review (https://github.com/barvak-lang/rfcs/issues/39#issuecomment-7928302538): B1 option (a), a step (0) at the start of the window exports and imports the board, and the final check imports that file again with `--map`; M1 to M7 as the review proposed, with M1 extended: the links are exported before the window, and the pilot with `.github` also checks that parent and blocked-by links with the other repositories are kept, and the window stops if they are lost; M7 option (a), the general rule for derived names goes in FR-1. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: Design fixes these names: the language is Barvak; the command-line tool is `barvak`, one binary with subcommands (for example `barvak run`), with no separate compiler binary (`barvakc`) for now; the source file extension is `.bvk`; the GitHub organization is `barvak-lang`, created by the human on 2026-12-21; the four repositories are transferred from `isthmos` to `barvak-lang`, so issues, pull requests, comments and history move with them (issue types are kept when the organization of destination has an issue type with the same name, and other issue types are removed, which is why Epic is created in `barvak-lang` first; whether labels, milestones, sub-issues, issue dependencies and project board items move or stay linked is not documented, and the RFC marks it unverified); the compiler repository `isthmos/isthmos` becomes `barvak-lang/barvak`, and the repositories `.github`, `rfcs` and `spec` keep their names; the domain is `barvak.dev`; `registry.barvak.dev` is reserved for a future package registry and has no service; the npm scope is `@barvak/*`; the VS Code Marketplace publisher is `barvak`; the runtime crate is `barvak-runtime`, published to crates.io only if needed; the project manifest is `barvak.toml`; the build directory is `.barvak/`; the MIME type is `text/x-barvak`; the Markdown code block info string is `barvak`; the language id is `barvak`. Any other name derived from Isthmos that this list does not name is renamed by replacing `isthmos` with `barvak` and keeping its case and separators (for example `isthmos_runtime` becomes `barvak_runtime`, `isthmos-cargo.lock` becomes `barvak-cargo.lock` and `IsthmosDate` becomes `BarvakDate`). Design shows each name next to the name it replaces.",
         "FR-2: Design states these rules: accepted RFCs, `docs/decisions/` and files under `reference/` are historical records and are not edited, and this RFC governs the names wherever they say Isthmos; closed issues and merged pull requests are not edited; new text, open issues, the registry and code use only the new names; the old names are not kept as aliases (no `isthmos` binary, no `.isthmos` extension, no `@isthmos` packages).",
         "FR-3: Design states the order of the change: reservations (barvak-lang/.github#125), this RFC, the language names in the compiler code, documents and synced files, the transfer window, the open issues, and local tools (folders and notes; the git remotes are updated in the window). Before the window: the issue type Epic is created in `barvak-lang` (Task already exists); the profile of `barvak-lang` gets its description and `barvak.dev`; the human copies the project board to `barvak-lang` in the GitHub interface; the board is exported to a backup file and imported into the copy with the script of barvak-lang/.github#128; every parent (sub-issue) link and blocked-by link of the issues of the four repositories is exported with `gh api` to a second backup file. The transfer window covers the four repositories `.github`, `spec`, `rfcs` and the compiler repository, and runs with no agent at work: (0) before the first transfer, the old board is exported to a new backup file (the window backup) and imported into the new board, again until an import makes no change, because the built-in workflows of the copied board may change a Status right after an item is added; (1) the human transfers `.github` first, as a pilot, and checks that its issues keep their types Task and Epic, their labels and milestones, their parent and blocked-by links, including the links with issues of the other three repositories, and their items on the new board; if any of these is lost, the window stops and the human decides before the other three repositories are transferred; (2) right after each transfer, before any push, the git remotes of that repository's local clone, of its worktrees and of the agent launcher are updated to `barvak-lang`; (3) the human transfers `spec`, `rfcs` and the compiler repository, which becomes `barvak`; (4) the human merges the four pull requests that change every reference to the organization that GitHub or a tool resolves or runs: `uses:`, `repository:`, the `github.repository` conditions, `gh` commands, git and Claude Code hooks, scripts, `projects:` in the issue forms (which point to the copied board in `barvak-lang`), templates and AGENTS.md; `.github` first; (5) the workflow that adds sub-issues to the board is set up again on the new board, because a copied project does not keep auto-add workflows. Text references in comments (for example `(barvak-lang/.github#25)`) are not part of the window; whether they keep working through the redirect is not documented (the documentation covers links only), so the RFC marks it unverified, and they are renewed with the text by the rename tasks for documents and open issues. The four pull requests of step (4) may be merged with the Protocol check failing only inside the window, from the first transfer until the check that ends the window passes, and only when every failing step fails because of a reference to `isthmos/` (the reusable workflow or the checkout of `isthmos/.github`, the `github.repository` conditions, or drift from the transferred `.github`); any other failure blocks the merge. The window ends with a check that: no reference to `isthmos/` of those kinds (resolved or run by GitHub or a tool) is left in the four repositories; an import of the window backup with `--map isthmos=barvak-lang --map isthmos/isthmos=barvak-lang/barvak` makes no change on the new board; the parent and blocked-by links match the link backup; and the transferred issues keep their types Task and Epic. After that check the old board is closed and kept as an archive, not deleted.",
         "FR-4: Design states what happens to the old name: the human keeps the organization `isthmos`, with no repositories, so nobody else can take the name and GitHub keeps redirecting links to the transferred repositories; accepted RFCs and closed issues keep working repository links. No repository or fork named `.github`, `spec`, `rfcs` or `isthmos` is ever created in `isthmos`, because creating a repository or fork at a previous location permanently deletes the redirects to the transferred repository. Whether API requests that use the old owner are redirected after a transfer is not documented: the RFC marks it unverified, including `gh api repos/isthmos/...` commands written in closed issues.",
         "FR-5: Motivation is this text, unchanged, as plain paragraphs (not quoted): \"Barvak takes its name from the Barva volcano and canton of Heredia, Costa Rica, where the project started. It is short, easy to say in English and Spanish, and free on GitHub (barvak-lang), npm (@barvak), the VS Code Marketplace and as barvak.dev.\" Alternatives is this text, unchanged, as plain paragraphs (not quoted): \"Keeping Isthmos; Ontara (GitHub organization and npm scope taken, and close to a pending software trademark, ONTORA); Ontyra (free, but close to the same trademark).\"",
         "FR-6: Examples shows the command `barvak run examples/hello/hello.bvk` and a file name with the `.bvk` extension, marked illustrative and not normative (`template.md`)."],
     nfr=["NFR-1: Every statement about how GitHub behaves when a repository is transferred (what moves with it, redirects of web links and git remotes, API requests with the old owner, issue types, project board items, reusable workflows and `actions/checkout`) cites its page on docs.github.com, mainly \"Transferring a repository\", with a link and the date checked, or is marked unverified. The RFC cites that issue types are kept only when the organization of destination has an issue type with the same name. Whether GitHub Actions follows the redirect for `uses: isthmos/.github/...` and `actions/checkout` with `repository: isthmos/.github` after a transfer is not documented: the RFC marks it unverified and assumes they fail. The RFC also cites the rule that permanently retires an old owner and repository name combination, and marks as unverified whether `isthmos/.github`, the only public repository, meets it.",
         "NFR-2: Design only: no syntax or semantics change, and no change to code, documents or the organization beyond the RFC file and its row in README.md."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: The RFC covers FR-1 to FR-6, and Motivation and Alternatives are the texts of FR-5 unchanged."],
     scope_out=["Changing code, documents, synced files, the registry or open issues", "Transferring or renaming any repository; changing the organizations `isthmos` or `barvak-lang`; copying or importing the project board", "Editing accepted RFCs, `docs/decisions/` or `reference/`"],
     interfaces=["text/NNNN-rename-to-barvak.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-rename-to-barvak.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-rename-to-barvak.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-rename-to-barvak.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
f=$(ls text/[0-9][0-9][0-9][0-9]-rename-to-barvak.md) && tr -s ' \\n' ' ' < "$f" | grep -qF 'Barvak takes its name from the Barva volcano and canton of Heredia, Costa Rica, where the project started.' && tr -s ' \\n' ' ' < "$f" | grep -qF 'Ontyra (free, but close to the same trademark).'; echo "texts=$?"   # AC-2 the texts of FR-5 (first and last sentence, line breaks ignored): texts=0
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree, and the decision comment comes after barvak-lang/.github#125 is closed), the content of AC-2 (FR-1 to FR-6, the texts of FR-5 unchanged), NFR-1 (GitHub statements with a link and the date checked, or marked unverified), the rendered Markdown on GitHub and every link.""")

task("F-REGISTRY1221B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-21: transfer to barvak-lang instead of an organization rename", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decision of 2026-12-21: the human created the organization `barvak-lang`, so the organization `isthmos` can no longer be renamed to it; the four repositories are transferred to `barvak-lang` instead, and `isthmos` is kept with no repositories, so it protects the old name and the redirects. The rename RFC task N-RFC (barvak-lang/rfcs#39) changes accordingly and goes back to Backlog for a new Ready review (AGENTS.md §2); N-RESERVE (barvak-lang/.github#125) changes its Context and Scope; the new task N-PROJECT (barvak-lang/.github#128) exports the project board to a backup file and imports it into the copy of the board in `barvak-lang`. N-PROJECT is not blocked by N-RFC (human decision of 2026-12-21): the script is neutral, and only running the import against a real board depends on the RFC, which is out of its scope.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: N-RFC (barvak-lang/rfcs#39: Context, FR-1, FR-3, FR-4 and NFR-1, the transfer instead of the organization rename), N-RESERVE (barvak-lang/.github#125: Context and Scope), the new task N-PROJECT (barvak-lang/.github#128) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "Copying the project board, creating the issue type Epic or transferring any repository", "The rename tasks that follow the RFC (a later registry task)"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["N-RFC", "N-RESERVE", "N-PROJECT", "F-REGISTRY1221B"]'))

task("N-PROJECT", ".github", "Foundations", "E-FOUND",
     "Script to export and import the roadmap project board", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Human decision of 2026-12-21: the four repositories are transferred from the organization `isthmos` to `barvak-lang` (rename RFC, barvak-lang/rfcs#39). The project board \"Isthmos Roadmap\" (project 1 of `isthmos`) holds the state of every issue: Status, Executor, Size, Priority, Start date and Target date. The human copies the board to `barvak-lang` in the GitHub interface; a copy keeps fields, views and workflows (except auto-add workflows) but not the items (docs.github.com, \"Copying an existing project\", checked 2026-12-21). The registry script cannot migrate the items: it adds items only when it creates issues and never writes Status. This task writes a neutral script that exports a board to a backup file and imports that file into another board, so it can run before the transfer window and again inside it. An organization project can include issues from any organization (docs.github.com, \"Adding items to your project\", checked 2026-12-21). Not blocked by barvak-lang/rfcs#39 (human decision of 2026-12-21): running the import against a real board belongs to the transfer window and is out of scope. On 2026-12-21 the board had 196 items, all issues (198 later that day). Human decisions of 2026-12-21 on its Ready review (https://github.com/barvak-lang/.github/issues/128#issuecomment-7928177588): B1 option (a), the CI `paths:` filter also lists the script and the test folder; B2, a `null` in the file clears a set field, with AC-8; M1 to M9 as the review proposed. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2). A copied board keeps its built-in workflows, which may change a Status right after `item-add`; a second `import` corrects it (the window in barvak-lang/rfcs#39 runs it until it makes no change).",
     fr=["FR-1: `scripts/roadmap-project-migrate.py` uses only the Python standard library and calls `gh` through `subprocess`, found on `PATH`, as `scripts/barvak-roadmap-setup.py` does.",
         "FR-2: `export --owner OWNER --project NUMBER --out FILE` writes one JSON object with the keys `owner`, `project` and `items`; `items` is a list ordered by `url`, and each item has the keys `url`, `status`, `executor`, `size`, `priority`, `start_date` and `target_date`, with `null` for an empty field and dates as `YYYY-MM-DD`. The keys map to the board fields `status`→Status, `executor`→Executor, `size`→Size, `priority`→Priority, `start_date`→Start date and `target_date`→Target date (`gh project item-list` returns them lowercase, as `start date` and `target date`, and leaves a key out when the field is empty). It reads all items and fields, with limits large enough for the board (for example `item-list --limit 500`, as in AGENTS.md §8, and `field-list --limit 100`). Running it twice on an unchanged board writes the same file. It makes no write call. An item that is a draft issue stops the export with an error and a non-zero exit code, and no file is written.",
         "FR-3: `import --owner OWNER --project NUMBER --in FILE [--map OLD=NEW ...]` first reads the fields of the target board and checks that every field of FR-2 exists and that every Status, Executor, Size and Priority value in the file is an option of its field, matched by name; if anything is missing it exits with a non-zero code before any write call. `--map OLD=NEW` replaces the prefix `https://github.com/OLD/` of an item URL with `https://github.com/NEW/` (OLD and NEW are `owner` or `owner/repo`; the longest match wins); both sides of a pair must have the same form, and an `OLD` given twice is an error; either error exits non-zero before any call to `gh`. It reads the items already on the target board, adds only the missing ones, and edits only the fields whose value differs from the file; a `null` in the file clears a field that is set, with `gh project item-edit --clear`, and dates are set with `--date YYYY-MM-DD`. `item-edit` takes the project node id (`--project-id`, from `gh project view NUMBER --owner OWNER --format json --jq .id`) and sets one field per call. Items on the target board that are not in the file are left unchanged and not counted. It prints how many items it added, how many it changed and how many it left unchanged; each item of the file falls in exactly one of these, and an item added and then given its fields counts as added only.",
         "FR-4: Tests in `tests/project-migrate/` use `unittest` and a fake `gh` executable put first on `PATH`, which answers from fixture data, keeps the board state in a temporary file, applies `item-add` and `item-edit` to it, and records every call; the AC-5 test may use the literal URLs of AC-5 as strings, with no board data. `.github/workflows/protocol-check-tests.yml` runs them with `python3 -m unittest discover -s tests/project-migrate`, like the other test folders, and its `paths:` filter also lists `tests/project-migrate/**` and `scripts/roadmap-project-migrate.py`."],
     nfr=["NFR-1: No real data in fixtures: the fake board uses invented issue URLs under a fake owner.",
          "NFR-2: Idempotent: running `import` again with the same file makes no write call; an import stopped halfway and run again ends in the same state."],
     ac=["AC-1: Against the fake `gh`, `export` writes the JSON of FR-2, ordered by `url`, with `null` for empty fields, and makes no write call; a draft issue makes it exit non-zero without writing the file.",
         "AC-2: Against a fake empty board, `import` adds every item of the file and sets its fields.",
         "AC-3: A second `import` with the same file makes no write call and reports every item as unchanged.",
         "AC-4: When a Status, Executor, Size or Priority value of the file is not an option of the target board, `import` exits non-zero and makes no write call.",
         "AC-5: `--map isthmos=barvak-lang --map isthmos/isthmos=barvak-lang/barvak` turns `https://github.com/isthmos/isthmos/issues/1` into `https://github.com/barvak-lang/barvak/issues/1` and `https://github.com/isthmos/spec/issues/2` into `https://github.com/barvak-lang/spec/issues/2`.",
         "AC-6: `export` against the real board (project 1 of `isthmos`, read only) writes as many items as `gh project view` reports at that moment.",
         "AC-7: Each of AC-1 to AC-5, AC-8 and AC-9 has at least one test whose name starts with `test_ac<n>_`, and the CI workflow runs the folder and lists `tests/project-migrate/**` and `scripts/roadmap-project-migrate.py` in its `paths:` filter.",
         "AC-8: Against a fake board where an item has Size and Start date set and the file has them `null`, `import` makes exactly one `item-edit --clear` call per field, and a second run makes no write call.",
         "AC-9: When the fake `gh` fails the Nth write call, `import` exits non-zero; a second run with a working fake ends with the same board as one clean run, and a third run makes no write call."],
     scope_out=["Running `import` against a real board (the transfer window, barvak-lang/rfcs#39)", "Copying the board, its views or its workflows", "Changing the registry or the schedule script"],
     interfaces=["scripts/roadmap-project-migrate.py", "tests/project-migrate/**", ".github/workflows/protocol-check-tests.yml (one step that runs tests/project-migrate, and `tests/project-migrate/**` and `scripts/roadmap-project-migrate.py` added to `paths:`)"],
     verify="""python3 -m unittest discover -s tests/project-migrate 2>&1 | tail -1   # AC-1 to AC-5, AC-8 and AC-9: OK
for n in 1 2 3 4 5 8 9; do grep -rqE "def test_ac${n}_" tests/project-migrate || echo "missing test_ac${n}_"; done; w=.github/workflows/protocol-check-tests.yml; grep -q 'unittest discover -s tests/project-migrate' $w && grep -qF 'tests/project-migrate/**' $w && grep -qF 'scripts/roadmap-project-migrate.py' $w; echo "tests=$?"   # AC-7: no "missing" line, tests=0
out=$(mktemp) && python3 scripts/roadmap-project-migrate.py export --owner isthmos --project 1 --out "$out" && python3 -c 'import json, sys; print(len(json.load(open(sys.argv[1]))["items"]))' "$out" && gh project view 1 --owner isthmos --format json --jq .items.totalCount; rm -f "$out"   # AC-6: the two numbers are equal (needs gh)""")

task("F-REGISTRY1221C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-21: N-RFC and N-PROJECT after their Ready reviews", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The second Ready review of N-RFC (barvak-lang/rfcs#39, https://github.com/barvak-lang/rfcs/issues/39#issuecomment-7928302538) and the Ready review of N-PROJECT (barvak-lang/.github#128, https://github.com/barvak-lang/.github/issues/128#issuecomment-7928177588) found both not ready. Human decisions of 2026-12-21: for barvak-lang/rfcs#39, B1 option (a) and M1 to M7 as proposed, with the pilot also checking parent and blocked-by links with the other repositories, and M7 option (a); for barvak-lang/.github#128, B1 option (a), B2 with AC-8, and M1 to M9 as proposed. The edits only apply what the reviews asked for, so neither review is repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: N-RFC (barvak-lang/rfcs#39: Context, FR-1, FR-3, FR-4, NFR-1 and Scope) and N-PROJECT (barvak-lang/.github#128: Context, FR-2 to FR-4, AC-7 to AC-9, Interfaces and Verification), after their Ready reviews, and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "The rename tasks that follow the RFC (a later registry task)"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["N-RFC", "N-PROJECT", "F-REGISTRY1221C"]'))

task("F-REGISTRY1222A", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-22: the Barvak rename tasks", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). RFC 0015 (barvak-lang/rfcs#39) was accepted on 2026-12-22 (https://github.com/barvak-lang/rfcs/pull/40#issuecomment-7932355028), so the rename tasks that follow it are added now (human decision of 2026-12-21). Human decisions of 2026-12-22 on the proposal of these tasks: text references to the organization in documents are renewed after the transfer window (N-REFS and its three copies), because before the transfer a reference to `barvak-lang` does not resolve (Q1 option (a)); the open issues are updated once, after the window (N-ISSUES, Q2 option (a)); the links are backed up and checked with a tested script (N-LINKS, Q3 option (a)); the registry and schedule scripts are renamed to `barvak-roadmap-*.py` in N-ISSUES, not in the window, so the pull requests of the window stay minimal, and their `ORG`, `PROJECT` and repository names change there too, so the final check of the window excludes them (Q4); the copied board is named \"Barvak Roadmap\" (Q5); N-CODE adds a CHANGELOG entry and leaves the existing entries as written; one Ready review covers the three copies of N-DOCS, one covers the four N-ORG-PREP tasks, and every other task has its own.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new tasks N-CODE, N-DOCS, N-DOCS-SPEC, N-DOCS-RFCS, N-DOCS-ISTHMOS, N-LINKS, N-PREP, N-ORG-PREP-GITHUB, N-ORG-PREP-SPEC, N-ORG-PREP-RFCS, N-ORG-PREP-ISTHMOS, N-WINDOW, N-ISSUES, N-REFS, N-REFS-SPEC, N-REFS-RFCS, N-REFS-ISTHMOS and N-LOCAL, with their dependencies, and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it adds, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it adds.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "Changing existing tasks other than through the dependencies of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it adds.""".replace("KEYS", '["N-CODE", "N-DOCS", "N-DOCS-SPEC", "N-DOCS-RFCS", "N-DOCS-ISTHMOS", "N-LINKS", "N-PREP", "N-ORG-PREP-GITHUB", "N-ORG-PREP-SPEC", "N-ORG-PREP-RFCS", "N-ORG-PREP-ISTHMOS", "N-WINDOW", "N-ISSUES", "N-REFS", "N-REFS-SPEC", "N-REFS-RFCS", "N-REFS-ISTHMOS", "N-LOCAL", "F-REGISTRY1222A"]'))

task("F-REGISTRY1222B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-22: the first Ready reviews of the Barvak rename tasks", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready reviews of 2026-12-22 of N-CODE (barvak-lang/barvak#117, https://github.com/barvak-lang/barvak/issues/117#issuecomment-7936588112, Not ready), N-DOCS (barvak-lang/.github#134, https://github.com/barvak-lang/.github/issues/134#issuecomment-7936604218, Not ready) and N-LINKS (barvak-lang/.github#135, https://github.com/barvak-lang/.github/issues/135#issuecomment-7936631463, Ready) asked for changes. Human decisions of 2026-12-22: N-CODE B1, AC-3 counts deleted CHANGELOG lines with `git diff --numstat`; N-CODE M1 and N-DOCS B2, the filters remove the organization references from each line before looking for `isthmos`, with a pattern that does not take `.isthmos/` paths or `@isthmos/` packages for organization references, also in the copies N-DOCS-SPEC and N-DOCS-RFCS (approved addition), and N-DOCS AC-1 also leaves out the project line of AGENTS.md §3; N-DOCS B1 option (a), the compiler repository name, the board name and the organization display name in `docs/CONTEXT.md` change in N-REFS; N-DOCS M1, only the names already in `docs/CONTEXT.md` plus one line with the reservation positions; N-LINKS M1 with the GraphQL fields `parent` and `blockedBy` and `totalCount`, M2 and M3 as the review proposed. These edits only apply what the reviews asked for, so none is repeated (AGENTS.md §2); N-DOCS-SPEC, N-DOCS-RFCS and N-REFS have not been reviewed yet.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: N-CODE (Context, AC-3 and the AC-2 filter in Verification), N-DOCS (Context, FR-2, FR-3, AC-1 and its filter), N-DOCS-SPEC and N-DOCS-RFCS (the AC-3 filter), N-LINKS (Context, FR-2, NFR-2 and AC-1), N-REFS (FR-1) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "Ready reviews of the tasks not yet reviewed"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1222A"][0]["verify"].replace('["N-CODE", "N-DOCS", "N-DOCS-SPEC", "N-DOCS-RFCS", "N-DOCS-ISTHMOS", "N-LINKS", "N-PREP", "N-ORG-PREP-GITHUB", "N-ORG-PREP-SPEC", "N-ORG-PREP-RFCS", "N-ORG-PREP-ISTHMOS", "N-WINDOW", "N-ISSUES", "N-REFS", "N-REFS-SPEC", "N-REFS-RFCS", "N-REFS-ISTHMOS", "N-LOCAL", "F-REGISTRY1222A"]', '["N-CODE", "N-DOCS", "N-DOCS-SPEC", "N-DOCS-RFCS", "N-LINKS", "N-REFS", "F-REGISTRY1222B"]').replace("implementing none of the tasks it adds", "implementing none of the tasks it changes"))

task("F-REGISTRY1222C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-22: the Ready reviews of N-ORG-PREP, N-ISSUES, N-REFS and N-LOCAL", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-22 on the Ready reviews of the four N-ORG-PREP tasks (https://github.com/barvak-lang/.github/issues/137#issuecomment-7937430062, Not ready), the copies of N-DOCS (https://github.com/barvak-lang/rfcs/issues/41#issuecomment-7937301674, M1 for rfcs#41), N-ISSUES (https://github.com/barvak-lang/.github/issues/139#issuecomment-7937463177, Not ready), N-REFS (https://github.com/barvak-lang/.github/issues/140#issuecomment-7937524351, Not ready) and N-LOCAL (https://github.com/barvak-lang/.github/issues/141#issuecomment-7937517797, Not ready). N-ORG-PREP: B1 option (a), the bodies keep `Closes isthmos/...` until the window and the human edits them in step 4, which N-WINDOW FR-6 now describes, with the Context of N-ORG-PREP-GITHUB corrected; M1 to M4 as the review proposed; the Definition of done items that do not apply to a copy are marked not applicable (copy only), also in N-DOCS-RFCS. N-ISSUES: the registry keys do not change (the suffix `-ISTHMOS` stays, an exception to the rule for derived names), no closed issue is edited and the Verification proves it from a timestamp taken right before the first write; M1, M2, M4 and M5 as proposed; M3 and the label and milestone descriptions that name the language, applied by the human right after N-ISSUES is merged. N-REFS: B1 option (a), M1 option (a) and M2. N-LOCAL: B1 option (a), B2, M2 to M5; M1, the agent launcher already accepts `isthmos` and `barvak`, so step 2 of N-WINDOW changes only the remotes. A-XREVIEW (barvak-lang/.github#28): its body named the old title of barvak-lang/.github#22, renamed in the registry of 2026-12-16 (barvak-lang/.github#82) without an update of #28; it is applied again from the registry. These edits only apply what the reviews asked for, so none is repeated (AGENTS.md §2); N-WINDOW has not been reviewed yet and is reviewed after this task is merged.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: N-ORG-PREP-GITHUB, N-ORG-PREP-SPEC, N-ORG-PREP-RFCS and N-ORG-PREP-ISTHMOS (Context, FR-4, FR-6, AC-1, AC-4, NFR and Verification), N-DOCS-RFCS (Context), N-WINDOW (Context, FR-4, FR-6, Scope and Interfaces), N-ISSUES (Context, FR-1 to FR-4, AC-4, AC-6, AC-7, Scope, Interfaces and Verification), N-REFS (Context, FR-1, FR-2, AC-1, Scope, Interfaces and Verification), N-LOCAL (rewritten), A-XREVIEW (applied again, no registry change) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1", "The Ready review of N-WINDOW (after this task is merged)", "Label and milestone descriptions on GitHub (after N-ISSUES)"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1222B"][0]["verify"].replace('["N-CODE", "N-DOCS", "N-DOCS-SPEC", "N-DOCS-RFCS", "N-LINKS", "N-REFS", "F-REGISTRY1222B"]', '["N-ORG-PREP-GITHUB", "N-ORG-PREP-SPEC", "N-ORG-PREP-RFCS", "N-ORG-PREP-ISTHMOS", "N-DOCS-RFCS", "N-WINDOW", "N-ISSUES", "N-REFS", "N-LOCAL", "A-XREVIEW", "F-REGISTRY1222C"]'))

task("F-REGISTRY1222D", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-22: the Ready reviews of N-WINDOW, N-PREP and the N-REFS copies", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-22 on the Ready reviews of N-WINDOW (barvak-lang/.github#138, https://github.com/barvak-lang/.github/issues/138#issuecomment-7938155072, Not ready), N-PREP (barvak-lang/.github#136, https://github.com/barvak-lang/.github/issues/136#issuecomment-7938135604, Ready), N-REFS-SPEC (barvak-lang/spec#53, Ready), N-REFS-RFCS (barvak-lang/rfcs#43, Not ready) and N-REFS-ISTHMOS (barvak-lang/barvak#120, Ready). N-WINDOW: B1 option (a) with an adjustment, the full command of every check, the board checked with `import` only in the pilot and in the final check, and after each later transfer only the link check with the `--map` pairs of the repositories already transferred and the issue list of the repository just moved; M1 to M6 as the review proposed, with M2 as decided (the body edit is the new event, close and reopen if no check runs, never \"Re-run jobs\", a GraphQL query for the link) and M3 as decided (the Status of N-WINDOW set before step 0, no board field changed until the final check except by \"Item closed\"). N-PREP: M1, AC-1 also checks the description and color of Epic; M2 option (a), if the count differs or `check` reports differences, the board and the links are exported again and the import and check are repeated, at most twice, then the stop rule; FR-1 adds the precondition of N-WINDOW that no agent is at work. N-REFS-RFCS: B1 option (a), every RFC under `text/` is excluded, the withdrawn RFC 0006 included; M1, the Definition of done item about RFCs is not applicable (copy only). N-REFS-ISTHMOS M1: the bare repository slug, such as the heading after the end marker of AGENTS.md, becomes `barvak-lang/<name>`; spec and rfcs have the same heading, so the three copies say it. These edits only apply what the reviews asked for, so none is repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: N-WINDOW (Context, FR-1 to FR-6, FR-8, FR-9, AC-2, AC-3, AC-5, AC-6 and Verification), N-PREP (Context, FR-1, FR-6, AC-1 and Verification), N-REFS-SPEC, N-REFS-RFCS and N-REFS-ISTHMOS (Context and FR-2; for N-REFS-RFCS also AC-2, Scope and Interfaces) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1222C"][0]["verify"].replace('["N-ORG-PREP-GITHUB", "N-ORG-PREP-SPEC", "N-ORG-PREP-RFCS", "N-ORG-PREP-ISTHMOS", "N-DOCS-RFCS", "N-WINDOW", "N-ISSUES", "N-REFS", "N-LOCAL", "A-XREVIEW", "F-REGISTRY1222C"]', '["N-WINDOW", "N-PREP", "N-REFS-SPEC", "N-REFS-RFCS", "N-REFS-ISTHMOS", "F-REGISTRY1222D"]'))

task("F-REGISTRY1222E", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-22: the visual identity tasks, F-PROFILE and F-COMMUNITY", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-22: the visual identity of Barvak is approved and gets two tasks, one per repository (N-BRAND and N-BRAND-VSCODE); F-PROFILE (barvak-lang/.github#12) uses its logo, does not link to the private repositories or the board until they are public, and corrects the address of the organization page, which N-ISSUES left without `-lang`; F-COMMUNITY (barvak-lang/.github#8) takes its contact address from the human, because the project does not control `barvak.dev`, and names the board without a link. The four Ready reviews of the same day (barvak-lang/.github#155, #12 and barvak-lang/barvak#124: Ready; barvak-lang/.github#8: Not ready) and the human decisions on them are applied in the same branch: their minor findings, the rule that L-VSCODE and N-BRAND-VSCODE never run at the same time, also in L-VSCODE (barvak-lang/barvak#52), option (a) for B1 and B2 of F-COMMUNITY, a public mail provider accepted for its contact address if the account belongs to the project, and, in N-BRAND, that the identity replaces the Isthmos logos of `docs/CONTEXT.md` §6. These edits only apply what the reviews and the human asked for, so the reviews are not repeated (AGENTS.md §2).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new tasks N-BRAND and N-BRAND-VSCODE, F-PROFILE (Context, FR-1, FR-2, AC-1 to AC-3, Scope, Dependencies and Verification), F-COMMUNITY (Context, FR-1 to FR-3, AC-2 to AC-5 and Verification), L-VSCODE (Context) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it adds or changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it adds or changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1222D"][0]["verify"].replace('["N-WINDOW", "N-PREP", "N-REFS-SPEC", "N-REFS-RFCS", "N-REFS-ISTHMOS", "F-REGISTRY1222D"]', '["N-BRAND", "N-BRAND-VSCODE", "F-PROFILE", "F-COMMUNITY", "L-VSCODE", "F-REGISTRY1222E"]'))

task("F-REGISTRY1223A", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-23: one license task per repository", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). F-LICENSE (barvak-lang/.github#7) covered four repositories, and one issue cannot be closed by four pull requests. Human decisions of 2026-12-23: F-LICENSE covers only .github and its executor becomes Agent; spec, rfcs and barvak get their own tasks (F-LICENSE-SPEC, F-LICENSE-RFCS and F-LICENSE-BARVAK); the copyright holder is \"The Barvak Authors\"; there is no NOTICE file; the images of the visual identity are excepted from Apache-2.0; and the MIT text of Langium is linked at a fixed commit. The four license tasks stay in Backlog until the human approves moving them to Ready.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: F-LICENSE (all sections and the executor), the new tasks F-LICENSE-SPEC, F-LICENSE-RFCS and F-LICENSE-BARVAK, and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it adds or changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it adds or changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1222E"][0]["verify"].replace('["N-BRAND", "N-BRAND-VSCODE", "F-PROFILE", "F-COMMUNITY", "L-VSCODE", "F-REGISTRY1222E"]', '["F-LICENSE", "F-LICENSE-SPEC", "F-LICENSE-RFCS", "F-LICENSE-BARVAK", "F-REGISTRY1223A"]'))

task("F-REGISTRY1223B", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-23: governance, trademark and the license tasks", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-23: F-GOVERNANCE (barvak-lang/.github#11) will record in documents a governance model that is proposed and waits for the written agreement of Meddyg, its executor becomes Agent and F-LICENSE blocks it; the trademark check moves to the new task F-TRADEMARK (Human); the Context of the four license tasks no longer says that the copyright holder waits for F-GOVERNANCE; sponsorship is added to F-GOVERNANCE; and the findings of the Ready reviews of the four license tasks are applied: B1 (AC-3 could not pass before the merge) in the four, and M1 (option a) and M2 in F-LICENSE-BARVAK.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: F-GOVERNANCE (all sections, the executor and the dependency), the new task F-TRADEMARK, the Context, AC-3 and Verification of F-LICENSE, F-LICENSE-SPEC, F-LICENSE-RFCS and F-LICENSE-BARVAK, also FR-4, AC-1, Scope and Interfaces of F-LICENSE-BARVAK, and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it adds or changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it adds or changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223A"][0]["verify"].replace('["F-LICENSE", "F-LICENSE-SPEC", "F-LICENSE-RFCS", "F-LICENSE-BARVAK", "F-REGISTRY1223A"]', '["F-GOVERNANCE", "F-TRADEMARK", "F-LICENSE", "F-LICENSE-SPEC", "F-LICENSE-RFCS", "F-LICENSE-BARVAK", "F-REGISTRY1223B"]'))

task("F-REGISTRY1223C", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-23: the fn and operators RFC, and the Ready reviews of spec#17 and rfcs#11", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-23: the new task R-EXPRSYNTAX (barvak-lang/rfcs#48), an RFC that comes from a pilot of the syntax test and blocks chapters 01 to 04, 06 and 07 and R-DIAG; the findings of the Ready reviews of S-MVP (two reviews), R-DIAG and R-EXPRSYNTAX are applied, and S-MVP lists as pending what that RFC decides; and `valueset` is a keyword implemented in v0.1 in S-LEX (RFC 0014).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new task R-EXPRSYNTAX; S-MVP and R-DIAG (Context, FRs, ACs, Verification and, in R-DIAG, NFR-1, Interfaces and the dependency); FR-2 of S-LEX; the dependency on R-EXPRSYNTAX of S-LEX, S-TYPES, S-FLOW, S-FUNC, S-MOD and S-TEST; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it adds or changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it adds or changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223B"][0]["verify"].replace('["F-GOVERNANCE", "F-TRADEMARK", "F-LICENSE", "F-LICENSE-SPEC", "F-LICENSE-RFCS", "F-LICENSE-BARVAK", "F-REGISTRY1223B"]', '["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]'))

task("F-REGISTRY1223D", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-23: what RFC 0016 changes in the open tasks", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md) lists the roadmap issues it changes, and a human approved the texts. barvak-lang/spec#17 is closed, so the new task S-MVPRFC16 updates MVP.md. The new task R-COLLCHANGE is an RFC for three gaps found while preparing chapters 01 and 02. The table of that RFC says that barvak-lang/spec#24, barvak-lang/barvak#50 and barvak-lang/barvak#60 need no change.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new tasks C-FN, S-MVPRFC16 and R-COLLCHANGE; the FRs of S-LEX, S-TYPES, S-FLOW, S-FUNC, S-ASYNC, G-DECL, G-FUNC, G-OPS, G-FLOW, V-TYPES, V-MATCH, X-CODEGEN and X-STDLIB; the Context of S-LEX, S-TYPES, S-FLOW, S-FUNC, S-ERR, S-TEST and X-STDLIB; in R-DIAG, Context, FR-3, FR-5, AC-3 and Verification; the ACs and Verification of S-LEX; the FRs, ACs and Interfaces of C-INDENT; AC-4 of T-SYNTAX, which receives the FHIR review of chapter 01; the dependency of S-LEX and S-TYPES on S-MVPRFC16, of S-TYPES on R-COLLCHANGE and of C-INDENT on C-FN; and the entry of this task.",
         "FR-2: `docs/CONTEXT.md` uses the keyword of RFC 0016: `fn(item: T) -> bool: ...` in \"Syntax\"; `fn` for free functions, with `(RFC 0016)`; and `async fn` in \"Concurrency (v0.2)\". Nothing else changes in that file.",
         "FR-3: The pull request changes only the registry and those lines: no creation mode and no AGENTS.md; it implements none of the tasks it adds or changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py` and `docs/CONTEXT.md`, and `docs/CONTEXT.md` has no `function` as a keyword.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it adds or changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)", "docs/CONTEXT.md (the three lines of FR-2)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["C-FN", "S-MVPRFC16", "R-COLLCHANGE", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-ERR", "S-TEST", "S-ASYNC", "C-INDENT", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "V-TYPES", "V-MATCH", "X-CODEGEN", "X-STDLIB", "R-DIAG", "T-SYNTAX", "F-REGISTRY1223D"]').replace("# AC-2: prints only scripts/barvak-roadmap-setup.py", "# AC-2: prints only docs/CONTEXT.md and scripts/barvak-roadmap-setup.py\ngit grep -nE '`(async )?function[(` ]' -- docs/CONTEXT.md; echo \"old=$?\"   # AC-2: prints only old=1"))

task("F-REGISTRY1223E", ".github", "Foundations", "E-FOUND",
     "Record the reviews of rfcs#50, barvak#30 and barvak#130, two new tasks and what RFC 0017 changes (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The third Ready review of R-COLLCHANGE (barvak-lang/rfcs#50) gave four minor findings, and no task checked the names that FR-5 of chapter 01 protects (barvak-lang/spec#19). A human approved the texts of both on 2026-12-23. On the same day a human approved the texts of the Ready review of C-INDENT (barvak-lang/barvak#30) and its addendum, with option (a) of D1 to D4, and decided to record them here instead of in another task. Also on that day a human approved the texts of the Ready review of C-LEXICAL (barvak-lang/barvak#130), with option (a) of D1, and accepted RFC 0017 (barvak-lang/rfcs#51), whose changes to the open tasks are recorded here because they touch the same entries.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: FR-2 and FR-3 of R-COLLCHANGE; FR-3, FR-4, AC-3 and the dependencies of V-RULES on G-FLOW, G-LOOPS, G-ERR, G-MOD and G-VALUESET; FR-9, FR-11 and FR-12 of S-LEX (barvak-lang/spec#19), with the rules that the reviews of barvak-lang/spec#61 and barvak-lang/barvak#30 found missing; the Context, FR-1 to FR-3, ACs, Interfaces and Verification of C-INDENT; FR-3 of G-DECL; the new task C-LEXICAL (barvak-lang/barvak#130), and its dependency in G-DECL, G-FUNC, G-OPS, G-FLOW, G-LOOPS, G-COLL, G-ERR, G-MOD, G-TEST and G-VALUESET; the texts of the two Ready reviews of C-LEXICAL, and FR-3 of G-VALUESET; the new task S-LEXRFC17 (barvak-lang/spec#62), with the texts of its Ready review, which blocks C-LEXICAL and T-SYNTAX; what RFC 0017 changes in C-LEXICAL, S-TYPES, S-FLOW, S-FUNC, S-ERR, S-TEST, T-SYNTAX, G-DECL, G-FUNC, G-OPS, G-FLOW, G-LOOPS, G-COLL, G-ERR, G-TEST, V-TYPES, X-CODEGEN, X-STDLIB, L-VSCODE and R-DIAG; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["R-COLLCHANGE", "V-RULES", "S-LEX", "C-INDENT", "C-LEXICAL", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-ERR", "G-MOD", "G-TEST", "G-VALUESET", "S-LEXRFC17", "S-TYPES", "S-FLOW", "S-FUNC", "S-ERR", "S-TEST", "T-SYNTAX", "V-TYPES", "X-CODEGEN", "X-STDLIB", "L-VSCODE", "R-DIAG", "F-REGISTRY1223E"]'))

task("F-REGISTRY1223F", ".github", "Foundations", "E-FOUND",
     "Record the split of barvak#42, the parser messages task, the end of a function and the review of rfcs#11 (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1223E"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). RFC 0017 took V-TYPES (barvak-lang/barvak#42) from 2 to 6 requirements. On 2026-12-23 a human approved its split in two tasks and the small task C-MESSAGES, and decided what happens at the end of a function that returns a value, also with a `while true`. On the same day a human approved the texts of the second Ready review of R-DIAG (barvak-lang/rfcs#11), a new requirement there about `while true`, and that X-CODEGEN (barvak-lang/barvak#47) waits for V-MATCH (barvak-lang/barvak#45).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new task V-CHANGES, with FR-3 to FR-6 of V-TYPES and the end of a function; the FRs and dependencies of V-TYPES; the dependencies of X-CODEGEN on V-CHANGES and V-MATCH; FR-1 of S-FUNC, with the end of a function; the new task C-MESSAGES; R-DIAG, with the texts of its second Ready review, its dependency on R-COLLCHANGE, and FR-6 and AC-4 about `while true` and the end of a block; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["V-TYPES", "V-CHANGES", "X-CODEGEN", "S-FUNC", "C-MESSAGES", "R-DIAG", "F-REGISTRY1223F"]'))

task("F-REGISTRY1224C", ".github", "Foundations", "E-FOUND",
     "Record the decisions on chapters 06 and 07 and RFC 0018 (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready review of S-MOD (barvak-lang/spec#24) found points that no RFC decides, four that only needed text and a Verification that passes on an empty chapter. A human decided them on 2026-12-24, and also which files are the program of a command. The same day a human decided the points of the Ready review of S-TEST (barvak-lang/spec#25), accepted RFC 0018 (barvak-lang/rfcs#11), and approved the task V-MODULES; these changes touch the same lines, so they are here too.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-MOD, with the texts of its Ready review, the files of the program in FR-3 and FR-4, the links of MVP.md in FR-9 and four dependencies; FR-2 of S-FUNC, which links to chapter 06; S-TEST, with the texts of its Ready review; the new task V-MODULES; G-TEST, G-ERR, G-MOD, V-TYPES, V-RAISES, S-ERR and S-PKG, with what those decisions change; X-CODEGEN, X-STDLIB and X-CLI, with the changes that RFC 0018 asks for, and in X-CODEGEN also the project directory and V-MODULES as a blocker; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["S-MOD", "S-FUNC", "S-TEST", "S-ERR", "S-PKG", "G-MOD", "G-TEST", "G-ERR", "V-TYPES", "V-RAISES", "V-MODULES", "X-CODEGEN", "X-STDLIB", "X-CLI", "F-REGISTRY1224C"]'))

task("F-REGISTRY1224D", ".github", "Foundations", "E-FOUND",
     "Record the decisions on chapters 03 and 04, `barvak.toml` and two RFC tasks (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224C"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human decided on 2026-12-24 the points of the Ready reviews of S-FLOW (barvak-lang/spec#21) and S-FUNC (barvak-lang/spec#22), with what they change in other tasks; that a `barvak.toml` marks the root of the project when a command receives a file; and a task for the lints that RFC 0018 (barvak-lang/rfcs#11) leaves open.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-FLOW and S-FUNC, with the texts of their Ready reviews; S-MOD, with `barvak.toml` and symbolic links in FR-3 and one more link in FR-9; S-TEST, with when two descriptions are the same in FR-1 and what a failure shows in FR-7; G-FUNC, G-OPS, G-FLOW and G-LOOPS, with the forms that they add and narrower criteria; G-ERR, with the complete examples of chapters 03, 04 and 07 and the grammar tasks that it waits for; V-TYPES, V-MATCH, V-CHANGES, V-LITERALS, V-MODULES and X-CLI, with the rules that no task checked, and in X-CLI the description of each test in the results; R-COLLLIT, which also decides the Rust form of `in`, default values and named arguments; the new task R-PERFLINTS; X-CODEGEN, with the project directory and R-PERFLINTS as a blocker; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-ERR", "V-TYPES", "V-MATCH", "V-CHANGES", "V-LITERALS", "V-MODULES", "X-CLI", "R-COLLLIT", "R-PERFLINTS", "X-CODEGEN", "F-REGISTRY1224D"]'))

task("F-REGISTRY1224E", ".github", "Foundations", "E-FOUND",
     "Record the decisions on chapter 05 (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224D"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human decided on 2026-12-24 the points of the Ready review of S-ERR (barvak-lang/spec#23, https://github.com/barvak-lang/spec/issues/23#issuecomment-8044374344), with option (a) in B1 to B8, and approved what it changes in other tasks. The human also decided that G-ERR waits for G-MOD and G-VALUESET, because the examples that it parses use `import` and `valueset`.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-ERR, with the texts of its Ready review; G-ERR, with the new forms of `error` and `raise`, a narrower AC-2, and G-MOD and G-VALUESET as blockers; V-RAISES, with the rules on errors and contracts that no task checked; V-TYPES, which waits for G-ERR; V-CHANGES, with what it suggests for an error that is built and not raised; R-COLLLIT, which also decides the Rust form of `raise` with a value; X-CODEGEN, which names it; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224D"][0]["verify"].replace('["S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-ERR", "V-TYPES", "V-MATCH", "V-CHANGES", "V-LITERALS", "V-MODULES", "X-CLI", "R-COLLLIT", "R-PERFLINTS", "X-CODEGEN", "F-REGISTRY1224D"]', '["S-ERR", "G-ERR", "V-RAISES", "V-TYPES", "V-CHANGES", "R-COLLLIT", "X-CODEGEN", "F-REGISTRY1224E"]'))

task("F-REGISTRY1224F", ".github", "Foundations", "E-FOUND",
     "Record the decisions on the lint gate RFC and on `print` (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224E"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human decided on 2026-12-24 the points of the Ready review of R-PERFLINTS (barvak-lang/rfcs#54, https://github.com/barvak-lang/rfcs/issues/54#issuecomment-8045064999): option (a) in D1 and D2, option (b) in D3, with the text of the note of that review for AC-1, and B2 and m1 to m3. The human also decided that `print` accepts at least `str` and `int`.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: R-PERFLINTS, with the texts of its Ready review; R-COLLLIT, whose AC-2 also names the `allow` list of R-PERFLINTS; X-STDLIB, with the types that `print` accepts at least; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224E"][0]["verify"].replace('["S-ERR", "G-ERR", "V-RAISES", "V-TYPES", "V-CHANGES", "R-COLLLIT", "X-CODEGEN", "F-REGISTRY1224E"]', '["R-PERFLINTS", "R-COLLLIT", "X-STDLIB", "F-REGISTRY1224F"]'))

task("F-REGISTRY1224G", ".github", "Foundations", "E-FOUND",
     "Record the decisions on dead `except` blocks, anonymous functions and the RFC of literals and calls (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224F"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human decided on 2026-12-24 that an `except` is an error when its error cannot leave the body of its `try`, and that the end of the indented block of an anonymous function that returns a value cannot be reached. The human also approved the Ready review of R-COLLLIT (barvak-lang/rfcs#52, https://github.com/barvak-lang/rfcs/issues/52#issuecomment-8045398638): option (a) in D1 and D2, B1 to B3 and m1 to m5.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-ERR and V-RAISES, with the rule on `except`; S-FUNC and V-CHANGES, with the rule on anonymous functions; R-COLLLIT, with the texts of its Ready review, and X-CODEGEN, whose FR-1 also names the value of an error; the new task S-TESTTRY; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224F"][0]["verify"].replace('["R-PERFLINTS", "R-COLLLIT", "X-STDLIB", "F-REGISTRY1224F"]', '["S-ERR", "V-RAISES", "S-FUNC", "V-CHANGES", "R-COLLLIT", "X-CODEGEN", "S-TESTTRY", "F-REGISTRY1224G"]'))

task("F-REGISTRY1224H", ".github", "Foundations", "E-FOUND",
     "Record the decisions on the syntax test and on accepting the chapters (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224G"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human approved on 2026-12-24 the Ready review of T-SYNTAX (barvak-lang/spec#37, https://github.com/barvak-lang/spec/issues/37#issuecomment-8047617921): option (c) in D1, option (b) in D2 to D5, D7 and D8, the language of the participant and only notes in D6, B1 to B3 and m1 to m5. The human also approved two new tasks.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: T-SYNTAX, with the texts of its Ready review; the new tasks S-EXAMPLES, for the sentence on examples, and S-ACCEPT, which accepts chapters 05 to 07; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224G"][0]["verify"].replace('["S-ERR", "V-RAISES", "S-FUNC", "V-CHANGES", "R-COLLLIT", "X-CODEGEN", "S-TESTTRY", "F-REGISTRY1224G"]', '["T-SYNTAX", "S-EXAMPLES", "S-ACCEPT", "F-REGISTRY1224H"]'))

task("F-REGISTRY1224I", ".github", "Foundations", "E-FOUND",
     "Record the decisions on imports and visible names, and what RFC 0019 changes in two tasks (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224H"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human approved on 2026-12-24 the Ready review of G-MOD (barvak-lang/barvak#39, https://github.com/barvak-lang/barvak/issues/39#issuecomment-8047785708): option (a) in D1 and D2, option (b) in D3, B1 to B5 and m1 to m5. The same day a human accepted RFC 0019 (https://github.com/barvak-lang/rfcs/pull/55#issuecomment-8048045962), which lists what changes in two tasks.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: G-MOD, with the texts of its Ready review; the new task V-NAMES, which V-TYPES, V-RULES and V-MODULES wait for; the notes of that review in G-DECL, G-ERR, V-RULES, V-MODULES and X-CLI; the new task S-MVPNAMES, for the link in MVP.md; what RFC 0019 changes in X-CODEGEN and R-COLLLIT; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224H"][0]["verify"].replace('["T-SYNTAX", "S-EXAMPLES", "S-ACCEPT", "F-REGISTRY1224H"]', '["G-MOD", "V-NAMES", "V-TYPES", "V-RULES", "V-MODULES", "G-DECL", "G-ERR", "X-CLI", "S-MVPNAMES", "X-CODEGEN", "R-COLLLIT", "F-REGISTRY1224I"]'))

task("F-REGISTRY1224J", ".github", "Foundations", "E-FOUND",
     "Record the decisions on captured variables and on the sentence about examples (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224I"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). On 2026-12-24 a human decided how the Rust of a captured variable is written, a point that the agent of barvak-lang/rfcs#52 found and left open. The same day a human approved the two minor points of the Ready review of S-EXAMPLES (barvak-lang/spec#71, https://github.com/barvak-lang/spec/issues/71#issuecomment-8048271977).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: FR-10 and AC-8 of R-COLLLIT, with its Context and its FR-8; one command more in the Verification of T-SYNTAX; the item on code examples in the definition of done of the open tasks of barvak-lang/spec, which are S-MVPNAMES, S-EXAMPLES, S-ACCEPT, S-CLASS, S-ASYNC, S-NS, S-AUDIT, S-PKG, S-AUTH, S-DATA, S-API, S-VIEW and S-PROFILE; and the entry of this task. The issues of the closed tasks keep the old text of that item.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224I"][0]["verify"].replace('["G-MOD", "V-NAMES", "V-TYPES", "V-RULES", "V-MODULES", "G-DECL", "G-ERR", "X-CLI", "S-MVPNAMES", "X-CODEGEN", "R-COLLLIT", "F-REGISTRY1224I"]', '["R-COLLLIT", "T-SYNTAX", "S-MVPNAMES", "S-EXAMPLES", "S-ACCEPT", "S-CLASS", "S-ASYNC", "S-NS", "S-AUDIT", "S-PKG", "S-AUTH", "S-DATA", "S-API", "S-VIEW", "S-PROFILE", "F-REGISTRY1224J"]'))

task("F-REGISTRY1224K", ".github", "Foundations", "E-FOUND",
     "Record what RFC 0020 changes in the code generation task (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224J"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human accepted RFC 0020 on 2026-12-24 (barvak-lang/rfcs#52, https://github.com/barvak-lang/rfcs/pull/56). The RFC lists what changes in barvak-lang/barvak#47.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: FR-1, FR-2 and AC-1 of X-CODEGEN, as RFC 0020 lists them; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing the task of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224J"][0]["verify"].replace('["R-COLLLIT", "T-SYNTAX", "S-MVPNAMES", "S-EXAMPLES", "S-ACCEPT", "S-CLASS", "S-ASYNC", "S-NS", "S-AUDIT", "S-PKG", "S-AUTH", "S-DATA", "S-API", "S-VIEW", "S-PROFILE", "F-REGISTRY1224J"]', '["X-CODEGEN", "F-REGISTRY1224K"]'))

task("F-REGISTRY1224L", ".github", "Foundations", "E-FOUND",
     "Record the decisions on names that are visible (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224K"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). A human approved on 2026-12-24 the Ready review of V-NAMES (barvak-lang/barvak#138, https://github.com/barvak-lang/barvak/issues/138#issuecomment-8048869370): option (a) in D1 and D2, and the texts of B1 to B3 and m1 to m4.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: V-NAMES, with the texts of its Ready review; the texts of that review in V-TYPES, V-RULES, V-RAISES, V-MATCH, V-VALUESET and V-LITERALS; the dependency of V-VALUESET on V-NAMES; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224K"][0]["verify"].replace('["X-CODEGEN", "F-REGISTRY1224K"]', '["V-NAMES", "V-TYPES", "V-RULES", "V-RAISES", "V-MATCH", "V-VALUESET", "V-LITERALS", "F-REGISTRY1224L"]'))

task("F-REGISTRY1224M", ".github", "Foundations", "E-FOUND",
     "Record the decisions on the order of the syntax test and on test blocks (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224L"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-24: T-SYNTAX (barvak-lang/spec#37) is postponed, so it no longer blocks the grammar tasks and it blocks X-CODEGEN (barvak-lang/barvak#47); and the Ready review of G-TEST (barvak-lang/barvak#40, https://github.com/barvak-lang/barvak/issues/40#issuecomment-8049280623) is approved with option (a) in D1 to D3 and the texts of B1 to B4 and m1.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the Context, FR-3, FR-4, FR-6 and AC-2 of T-SYNTAX; G-DECL, G-FUNC, G-OPS, G-FLOW, G-LOOPS, G-COLL and G-VALUESET, which no longer wait for T-SYNTAX; X-CODEGEN, which waits for it; G-TEST, with the texts of its Ready review; AC-3 of G-ERR; FR-1, AC-3 and the Interfaces of G-FUNC, on an import or a test inside a block; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224L"][0]["verify"].replace('["V-NAMES", "V-TYPES", "V-RULES", "V-RAISES", "V-MATCH", "V-VALUESET", "V-LITERALS", "F-REGISTRY1224L"]', '["T-SYNTAX", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-VALUESET", "G-TEST", "G-ERR", "X-CODEGEN", "F-REGISTRY1224M"]'))

task("F-REGISTRY1226A", ".github", "Foundations", "E-FOUND",
     "Record the decisions on let and const, and the task on errors as types (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224M"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-26: the Ready review of G-DECL (barvak-lang/barvak#32, https://github.com/barvak-lang/barvak/issues/32#issuecomment-8049544643) is approved with option (a) in D1 to D3 and m2, and with the texts of B1 to B4 and m1 to m4; and a new task in barvak-lang/spec says that an error of another module can be a type.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: G-DECL, with the texts of its Ready review, which waits for G-TEST; G-FUNC, G-OPS, G-FLOW, G-LOOPS, G-COLL and G-VALUESET, which wait for G-DECL; AC-2 of G-FUNC and of G-LOOPS, on a missing type; AC-3 of G-ERR; FR-1 of V-RULES; FR-2 and FR-3 of V-NAMES; the new task S-ERRTYPE; S-ACCEPT, which waits for S-ERRTYPE; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1224M"][0]["verify"].replace('["T-SYNTAX", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-VALUESET", "G-TEST", "G-ERR", "X-CODEGEN", "F-REGISTRY1224M"]', '["G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-VALUESET", "G-ERR", "V-RULES", "V-NAMES", "S-ERRTYPE", "S-ACCEPT", "F-REGISTRY1226A"]'))

task("F-REGISTRY1226B", ".github", "Foundations", "E-FOUND",
     "Record the texts on the symbols of a wrong test, and the task on keywords in an import (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1226A"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-26: m1 and m2 (b) of the Ready review of S-ERRTYPE (barvak-lang/spec#77, https://github.com/barvak-lang/spec/issues/77#issuecomment-8099192962); a sentence on the rule `OtherToken` in G-DECL, G-OPS and G-COLL, with m1 of its short review (https://github.com/barvak-lang/barvak/issues/32#issuecomment-8099417552); and a new task in barvak-lang/barvak, so that a keyword in place of a name in an import gives one error.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the Context, FR-2, AC-1, AC-2 and the Verification of S-ERRTYPE; FR-1 of G-DECL, G-OPS and G-COLL; AC-2 of G-DECL; FR-2 of V-NAMES; the new task G-IMPORTWORD; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1226A"][0]["verify"].replace('["G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-VALUESET", "G-ERR", "V-RULES", "V-NAMES", "S-ERRTYPE", "S-ACCEPT", "F-REGISTRY1226A"]', '["S-ERRTYPE", "G-DECL", "G-OPS", "G-COLL", "V-NAMES", "G-IMPORTWORD", "F-REGISTRY1226B"]'))

task("F-REGISTRY1226C", ".github", "Foundations", "E-FOUND",
     "Record the decisions on functions, calls and the texts of dates (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1226B"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-26 (https://github.com/barvak-lang/barvak/issues/33#issuecomment-8100713057): D1 (a), D2 (a), B1 to B5 and m1 to m5 of the Ready review of G-FUNC (barvak-lang/barvak#33, https://github.com/barvak-lang/barvak/issues/33#issuecomment-8100157857), with what they change in other tasks; D1 (a), B1, B2 and m1 to m4 of the short review of its FR-4 and AC-4 (https://github.com/barvak-lang/barvak/issues/33#issuecomment-8100889709); one list of texts of dates for the compiler and the runtime, in X-CODEGEN (barvak-lang/barvak#47); a new task in barvak-lang/spec for the comma after the last parameter of an anonymous function; and D1 (a) of the Ready review of that task (https://github.com/barvak-lang/spec/issues/79#issuecomment-8100941975), so T-SYNTAX (barvak-lang/spec#37) waits for it too.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the FRs, the ACs, the Scope, the Interfaces and the Verification of G-FUNC; FR-2, AC-1, AC-2, AC-3, the Interfaces and the Verification of G-OPS; AC-2 of G-FLOW; AC-3 of G-ERR; FR-3 of V-TYPES; FR-3 of G-VALUESET; FR-6, FR-7, AC-5, AC-6 and the Interfaces of X-CODEGEN; the new task S-ANONCOMMA, which S-ACCEPT and T-SYNTAX wait for; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1226B"][0]["verify"].replace('["S-ERRTYPE", "G-DECL", "G-OPS", "G-COLL", "V-NAMES", "G-IMPORTWORD", "F-REGISTRY1226B"]', '["G-FUNC", "G-OPS", "G-FLOW", "G-ERR", "V-TYPES", "G-VALUESET", "X-CODEGEN", "S-ANONCOMMA", "S-ACCEPT", "T-SYNTAX", "F-REGISTRY1226C"]'))

task("F-REGISTRY1226D", ".github", "Foundations", "E-FOUND",
     "Record the decisions on operators and on the examples of the chapters (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1226C"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-26: D1 (a), D2 (a), B1 to B5, m1 and m2 of the Ready review of G-OPS (barvak-lang/barvak#34, https://github.com/barvak-lang/barvak/issues/34#issuecomment-8101325695), with a new text for comments with `//`, and m3 only for G-FLOW (https://github.com/barvak-lang/barvak/issues/34#issuecomment-8101667005); D1 (c), B1 to B3 and m1 of the short review of that text (https://github.com/barvak-lang/barvak/issues/34#issuecomment-8101984249, decided in https://github.com/barvak-lang/barvak/issues/34#issuecomment-8102140082); a new task in barvak-lang/spec for the examples that the rules of chapters 01 to 04 lack, and the exit criterion of its epic (https://github.com/barvak-lang/spec/issues/18#issuecomment-8101667247); D1 (a), D2 (a), B1, m1 and m2 of the Ready review of that task (https://github.com/barvak-lang/spec/issues/81#issuecomment-8101934813, decided in https://github.com/barvak-lang/spec/issues/81#issuecomment-8102140346), so G-VALUESET (barvak-lang/barvak#113) waits for it too; and two paths of G-FUNC in backticks, because GitHub did not show their asterisks (https://github.com/barvak-lang/barvak/issues/33#issuecomment-8101193800).",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the FRs, the ACs, the Scope, the Interfaces, the Verification and the dependencies of G-OPS; AC-2 and the dependencies of G-FLOW; FR-1 of G-COLL; the dependencies of G-VALUESET; the Interfaces of G-FUNC; the new task S-RULEEX, which T-SYNTAX, S-ACCEPT, G-ERR and G-VALUESET wait for; the exit criteria of E-SPEC01; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1226C"][0]["verify"].replace('["G-FUNC", "G-OPS", "G-FLOW", "G-ERR", "V-TYPES", "G-VALUESET", "X-CODEGEN", "S-ANONCOMMA", "S-ACCEPT", "T-SYNTAX", "F-REGISTRY1226C"]', '["G-FUNC", "G-OPS", "G-FLOW", "G-COLL", "G-ERR", "G-VALUESET", "S-RULEEX", "T-SYNTAX", "S-ACCEPT", "E-SPEC01", "F-REGISTRY1226D"]'))

task("F-REGISTRY1226E", ".github", "Foundations", "E-FOUND",
     "Record the task on keywords as names and the task on a while in chapter 02 (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1226D"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decisions of 2026-12-26: G-IMPORTWORD (barvak-lang/barvak#141) also covers a reserved keyword in place of the name of a `let`, of a `const` or of a `fn`, with priority High (https://github.com/barvak-lang/barvak/issues/141#issuecomment-8102385687); and a new task in barvak-lang/spec says in chapter 02 that the condition of a `while` makes known a name that its block assigns (https://github.com/barvak-lang/spec/issues/18#issuecomment-8102385998). It goes after S-RULEEX (barvak-lang/spec#81), and T-SYNTAX (barvak-lang/spec#37), S-ACCEPT (barvak-lang/spec#72) and V-TYPES (barvak-lang/barvak#42) wait for it.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the title, the priority, the Context, FR-3, AC-5, AC-6, the Scope, the Interfaces, the Verification and the dependencies of G-IMPORTWORD; the new task S-WHILEKNOWN, which T-SYNTAX, S-ACCEPT and V-TYPES wait for; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1226C"][0]["verify"].replace('["G-FUNC", "G-OPS", "G-FLOW", "G-ERR", "V-TYPES", "G-VALUESET", "X-CODEGEN", "S-ANONCOMMA", "S-ACCEPT", "T-SYNTAX", "F-REGISTRY1226C"]', '["G-IMPORTWORD", "S-WHILEKNOWN", "T-SYNTAX", "S-ACCEPT", "V-TYPES", "F-REGISTRY1226E"]'))

task("F-REGISTRY1224", ".github", "Foundations", "E-FOUND",
     "Record the decisions on chapter 02 and what they change in six tasks (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1223F"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). The Ready review of S-TYPES (barvak-lang/spec#20) found seven points that no RFC decides, a Verification that passes on an empty chapter, and six minor points. A human decided them on 2026-12-24, with the notes that they add to other tasks. A short review of FR-9 to FR-11 of that task found five more points and three minor ones, decided the same day, together with what can leave a `finally`.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-TYPES, with the texts of its Ready review and of the short review of FR-9 to FR-11, its AC-1, its Verification and three dependencies; the rule about `finally` in FR-3 of S-ERR; the new task R-COLLLIT, which X-CODEGEN waits for; what the test observes in FR-1 of T-SYNTAX; the function type in FR-2 of G-DECL; the note about `print` in FR-2 of G-OPS; the literals of `map` and `set` in FR-1 of X-CODEGEN; the types of `min`, `max` and `print` in the Context of X-STDLIB; and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["S-TYPES", "S-ERR", "T-SYNTAX", "G-DECL", "G-OPS", "X-CODEGEN", "X-STDLIB", "R-COLLLIT", "F-REGISTRY1224"]'))

task("F-REGISTRY1224B", ".github", "Foundations", "E-FOUND",
     "Record the validation task of chapter 02 and the new rules of barvak#43 and barvak#44 (registry only)", ["type:chore", "area:governance"],
     size="XS", priority="High", blocked_by=["F-REGISTRY1224"],
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). No task of the compiler checked the rules of FR-9 to FR-11 of chapter 02 (barvak-lang/spec#20) or the rule about `finally` of FR-3 of chapter 05 (barvak-lang/spec#23). A human decided on 2026-12-24 which task checks each one.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: the new task V-LITERALS, which X-CODEGEN waits for; FR-5 and AC-4 of V-RULES (a name that is already visible); FR-2 and AC-3 of V-RAISES (nothing leaves a `finally`); and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify=[it for it in ITEMS if it["key"] == "F-REGISTRY1223C"][0]["verify"].replace('["S-MVP", "S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-MOD", "S-TEST", "R-DIAG", "R-EXPRSYNTAX", "F-REGISTRY1223C"]', '["V-LITERALS", "V-RULES", "V-RAISES", "X-CODEGEN", "F-REGISTRY1224B"]'))

# ------------------------------------------------- Barvak rename (RFC 0015)

_RENAME_CTX = ("RFC 0015 (barvak-lang/rfcs#39, https://github.com/barvak-lang/rfcs/blob/develop/text/0015-rename-to-barvak.md), accepted on 2026-12-22, "
               "renames the language, its tools and its GitHub organization from Isthmos to Barvak. Its order of the change: reservations, the RFC, "
               "the language names in the compiler code, documents and synced files, the transfer window after its preparation, the open issues, and local tools. "
               "RFC 0015 governs the names, including its rule for any other derived name: replace `isthmos` with `barvak`, keeping case and separators. "
               "Until N-ISSUES is merged, no agent is launched on a task outside the rename tasks (human decision of 2026-12-22).")
# Filter for `git grep -n -i isthmos` output where references to the organization may stay: it removes them from each line
# and prints the original line only if `isthmos` is still left, so a line with an organization reference and a language name
# is not hidden; `.isthmos/` paths and `@isthmos/` packages are not organization references (human decisions of 2026-12-22).
_ORG_STRIP_RULES = "s#(^|[^@.A-Za-z0-9_-])isthmos/[A-Za-z0-9._<>-]*#\\1#gI; s#--owner isthmos##gI; s#isthmos.? organization##gI; s#organization:? .?isthmos##gI; s#isthmos-roadmap-##gI"
_ORG_STRIP = "sed -E 'h; s/^[^:]*:[0-9]+://; " + _ORG_STRIP_RULES + "; /isthmos/I!d; g'"
# Markdown files changed by a task: no more markdownlint errors than the same files on develop (some, such as AGENTS.md, already have findings).
_LINT_NOWORSE = ("git fetch -q origin && f=$(git diff --name-only origin/develop...HEAD -- '*.md') && T=$(mktemp -d) && cp .markdownlint* \"$T\"/ 2>/dev/null; "
                 "for p in $f; do mkdir -p \"$T/$(dirname \"$p\")\" && git show origin/develop:\"$p\" > \"$T/$p\" 2>/dev/null; done; "
                 "before=$( (cd \"$T\" && npx markdownlint-cli2@0.24.2 $f 2>&1) | grep -c ' error '); after=$(npx markdownlint-cli2@0.24.2 $f 2>&1 | grep -c ' error '); "
                 "echo \"before=$before after=$after\"; rm -rf \"$T\"")
# The references to the organization that GitHub or a tool resolves or runs (RFC 0015, the transfer window, step 4).
_ORGREF_CHECK = ("git grep -nEi \"uses: isthmos/|repository: isthmos/|github\\.repository *[!=]= *'isthmos/|projects: \\[\\\"isthmos/|--owner isthmos|repos/isthmos/|orgs/isthmos|closes isthmos/|isthmos contract\" "
                 "-- . ':!docs/decisions' ':!reference' ':!text' ':!scripts/isthmos-roadmap-setup.py' ':!scripts/isthmos-roadmap-schedule.py'; echo \"refs=$?\"")
_NEW_BEGIN = "<!-- BEGIN barvak contract: synced from barvak-lang/.github, do not edit -->"
_NEW_END = "<!-- END barvak contract -->"
_PRCHECKS = ("gh pr checks <pr> -R {owner}/{name}   # {ac}: protocol / Protocol check passes\n"
             "gh run view \"$(gh run list -R {owner}/{name} --branch <branch> --workflow protocol.yml --limit 1 --json databaseId --jq '.[0].databaseId')\" -R {owner}/{name} --json jobs --jq '.jobs[].steps[] | \"\\(.name) \\(.conclusion)\"'   # {ac}: \"Check out the calling repository for the drift check success\" and \"Drift check success\"")
NO_CODE_TASKS |= {"N-DOCS-ISTHMOS", "N-ORG-PREP-ISTHMOS", "N-REFS-ISTHMOS"}
# N-CODE changes names only: no new behavior and no new diagnostics.
PROFILE_OVERRIDES["N-CODE"] = dict(
    drop_nfr=[STACKS["ts"]["nfr"][1]],
    dod={STACKS["rust"]["dod"][0]: "`cargo build --locked`, `cargo test --locked`, `cargo clippy --locked --all-targets -- -D warnings` and `cargo fmt --check` pass at the repository root locally and in CI, and the generated workspace builds, tests and lints outside the repository (AC-1).",
         CODE_DOD[0]: "No new behavior: the existing tests, updated to the new names, pass; the end-to-end run is in the Verification and in the `generated-workspace` job."})

task("N-CODE", "barvak", "Foundations", "E-FOUND",
     "Rename the language names in the compiler code to Barvak", ["type:chore", "area:cli"],
     size="M", priority="High", stack=["ts", "rust"],
     context=_RENAME_CTX + " This task is step 3 of that order for the compiler repository: it changes the language names in code, tests, build files and the repository's own documents. The files synced from barvak-lang/.github change in N-DOCS and its copy N-DOCS-ISTHMOS; the references to the organization change in the transfer window (N-ORG-PREP-ISTHMOS) and after it (N-REFS-ISTHMOS). Human decisions of 2026-12-20 and 2026-12-22: the example prints \"Hello, Barvak!\"; CHANGELOG.md gets one new entry and its existing entries stay as written. C-INDENT and the grammar tasks (G-) stay frozen until this task is merged, because it renames `packages/language/src/isthmos.langium` (human decision of 2026-12-21). Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/barvak/issues/117#issuecomment-7936588112): B1, AC-3 counts the deleted lines of CHANGELOG.md with `git diff --numstat`; M1, the AC-2 filter removes the organization references from each line before it looks for `isthmos`, instead of dropping the line. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: These files are renamed with `git mv`: `packages/language/src/isthmos.langium` to `barvak.langium`, `packages/language/src/isthmos-module.ts` to `barvak-module.ts`, `packages/language/src/isthmos-validator.ts` to `barvak-validator.ts`, `crates/isthmos-runtime/` to `crates/barvak-runtime/`, and `examples/hello/hello.isthmos` to `examples/hello/hello.bvk`.",
         "FR-2: The names of RFC 0015 replace the old ones in code, tests, snapshots and build files: the language id `barvak` and the file extension `.bvk` (`langium-config.json`, the language server and the VS Code extension); the grammar name and every name Langium generates from it (for example `IsthmosAstType` becomes `BarvakAstType` and `createIsthmosServices` becomes `createBarvakServices`); the npm packages `@barvak/language`, `@barvak/cli`, `@barvak/lsp` and `@barvak/codegen-rust`, and the root package `barvak-workspace`; the VS Code extension `barvak` with publisher `barvak`; the command-line binary `barvak` (the `bin` entry of `packages/cli/package.json` and the usage text); the runtime crate `barvak-runtime` and its Rust path `barvak_runtime`; the build directory `.barvak/` and `barvak-cargo.lock`; any other derived name by the rule of RFC 0015.",
         "FR-3: The example program prints `Hello, Barvak!`, and the tests, the snapshots and the `generated-workspace` job of `.github/workflows/ci.yml` expect that text and the paths of FR-1 and FR-2.",
         "FR-4: `Cargo.lock` and `pnpm-lock.yaml` are regenerated by cargo and pnpm, not edited by hand, and no dependency version changes.",
         "FR-5: `.gitignore`, `.vscode/tasks.json`, `README.md`, `packages/language/README.md` and the comments of the changed files use the new names; references to the organization (`isthmos/<repo>`, `github.com/isthmos/...`) stay as they are.",
         "FR-6: CHANGELOG.md gets one entry under Unreleased, in a `### Changed` section, that names the rename and RFC 0015; its existing entries do not change."],
     ac=["AC-1: `node packages/cli/bin/cli.js run examples/hello/hello.bvk` prints exactly `Hello, Barvak!`, and the generated workspace under `examples/hello/.barvak/build/rust` builds, tests and lints outside the repository.",
         "AC-2: The `bin` entry is `\"barvak\": \"./bin/cli.js\"`, and outside the synced files, `.github/workflows/protocol.yml` and CHANGELOG.md, no line of the repository contains `isthmos` in any case, except references to the organization (`isthmos/.github`, `isthmos/spec`, `isthmos/rfcs`, `isthmos/isthmos`).",
         "AC-3: The diff of CHANGELOG.md only adds lines.",
         "AC-4: `pnpm install --frozen-lockfile`, `pnpm build`, `pnpm lint` and `pnpm test` pass after removing `node_modules`, and the cargo commands pass with `--locked` at the repository root.",
         "AC-5: On this task's pull request, the CI workflow passes, including the `generated-workspace` job."],
     scope_out=["The files synced from barvak-lang/.github (AGENTS.md, CLAUDE.md, `agents/roles/`, `.claude/`, `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md`): N-DOCS and N-DOCS-ISTHMOS",
                "References to the organization, and `.github/workflows/protocol.yml`: N-ORG-PREP-ISTHMOS and N-REFS-ISTHMOS",
                "The existing entries of CHANGELOG.md",
                "Any change of behavior, syntax or dependency versions",
                "Publishing any package, crate or extension"],
     interfaces=["packages/language/ (`langium-config.json`, `package.json`, README.md, `src/` with the renamed files of FR-1, `test/`)",
                 "packages/cli/", "packages/lsp/", "packages/codegen-rust/ (including the test snapshots)", "packages/vscode-extension/",
                 "crates/isthmos-runtime/ (renamed to crates/barvak-runtime/)", "examples/hello/hello.isthmos (renamed to examples/hello/hello.bvk)",
                 "package.json, Cargo.toml, Cargo.lock and pnpm-lock.yaml (repository root)", ".github/workflows/ci.yml", ".gitignore", ".vscode/tasks.json", "README.md",
                 CHANGELOG_INTERFACE],
     verify="""rm -rf node_modules packages/*/node_modules && pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-4: exit=0
cargo build --locked && cargo test --locked && cargo clippy --locked --all-targets -- -D warnings && cargo fmt --check; echo "exit=$?"   # AC-4, repository root: exit=0
test "$(node packages/cli/bin/cli.js run examples/hello/hello.bvk)" = "Hello, Barvak!"; echo "exit=$?"   # AC-1: exit=0
W=$(mktemp -d) && cp -r examples/hello/.barvak/build/rust/. "$W" && rm -rf "$W/target" && (cd "$W" && cargo build && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check); echo "exit=$?"   # AC-1, generated workspace outside the repository: exit=0
grep -n '"barvak": "./bin/cli.js"' packages/cli/package.json; echo "exit=$?"   # AC-2: one line and exit=0
git grep -n -i isthmos -- . ':!AGENTS.md' ':!CLAUDE.md' ':!agents/' ':!.claude/' ':!.github/ISSUE_TEMPLATE/' ':!.github/pull_request_template.md' ':!.github/workflows/protocol.yml' ':!CHANGELOG.md' | ORGSTRIP   # AC-2: prints nothing
git fetch -q origin && git diff --numstat origin/develop...HEAD -- CHANGELOG.md | awk '{s += $2} END {print "deleted=" s + 0}'   # AC-3: deleted=0
# AC-5: the run URL of the CI workflow on the task pull request, with the `generated-workspace` job, is recorded on this issue; checked by the person who reviews the pull request.""".replace("ORGSTRIP", _ORG_STRIP))

task("N-DOCS", ".github", "Foundations", "E-FOUND",
     "Rename the language names in the contract, role files and documents of barvak-lang/.github", ["type:docs", "area:governance"],
     size="XS", priority="High",
     context=_RENAME_CTX + " This task is step 3 for the documents of barvak-lang/.github: it changes the language names, not the organization. Every mention of the GitHub organization (its name, `isthmos/<repo>` references, links, `gh` commands and the markers of the synced contract) changes in the transfer window (N-ORG-PREP-GITHUB, only what GitHub or a tool resolves or runs) or after it (N-REFS, the rest), human decision of 2026-12-22 (Q1 option (a)). AGENTS.md is unfrozen only for name changes (human decision of 2026-12-21). Three of the files are synced, so once this task is merged the drift check fails in spec, rfcs and barvak until N-DOCS-SPEC, N-DOCS-RFCS and N-DOCS-ISTHMOS copy them; the three copies are launched together. The registry and schedule scripts change in N-ISSUES. Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/134#issuecomment-7936604218): B1 option (a), the compiler repository name, the board name and the organization display name in `docs/CONTEXT.md` stay here and change in N-REFS; B2, the AC-1 filter removes the organization references from each line instead of dropping the line, and AC-1 also leaves out the project line of AGENTS.md §3; M1 option (a), only the names already in `docs/CONTEXT.md` plus one line with the reservation positions. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: The language names of RFC 0015 replace the old ones in: the title line of AGENTS.md (no other line of AGENTS.md changes); `.github/ISSUE_TEMPLATE/bug.yml` (a minimal `.bvk` program, the output of `barvak --version`); `agents/roles/execution.md` (the `barvak-runtime` crate); and `docs/CONTEXT.md`.",
         "FR-2: In `docs/CONTEXT.md` only the names already in the file are renamed (for example the file extension, the MIME type, `isthmos.toml` and `tree-sitter-isthmos`), and one line is added with the positions recorded with the decision of RFC 0015: only the organization `barvak-lang` is held; the npm scope `@barvak` and the domain `barvak.dev`, with `registry.barvak.dev`, are the intended names and are not reserved. The table of names of RFC 0015 is not copied. The old name Isthmos stays only where the text tells the history of the name.",
         "FR-3: No mention of the GitHub organization changes, and neither do the paths of the registry and schedule scripts (N-ISSUES). These names in `docs/CONTEXT.md` also stay, because they change with the transfer window (N-REFS): the compiler repository name `isthmos`, the board name \"Isthmos Roadmap\" and the organization display name \"Isthmos Health\"."],
     ac=["AC-1: In the four files of FR-1, after removing from each line the mentions of the organization, the project line of AGENTS.md §3 (N-ORG-PREP-GITHUB) and the names kept by FR-3, every line that still contains `isthmos` in any case is a line of `docs/CONTEXT.md` that tells the history of the name.",
         "AC-2: The pull request changes only the four files of FR-1, and in AGENTS.md only its title line.",
         "AC-3: The changed Markdown files have no more markdownlint errors than the same files on `develop`."],
     scope_out=["Mentions of the GitHub organization: N-ORG-PREP-GITHUB and N-REFS", "The markdownlint findings that AGENTS.md and docs/CONTEXT.md already have on `develop`", "Copying the synced files to spec, rfcs and barvak: N-DOCS-SPEC, N-DOCS-RFCS and N-DOCS-ISTHMOS",
                "The registry and schedule scripts: N-ISSUES", "`docs/decisions/` and `reference/`", "Any rule of AGENTS.md"],
     interfaces=["AGENTS.md (the title line)", ".github/ISSUE_TEMPLATE/bug.yml", "agents/roles/execution.md", "docs/CONTEXT.md"],
     verify="""git grep -n -i isthmos -- AGENTS.md .github/ISSUE_TEMPLATE/bug.yml agents/roles/execution.md docs/CONTEXT.md | ORGSTRIPNDOCS   # AC-1: only lines of docs/CONTEXT.md that tell the history of the name
git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: only the four files of Interfaces
git diff origin/develop...HEAD -- AGENTS.md | grep -E '^[-+][^-+]'   # AC-2: two lines, the old and the new title
LINTNOWORSE   # AC-3: after is not greater than before
# Reviewed by the person who reviews the pull request: AC-1 (each remaining line tells the history of the name), the rendered Markdown on GitHub and every link.""".replace("ORGSTRIPNDOCS", _ORG_STRIP.replace("; /isthmos/I!d", "; s#isthmos roadmap##gI; s#isthmos health##gI; s#.isthmos. \\(private\\)##gI; /isthmos/I!d")).replace("LINTNOWORSE", _LINT_NOWORSE))

_NDOCS_OWN = {
    "spec": (["README.md", "CONVENTIONS.md"],
             "FR-3: README.md and CONVENTIONS.md use the language names of RFC 0015: the title \"Barvak Language Specification\", the name of the language, and the code block info string `barvak`. Mentions of the organization do not change (N-REFS-SPEC)."),
    "rfcs": (["README.md"],
             "FR-3: README.md uses the language name Barvak. The RFC files under `text/` and the mentions of the organization do not change (RFC 0015; N-REFS-RFCS)."),
    "barvak": ([], "FR-3: No other file changes: the compiler names changed in N-CODE."),
}
for _repo in ["spec", "rfcs", "barvak"]:
    _own, _fr3 = _NDOCS_OWN[_repo]
    _ref = f"../barvak-github-ref-{_repo}"
    task(f"N-DOCS-{KEY_SUFFIX[_repo]}", _repo, "Foundations", "E-FOUND",
         f"Copy the renamed synced files to {_repo}" + (" and rename its own documents" if _own else ""), ["type:docs" if _own else "type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["N-DOCS"] + (["N-CODE"] if _repo == "barvak" else []),
         context=_RENAME_CTX + f" N-DOCS (barvak-lang/.github#134) changes the language names in AGENTS.md, `.github/ISSUE_TEMPLATE/bug.yml` and `agents/roles/execution.md`, which are synced, so once it is merged the drift check fails on every pull request of barvak-lang/{_repo} until this copy is merged. The three copies are launched together, and one Ready review covers the three (human decision of 2026-12-22)." + (" This task also renames the language names in this repository's own documents (step 3 of RFC 0015)." + (" The shared Definition of done of spec tasks still names an `isthmos` code block until N-ISSUES; this task creates no code example." if _repo == "spec" else "") if _own else " N-CODE comes first because both change this repository.") + (" The Definition of done item about RFCs is not applicable (copy only): this task creates no RFC (human decision of 2026-12-22 on the Ready review of the three copies, https://github.com/barvak-lang/rfcs/issues/41#issuecomment-7937301674, M1)." if _repo == "rfcs" else ""),
         fr=["FR-1: The text between the begin and end marker lines of AGENTS.md becomes the whole AGENTS.md of barvak-lang/.github@develop, unchanged; the marker lines and the text after the end marker do not change.",
             "FR-2: `.github/ISSUE_TEMPLATE/bug.yml` and `agents/roles/execution.md` are copied unchanged from barvak-lang/.github@develop.",
             _fr3],
         ac=["AC-1: The drift check of barvak-lang/.github@develop, run locally against this branch, reports no difference.",
             "AC-2: The pull request changes only the files of Interfaces."]
            + ([f"AC-3: In {' and '.join(_own)}, after leaving out the mentions of the organization, no line contains `isthmos` in any case.",
                "AC-4: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."] if _own else
               ["AC-3: On this task's own pull request, the protocol check of barvak-lang/.github runs and passes, drift steps included."]),
         nfr=[f"NFR-{2 if _repo == 'spec' else 1}: The synced files are copies; nothing in them is edited by hand."],
         scope_out=["Changing the copied files (they change in barvak-lang/.github)", "Mentions of the organization: N-ORG-PREP and N-REFS tasks", "Any other synced file that the drift check reports: apply the stop rule; do not copy it", "Accepted RFCs, `docs/decisions/` and `reference/`"],
         interfaces=["AGENTS.md (the common block)", ".github/ISSUE_TEMPLATE/bug.yml", "agents/roles/execution.md"] + _own,
         verify="\n".join([f"rm -rf {_ref} && git clone -q --depth 1 --branch develop https://github.com/barvak-lang/.github.git {_ref} && python3 {_ref}/tests/drift-check/drift_check.py --protocol {_ref} --caller .; echo \"drift=$?\"   # AC-1: drift=0",
                           "git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: only the files of Interfaces"]
                          + ([f"git grep -n -i isthmos -- {' '.join(_own)} | {_ORG_STRIP}   # AC-3: prints nothing",
                              f"npx markdownlint-cli2@0.24.2 {' '.join(_own)}; echo \"exit=$?\"   # lint: \"Summary: 0 issues\", exit=0",
                              _PRCHECKS.format(owner="barvak-lang", name=_repo, ac="AC-4")] if _own else
                             [_PRCHECKS.format(owner="barvak-lang", name=_repo, ac="AC-3")])))

task("N-LINKS", ".github", "Foundations", "E-FOUND",
     "Script to back up and check the sub-issue and blocked-by links of the roadmap issues", ["type:chore", "area:governance"],
     size="S", priority="High",
     context=_RENAME_CTX + " Before the transfer window, every parent (sub-issue) link and every blocked-by link of the issues of the four repositories is exported to a backup file, the link backup; the pilot of the window checks that `.github` keeps its links, including those with the other three repositories, and the final check compares the links with the backup, because the documentation does not say whether sub-issues and issue dependencies survive a transfer (RFC 0015, unresolved questions). Human decision of 2026-12-22 (Q3 option (a)): a tested script, like the board script of barvak-lang/.github#128 (`scripts/roadmap-project-migrate.py`), instead of commands written in the task. During the window the repositories have different owners, so the script takes each repository as `OWNER/NAME`. Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/135#issuecomment-7936631463, Ready): M1, the links are read with the GraphQL fields `parent` and `blockedBy` and checked with `totalCount`, not with the REST parent endpoint; M2, a write call is defined in NFR-2; M3, AC-1 covers the repeatable export. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: `scripts/roadmap-links.py` uses only the Python standard library and calls `gh` through `subprocess`, found on `PATH`, as `scripts/roadmap-project-migrate.py` does.",
         "FR-2: `export --repo OWNER/NAME [--repo OWNER/NAME ...] --out FILE` reads every issue of the given repositories, open and closed, without pull requests, and writes one JSON object with the keys `repos` (the list as given) and `issues`: a list ordered by `url`, where each issue has `url`, `parent` (the URL of its parent issue, or `null`) and `blocked_by` (the sorted URLs of the issues that block it, open or closed, in any repository). It reads the links with the GraphQL fields `parent` and `blockedBy` of each issue (through `gh api graphql`), not with the REST endpoint of the parent, whose 404 can also mean no access or a moved issue; a list is complete only when the number of nodes read equals its `totalCount`. Links to issues outside the given repositories are kept as they are. It reads every page; an incomplete or failed read stops the export with a non-zero exit code and no file is written. Running it twice on unchanged repositories writes the same file. It makes no write call.",
         "FR-3: `check --repo OWNER/NAME [--repo ...] --in FILE [--map OLD=NEW ...]` rewrites the URLs of the file with `--map`, with the same rule and the same errors as `scripts/roadmap-project-migrate.py` (OLD and NEW are `owner` or `owner/repo`, the longest match wins, both sides of a pair have the same form, an `OLD` given twice is an error, errors exit non-zero before any call to `gh`), reads the links of the given repositories as `export` does, and prints every difference: an issue of the file that is missing, an issue that is not in the file, a parent that differs, and each blocked-by link added or removed. It exits 1 if there is any difference and 0, printing `no differences`, otherwise. It makes no write call.",
         "FR-4: Tests in `tests/roadmap-links/` use `unittest` and a fake `gh` executable put first on `PATH` that answers from fixture data, as in `tests/project-migrate/`. `.github/workflows/protocol-check-tests.yml` runs them with `python3 -m unittest discover -s tests/roadmap-links`, and its `paths:` filter also lists `tests/roadmap-links/**` and `scripts/roadmap-links.py`."],
     nfr=["NFR-1: No real data in fixtures: the fake repositories use invented issue URLs under a fake owner.",
          "NFR-2: Read only: neither command makes a write call to GitHub. A write call is a REST call with a method other than GET, or a GraphQL mutation; GraphQL queries sent by `gh api graphql` are reads."],
     ac=["AC-1: Against the fake `gh`, `export` writes the JSON of FR-2, ordered by `url`, with a parent and a blocked-by link that point to an issue of another repository, and makes no write call; running it twice on the same fake state writes the same file.",
         "AC-2: `check` against the same fake state exits 0 and prints `no differences`.",
         "AC-3: `check` reports a removed parent link, a removed blocked-by link, an added blocked-by link and a missing issue, each on its own line, and exits 1.",
         "AC-4: `check` with `--map isthmos=barvak-lang --map isthmos/isthmos=barvak-lang/barvak` compares `https://github.com/isthmos/isthmos/issues/1` with `https://github.com/barvak-lang/barvak/issues/1` and `https://github.com/isthmos/spec/issues/2` with `https://github.com/barvak-lang/spec/issues/2`; a pair of different forms, or an `OLD` given twice, exits non-zero before any call to `gh`.",
         "AC-5: When the fake `gh` fails a read or returns an incomplete list, `export` exits non-zero and writes no file.",
         "AC-6: `export` against the four real repositories (read only) writes as many issues as `gh api` lists for them, and `check` with that file right away exits 0.",
         "AC-7: Each of AC-1 to AC-5 has at least one test whose name starts with `test_ac<n>_`, and the CI workflow runs the folder and lists `tests/roadmap-links/**` and `scripts/roadmap-links.py` in its `paths:` filter."],
     scope_out=["Writing or repairing links on GitHub", "Running the script inside the transfer window (N-PREP and N-WINDOW)", "Board items, labels, milestones and issue types"],
     interfaces=["scripts/roadmap-links.py (new)", "tests/roadmap-links/** (new)", ".github/workflows/protocol-check-tests.yml (one step that runs tests/roadmap-links, and `tests/roadmap-links/**` and `scripts/roadmap-links.py` added to `paths:`)"],
     verify="""python3 -m unittest discover -s tests/roadmap-links 2>&1 | tail -1   # AC-1 to AC-5: OK
for n in 1 2 3 4 5; do grep -rqE "def test_ac${n}_" tests/roadmap-links || echo "missing test_ac${n}_"; done; w=.github/workflows/protocol-check-tests.yml; grep -q 'unittest discover -s tests/roadmap-links' $w && grep -qF 'tests/roadmap-links/**' $w && grep -qF 'scripts/roadmap-links.py' $w; echo "tests=$?"   # AC-7: no "missing" line, tests=0
R="--repo barvak-lang/.github --repo barvak-lang/spec --repo barvak-lang/rfcs --repo barvak-lang/barvak"; out=$(mktemp) && python3 scripts/roadmap-links.py export $R --out "$out" && python3 -c 'import json, sys; print(len(json.load(open(sys.argv[1]))["issues"]))' "$out" && for r in .github spec rfcs barvak; do gh api --paginate "repos/barvak-lang/$r/issues?state=all&per_page=100" --jq '.[] | select(.pull_request | not) | .number'; done | wc -l && python3 scripts/roadmap-links.py check $R --in "$out"; echo "check=$?"; rm -f "$out"   # AC-6: the two numbers are equal, "no differences", check=0 (needs gh)""")

task("N-PREP", ".github", "Foundations", "E-FOUND",
     "Prepare barvak-lang for the transfer window", ["type:chore", "area:governance"],
     executor="Human", size="S", priority="High", blocked_by=["N-LINKS"],
     context=_RENAME_CTX + " This task is the preparation that RFC 0015 places before the transfer window. Issue types are kept on transfer only if the destination organization has a type with the same name, so Epic is created first (Task already exists in `barvak-lang`). A copied project keeps its views, fields and workflows, except auto-add workflows, but not its items (RFC 0015, [G3]); the items are loaded with the board script of barvak-lang/.github#128. Positions recorded with the decision of RFC 0015: until `barvak.dev` is registered, the organization profile points to https://github.com/barvak-lang. Human decision of 2026-12-22 (Q5): the copied board is named \"Barvak Roadmap\". The profile name follows the rule for derived names (\"Isthmos Health\" becomes \"Barvak Health\"); the description \"Health Interoperability Language\" has no derived name and stays. The pull requests of N-ORG-PREP point the issue forms to the number of the copied board, so they wait for this task. Human decision of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/136#issuecomment-7938135604, Ready): M1, AC-1 also checks the description and color of Epic; M2 option (a), FR-6 repeats the export, import and check at most twice before the stop rule; and FR-1 adds the precondition of N-WINDOW that no agent is at work while this task runs. These edits only apply what the review asked for and a human decision, so the review is not repeated (AGENTS.md §2).",
     fr=["FR-1: Precondition, for as long as this task runs: no agent is at work (no issue has `agent:working` and no launcher run is active), as in N-WINDOW. The human creates the issue type `Epic` in `barvak-lang`, with the description and color of the type in `isthmos` (\"Capability grouping several tasks\", purple).",
         "FR-2: The profile of `barvak-lang` gets the name \"Barvak Health\", the description \"Health Interoperability Language\" and the website https://github.com/barvak-lang.",
         "FR-3: The human copies the project \"Isthmos Roadmap\" (project 1 of `isthmos`) to `barvak-lang` in the GitHub interface, with the name \"Barvak Roadmap\", and records its number on this issue.",
         "FR-4: The board backup: `python3 scripts/roadmap-project-migrate.py export --owner isthmos --project 1 --out board-backup.json`, then `import --owner barvak-lang --project <number> --in board-backup.json`, repeated until an import reports no item added and no item changed.",
         "FR-5: The link backup: `python3 scripts/roadmap-links.py export --repo isthmos/.github --repo isthmos/spec --repo isthmos/rfcs --repo isthmos/isthmos --out link-backup.json`.",
         "FR-6: If AC-3 or AC-4 fails (the item count differs or `check` reports differences), the human exports the board and the links again with the commands of FR-4 and FR-5 and repeats the import and the check, at most twice; if they still fail, the stop rule applies: the human records it on this issue and decides there. The human keeps both files until N-WINDOW ends, and records on this issue the number of the new board, the number of items of both boards and the number of issues of the link backup."],
     ac=["AC-1: `barvak-lang` has the issue type Epic, with the description and color of FR-1.",
         "AC-2: The profile of `barvak-lang` shows the values of FR-2.",
         "AC-3: The board \"Barvak Roadmap\" exists in `barvak-lang`, has as many items as project 1 of `isthmos`, and one more import of `board-backup.json` makes no change.",
         "AC-4: `roadmap-links.py check` with `link-backup.json` against the four repositories reports no differences.",
         "AC-5: A comment on this issue records the values of FR-6."],
     scope_out=["Transferring any repository (N-WINDOW)", "The workflow that adds sub-issues to the board (step 5 of the window)", "Registering `barvak.dev` or reserving `@barvak` (not reserved on acceptance of RFC 0015)", "Closing the old board (after the final check of N-WINDOW)"],
     interfaces=["Organization `barvak-lang` (issue types, profile, projects)", "Project 1 of `isthmos` (read only)", "scripts/roadmap-project-migrate.py and scripts/roadmap-links.py (run, not changed)", "This issue (comment with the values of FR-6)"],
     verify="""gh api graphql -f query='{organization(login:"barvak-lang"){issueTypes(first:20){nodes{name description color}}}}' --jq '.data.organization.issueTypes.nodes[] | select(.name == "Epic") | "\\(.name)|\\(.description)|\\(.color)"'   # AC-1: Epic|Capability grouping several tasks|PURPLE
gh api orgs/barvak-lang --jq '"\\(.name)|\\(.description)|\\(.blog)"'   # AC-2: Barvak Health|Health Interoperability Language|https://github.com/barvak-lang
gh project view <number> --owner barvak-lang --format json --jq '"\\(.title) \\(.items.totalCount)"'; gh project view 1 --owner isthmos --format json --jq .items.totalCount   # AC-3: "Barvak Roadmap" and the same number of items
python3 scripts/roadmap-project-migrate.py import --owner barvak-lang --project <number> --in board-backup.json   # AC-3: no item added and no item changed
python3 scripts/roadmap-links.py check --repo isthmos/.github --repo isthmos/spec --repo isthmos/rfcs --repo isthmos/isthmos --in link-backup.json; echo "check=$?"   # AC-4: no differences, check=0 (FR-6 if not)
gh search issues --owner isthmos --label agent:working --state open   # FR-1 precondition: prints nothing, before the task and before each import
# AC-5: the comment on this issue.""")

task("N-ORG-PREP-GITHUB", ".github", "Foundations", "E-FOUND",
     "Change the organization references of isthmos/.github to barvak-lang (merged in the transfer window)", ["type:chore", "area:governance"],
     size="S", priority="High", blocked_by=["N-PREP", "N-DOCS"],
     context=_RENAME_CTX + " Step 4 of the transfer window merges four pull requests, `.github` first, that change every reference to the organization that GitHub or a tool resolves or runs: `uses:`, `repository:`, the `github.repository` conditions, `gh` commands, hooks, `projects:` in the issue forms (pointing to the copied board in `barvak-lang`, numbered in N-PREP), templates and AGENTS.md. This task opens the pull request of `.github`; it is not merged until the window. Its workflow is local, so before the transfer its Protocol check fails for two reasons: the `github.repository` conditions name `barvak-lang/.github` (the drift step, and possibly the protected-path step), and the `Closes` step, because the body keeps `Closes isthmos/.github#137` (FR-6) while the new rule asks for `barvak-lang`. In step 4 of the window the human edits the body to `Closes barvak-lang/.github#137` before the merge, which keeps the link and runs the check again (N-WINDOW FR-6). RFC 0015 allows a merge with the check failing only inside the window, when every failing step fails because of a reference to the organization. The copies in spec, rfcs and barvak (N-ORG-PREP-SPEC, N-ORG-PREP-RFCS, N-ORG-PREP-ISTHMOS) copy the synced files from this pull request's branch. Human decision of 2026-12-22 (Q4): the pull requests of the window stay minimal, so the registry and schedule scripts (`ORG`, `PROJECT`, the repository names and their file names) change in N-ISSUES, and text references in documents change in N-REFS. One Ready review covers the four N-ORG-PREP tasks (human decision of 2026-12-22). Human decisions of 2026-12-22 on the Ready review of the four N-ORG-PREP tasks (https://github.com/barvak-lang/.github/issues/137#issuecomment-7937430062): B1 option (a), the body keeps `Closes isthmos/...` until the window and the human edits it in step 4; M1, the board number of the `gh project` commands; M2, AC-1 also checks the comments and messages of FR-1; M3, the hook tests run with `sh`. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: In these files every reference to the organization `isthmos` becomes `barvak-lang`, and the repository name `isthmos` becomes `barvak` where it names the compiler repository (`isthmos/.github` becomes `barvak-lang/.github`, `isthmos/isthmos` becomes `barvak-lang/barvak`), comments and messages included: `.github/workflows/protocol-check.yml`, `.github/workflows/protocol-check-tests.yml`, `.github/workflows/protocol.yml`, `tests/drift-check/**`, `tests/protocol-check/**` (the `Closes` rule of `protocol_check.py`, its tests and samples), `tests/hooks/**`, `.claude/hooks/block-protected-push.sh` and `.github/ISSUE_TEMPLATE/*`.",
         f"FR-2: The marker lines of the synced contract become `{_NEW_BEGIN}` and `{_NEW_END}` in `tests/drift-check/drift_check.py` and its tests.",
         "FR-3: The issue forms point to the copied board: `projects: [\"barvak-lang/<number>\"]`, with the number recorded in N-PREP.",
         "FR-4: In AGENTS.md and `.github/pull_request_template.md` only the lines that GitHub or a tool runs change: the project line of §3 (\"Barvak Roadmap\", `gh project … <number> --owner barvak-lang`), the `gh` commands of §3 and §8, where the project number `1` becomes the number recorded in N-PREP, and the `Closes barvak-lang/<repo>#<number>` lines. Every other line stays (N-REFS).",
         "FR-5: Nothing else changes: not the registry and schedule scripts (N-ISSUES), not `tests/project-migrate/` (its tests use the old URLs on purpose, for `--map`), not `docs/decisions/` or `reference/`, not other documents.",
         "FR-6: The pull request stays open until the window, with `needs:review`; its Verification runs locally. Its body keeps `Closes isthmos/.github#137` until the window, so that GitHub links it to this issue and the copies find its branch; the human changes it in step 4 of N-WINDOW."],
     ac=["AC-1: No reference of the kinds of step 4 to the organization `isthmos` is left outside the excluded paths, and no line of the files of FR-1 contains `isthmos` in any case.",
         "AC-2: The unit tests of `tests/protocol-check`, `tests/drift-check` and `tests/project-migrate`, and the two hook tests, pass.",
         "AC-3: The pull request changes only the files of Interfaces, and in AGENTS.md and the pull request template only the lines of FR-4.",
         "AC-4: The issue forms and the `gh project` commands of AGENTS.md name the board number recorded in N-PREP."],
     scope_out=["Merging the pull request (the human, in N-WINDOW)", "The registry and schedule scripts: N-ISSUES", "Text references and the organization name in documents: N-REFS", "Copying the synced files to spec, rfcs and barvak: the other three N-ORG-PREP tasks", "`tests/project-migrate/`, `docs/decisions/` and `reference/`"],
     interfaces=[".github/workflows/protocol-check.yml", ".github/workflows/protocol-check-tests.yml (comments)", ".github/workflows/protocol.yml (comments)", "tests/drift-check/**", "tests/protocol-check/**", "tests/hooks/**", ".claude/hooks/block-protected-push.sh", ".github/ISSUE_TEMPLATE/*", ".github/pull_request_template.md (the `Closes` line)", "AGENTS.md (the lines of FR-4)"],
     verify=_ORGREF_CHECK + "   # AC-1: prints nothing and refs=1\n"
            + """git grep -n -i isthmos -- .github/workflows/protocol-check.yml .github/workflows/protocol-check-tests.yml .github/workflows/protocol.yml tests/drift-check tests/protocol-check tests/hooks .claude/hooks/block-protected-push.sh .github/ISSUE_TEMPLATE .github/pull_request_template.md   # AC-1: prints nothing
for d in protocol-check drift-check project-migrate; do python3 -m unittest discover -s tests/$d 2>&1 | tail -1; done; sh tests/hooks/test-pre-push.sh >/dev/null 2>&1; echo "pre-push=$?"; sh tests/hooks/test-claude-hook.sh >/dev/null 2>&1; echo "claude-hook=$?"   # AC-2: OK three times, pre-push=0, claude-hook=0
git fetch origin && git diff --name-only origin/develop...HEAD; git diff origin/develop...HEAD -- AGENTS.md .github/pull_request_template.md | grep -E '^[-+][^-+]'   # AC-3: only files of Interfaces; only the lines of FR-4
grep -h '^projects:' .github/ISSUE_TEMPLATE/*.yml | sort -u; grep -n 'gh project' AGENTS.md   # AC-4: one line, projects: ["barvak-lang/<number>"], and every `gh project` command with --owner barvak-lang and the number of N-PREP
# Reviewed by the person who reviews the pull request: AC-3 and AC-4 against N-PREP; the Protocol check of this pull request is expected to fail until the window.""")

for _repo, _name, _prepnum in [("spec", "spec", 52), ("rfcs", "rfcs", 42), ("isthmos", "barvak", 119)]:
    _ref = f"../barvak-github-ref-{_name}"
    task(f"N-ORG-PREP-{_repo.upper()}", _name, "Foundations", "E-FOUND",
         f"Copy the organization references of barvak-lang to {_name} (merged in the transfer window)", ["type:chore", "area:governance"],
         size="XS", priority="High", blocked_by=["N-PREP", f"N-DOCS-{_repo.upper()}"],
         context=_RENAME_CTX + f" N-ORG-PREP-GITHUB (barvak-lang/.github#137) opens the pull request of `.github` for step 4 of the transfer window; its issue stays open until the window, so it is not a blocker of this task: this task starts when that pull request is open and copies the synced files from its branch, so that both are merged in the window, `.github` first. Before the transfer, the Protocol check of this pull request fails, because it calls the reusable workflow of `barvak-lang/.github`, which does not exist yet; RFC 0015 allows that merge only inside the window. Its body keeps `Closes isthmos/{_repo}#{_prepnum}` until the window, so that GitHub links it to this issue; in step 4 the human edits it to `Closes barvak-lang/{_name}#{_prepnum}` before the merge (N-WINDOW FR-6). If the pull request of `.github` changes after this copy, the human records it on this issue and the copy is updated before the window. One Ready review covers the four N-ORG-PREP tasks (human decision of 2026-12-22)." + (" The Definition of done items about the specification README and code examples are not applicable (copy only)." if _repo == "spec" else " The Definition of done item about RFCs is not applicable (copy only): this task creates no RFC." if _repo == "rfcs" else "") + " Human decisions of 2026-12-22 on the Ready review of the four N-ORG-PREP tasks (https://github.com/barvak-lang/.github/issues/137#issuecomment-7937430062): B1 option (a), the body keeps `Closes isthmos/...` until the window and the human edits it in step 4 (FR-4); M4, the numbering of the NFRs and the Definition of done items that do not apply. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
         fr=["FR-1: Precondition: an open pull request closes barvak-lang/.github#137; if there is none, apply the stop rule. Its head branch is the source of the copies of FR-2 and FR-3.",
             f"FR-2: The begin and end marker lines of AGENTS.md become `{_NEW_BEGIN}` and `{_NEW_END}`, the text between them becomes the whole AGENTS.md of that branch, unchanged, and the text after the end marker does not change.",
             "FR-3: Every synced file that differs from that branch is copied unchanged from it, and `.github/workflows/protocol.yml` becomes a copy of its `tests/drift-check/protocol-caller.yml`.",
             f"FR-4: No other file changes. The pull request stays open until the window, with `needs:review`; its Verification runs locally. Its body keeps `Closes isthmos/{_repo}#{_prepnum}` until the window; the human changes it to `Closes barvak-lang/{_name}#{_prepnum}` in step 4 of N-WINDOW."],
         ac=["AC-1: The drift check of that branch, run locally against this branch, reports no difference.",
             "AC-2: No reference of the kinds of step 4 to the organization `isthmos` is left in this repository.",
             "AC-3: The pull request changes only the files of Interfaces."],
         nfr=[f"NFR-{2 if _repo == 'spec' else 1}: Copies only; nothing is edited by hand."],
         scope_out=["Merging the pull request (the human, in N-WINDOW)", "Changing the copied files (they change in the pull request of N-ORG-PREP-GITHUB)", "Text references and the organization name in this repository's own files: N-REFS-" + _repo.upper()],
         interfaces=["AGENTS.md (the marker lines and the common block)", ".github/workflows/protocol.yml",
                     "The synced files that the pull request of N-ORG-PREP-GITHUB changes, among `CLAUDE.md`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md`, `.githooks/pre-push`, `.claude/settings.json`, `.claude/hooks/*`, `agents/roles/*.md` and `.claude/agents/*.md`"],
         verify="\n".join([f"B=$(gh api graphql -f query='{{repository(owner:\"barvak-lang\",name:\".github\"){{issue(number:137){{closedByPullRequestsReferences(first:5,includeClosedPrs:false){{nodes{{headRefName}}}}}}}}}}' --jq '.data.repository.issue.closedByPullRequestsReferences.nodes[0].headRefName') && echo \"$B\" && rm -rf {_ref} && git clone -q --depth 1 --branch \"$B\" https://github.com/barvak-lang/.github.git {_ref} && python3 {_ref}/tests/drift-check/drift_check.py --protocol {_ref} --caller .; echo \"drift=$?\"   # AC-1: the branch name and drift=0",
                           _ORGREF_CHECK + "   # AC-2: prints nothing and refs=1",
                           "git fetch origin && git diff --name-only origin/develop...HEAD   # AC-3: only files of Interfaces",
                           "# The Protocol check of this pull request is expected to fail until the window."]))

_WIN_META = """gh api --paginate "repos/{o}/{r}/issues?state=all&per_page=100" --jq '.[] | select(.pull_request | not) | "\\(.number)\\t\\(.type.name // "-")\\t\\(.milestone.title // "-")\\t\\([.labels[].name] | sort | join(","))"' | sort -n"""
_WIN_LINKS = "python3 scripts/roadmap-links.py check {repos} --in window-links.json {maps}; echo \"check=$?\""
_WIN_STEPS = [("spec", "--repo barvak-lang/.github --repo barvak-lang/spec --repo isthmos/rfcs --repo isthmos/isthmos", "--map isthmos/.github=barvak-lang/.github --map isthmos/spec=barvak-lang/spec", "barvak-lang", "spec", "meta-spec.txt"),
              ("rfcs", "--repo barvak-lang/.github --repo barvak-lang/spec --repo barvak-lang/rfcs --repo isthmos/isthmos", "--map isthmos/.github=barvak-lang/.github --map isthmos/spec=barvak-lang/spec --map isthmos/rfcs=barvak-lang/rfcs", "barvak-lang", "rfcs", "meta-rfcs.txt"),
              ("isthmos (it becomes `barvak`)", "--repo barvak-lang/.github --repo barvak-lang/spec --repo barvak-lang/rfcs --repo barvak-lang/barvak", "--map isthmos=barvak-lang --map isthmos/isthmos=barvak-lang/barvak", "barvak-lang", "barvak", "meta-isthmos.txt")]
_WIN_FULLMAP = "--map isthmos=barvak-lang --map isthmos/isthmos=barvak-lang/barvak"
task("N-WINDOW", ".github", "Foundations", "E-FOUND",
     "Transfer window: move the four repositories to barvak-lang", ["type:chore", "area:governance"],
     executor="Human", size="M", priority="High", blocked_by=["N-PREP", "N-CODE", "N-DOCS-SPEC", "N-DOCS-RFCS", "N-DOCS-ISTHMOS"],
     context=_RENAME_CTX + " This task is the transfer window of RFC 0015, run by the human with no agent at work. It starts when the four pull requests of N-ORG-PREP (barvak-lang/.github#137, barvak-lang/spec#52, barvak-lang/rfcs#42, barvak-lang/barvak#119) are open and reviewed; their issues close when those pull requests are merged in step 4, so they are not blockers of this task. Positions recorded with the decision of RFC 0015: the issues that the window's pull requests close (the four N-ORG-PREP issues) are expected to be Done, so their Status is left out of the comparison with the window backup, and the last import does not set their old Status again; the unresolved questions are checked by the pilot and after the window. Human decision of 2026-12-22 (Q4): the registry and schedule scripts change in N-ISSUES, right after the window, so the final check leaves them out and nobody runs them until then. The link backup is exported again in step 0, like the board, so the final check compares with the state right before the first transfer. The agent launcher already accepts `isthmos` and `barvak`: the human updates it before the window, so step 2 changes only the git remotes (human decisions of 2026-12-22). Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/138#issuecomment-7938155072): B1 option (a) with an adjustment, every check of step 3 has its full command, the board (`import`, which writes) is checked only in the pilot and in the final check, and after `spec`, `rfcs` and the compiler only `roadmap-links.py check` with the `--map` pairs of the repositories already transferred, plus the issue list of the repository just moved; M1, the link export of step 0 has its command; M2, the body edit is the event that runs the Protocol check again, closing and reopening the pull request if no check runs, never \"Re-run jobs\", and a GraphQL query checks the link; M3, the Status of this issue is set before step 0 and no field of the board changes until the final check, except by the workflow \"Item closed\"; M4, AC-6 covers the remotes and the sub-issue workflow; M5, a failed pull no longer prints the pass value; M6, the comment of FR-9 records what the window showed about the unresolved questions. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: Preconditions: N-PREP is closed, and its board number is in the four N-ORG-PREP pull requests; no agent is at work (no issue has `agent:working` and no launcher run is active). Before step 0 the human sets the Status of this issue to `In progress`; from step 0 until the final check no field of either board is changed by hand, so that the imports find what step 0 exported; the only expected changes are those of the workflow \"Item closed\" on the four N-ORG-PREP issues.",
         "FR-2: Step 0, before the first transfer, run from a clone of isthmos/.github at `develop`: the window backup `python3 scripts/roadmap-project-migrate.py export --owner isthmos --project 1 --out window-backup.json`, imported into the new board with `python3 scripts/roadmap-project-migrate.py import --owner barvak-lang --project <number> --in window-backup.json` until an import reports no item added and no item changed; the link backup `python3 scripts/roadmap-links.py export --repo isthmos/.github --repo isthmos/spec --repo isthmos/rfcs --repo isthmos/isthmos --out window-links.json`; and, for each repository `<repo>` of `.github`, `spec`, `rfcs` and `isthmos`, the list of its issues with type, milestone and labels: `" + _WIN_META.format(o="isthmos", r="<repo>") + " > meta-<repo>.txt`.",
         "FR-3: Step 1, the pilot: the human transfers `.github` to `barvak-lang` and checks, with these commands, that its issues keep their types, milestones and labels (`" + _WIN_META.format(o="barvak-lang", r=".github") + " | diff - meta-.github.txt`, no output), their parent and blocked-by links, including those with the other three repositories (`" + _WIN_LINKS.format(repos="--repo barvak-lang/.github --repo isthmos/spec --repo isthmos/rfcs --repo isthmos/isthmos", maps="--map isthmos/.github=barvak-lang/.github") + "`, `no differences` and check=0), and their items on the new board (`python3 scripts/roadmap-project-migrate.py import --owner barvak-lang --project <number> --in window-backup.json --map isthmos/.github=barvak-lang/.github`, no item added and no item changed). The board is checked with `import` only here and in the final check, because `import` writes. If any of these is lost, the window stops and the human decides on this issue before the other three repositories are transferred.",
         "FR-4: Step 2, right after each transfer and before any push: the git remote of that repository's local clone (its worktrees share it) points to `barvak-lang` (`git remote set-url origin https://github.com/barvak-lang/<name>.git`, where `<name>` is `barvak` for the compiler repository).",
         "FR-5: Step 3: the human transfers `spec`, `rfcs` and `isthmos`, which becomes `barvak`, in this order, each followed by step 2 and by these checks, where `--map` holds one pair for every repository already transferred: " + "; ".join(f"after {n}: `{_WIN_LINKS.format(repos=r, maps=m)}` (`no differences`, check=0) and `{_WIN_META.format(o=o, r=nm)} | diff - {mf}` (no output)" for n, r, m, o, nm, mf in _WIN_STEPS) + ". If a check fails, the window stops and the human decides on this issue.",
         "FR-6: Step 4: the human merges the four N-ORG-PREP pull requests, `.github` first. A pull request may be merged with the Protocol check failing only inside the window and only when every failing step fails because of a reference to `isthmos/` (the reusable workflow or the checkout of `isthmos/.github`, the `github.repository` conditions, or drift from the transferred `.github`); any other failure blocks the merge. Before each merge the human edits the body of the pull request from `Closes isthmos/<repo>#<number>` to `Closes barvak-lang/<repo>#<number>` (`Closes barvak-lang/barvak#119` for the compiler repository); that edit is the event that runs the Protocol check again. The human checks that the pull request is still linked to its issue: `gh api graphql -f query='{repository(owner:\"barvak-lang\",name:\"<name>\"){pullRequest(number:<pr>){closingIssuesReferences(first:5){nodes{url}}}}}' --jq '.data.repository.pullRequest.closingIssuesReferences.nodes[].url'` prints the URL of its issue. If no check runs after the edit, the human closes and reopens the pull request; \"Re-run jobs\" is never used, because it runs again with the old body. If the check fails for a cause other than the three allowed, the stop rule applies.",
         "FR-7: Step 5: the workflow that adds sub-issues to the board is set up again on the new board.",
         "FR-8: The final check: in each of the four clones, at `develop`, no reference of the kinds of step 4 to `isthmos` is left outside the excluded paths and the registry and schedule scripts; a copy of the window backup in which the four N-ORG-PREP issues have Status `Done` (`jq` command in Verification), imported with `" + _WIN_FULLMAP + "`, makes no change; `roadmap-links.py check` of the four repositories in `barvak-lang` with `window-links.json` and the same `--map` reports no differences; and the issue lists of FR-2, taken again with the new owners, are equal to those of step 0.",
         "FR-9: After the final check the human closes project 1 of `isthmos` and keeps it as an archive, not deleted, and records on this issue the result of every step and what the window showed about the unresolved questions of RFC 0015: whether the callers that still used `uses: isthmos/.github/...@develop` failed after the transfer of `.github`, and whether `gh api repos/isthmos/<repo>` was redirected."],
     ac=["AC-1: The four repositories are in `barvak-lang`, and the compiler repository is `barvak-lang/barvak`.",
         "AC-2: Every check of FR-3 and FR-5 passed for each repository, or the window stopped and the decision is recorded on this issue.",
         "AC-3: The four N-ORG-PREP pull requests are merged, each linked to its issue, and every merge with the Protocol check failing meets FR-6.",
         "AC-4: Every check of FR-8 passed, and the old board is closed.",
         "AC-5: A comment on this issue records the result of every step and the observations of FR-9.",
         "AC-6: The git remote of each local clone points to `barvak-lang` (FR-4), and the workflow \"Auto-add sub-issues to project\" is enabled on the new board (FR-7)."],
     scope_out=["Agent work of any kind during the window", "The registry, the schedule script and the open issues: N-ISSUES", "Text references in documents: N-REFS and its copies", "Local folders and notes, and the agent launcher: N-LOCAL and the human", "Creating any repository or fork in `isthmos` (never, RFC 0015)"],
     interfaces=["The repositories `.github`, `spec`, `rfcs` and `isthmos` (transfer settings)", "Project 1 of `isthmos` and the board \"Barvak Roadmap\" of `barvak-lang`", "The four N-ORG-PREP pull requests", "The git remotes of the local clones", "scripts/roadmap-project-migrate.py and scripts/roadmap-links.py (run, not changed)", "This issue (comment with the result of every step)"],
     verify="for r in .github spec rfcs isthmos; do git -C ../$r pull -q --ff-only || echo \"$r pull failed\"; (cd ../$r || exit 9; " + _ORGREF_CHECK.replace("; echo \"refs=$?\"", "") + "; echo \"$r refs=$?\"); done   # AC-4: prints only the four refs=1 lines, no \"pull failed\" (run from a clone whose siblings are the four clones, before N-LOCAL renames them)\n"
            + """jq --argjson done '["https://github.com/isthmos/.github/issues/137", "https://github.com/isthmos/spec/issues/52", "https://github.com/isthmos/rfcs/issues/42", "https://github.com/isthmos/isthmos/issues/119"]' '.items |= map(if (.url as $u | $done | index($u)) then .status = "Done" else . end)' window-backup.json > window-backup-final.json && python3 scripts/roadmap-project-migrate.py import --owner barvak-lang --project <number> --in window-backup-final.json """ + _WIN_FULLMAP + """   # AC-4: no item added and no item changed
""" + _WIN_LINKS.format(repos="--repo barvak-lang/.github --repo barvak-lang/spec --repo barvak-lang/rfcs --repo barvak-lang/barvak", maps=_WIN_FULLMAP) + """   # AC-4: no differences, check=0
""" + "; ".join(f"{_WIN_META.format(o='barvak-lang', r=nm)} | diff - {mf} >/dev/null; echo \"{nm} meta=$?\"" for nm, mf in [(".github", "meta-.github.txt"), ("spec", "meta-spec.txt"), ("rfcs", "meta-rfcs.txt"), ("barvak", "meta-isthmos.txt")]) + """   # AC-4: four lines with meta=0
gh api graphql -f query='{organization(login:"isthmos"){projectV2(number:1){closed}}}' --jq .data.organization.projectV2.closed   # AC-4: true
for r in .github spec rfcs isthmos; do git -C ../$r remote get-url origin; done   # AC-6: four https://github.com/barvak-lang/ URLs, the compiler ending in barvak.git
gh api graphql -f query='{organization(login:"barvak-lang"){projectV2(number:<number>){workflows(first:20){nodes{name enabled}}}}}' --jq '.data.organization.projectV2.workflows.nodes[] | "\\(.name) \\(.enabled)"'   # AC-6: the line "Auto-add sub-issues to project true"
# AC-1 to AC-3 and AC-5: verified by the human who runs the window, in the comment on this issue.""")

task("N-ISSUES", ".github", "Foundations", "E-FOUND",
     "Rename the registry and schedule scripts to barvak-roadmap and update the open issues", ["type:chore", "area:governance"],
     size="M", priority="High", blocked_by=["N-WINDOW"],
     context=_RENAME_CTX + " This task is step 5 of the order: the open issues, whose bodies the registry renders. Human decisions of 2026-12-22: the open issues are updated once, after the window (Q2 option (a)); if the window is delayed, the orchestrator proposes a targeted `--update` of the tasks to be launched before it (for example C-INDENT); the scripts are renamed to `barvak-roadmap-*.py` here, not in the window, and their `ORG`, `PROJECT` and repository names change here too, so the final check of N-WINDOW leaves them out and nobody runs them between the window and this task (Q4). The hidden marker `<!-- isthmos-key: KEY -->` that links each entry to its issue stays: closed issues are not edited (RFC 0015), so a new marker would break the link to them. Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/139#issuecomment-7937463177): B1, the registry keys do not change, and the suffix `-ISTHMOS` stays although the repository becomes `barvak`, an exception to the rule for derived names, because the key lives in the marker of open and closed issues; B2, the list of keys is the open issues with a marker, and the Verification proves that no closed issue was edited, from a timestamp taken right before the first write; M1, the lines that search for or map the old name stay; M2, the real references to the script paths and `docs/CONTEXT.md` in Interfaces; M3, the descriptions of labels and milestones on GitHub are out of scope; M4, `--update` runs after the last push; M5, the board is found by its title. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: `scripts/isthmos-roadmap-setup.py` and `scripts/isthmos-roadmap-schedule.py` are renamed with `git mv` to `scripts/barvak-roadmap-setup.py` and `scripts/barvak-roadmap-schedule.py`, and every reference to the old paths changes: the schedule script's import, `agents/roles/README.md`, `docs/CONTEXT.md` and the Verification commands of the registry entries.",
         "FR-2: `ORG = \"barvak-lang\"`, `PROJECT = \"Barvak Roadmap\"`, the compiler repository is `barvak` in `REPOS` and in every entry, and every `gh` call of both scripts works against `barvak-lang` and its board, which the scripts find by its title `PROJECT`. The registry keys do not change: the eight keys that end in `-ISTHMOS` (for example `N-REFS-ISTHMOS`) keep that suffix while the repository of their entries becomes `barvak` (an exception to the rule for derived names, human decision of 2026-12-22, because the key lives in the marker of open and closed issues).",
         "FR-3: The text of every entry uses the names of RFC 0015: the language names and the references to the organization (`barvak-lang/<repo>#<n>`, `barvak-lang/barvak#<n>`, links). A line that names Isthmos as the former name stays, and so does the `isthmos-key` marker (Context). Lines that search for or map the old name also stay, because they must still find it: the AC-1 grep of N-REFS and its copies, the Verification of N-WINDOW, `_ORG_STRIP_RULES`, `_ORGREF_CHECK`, the `--map isthmos=barvak-lang` arguments and the AC-4 line of this task.",
         "FR-4: Every open issue that has a registry key gets its body from the branch with `--update KEYS`, after the last push to the branch. KEYS are the keys of the open issues that carry the marker, read per repository from `gh api --paginate \"repos/barvak-lang/<repo>/issues?state=open&per_page=100\"`. `--update ALL` and a run without `--update` are not allowed, because they also edit closed issues. Closed issues do not change (RFC 0015). Right before the first write, the agent records the UTC time on this issue; running the same `--update KEYS` again after a failure is safe."],
     ac=["AC-1: For every open issue that has a registry key, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The pull request changes only the two renamed scripts and the files that named their old paths, and its body lists those files.",
         "AC-3: No key of the registry appears twice.",
         "AC-4: In the two scripts, the lines that still contain `isthmos` in any case are only the `isthmos-key` marker, lines whose only `isthmos` is inside a registry key, lines that name Isthmos as the former name and the lines of FR-3 that search for or map the old name.",
         "AC-5: The title and body of the pull request say that it renames the scripts and records the registry, and implements none of the tasks it changes.",
         "AC-6: The set of registry keys is the same as on `develop`.",
         "AC-7: No closed issue with a registry key was edited by this task."],
     scope_out=["Closed issues and merged pull requests (RFC 0015)", "Implementing any task of the registry", "Text references in documents other than the paths of FR-1: N-REFS", "Changing the `isthmos-key` marker or any registry key", "Label and milestone descriptions on GitHub (area:cli; v0.1.0-alpha, v0.3.0-alpha, v0.5.0-alpha in the four repositories): applied by the human right after this task is merged, from the LABELS and MILESTONES texts of the script (human decision of 2026-12-22)"],
     interfaces=["scripts/isthmos-roadmap-setup.py (renamed to scripts/barvak-roadmap-setup.py: `ORG`, `PROJECT`, `REPOS` and every entry)", "scripts/isthmos-roadmap-schedule.py (renamed to scripts/barvak-roadmap-schedule.py)", "agents/roles/README.md (the path of the registry script)", "docs/CONTEXT.md (the path of the schedule script)", "The open issues of the four repositories (bodies, with `--update`)"],
     verify="""python3 - <<'PY'   # AC-1: prints [] (needs gh)
import json, subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
bad = []
for k, it in index.items():
    if "number" not in it: continue
    issue = json.loads(subprocess.run(["gh", "api", f"repos/barvak-lang/{it['repo']}/issues/{it['number']}"], capture_output=True, text=True).stdout)
    if issue["state"] == "open" and issue["body"].strip() != g["render"](it, index).strip(): bad.append(k)
print(bad)
PY
git fetch origin && git diff --name-status origin/develop...HEAD   # AC-2: the two renames and the files that named the old paths
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-3: prints []
git grep -n -i isthmos -- scripts/barvak-roadmap-setup.py scripts/barvak-roadmap-schedule.py | grep -v 'isthmos-key'   # AC-4: only the lines that AC-4 allows
python3 - <<'PY'   # AC-6: prints set()
import subprocess
def keys(src):
    m = 'if __name__ == "__main__":'; i = src.rindex(m); g = {"__name__": "x"}; exec(src[:i] + "if False:" + src[i + len(m):], g); return {it["key"] for it in g["ITEMS"]}
old = subprocess.run(["git", "show", "origin/develop:scripts/isthmos-roadmap-setup.py"], capture_output=True, text=True, check=True).stdout
print(keys(old) ^ keys(open("scripts/barvak-roadmap-setup.py").read()))
PY
T="<the UTC time recorded on this issue before the first write, as 2026-12-31T12:00:00Z>"; for r in .github spec rfcs barvak; do gh api --paginate "repos/barvak-lang/$r/issues?state=closed&since=$T&per_page=100" --jq '.[] | select(.pull_request | not) | select((.body // "") | test("isthmos-key:")) | .html_url'; done   # AC-7: prints nothing (needs gh)
# AC-4 and AC-5: verified by the person who reviews the pull request.""")

task("N-REFS", ".github", "Foundations", "E-FOUND",
     "Renew the text references to the organization in barvak-lang/.github", ["type:docs", "area:governance"],
     size="S", priority="High", blocked_by=["N-ISSUES"],
     context=_RENAME_CTX + " After the transfer window, the references to the organization that GitHub or a tool resolves or runs already point to `barvak-lang` (N-ORG-PREP-GITHUB), and the registry and its scripts were renamed in N-ISSUES. This task renews the rest of the text: references such as `(isthmos/.github#25)`, links to `github.com/isthmos/...` and the name of the organization. Whether such references keep working through the redirect is not documented (RFC 0015), and before the transfer a reference to `barvak-lang` would not resolve, so they change only now (human decision of 2026-12-22, Q1 option (a)). Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/140#issuecomment-7937524351): B1 option (a), `tests/roadmap-links/` is excluded like `tests/project-migrate/`; M1 option (a), the dated entries of `docs/CONTEXT.md` §6 keep their names; M2, a line may be wrapped again when the new name makes it too long. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2). Some files are synced, so once this task is merged the drift check fails in spec, rfcs and barvak until N-REFS-SPEC, N-REFS-RFCS and N-REFS-ISTHMOS copy them.",
     fr=["FR-1: In every file of the repository except `docs/decisions/`, `reference/`, `scripts/barvak-roadmap-setup.py`, `scripts/barvak-roadmap-schedule.py`, `tests/project-migrate/` and `tests/roadmap-links/`, every remaining mention of the organization changes: `isthmos/<repo>#<n>` becomes `barvak-lang/<repo>#<n>` and `isthmos/isthmos#<n>` becomes `barvak-lang/barvak#<n>`; links `https://github.com/isthmos/...` point to `https://github.com/barvak-lang/...`, with `isthmos/isthmos` becoming `barvak-lang/barvak`; `isthmos/.github` becomes `barvak-lang/.github`; the name of the organization in text becomes `barvak-lang`; in `docs/CONTEXT.md`, the compiler repository name `isthmos` becomes `barvak`, the board name \"Isthmos Roadmap\" becomes \"Barvak Roadmap\" and the organization display name \"Isthmos Health\" becomes \"Barvak Health\" (left by N-DOCS, human decision of 2026-12-22).",
         "FR-2: A line that names Isthmos or the organization `isthmos` as the former name stays as it is, and so do the dated entries of `docs/CONTEXT.md` §6, which keep the names they had on that date. A line that the new name makes longer than the markdownlint limit may be wrapped again, with no other change of wording.",
         "FR-3: No rule, behavior or test expectation changes."],
     ac=["AC-1: In the files of FR-1, every line that still contains `isthmos` in any case names it as the former name or is a dated entry of `docs/CONTEXT.md` §6.",
         "AC-2: The unit tests of `tests/protocol-check`, `tests/drift-check`, `tests/project-migrate` and `tests/roadmap-links` pass.",
         "AC-3: The changed Markdown files have no more markdownlint errors than the same files on `develop`."],
     scope_out=["`docs/decisions/` and `reference/`", "The markdownlint findings that files already have on `develop`", "The registry and schedule scripts (N-ISSUES)", "`tests/project-migrate/` and `tests/roadmap-links/` (their tests use the old URLs on purpose)", "Label and milestone descriptions on GitHub: applied by the human right after N-ISSUES is merged (human decision of 2026-12-22)", "Copying the synced files to spec, rfcs and barvak: N-REFS-SPEC, N-REFS-RFCS and N-REFS-ISTHMOS"],
     interfaces=["Every file of barvak-lang/.github except docs/decisions/, reference/, scripts/barvak-roadmap-setup.py, scripts/barvak-roadmap-schedule.py, tests/project-migrate/ and tests/roadmap-links/ (text references to the organization only)"],
     verify="""git grep -n -i isthmos -- . ':!docs/decisions' ':!reference' ':!scripts/barvak-roadmap-setup.py' ':!scripts/barvak-roadmap-schedule.py' ':!tests/project-migrate' ':!tests/roadmap-links'   # AC-1: only lines that name the former name and the dated entries of docs/CONTEXT.md §6
for d in protocol-check drift-check project-migrate roadmap-links; do python3 -m unittest discover -s tests/$d 2>&1 | tail -1; done   # AC-2: OK four times
LINTNOWORSE   # AC-3: after is not greater than before
# Reviewed by the person who reviews the pull request: AC-1, the rendered Markdown on GitHub and every link.""".replace("LINTNOWORSE", _LINT_NOWORSE))

for _repo, _name in [("spec", "spec"), ("rfcs", "rfcs"), ("isthmos", "barvak")]:
    _ref = f"../barvak-github-ref-{_name}"
    _excl = {"spec": "`reference/`", "rfcs": "the RFCs under `text/` (accepted or withdrawn) and `reference/`", "isthmos": "the existing entries of CHANGELOG.md and `reference/`"}[_repo]
    _rr = {"spec": "https://github.com/barvak-lang/spec/issues/53#issuecomment-7938206017, Ready", "rfcs": "https://github.com/barvak-lang/rfcs/issues/43#issuecomment-7938217126, Not ready", "isthmos": "https://github.com/barvak-lang/barvak/issues/120#issuecomment-7938273712, Ready"}[_repo]
    _excl_git = {"spec": "':!reference'", "rfcs": "':!text' ':!reference'", "isthmos": "':!CHANGELOG.md' ':!reference'"}[_repo]
    task(f"N-REFS-{_repo.upper()}", _name, "Foundations", "E-FOUND",
         f"Copy the renewed synced files to {_name} and renew its own text references", ["type:docs", "area:governance"],
         size="XS", priority="Medium", blocked_by=["N-REFS"],
         context=_RENAME_CTX + f" N-REFS (barvak-lang/.github#140) renews the text references to the organization in barvak-lang/.github, including synced files, so once it is merged the drift check fails on every pull request of this repository until this copy is merged. This task also renews the text references in this repository's own files, with the same rule. The three copies are launched together." + (" The existing CHANGELOG.md entries stay as written, as in N-CODE (human decision of 2026-12-22)." if _repo == "isthmos" else "") + (" The Definition of done item about RFCs is not applicable (copy only): this task creates no RFC." if _repo == "rfcs" else "") + f" Human decisions of 2026-12-22 on the Ready reviews of the N-REFS copies (this task: {_rr}): the bare repository slug, such as the heading after the end marker of AGENTS.md, follows the rule of FR-2 (barvak-lang/barvak#120, M1, also applied to spec and rfcs, whose AGENTS.md has the same heading)" + (", and the RFCs under `text/` are excluded whether accepted or withdrawn (B1 option (a)), and the Definition of done item about RFCs is not applicable (M1)" if _repo == "rfcs" else "") + ". These edits only apply what the reviews asked for, so none is repeated (AGENTS.md §2).",
         fr=["FR-1: The text between the marker lines of AGENTS.md becomes the whole AGENTS.md of barvak-lang/.github@develop, unchanged, and every synced file that differs is copied unchanged from it.",
             f"FR-2: In this repository's own files, except {_excl}, every text reference to the organization is renewed with the rule of N-REFS FR-1, and a line that names Isthmos or the organization `isthmos` as the former name stays. `isthmos/{_repo}` becomes `barvak-lang/{_name}` wherever it appears, including the heading after the end marker of AGENTS.md.",
             "FR-3: No rule, behavior or test expectation changes."],
         ac=["AC-1: The drift check of barvak-lang/.github@develop, run locally against this branch, reports no difference.",
             f"AC-2: Outside {_excl}, every line that still contains `isthmos` in any case names it as the former name.",
             "AC-3: The changed Markdown files have no more markdownlint errors than the same files on `develop`.",
             "AC-4: On this task's own pull request, the protocol check runs and passes, drift steps included."],
         nfr=[f"NFR-{2 if _repo == 'spec' else 1}: The synced files are copies; nothing in them is edited by hand."],
         scope_out=["Changing the copied files (they change in barvak-lang/.github)", _excl[0].upper() + _excl[1:], "Any rule specific to this repository"],
         interfaces=["AGENTS.md (the common block and the text after the end marker)", "The synced files that N-REFS changed",
                     f"Every other file of this repository except {_excl} (text references to the organization only)"],
         verify="\n".join([f"rm -rf {_ref} && git clone -q --depth 1 --branch develop https://github.com/barvak-lang/.github.git {_ref} && python3 {_ref}/tests/drift-check/drift_check.py --protocol {_ref} --caller .; echo \"drift=$?\"   # AC-1: drift=0",
                           f"git grep -n -i isthmos -- . {_excl_git}   # AC-2: only lines that name the former name",
                           _LINT_NOWORSE + "   # AC-3: after is not greater than before",
                           _PRCHECKS.format(owner="barvak-lang", name=_name, ac="AC-4")]))

# ------------------------------------------------- Visual identity (human decisions of 2026-12-22)

task("N-BRAND", ".github", "Foundations", "E-FOUND",
     "Add the Barvak visual identity", ["type:docs", "area:governance"],
     size="S", priority="Medium", blocked_by=["N-REFS"],
     context="The human approved the visual identity of Barvak on 2026-12-22. The source files are in the local folder `../brand/barvak-logo/`, next to the clones and outside the repositories. This repository is public, so it keeps the originals. If a source file is missing or its SHA-256 is not the one of FR-1, the stop rule applies. This identity replaces the Isthmos logos that `docs/CONTEXT.md` §6 (2026-12-11) calls official (human decision of 2026-12-22); that dated entry is not edited here. The `LICENSE` file does not exist yet (barvak-lang/.github#7), so `brand/README.md` names the license without a link to it.",
     fr=["FR-1: These files are copied unchanged from the source folder: `brand/logo-light.png` from `barvak-logo-transparente-para-claro.png` (SHA-256 `0e2b1e7de225afd889c209073d6f6aa6cf03abb453011b96e4a232208614538b`); `brand/logo-dark.png` from `barvak-logo-transparente-para-oscuro.png` (SHA-256 `4f496a3c9db915296f4b76ba9af32a282091fa565eaa4661cece5bbb801f6714`); `brand/isotype.png` from `barvak-isotipo-transparente.png` (SHA-256 `1d7036c10a7fb5443face494e9c2ee1d0394108e8dad13dba367e3b6b6833d59`); `brand/isotype-dark.png` from `barvak-isotipo-transparente-para-oscuro.png` (SHA-256 `d23de1aac52c79c91a2554eeef1fc2dcf4f4693c6b7f81691ebc7f977bb25850`); `brand/favicon.png` from `favicon/favicon-32.png` (SHA-256 `0178261865d4d1fbbf24d97a0ba8a90a1febddc9b13fad39f37fa6339d56e68b`); `brand/bvk-light.png` from `icono-bvk/bvk-tema-claro-128.png` (SHA-256 `635fc326bd29dd86ea57475b8faecb6edad1cef6cf6294852ed2d50b58ab8745`); `brand/bvk-dark.png` from `icono-bvk/bvk-tema-oscuro-128.png` (SHA-256 `156eeab9371f5fe3b65e2d2c144a1b0a7c93f54333272e95bcc41b40938307ba`); `brand/avatar.png` from `barvak-avatar-github.png` (SHA-256 `d5466cc64edb4fec138c50db9045400a65e3bbf3cb72ef2c601135d675805f6e`).",
         "FR-2: `brand/README.md` lists each file and its use: `logo-light.png` and `isotype.png` on light backgrounds; `logo-dark.png` and `isotype-dark.png` on dark backgrounds; `bvk-light.png` and `bvk-dark.png` for `.bvk` files in light and dark themes; `favicon.png` for a future website; `avatar.png` on any background. It says that this identity replaces the Isthmos logos that `docs/CONTEXT.md` §6 (2026-12-11) calls official.",
         "FR-3: `brand/README.md` gives the palette: `#243441`, `#365065`, `#FFAC30` and `#F7F4EF`, and for dark backgrounds `#47657E` and `#7393AC`. It says that `#FFAC30` is not used for text on a light background.",
         "FR-4: `brand/README.md` says that the logo uses the typeface Montserrat ExtraBold (SIL Open Font License) and that the font file is not included.",
         "FR-5: `brand/README.md` says that the logo may be used to refer to Barvak, without modifying it or suggesting official endorsement, and that the Apache-2.0 license grants no trademark rights."],
     ac=["AC-1: The SHA-256 of the eight files is the one of FR-1.",
         "AC-2: The pull request adds only the eight PNG files and `brand/README.md`.",
         "AC-3: `brand/README.md` has no markdownlint errors and contains FR-2 to FR-5."],
     scope_out=["SVG files and the font file", "`profile/README.md` (F-PROFILE)", "The icons of the VS Code extension (N-BRAND-VSCODE)", "Any website", "The REPL and its banner, `--info` and `--quiet` (they need their own RFC)"],
     interfaces=["brand/logo-light.png", "brand/logo-dark.png", "brand/isotype.png", "brand/isotype-dark.png", "brand/favicon.png", "brand/bvk-light.png", "brand/bvk-dark.png", "brand/avatar.png", "brand/README.md"],
     verify="""sha256sum -c - <<'SUMS'   # AC-1: eight lines with OK
0e2b1e7de225afd889c209073d6f6aa6cf03abb453011b96e4a232208614538b  brand/logo-light.png
4f496a3c9db915296f4b76ba9af32a282091fa565eaa4661cece5bbb801f6714  brand/logo-dark.png
1d7036c10a7fb5443face494e9c2ee1d0394108e8dad13dba367e3b6b6833d59  brand/isotype.png
d23de1aac52c79c91a2554eeef1fc2dcf4f4693c6b7f81691ebc7f977bb25850  brand/isotype-dark.png
0178261865d4d1fbbf24d97a0ba8a90a1febddc9b13fad39f37fa6339d56e68b  brand/favicon.png
635fc326bd29dd86ea57475b8faecb6edad1cef6cf6294852ed2d50b58ab8745  brand/bvk-light.png
156eeab9371f5fe3b65e2d2c144a1b0a7c93f54333272e95bcc41b40938307ba  brand/bvk-dark.png
d5466cc64edb4fec138c50db9045400a65e3bbf3cb72ef2c601135d675805f6e  brand/avatar.png
SUMS
git fetch origin && git diff --name-status origin/develop...HEAD   # AC-2: nine lines with A, the files of Interfaces
npx markdownlint-cli2@0.24.2 brand/README.md; echo "exit=$?"   # AC-3: "Linting: 1 file", "Summary: 0 issues", exit=0
# AC-3, the content of FR-2 to FR-5 and the rendered Markdown: reviewed by the person who reviews the pull request.""")

# ------------------------------------------------- Barvak rename: local names (RFC 0015)

task("N-LOCAL", ".github", "Foundations", "E-FOUND",
     "Rename the local folders and tools after the Barvak rename", ["type:chore", "area:governance"],
     executor="Human", size="XS", priority="Medium", blocked_by=["N-ISSUES"],
     context=_RENAME_CTX + " This is step 6 of the order: local tools, folders and notes. The git remotes are not part of it: they are updated inside the window (N-WINDOW, step 2). The orchestrator's notes are changed by the orchestrator with the human's permission. Claude Code keeps one project folder, named after the path, for each folder where a session ran, so those folders must follow the renames or their memory is lost. Git links each worktree to its clone with absolute paths in both directions, so renaming a folder breaks those links until `git worktree repair` runs. Human decisions of 2026-12-22 on its Ready review (https://github.com/barvak-lang/.github/issues/141#issuecomment-7937517797): B1 option (a), the order of FR-2 with `git worktree repair`; B2, the precondition of FR-1; M1, the agent launcher already accepts `isthmos` and `barvak` (the human updates it before the window), so step 2 of N-WINDOW only changes the remotes and this task only renames the launcher file and sets its model, done by the human; M2, the reference clones are deleted; M3, the Claude Code project folders of each clone; M4, the orchestrator's notes are named; M5, read-only checks on disk and the person who verifies them. These edits only apply what the review asked for, so it is not repeated (AGENTS.md §2).",
     fr=["FR-1: Precondition: no agent is at work: no open issue of `barvak-lang` has `agent:working`, no launcher run is active, and no other Claude Code session is open in the working folder. If one is, the human waits.",
         "FR-2: Folders, in this order: (1) in each clone, the worktrees of merged tasks are removed with `git worktree remove`, then `git worktree prune` runs; (2) the reference clones `isthmos-github-ref*` (separate clones of `.github` with the old remote) are deleted, because the Verification lines clone them again when needed; (3) with `mv`, the working folder becomes `Barvak`, the clone `isthmos` becomes `barvak`, and each remaining worktree whose name contains `isthmos` gets the new repository name (for example `isthmos-issue-<n>` becomes `barvak-issue-<n>`); (4) in each clone, `git worktree repair` runs with the new path of each of its worktrees. New worktrees are named after the new repository names.",
         "FR-3: The orchestrator's notes: the Claude Code project folders of the working folder and of each clone move to the names of their new paths (the clone `isthmos` becomes `barvak`); those of removed worktrees are not needed. The orchestrator's `CONTEXT.md` in the working folder and the shared memory (ai-memoria) use the new names. No helper script that holds board ids was found by the Ready review; if none exists, the item is recorded as not needed.",
         "FR-4: The agent launcher: the human renames `tools/isthmos-agent.sh` to `tools/barvak-agent.sh` and sets its model. Its repository names and owner were already changed by the human before the window.",
         "FR-5: The human records on this issue each item of FR-1 to FR-4 as done or not needed."],
     ac=["AC-1: Before FR-2, no open issue of `barvak-lang` has `agent:working` and no launcher run is active.",
         "AC-2: In each clone, `git worktree list` shows only paths under `Barvak`, with no `prunable` entry, and `git remote -v` shows `barvak-lang`.",
         "AC-3: The working folder has no folder whose name contains `isthmos`.",
         "AC-4: A comment on this issue lists each item of FR-1 to FR-4 as done or not needed, with the date."],
     scope_out=["The git remotes (N-WINDOW, step 2)", "The repository names and owner in the launcher (changed by the human before the window)", "Any file of a repository"],
     interfaces=["Local folders of the clones, worktrees and reference clones", "Claude Code project folders and ai-memoria", "The orchestrator's notes (`CONTEXT.md` in the working folder)", "The agent launcher `tools/isthmos-agent.sh` (renamed by the human)", "This issue (comment)"],
     verify="""gh search issues --owner barvak-lang --label agent:working --state open   # AC-1: prints nothing (needs gh)
for c in .github spec rfcs barvak; do (cd $c && git remote -v && git worktree list); done   # AC-2, run from the working folder: only barvak-lang remotes, only paths under Barvak, no "prunable"
ls | grep -i isthmos; echo "left=$?"   # AC-3, run from the working folder: left=1
# Verified by the human who closes this issue: AC-1 to AC-4, with the output of these commands in the comment of AC-4.""")

task("F-REGISTRY1219D", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: X-SKELETON prints a text", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). Human decision of 2026-12-19, from the critical path to the first executable Barvak program (a file with one function that prints a text, compiled by the `barvak` binary to Rust, built with cargo and run): X-SKELETON (barvak-lang/barvak#64) already runs a program end to end, but its example prints an integer; its FR-1 and AC-1 now print a text literal. X-SKELETON is in Backlog and has had no Ready review, so no review is repeated; the change is applied before that review.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: X-SKELETON (FR-1 and AC-1, a text literal instead of an integer) and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["X-SKELETON", "F-REGISTRY1219D"]'))
task("F-REGISTRY1219E", ".github", "Foundations", "E-FOUND",
     "Record the roadmap registry changes of 2026-12-19: the v0.1 tasks after RFC 0014", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="Every registry correction goes in a new branch with its own task (human decision of 2026-12-17). After RFC 0014 (health primitives in the core type system, accepted on 2026-12-19, https://github.com/barvak-lang/rfcs/pull/37#issuecomment-7875365097) and RFC 0013, a search of the registry found v0.1 tasks that did not cover the core health primitives. Human decisions of 2026-12-19: S-LEX gets the date and time literals of RFC 0014 and `icd10` and `icd11`; `dicom`, `hl7v2` and `gs1` stay in S-LEX and are reserved without content in S-NS, like atc; G-DECL accepts type arguments that name a declaration that is not a type; new tasks G-VALUESET (grammar), V-VALUESET (validation) and X-VALUESET (Rust code generation, blocked by V-VALUESET and X-CODEGEN, which is not changed); the TypeScript form of a value set goes to U-CODEGEN (barvak-lang/barvak#81), the TypeScript emitter that writes `dist/frontend`, as RFC 0014 places it. None of the changed tasks has had a Ready review, so no review is repeated.",
     fr=["FR-1: `develop` gets the registry changes applied on GitHub from this branch: S-LEX (FR-1, FR-5 and Context), S-NS (FR-4), G-DECL (FR-2), U-CODEGEN (FR-3), the new tasks G-VALUESET, V-VALUESET and X-VALUESET, and the entry of this task.",
         "FR-2: The pull request changes only the registry: no creation mode and no AGENTS.md; it implements none of the tasks it changes, and its title and body say so."],
     ac=["AC-1: For every entry of FR-1, the issue body on GitHub is equal to what the script renders from the branch.",
         "AC-2: The diff against `develop` touches only `scripts/barvak-roadmap-setup.py`.",
         "AC-3: The title and body of the pull request say that it only records the registry and implements none of the tasks it changes.",
         "AC-4: No key of the registry appears twice."],
     scope_out=["Implementing any of the tasks of FR-1"],
     interfaces=["scripts/barvak-roadmap-setup.py (registry entries)"],
     verify="""git fetch origin && git diff --name-only origin/develop...HEAD   # AC-2: prints only scripts/barvak-roadmap-setup.py
python3 - <<'PY'   # AC-1: prints [] (needs gh)
import subprocess
s = open("scripts/barvak-roadmap-setup.py").read(); m = 'if __name__ == "__main__":'; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g)
index = {it["key"]: it for it in g["ITEMS"]}
for k, (repo, number) in g["existing_issues"]().items():
    if k in index: index[k]["number"] = number
keys = KEYS
live = {k: subprocess.run(["gh", "api", f"repos/barvak-lang/{index[k]['repo']}/issues/{index[k]['number']}", "--jq", ".body"], capture_output=True, text=True).stdout for k in keys if "number" in index.get(k, {})}
print([k for k in keys if k not in live or live[k].strip() != g["render"](index[k], index).strip()])
PY
python3 -c 'from collections import Counter; s = open("scripts/barvak-roadmap-setup.py").read(); m = "if __name__ == \\"__main__\\":"; i = s.rindex(m); g = {"__name__": "x"}; exec(s[:i] + "if False:" + s[i + len(m):], g); print([k for k, c in Counter(it["key"] for it in g["ITEMS"]).items() if c > 1])'   # AC-4: prints []
# AC-3: verified by the person who reviews the pull request: the title and body say registry only, implementing none of the tasks it changes.""".replace("KEYS", '["S-LEX", "S-NS", "G-DECL", "U-CODEGEN", "G-VALUESET", "V-VALUESET", "X-VALUESET", "F-REGISTRY1219E"]'))

task("F-PRCHANGES", ".github", "Foundations", "E-FOUND",
     "AGENTS.md: how an agent addresses changes requested on its pull request, and a launcher mode for it", ["type:chore", "area:governance"],
     size="S", priority="Medium",
     context="On 2026-12-17 the person who reviewed the pull request of barvak-lang/.github#27 (https://github.com/barvak-lang/.github/pull/99) asked for a change. AGENTS.md only covers an agent taking a Task in `Ready` (§3.1), so no agent could address it, and a person made the change. Human decisions of 2026-12-17: this task writes the rule; the request comes from a person; the agent does not set `agent:working`, because Status does not change; the launcher mode is not part of this task (FR-3 option (a)), since `tools/barvak-agent.sh` is a local file outside the repositories. This task changes the synced block of AGENTS.md, so it goes together with the next change to AGENTS.md, to avoid syncing spec, rfcs and barvak again only for this.",
     fr=["FR-1: In AGENTS.md §3, after step 9, add this paragraph, wrapped at 100 columns like the rest of the file: `Changes requested in review. When the person who reviews asks for changes on the pull request of a Task in `In review`, an agent may be launched for that Task to address them. It works in the existing task branch, in its own worktree, adds commits without rewriting history, changes only what the request asks for and only within Interfaces, runs the Verification again, updates the pull request (acceptance criteria and verification output) and answers the request with a comment on the pull request. Status stays `In review` and the agent does not set `agent:working`. A request that is ambiguous or outside the issue scope follows the stop rule (section 5). Rule 7.5 does not apply to this Task's branch.`",
         "FR-2: This task creates no tasks: the sync tasks for spec, rfcs and barvak are created in the registry with the next change to AGENTS.md, blocked by this task.",
         "FR-3: Nothing else in AGENTS.md changes."],
     ac=["AC-1: §3 of AGENTS.md contains the text of FR-1 once.",
         "AC-2: The diff of AGENTS.md against `develop` has only the text of FR-1, in §3; checked by reading the diff, and the pull request says so.",
         "AC-3: The pull request changes only AGENTS.md."],
     scope_out=["The launcher mode of `tools/barvak-agent.sh` (a local file, changed by a person; FR-3 option (a), human decision of 2026-12-17)", "Creating or implementing the sync tasks", "Other changes to AGENTS.md"],
     interfaces=["AGENTS.md (§3)"],
     verify="""t='Changes requested in review. When the person who reviews asks for changes on the pull request of a Task in `In review`, an agent may be launched for that Task to address them. It works in the existing task branch, in its own worktree, adds commits without rewriting history, changes only what the request asks for and only within Interfaces, runs the Verification again, updates the pull request (acceptance criteria and verification output) and answers the request with a comment on the pull request. Status stays `In review` and the agent does not set `agent:working`. A request that is ambiguous or outside the issue scope follows the stop rule (section 5). Rule 7.5 does not apply to this Task'"'"'s branch.'
sed -n '/^## 3\\./,/^## 4\\./p' AGENTS.md | tr '\\n' ' ' | tr -s ' ' | grep -oF -- "$t" | wc -l   # AC-1: prints 1
git fetch origin && git diff origin/develop...HEAD -- AGENTS.md   # AC-2, after committing: only the text of FR-1, in §3
git diff --name-only origin/develop...HEAD   # AC-3, after committing: prints only AGENTS.md""")

task("A-ROLEPURPOSE", ".github", "Foundations", "E-AGENTSPEC",
     "Widen the Purpose of the advisory roles fhir and terminology", ["type:docs", "area:fhir", "area:terminology"],
     size="XS", priority="High",
     context="Human decision of 2026-12-17 on B1 of the Ready review of barvak-lang/rfcs#26 (https://github.com/barvak-lang/rfcs/issues/26#issuecomment-7814458860): the Purpose of fhir and terminology limits both roles to the health primitives RFC, so they could not draft barvak-lang/rfcs#18 or barvak-lang/rfcs#26 without a note in their Context. This task removes that limit. It joins the role batch: its pull request is merged together with those of barvak-lang/.github#27 and #34 to #38, and A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS, which it blocks, copy the two updated wrappers. Human decisions of 2026-12-17 on its Ready review (https://github.com/barvak-lang/.github/issues/107#issuecomment-7815097296), applied without a new review: M1 option (a), a Verification line for the wrapping of FR-1; M2, NFR-1. " + _BATCH_ORDER,
     fr=["FR-1: In `agents/roles/README.md`, the `Purpose:` bullet of fhir says `writes RFC drafts and reviews on FHIR; made active by [barvak-lang/.github#31][g31].` and that of terminology says `writes RFC drafts and reviews on terminology; made active by [barvak-lang/.github#31][g31].`, wrapped like the other bullets; nothing else in the README changes.",
         "FR-2: The `description:` line of `.claude/agents/fhir.md` is `description: Writes RFC drafts and reviews on FHIR.` and that of `.claude/agents/terminology.md` is `description: Writes RFC drafts and reviews on terminology.`; nothing else in the wrappers changes."],
     nfr=["NFR-1: " + ROLE_LIMIT],
     ac=["AC-1: Both role checks pass (BAD DESCRIPTION included) and the Purpose bullets of FR-1 read as written.",
         "AC-2: The diff of `agents/roles/README.md` against `develop` changes only the two Purpose bullets, including their continuation lines, and markdownlint passes on it.",
         "AC-3: The pull request changes only the three files of Interfaces."],
     scope_out=["The role files `agents/roles/fhir.md` and `agents/roles/terminology.md` (they only link to the registry)", "Copying the wrappers to spec, rfcs and barvak (A-SYNC3-*)", "The Owns and Never of the two roles"],
     interfaces=["agents/roles/README.md (the Purpose bullets of fhir and terminology)", ".claude/agents/fhir.md (the `description:` line)", ".claude/agents/terminology.md (the `description:` line)"],
     verify=_role_check("fhir") + "\n" + _role_check("terminology") + "\n" + r"""for r in fhir:FHIR terminology:terminology; do sed -n "/^## ${r%%:*}\$/,/^## /p" agents/roles/README.md | tr '\n' ' ' | tr -s ' ' | grep -qF -- "- Purpose: writes RFC drafts and reviews on ${r#*:}; made active by [barvak-lang/.github#31][g31]. - Owns:" || echo "BAD PURPOSE ${r%%:*}"; done   # FR-1: prints nothing
sed -n '/^## fhir$/,/^## tooling-lsp$/p' agents/roles/README.md | awk 'length > 80 {print "LONG: " $0}'   # FR-1 (wrapped like the other bullets): prints nothing
grep -x 'description: .*' .claude/agents/fhir.md .claude/agents/terminology.md   # FR-2: prints the two lines of FR-2
git fetch origin && git diff -U0 origin/develop...HEAD -- agents/roles/README.md | grep -E '^[-+]' | grep -vE '^(\+\+\+|---) '   # AC-2, after committing: prints only the old and new lines of the two Purpose bullets
npx markdownlint-cli2@0.24.2 agents/roles/README.md; echo "exit=$?"   # AC-2: "Linting: 1 file", "Summary: 0 issues in 0 files", exit=0
git diff --name-only origin/develop...HEAD   # AC-3, after committing: prints only the three files of Interfaces""")

task("F-SETUPARGS", ".github", "Foundations", "E-FOUND",
     "Setup script: reject unknown options and require an explicit creation mode", ["type:chore", "area:governance"],
     size="XS", priority="High",
     context="On 2026-12-16 the orchestrator ran `python3 scripts/barvak-roadmap-setup.py --help`. The script ignores arguments it does not know, so it started creation mode and recreated the labels of barvak-lang/.github, spec and rfcs with `--force` before it stopped on a closed pipe. The labels already matched the script, so nothing visible changed, but creation mode is not supposed to run: new issues are created by hand and then `--update` (barvak-lang/.github#71). Human decision of 2026-12-16: this task is an exception to the freeze on process changes, because an agent failed for this reason; until it is merged, the script is run only with an explicit mode. barvak-lang/.github#71, frozen, still says \"creation mode (without `--update`)\"; its wording follows this task when it is unfrozen.",
     fr=["FR-1: The script accepts exactly two forms: `--update KEY[,KEY…]` and `--create`. Any other argument list, including no arguments, `--help` and an unknown option, prints the usage to stderr and exits with code 2 before any call to `gh`.",
         "FR-2: Creation mode (labels, milestones, issue types, project, issues and links) runs only with `--create`; `--update` does not change.",
         "FR-3: The Usage section of the module docstring lists the two forms and says that any other argument list exits with code 2."],
     nfr=["NFR-1: Checked with a fake `gh` on `PATH` that records every call; no check calls GitHub."],
     ac=["AC-1: With no arguments, with `--help`, with `--bogus` and with `--create --bogus`, the script exits with code 2, prints the usage to stderr, and the fake `gh` records no call.",
         "AC-2: With `--create`, the first call the fake `gh` records is a `label create`, so creation mode starts.",
         "AC-3: With `--update` and no keys, the script still exits with its existing message and code 1, and the fake `gh` records no call.",
         "AC-4: The Usage section of the docstring matches FR-3."],
     scope_out=["What creation mode does once it runs (barvak-lang/.github#71)", "Changing `--update`", "Running the script against GitHub as part of this task"],
     interfaces=["scripts/barvak-roadmap-setup.py (`main` and the Usage section of the module docstring)"],
     verify=r'''d=$(mktemp -d) && printf '#!/bin/sh\necho "$*" >> "%s/calls"\nexit 1\n' "$d" > "$d/gh" && chmod +x "$d/gh"
for a in "" --help --bogus "--create --bogus"; do rm -f "$d/calls"; PATH="$d:$PATH" timeout 30 python3 scripts/barvak-roadmap-setup.py $a >/dev/null 2>"$d/err"; echo "[$a] exit=$? calls=$(cat "$d/calls" 2>/dev/null | wc -l) usage=$(grep -ci usage "$d/err")"; done   # AC-1: every line shows exit=2 calls=0 and usage of 1 or more
rm -f "$d/calls"; PATH="$d:$PATH" timeout 30 python3 scripts/barvak-roadmap-setup.py --create >/dev/null 2>&1; head -1 "$d/calls" | cut -d' ' -f1,2   # AC-2: prints label create
rm -f "$d/calls"; PATH="$d:$PATH" timeout 30 python3 scripts/barvak-roadmap-setup.py --update >/dev/null 2>"$d/err"; echo "exit=$? calls=$(cat "$d/calls" 2>/dev/null | wc -l)"; cat "$d/err"   # AC-3: exit=1 calls=0, then "--update needs a comma-separated list of keys"
sed -n '/^Usage/,/^$/p' scripts/barvak-roadmap-setup.py   # AC-4: the two forms and exit code 2''')

task("R-PROCESS", "rfcs", "Foundations", "E-RFC",
     "Define RFC process and template (RFC 0000)", ["type:rfc", "area:governance"],
     size="S", priority="High", blocked_by=["F-AGENTS", "A-COPY-RFCS"],
     context="RFCs record every design decision (AGENTS.md §1.4) and every new runtime dependency (§7.4). Agents may draft RFCs; only humans decide them. The RFC process cannot depend on an RFC, so its rules are the human decisions of 2026-12-16 recorded on this issue (https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783363497, https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783484594), taken after the Ready reviews (https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783163102, https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783773352, https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7783926180 for the decisions on the second one, and https://github.com/barvak-lang/rfcs/issues/5#issuecomment-7784086798, whose minor findings were applied afterwards). AGENTS.md and CLAUDE.md were copied to this repository by barvak-lang/rfcs#19.",
     fr=["FR-1: `text/0000-rfc-process.md` (RFC 0000) states when an RFC is required: every design decision (AGENTS.md §1.4) and every new runtime dependency (AGENTS.md §7.4), including at least syntax, semantics, standard namespaces, the security model, the runtime target, the compiler stage contracts, the compiler implementation language, the build artifacts and the supported FHIR versions. Anything else is handled with a normal issue.",
         "FR-2: `template.md` has an H1 with the RFC number and title, the line `Status: Proposed` right after it as a paragraph of its own, then the H2 sections Summary, Motivation, Design, Examples, Alternatives, Unresolved questions and Decision, in that order. The Examples section asks for examples marked as \"illustrative\" and \"not normative\" until the syntax RFCs are accepted. The Decision section records who decided and when; for Rejected or Withdrawn it gives the reason in a few lines; for Superseded it names the successor RFC.",
         "FR-3: RFC 0000 defines the states Proposed, Accepted, Rejected, Withdrawn and Superseded. The status is the line `Status: <state>` right after the H1, as a paragraph of its own. Every RFC that gets a number ends merged with its final status: merging \"records the decision\", it does not accept the RFC. Accepted: merged with `Status: Accepted`; \"only Accepted\" RFCs are normative (AGENTS.md §1.1). Rejected or Withdrawn: merged with that status and the reason in the Decision section. Superseded: an RFC becomes Superseded only when the new RFC is merged as Accepted; that pull request changes the `Status:` line of the old one, and the old one names its \"successor\" in its Decision section. The flow of a pull request: the agent opens it with `Status: Proposed`; the person who reviews it records the decision as a comment on the pull request; the agent changes the `Status:` line and the row of the index; the person merges.",
         "FR-4: RFC 0000 states the numbering and the path: an RFC gets the next free number after 0009 when its pull request is opened, numbers are \"never reused\", and the file is `text/NNNN-<slug>.md`.",
         "FR-5: README.md has an index table with the columns `RFC | Title | Status`, one row per RFC ordered by number, the number written as a link like `[0000](text/0000-rfc-process.md)`, and the status copied from the `Status:` line of the RFC; Rejected, Withdrawn and Superseded RFCs stay in the index. The pull request that adds an RFC or changes its `Status:` line updates its row of the index.",
         "FR-6: RFC 0000 states how an RFC issue (opened with the RFC form of barvak-lang/.github, whose fields are not the template sections) relates to the RFC: the RFC file follows `template.md`, and its pull request links the issue.",
         "FR-7: `.markdownlint-cli2.jsonc` keeps its `ignores` and adds `\"config\": { \"MD013\": { \"line_length\": 100, \"tables\": false, \"code_blocks\": false } }` (markdownlint-cli2 reads rules only under `config`); no other rule changes (decision of 2026-12-16)."],
     nfr=["NFR-1: Written in English (AGENTS.md §6.5).",
          "NFR-2: The files pass `markdownlint-cli2@0.24.2` with the repository configuration (its `ignores` and the MD013 rule of FR-7); the other default rules apply, MD041 among them."],
     ac=["AC-1: The agent opens the pull request with `Status: Proposed`; the person who reviews the pull request records the decision on RFC 0000 as a comment on it; the agent changes the `Status:` line of RFC 0000 and its row of the index; the person merges (FR-3).",
         "AC-2: `text/0000-rfc-process.md`, `template.md` and `README.md` exist and pass markdownlint.",
         "AC-3: `template.md` has an H1, `Status: Proposed` on its third line, the H2 sections of FR-2 in order, and the guidance of FR-2 for Examples and Decision.",
         "AC-4: RFC 0000 has an H1, a `Status:` line on its third line, the H2 sections of the template, and the content of FR-1, FR-3, FR-4 and FR-6.",
         "AC-5: README.md has the index of FR-5 with a row for RFC 0000 whose status matches the file.",
         "AC-6: `.markdownlint-cli2.jsonc` has its previous `ignores` and the MD013 rule of FR-7, and nothing else."],
     scope_out=["Other RFCs", "The changes these rules need in barvak-lang/rfcs#6 (RFC 0006 as a merged file with status Withdrawn and its reason), handled in that task", "Aligning barvak-lang/rfcs#7, #8, #9, #12 and #18 with these rules (pending, before they move to Ready)", "Changes to the RFC form of barvak-lang/.github"],
     interfaces=["README.md", "template.md", "text/0000-rfc-process.md", ".markdownlint-cli2.jsonc (MD013 only)"],
     verify="""ls -d text/0000-rfc-process.md template.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/0000-rfc-process.md template.md README.md; echo "exit=$?"   # AC-2: Linting: 3 files, Summary: 0 issues, exit=0
diff <(awk '/^```/{f=!f; next} !f && /^(## |Status: )/' template.md) <(printf '%s\\n' 'Status: Proposed' '## Summary' '## Motivation' '## Design' '## Examples' '## Alternatives' '## Unresolved questions' '## Decision') && head -1 template.md | grep -q '^# ' && [ "$(sed -n 3p template.md)" = 'Status: Proposed' ] && echo "template ok"   # AC-3: prints template ok
head -1 text/0000-rfc-process.md | grep -q '^# ' && sed -n 3p text/0000-rfc-process.md | grep -qE '^Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)$' && diff <(awk '/^```/{f=!f; next} !f && /^## /' text/0000-rfc-process.md) <(awk '/^```/{f=!f; next} !f && /^## /' template.md) && echo "rfc 0000 ok"   # AC-4: prints rfc 0000 ok
for t in '§1.4' '§7.4' 'Proposed' 'Accepted' 'Rejected' 'Withdrawn' 'Superseded' '0009' 'text/NNNN-' 'template.md' 'records the decision' 'only Accepted' 'never reused' 'successor'; do grep -qiF -- "$t" text/0000-rfc-process.md || echo "MISSING $t"; done   # AC-4: prints nothing
for t in 'illustrative' 'not normative' 'successor'; do grep -qiF -- "$t" template.md || echo "MISSING $t in template.md"; done   # AC-3: prints nothing
grep -E '^\\| *RFC *\\| *Title *\\| *Status *\\|' README.md && grep -E "^\\| *\\[0000\\]\\(text/0000-rfc-process\\.md\\) *\\|.*\\| *$(sed -n 3p text/0000-rfc-process.md | cut -d' ' -f2) *\\|" README.md   # AC-5: prints the header row and the RFC 0000 row
python3 - <<'PY'   # AC-6: prints config ok
import json
text = "\\n".join(l for l in open(".markdownlint-cli2.jsonc").read().splitlines() if not l.strip().startswith("//"))
print("config ok" if json.loads(text) == {"ignores": ["reference/**"], "config": {"MD013": {"line_length": 100, "tables": False, "code_blocks": False}}} else "config differs")
PY
# AC-1: verified by the person who reviews the pull request: records the decision as a comment on the pull request, checks that the agent then set the Status line and the index row (FR-3), checks the rendered Markdown on GitHub and every link, and merges.""")

task("R-REFDOC", "rfcs", "Foundations", "E-RFC",
     "Add the original design document as a non-normative reference", ["type:docs", "area:governance"],
     size="XS", priority="High",
     context="Decision of 2026-12-11: the original design document is kept as source material for the RFCs. It is not a source of requirements (AGENTS.md §1). Its header lists the sections superseded by later decisions. The body stays in Spanish, an exception declared in its header.",
     fr=["FR-1: Add `reference/design-vision.md` exactly as provided by the human: English header, Spanish body, not translated, no personal data.",
         "FR-2: Exclude `reference/` from markdownlint in `.markdownlint-cli2.jsonc`."],
     ac=["AC-1: The file exists with its header unchanged.",
         "AC-2: markdownlint does not check files under `reference/`."],
     interfaces=["reference/design-vision.md", ".markdownlint-cli2.jsonc"],
     verify="Review the rendered Markdown on GitHub; run `npx markdownlint-cli2 \"**/*.md\"` and check that no file under reference/ is reported.")

task("R-BACKFILL", "rfcs", "Foundations", "E-RFC",
     "Record design decisions already taken as accepted RFCs", ["type:rfc"],
     size="M", priority="Medium", blocked_by=["R-PROCESS", "R-REFDOC", "F-DOCVERIFY"],
     context="Decisions were taken during the design phase and must be traceable before implementation starts. RFC 0006 (Langium for parser and language server) was withdrawn on 2026-12-11: that decision belongs to RFC 0009 (barvak-lang/rfcs#7). RFC numbers are identifiers and are not reused or renumbered. Non-normative input: `reference/design-vision.md` (the original design document, barvak-lang/rfcs); follow its table of superseded sections. Requirements come only from this issue (AGENTS.md §1). Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision, https://github.com/barvak-lang/rfcs/issues/6#issuecomment-7784252178): a Withdrawn RFC is merged as a file with its reason in the Decision section, and the index copies the state of each `Status:` line; the Interfaces entry for 0001 to 0005 is split into one path per RFC so the default Verification of barvak-lang/.github#70 can lint each file. The minor findings of its Ready review (https://github.com/barvak-lang/rfcs/issues/6#issuecomment-7787431246) were applied on 2026-12-16 by human decision (FR-2 covers only the seven RFCs in force); they do not change the meaning of the FRs, so the review is not repeated.",
     fr=["FR-1: One RFC each, following `template.md`, merged with its final `Status:` line after the person who reviews records the decision as a comment on the pull request (RFC process, barvak-lang/rfcs#5): 0001 Python-like indentation with English keywords; 0002 explicit types everywhere and no single-letter identifiers; 0003 compact type notation (T?, list[T], map[K, V], Code[ValueSet]); 0004 `function` for free functions and `method` in classes, no dunder methods; 0005 try / except / finally and compiler-checked `raises`; 0007 canonical data model that maps to FHIR and openEHR without depending on either; 0008 IHE transaction scopes alongside SMART v2 scopes. Design states the FR-1 decision and only the details the reference gives for it, outside its table of superseded sections; any other detail goes in Unresolved questions. IHE transaction identifiers and SMART scopes in examples are verified against their source or marked unverified (AGENTS.md §6.2). One pull request holds the eight files; the decision comment of the person who reviews gives the decision for each RFC by number, and each Decision section links it.",
         "FR-2: Each of the seven RFCs of FR-1 in force (not 0006) includes at least one fully typed example and the alternatives that were rejected. RFC 0006 keeps every section of `template.md`.",
         "FR-3: RFC 0006 (Langium for the parser and the language server) is a file in `text/` with `Status: Withdrawn` and a Decision section that gives the reason: withdrawn on 2026-12-11, because the decision belongs to RFC 0009 (barvak-lang/rfcs#7). It names RFC 0009 with a link to barvak-lang/rfcs#7, not to its file. RFC 0006 follows the same flow: the person who reviews records the withdrawal as a comment on the pull request, and the Decision section gives the 2026-12-11 date and the reason and links that comment."],
     ac=["AC-1: Seven RFC files (0001–0005, 0007, 0008) exist, follow `template.md`, and each is listed in the index with the state of its `Status:` line.", "AC-2: The file of RFC 0006 has `Status: Withdrawn`, its Decision section names RFC 0009, and the index lists RFC 0006 as Withdrawn.", "AC-3: Each of the seven RFCs of AC-1 has at least one fully typed example in Examples, marked illustrative and not normative as `template.md` requires, and at least one rejected alternative in Alternatives."],
     interfaces=["text/0001-*.md", "text/0002-*.md", "text/0003-*.md", "text/0004-*.md", "text/0005-*.md", "text/0006-*.md", "text/0007-*.md", "text/0008-*.md", "README.md"],
     verify="""ls -d text/0001-*.md text/0002-*.md text/0003-*.md text/0004-*.md text/0005-*.md text/0006-*.md text/0007-*.md text/0008-*.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/0001-*.md text/0002-*.md text/0003-*.md text/0004-*.md text/0005-*.md text/0006-*.md text/0007-*.md text/0008-*.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
rc=0; for f in text/0001-*.md text/0002-*.md text/0003-*.md text/0004-*.md text/0005-*.md text/0006-*.md text/0007-*.md text/0008-*.md; do n=${f:5:4}; s=$(sed -n 3p "$f" | sed -E 's/^Status: //'); sed -n 1p "$f" | grep -qE "^# RFC $n: " && sed -n 3p "$f" | grep -qxE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)' && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qE "^\\| \\[$n\\]\\($f\\) \\| .+ \\| $s \\|$" README.md || { echo "FAIL $f"; rc=1; }; done; echo "structure=$rc"   # AC-1, AC-2 structure and index: structure=0
grep -q 'Status: Withdrawn' text/0006-*.md && grep -q 'RFC 0009' text/0006-*.md; echo "withdrawn=$?"   # AC-2: withdrawn=0
# Reviewed by the person who reviews the pull request: the content of FR-1 to FR-3 and AC-3, the decision comment with the final Status: lines and index rows before merge (AC-1, AC-2), the rendered Markdown on GitHub and every link.""")
task("R-COMPLANG", "rfcs", "Foundations", "E-RFC",
     "RFC 0009: Compiler and LSP implementation language", ["type:rfc", "area:runtime"],
     size="S", priority="High", blocked_by=["R-PROCESS", "F-DOCVERIFY"],
     context="Decision of 2026-12-09: Barvak transpiles to Rust from the alpha onwards. This RFC decides only what the compiler and the language server are written in; the Rust mapping is split into two other RFCs (v0.1 mapping, runtime, cargo pipeline and diagnostics; v0.2 inheritance and async). The human leans toward TypeScript/Langium emitting Rust, but the decision is taken here. It blocks the compiler scaffold and the Rust target RFC (barvak-lang/rfcs#9), whose package layout depends on it (human decision of 2026-12-16). The rust-anything alternative was evaluated (see the comment on this issue) and rejected by the human on 2026-12-10. Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision). The minor findings of its Ready review (https://github.com/barvak-lang/rfcs/issues/7#issuecomment-7787431683) were applied on 2026-12-16 by human decision (Design proposes the agent's recommendation); they do not change the meaning of the FRs, so the review is not repeated.",
     fr=["FR-1: Decide the implementation language of the compiler and the LSP, comparing on explicit criteria at least: (a) TypeScript/Langium emitting Rust; (b) a compiler written in Rust. The decision is left to the human. The Design section proposes the option the comparison favours, labelled as the agent's recommendation; the comparison addresses explicitly the human's lean toward (a) and, if it recommends another option, explains why. If the person who reviews prefers another option, they ask for changes before recording the decision.",
         "FR-2: Record as a rejected alternative, decided by the human on 2026-12-10: (c) TypeScript/Langium now and incremental migration to Rust later with rust-anything (https://github.com/erkamyaman/rust-anything). Reasons, from the evaluation posted on this issue: the tool is too young to plan around (created 2026-11-16, five major versions in under four weeks); Langium AST nodes carry back-references and cross-references, so compiler passes cannot be bridged function by function and the Langium, Chevrotain and LSP layer would be rewritten anyway; equivalence holds only on recorded cases, not as a proof; MIT-only license without an explicit patent grant; development concentrated in one author; its `setup` command rewrites agent configuration that our hooks manage.",
         "FR-3: State as a principle that any future migration of the compiler or the LSP to another implementation uses the golden and conformance suites as the equivalence oracle: the migration is done only when both suites pass unchanged on the new implementation.",
         "FR-4: Evaluation criterion (decision of 2026-12-11): the compiler will have two code generation backends, Rust (language core and api backend) and React with TypeScript (view), plus a generated contract (OpenAPI and profile types in Rust and TypeScript). Compare how each option supports both backends from one typed intermediate representation."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: Design and Alternatives together compare (a) and (b) on explicit criteria; Design labels its proposal as the agent's recommendation and addresses the human's lean toward (a); Alternatives records (c) as rejected with the FR-2 reasons.",
         "AC-3: The Design section states the FR-3 equivalence-oracle principle.",
         "AC-4: The comparison applies the FR-4 two-backend criterion to (a) and (b)."],
     interfaces=["text/0009-compiler-implementation-language.md", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/0009-compiler-implementation-language.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/0009-compiler-implementation-language.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=text/0009-compiler-implementation-language.md; s=$(sed -n 3p "$f" | sed -E 's/^Status: //'); sed -n 1p "$f" | grep -qE '^# RFC 0009: ' && sed -n 3p "$f" | grep -qxE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)' && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qE "^\\| \\[0009\\]\\($f\\) \\| .+ \\| $s \\|$" README.md; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: the content of AC-2 to AC-4, the decision comment and the matching Status: line and index row before merge (AC-1), the rendered Markdown on GitHub and every link.""")
task("R-RUSTV01", "rfcs", "Foundations", "E-RFC",
     "RFC: Rust target for v0.1 — construct mapping, runtime and cargo pipeline", ["type:rfc", "area:runtime"],
     size="M", priority="High", blocked_by=["R-PROCESS", "F-DOCVERIFY", "R-COMPLANG"],
     context="Split from RFC 0009 (barvak-lang/rfcs#7), which blocks it: where the code generation package lives depends on the compiler implementation language. Defines how the v0.1 language becomes Rust. It blocks the execution role instructions and the health-primitives RFC, whose Rust mapping must be consistent with it. Diagnostics on generated code are decided in a separate RFC, 'Diagnostics for generated Rust', which this one blocks (decision of 2026-12-10). Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision). Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/rfcs/issues/9#issuecomment-7787553712): B1 FR-6 made precise; B2 option (a), FR-1 is a closed list that follows the scope of barvak-lang/spec#18; B3 option (a), blocked by barvak-lang/rfcs#7; the minor findings applied. The minor findings of its second Ready review (https://github.com/barvak-lang/rfcs/issues/9#issuecomment-7788181931) were applied on 2026-12-16 by human decision (lexical structure, option (a); NFR-3 on versions; the fence-aware structure check); the review is not repeated.",
     fr=["FR-1: Map to Rust every construct of the v0.1 scope of barvak-lang/spec#18, and only those: types, including `T?`, `list[T]`, `nonempty[T]`, `map[K, V]` and `set[T]` (S-TYPES, barvak-lang/spec#20, FR-2); operators; control flow; functions; errors and raise / raises; require / ensure; modules and imports; tests. Lexical structure has no mapping of its own; literals are mapped with their types.",
         "FR-2: Runtime boundary: a `barvak-runtime` crate, so the target can change without changing semantics; how `extern` becomes interop with crates instead of npm.",
         "FR-3: Build pipeline: `barvak run` and `barvak test` invoke cargo; the Rust toolchain as a prerequisite; how the toolchain and dependencies are pinned and builds stay reproducible. List every runtime dependency it adds (AGENTS.md §7.4).",
         "FR-4: Package layout: where the code generation package and the `barvak-runtime` crate live in the monorepo (X-SKELETON, barvak-lang/barvak#64, creates them and X-CODEGEN, barvak-lang/barvak#47, extends them).",
         "FR-5: Confirm or correct, in the RFC, the Rust assumptions already written in X-CODEGEN (barvak-lang/barvak#47), X-STDLIB (barvak-lang/barvak#48), C-CI (barvak-lang/barvak#29) and X-SKELETON (barvak-lang/barvak#64), and list any other roadmap issue to update once accepted; a human applies those changes to the issues.",
         "FR-6: Generated output can be kept without Barvak (adoption-risk mitigation, decision of 2026-12-11): the generated Rust is a normal cargo project (a crate or a workspace: this RFC decides which, and barvak-lang/rfcs#12 refers to it) that builds with cargo alone and depends on no Barvak component other than the open-source `barvak-runtime` crate (plus the crates the program declares through `extern`, and their dependencies), formatted with rustfmt and with comments pointing to the source line. Stated here only as a constraint that the view and api architecture RFC (barvak-lang/rfcs#12) must meet: `dist/frontend` (from v0.5.0-alpha) is a normal React project that builds with its standard tooling without Barvak."],
     nfr=["NFR-1: Generated code passes `cargo clippy -- -D warnings` (proposed; the RFC confirms or changes it).",
          "NFR-2: Code generation is deterministic.", "NFR-3: Every Rust toolchain, crate or tool version cited is checked against its published source, with a link and the date checked, or marked unverified."],
     ac=["AC-1: The RFC follows `template.md` and is merged with its final `Status:` line after the person who reviews records the decision as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: Fully typed Barvak examples next to the expected Rust output for every FR-1 construct."],
     interfaces=["text/NNNN-rust-target-v0-1.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-rust-target-v0-1.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-rust-target-v0-1.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-rust-target-v0-1.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: the decision comment, the final Status: line and README row before merge (AC-1), that every FR-1 construct has an example next to its expected Rust (AC-2), the versions of NFR-3, the rendered Markdown on GitHub and every link.""")
task("R-EXPRSYNTAX", "rfcs", "v0.1.0-alpha", "E-RFC",
     "RFC: fn, numeric operators, absent values and match as an expression", ["type:rfc", "area:grammar"],
     size="M", priority="High", blocked_by=["R-PROCESS", "F-DOCVERIFY", "R-BACKFILL", "R-RUSTV01", "R-HEALTHPRIM"],
     context="Found in a pilot of the syntax test (barvak-lang/spec#37) on 2026-12-23. The human chose `fn` and supports the other proposals as the starting point of the draft; all of them are decided only when the RFC is accepted. `for item: T in items:` stays as in RFC 0010 and is not discussed here. Where an FR leaves a point to the RFC, the agent proposes one answer with its reason and the alternatives, without applying the stop rule; the human decides in the review of the pull request (RFC 0000).",
     fr=["FR-1: The keyword `fn` replaces `function` everywhere: declarations, the entry point (`fn main() -> none`), anonymous functions (`fn(hours: int) -> int: hours + 48`), function types (`fn(int) -> int`), and `async function` and `extern function`, which become `async fn` and `extern fn`. This fixes only the spelling of `async fn`; `async` stays outside v0.1. `method` and `constructor` do not change. `function` stays reserved, and using it gives an error that suggests `fn`. The RFC says whether an anonymous function can also have an indented body with `return`, as in RFC 0010. This replaces item 1 of RFC 0004, the word `function` in its item 3, and the keyword `function` in the rules, tables and examples of every accepted RFC.",
         "FR-2: Mixed `int` and `float`. In an arithmetic operation or a comparison, the `int` operand becomes `float`. `float` never becomes `int` without a written conversion. An `int` whose absolute value is over 2^53 in a mixed operation is a programming error, as an overflow is. This RFC decides that v0.1 has `float`, which RFC 0010 leaves to chapter 02.",
         "FR-3: `/` always gives `float`, also between two `int`; the RFC says whether the 2^53 limit of FR-2 applies there. `//` gives the integer quotient, so `//` cannot start a comment. The RFC sets the rounding of `//` and `%` for negative numbers, and what a zero divisor does in each operator. The RFC says whether `//` and `%` accept `float` or mixed operands, and with what result type.",
         "FR-4: Compound assignment: `+=`, `-=`, `*=`, `/=`, and whether `//=` and `%=` exist. No `++` or `--`. It states what `/=` does on an `int` variable. The RFC says which types each operator accepts, `str` included, and whether the left side can be anything other than a variable.",
         "FR-5: Absent values: `value.is_none()` replaces `value == none`. After the check, the compiler treats the value as present where it is known to be; the RFC says where that is, at least in the branches of the `if`, after an early `return`, in the rest of an `and` / `or` condition, and after the variable is assigned again. It gives the Rust form, which RFC 0010 leaves open. The RFC says what replaces `value != none`, and whether two `T?` values can still be compared with `==`, as an example of RFC 0014 does.",
         "FR-6: `match` as an expression that gives a value (`return match status:` with `case booked: \"Booked\"`), and as a statement with indented blocks. Only the matching case is evaluated; a missing case is a compile error; variables bound in a case have a written type (RFC 0002). It includes the mapping of `match` to Rust, which RFC 0010 lacks. The RFC says: which types can be matched and with which patterns (at least `Code[ValueSet]` and `T?`); whether a wildcard case exists and, if so, that it covers the cases not written; whether a `match` over `Code[ValueSet]` may use it or must name every code (open in RFC 0003 and RFC 0014); where the expression form is allowed, and whether its cases can have an indented block; and how a bare name in a case, such as `booked`, is told apart from a variable.",
         "FR-7: Style rule: what is done to or asked of a value uses a dot; what controls the flow is a keyword. The RFC says whether the rule applies to the standard library (barvak-lang/barvak#48) and to functions such as `year_of(onset)` in the examples of RFC 0014.",
         "FR-8: Alternatives, each with its reason: `function`, `func`, `def` and `fun`; `match(status).case(...)` as chained methods; `.none` as a member; `count++`; and no automatic conversion between numbers.",
         "FR-9: Every change to an accepted RFC is listed, at least to RFC 0003, RFC 0004, RFC 0010 (its assumed semantics, runtime table, mapping tables, examples and unresolved questions) and RFC 0014, with the Rust mapping. Accepted RFCs are not edited and stay Accepted; where they differ, this RFC governs, as RFC 0015 does for the names (RFC 0000 defines only the replacement of a whole RFC). The RFC also lists the roadmap issues to update once it is accepted (at least barvak-lang/spec#17, #19, #20, #21, #22 and #25, barvak-lang/barvak#30, #33, #34, #35, #42, #45, #47, #48 and #50, and barvak-lang/rfcs#11), or says that one needs no change, and the merged code that uses the old syntax (`packages/language/src/barvak.langium` and `examples/hello/hello.bvk` in barvak-lang/barvak); a human applies those changes to the issues.",
         "FR-10: Unresolved questions include the `decimal` type (already open in RFC 0014), whether an `int` is accepted where a `float` variable or parameter is expected, and whether a `float` can be a key of a `map` or an item of a `set` (open in RFC 0010)."],
     nfr=["NFR-1: Every statement about the behavior of Rust or of another language names its source with a link and the date checked, or is marked unverified."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: FR-1 to FR-6 each have a fully typed valid example, an invalid one with the error it gives, and, for FR-2 to FR-6, the expected Rust. The agent builds and tests that Rust with the pinned toolchain (Rust 1.100.1) and it passes `cargo clippy --all-targets -- -D warnings` with the `allow` attribute that RFC 0010 puts in the generated `lib.rs`; new `barvak_runtime` functions are tested with a stand-in; the RFC states how. The examples are marked illustrative and not normative.",
         "AC-3: The RFC covers FR-7 to FR-10."],
     scope_out=["The `decimal` type", "chapters 01 to 04", "any compiler change"],
     interfaces=["text/NNNN-fn-numbers-none-match.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-fn-numbers-none-match.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-fn-numbers-none-match.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-fn-numbers-none-match.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
for t in '`fn`' 'async fn' 'extern fn' '`//`' '%' '+=' '/=' '2^53' 'is_none()' 'match' 'decimal' 'RFC 0004' 'RFC 0010' 'RFC 0014'; do grep -qF -- "$t" "$f" || echo "missing: $t"; done; echo "template=$(grep -cxFf <(sed -n '6,$p' template.md | grep -E '^[A-Z]') "$f") rust=$(grep -c '^```rust' "$f")"   # not an empty draft: no "missing" line, template=0, rust at least 5 (AC-2)
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of AC-2 and AC-3, NFR-1, the rendered Markdown on GitHub and every link.""")

task("R-COLLCHANGE", "rfcs", "v0.1.0-alpha", "E-RFC",
     "RFC: changing collections, date literals, and a statement that does nothing", ["type:rfc", "area:grammar"],
     size="S", priority="High", blocked_by=["R-PROCESS", "F-DOCVERIFY", "R-BACKFILL", "R-RUSTV01", "R-HEALTHPRIM", "R-EXPRSYNTAX"],
     context="RFC 0010 gives collections value semantics, but no RFC says how a program adds an item to one (RFC 0016 leaves assignment to an item open). RFC 0014 does not fix how a date is written in source, and `parse_date` gives a `date?`, so a fixed date needs a check. Chapter 01 (barvak-lang/spec#19) does not allow an empty block, and RFC 0016 makes a `match` over codes name every code, so a case that needs no action cannot be written. Where an FR leaves a point to the RFC, the agent proposes one answer with its reason and the alternatives, without applying the stop rule; the human decides in the review of the pull request (RFC 0000).",
     fr=["FR-1: Adding, replacing and removing items in `list`, `nonempty`, `set` and `map`. Starting point: methods used as statements on a variable, such as `delays.append(5)`, following the style rule of RFC 0016. The RFC says how a `map` entry is set (`table[key] = value` or a method), and what happens with a missing key, an index out of range and the last item of a `nonempty`. The RFC gives one closed table of these operations for each of the four types, with the name, the parameters, the result (or `none`) and when it stops the program, in the form FR-8 of barvak-lang/spec#20 needs; it has only what adding, replacing and removing need. It says whether an operation that removes gives back the item, and what adding an item that a `set` already has, or a key that a `map` already has, does. It says what happens when the operation is written on something that is not a name, such as `table[key].append(5)`, because `table[key]` gives a copy (RFC 0010). Reading a missing key or an index out of range stays a programming error (RFC 0010). Starting point for all of this (human decision of 2026-12-23): a change is never lost without notice. Either it changes the variable itself, or it is a compile error. An operation that stops the program gives notice too.",
         "FR-2: Which names can be changed, by an operation of FR-1 or by giving them another value (`name = value` or a compound assignment). Starting point (human decision of 2026-12-23): a `let` variable can. A `const` cannot, and neither can a parameter (of a `fn` or of an anonymous function) or the variable of a `for`: it is a compile error to change its content (`allergies.append(\"penicillin\")`) or to give it another value. The error suggests to copy it first: `let updated: list[str] = allergies`. Reason: in Python and JavaScript the caller would see the change of the content of a parameter, and the collection the loop goes through would show the change of the content of the variable of a `for`; here only a copy would change, and the data would be lost without notice. Another value given to either name is not seen outside in those languages, so the RFC says why that is an error too. Allowing it later breaks no program. The RFC also says what happens with a variable bound in a `case`, an error bound by `except ... as`, and a variable captured by an anonymous function, which RFC 0010 does not let change. It confirms the value semantics of RFC 0010: a change through one name is never visible through another. The RFC says whether a `let` variable declared `list[T]?` (or any other optional collection) can be changed where it is known to be present (RFC 0016, \"Absent values\"). If it can, its Rust form changes the variable and not a copy. If it cannot, it is a compile error, by the starting point of FR-1.",
         "FR-3: What happens when a loop changes the collection it goes through, by an operation of FR-1 or by assigning the variable again (`delays = [1]`), for the four types. The mapping of `for` in RFC 0010 does not compile in either case, so the RFC makes it a compile error or changes that mapping. The lint gap of `for` stays in FR-5 of barvak-lang/rfcs#11. The examples here need an owned copy of the loop variable, for example because its last use moves it into the copy that FR-2 suggests; only reading a text or a collection is not enough. A loop that copies its variable, changes the copy and then only reads the original fails the gate because of that gap: this RFC names it, does not fix it and does not forbid it.",
         "FR-4: Literals for `date`, `instant`, `partial_date` and `partial_datetime`. Starting point: `date\"2026-03-01\"`, whose type is `date` and not `date?`; an invalid one is a compile error. Each literal has the type its prefix names, never the `T?` of the `parse_` function, and follows the valid values and \"kept as written\" of RFC 0014. The RFC says whether a space can go between the prefix and the quote, whether escapes are allowed inside, whether the prefixes become reserved words or stay names of basic types, which a program cannot redefine but can use as a member, a field or a named argument (barvak-lang/spec#19, FR-5), whether a literal can be the value of a `const`, and what the error suggests when the text is valid for another of the four types, such as `date\"2026-03\"`. The Rust form keeps no check that can fail in a valid program.",
         "FR-5: Alternatives, each with its reason: `delays = delays + [5]`, `delays += [5]`, methods that return a new collection, no date literals, and letting a program change a parameter or the variable of a `for`, only in its own copy. For the last one, the RFC says what Swift, Python and JavaScript do, with the source of each (NFR-1).",
         "FR-6: Every change to an accepted RFC is listed, with the Rust mapping, at least to RFC 0010 (semantics, runtime table, `mut` in the row of `let`, the `for` rows, lint gate), RFC 0014 (rule 6 of \"Dates and times\", runtime additions, the unresolved question on literals) and RFC 0016 (compound assignment, item 3; \"Absent values\"; the cases of the `match` statement; the unresolved question on assignment to an item). The RFC lists every example and rule of an earlier RFC that changes a parameter or the variable of a `for`, or says that there is none. Accepted RFCs are not edited and stay Accepted; where they differ, this RFC governs. The RFC tests an empty list followed by an `append`, and setting a `map` key only when it is missing: with a direct Rust `push` or `insert` they fail the lint gate (`clippy::vec_init_then_push`, `clippy::map_entry`), so the RFC chooses a Rust form that passes or adds the lint to the `allow` list, with its reason. The RFC also lists the roadmap issues to update once it is accepted, or says that one needs no change: at least barvak-lang/spec#19, #20, #21, #22, #23, #25 and #37, barvak-lang/barvak#30, #32, #33, #34, #35, #36, #37, #38, #40, #42, #47, #48, #50 and #52, and barvak-lang/rfcs#11; and the rows that MVP.md in barvak-lang/spec needs. A human applies those changes.",
         "FR-7: A statement that does nothing, for a block that needs no action, such as a case of a `match` statement or an `except`. Starting point: the reserved word `pass`, implemented in v0.1. The RFC says where it is allowed, whether it can share a block with other statements, and its Rust form, which passes the lint gate of RFC 0010. The answer covers at least the block of every statement that has one, the body of a `fn` and of a `test`, the short body of an anonymous function, and a case of the expression form of `match`. It says what happens when a function that returns a value reaches its end through `pass`, which gives no value. The one exception is a `for` whose block is only `pass`: its lint failure is the gap that FR-5 of barvak-lang/rfcs#11 fixes, so this RFC names it, does not fix it and does not forbid `pass` there because of it."],
     nfr=["NFR-1: Every statement about the behavior of Rust or of another language names its source with a link and the date checked, or is marked unverified."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: FR-1 to FR-4 and FR-7 each have a fully typed valid example, an invalid one with the error it gives (for FR-3, if the RFC allows the change, an example that shows which items the loop visits instead of the invalid one) and the expected Rust of the valid one. The agent builds and tests that Rust with the pinned toolchain (Rust 1.100.1) and it passes `cargo clippy --all-targets -- -D warnings` with the `allow` attribute that RFC 0010 puts in the generated `lib.rs`, with the lint that RFC 0016 adds and any lint this RFC adds under FR-6; new `barvak_runtime` functions are tested with a stand-in; the RFC states how. The examples are marked illustrative and not normative.",
         "AC-3: The RFC covers FR-5 and FR-6, and gives the alternatives to its answer to FR-7, each with its reason."],
     scope_out=["Classes and their fields", "Sorting, filtering and other operations", "Formatting of dates"],
     interfaces=["text/NNNN-collections-and-date-literals.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="ls -d text/[0-9][0-9][0-9][0-9]-collections-and-date-literals.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-collections-and-date-literals.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nf=$(ls text/[0-9][0-9][0-9][0-9]-collections-and-date-literals.md) && sed -n 1p \"$f\" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p \"$f\" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' \"$f\") >/dev/null && grep -qF \"]($f) |\" README.md && grep -F \"]($f) |\" README.md | grep -qE \"\\| ${st#Status: } \\|\\$\"; echo \"structure=$?\"   # AC-1 structure and index: structure=0\nfor t in 'append' '`list' '`nonempty' '`set' '`map' '`const`' 'date\"' 'instant' 'partial_date' 'partial_datetime' 'RFC 0010' 'RFC 0014' 'RFC 0016' '`pass`' 'delays = delays + [5]' 'delays += [5]' 'let updated: list[str] = allergies' 'Swift' 'Python' 'JavaScript' 'spec#19' 'spec#20' 'barvak#47' 'rfcs#11' 'MVP.md' 'clippy'; do grep -qF -- \"$t\" \"$f\" || echo \"missing: $t\"; done; echo \"template=$(grep -cxFf <(sed -n '6,$p' template.md | grep -E '^[A-Z]') \"$f\") rust=$(grep -c '^```rust' \"$f\")\"   # not an empty draft: no \"missing\" line, template=0, rust at least 5 (AC-2)\n# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of AC-2 and AC-3, NFR-1, the rendered Markdown on GitHub and every link.")

task("R-COLLLIT", "rfcs", "v0.1.0-alpha", "E-RFC",
     "RFC: the Rust form of map and set literals, `in`, default values, named arguments and `raise` with a value", ["type:rfc", "area:runtime"],
     size="S", priority="High", blocked_by=["R-PROCESS", "R-RUSTV01", "R-HEALTHPRIM", "R-COLLCHANGE", "R-DIAG", "R-EXPRSYNTAX"],
     context="RFC 0010 writes the literals of `map` and `set` with `BTreeMap::from` and `BTreeSet::from`. When two keys or items are equal, both keep the last one. That can happen with keys that look different, such as `{first_unit: 5, second_unit: 7}` when both variables have the same text, or two texts of one `instant`. RFC 0014 asks for the text of the first one, and FR-10 of chapter 02 (barvak-lang/spec#20) has the rule of the language (human decision of 2026-12-24): two keys of a `map` literal that are equal only when the program runs are a programming error, because one value would be lost; two such items of a `set` literal are the same item, and the set has it once, with the text of the first. Other rules have no Rust form that keeps them. FR-3 of chapter 03 (barvak-lang/spec#21) evaluates every operand from left to right, and RFC 0010 writes `in` as `items.contains(&item)`, which evaluates the right side first. FR-3 and FR-4 of chapter 04 (barvak-lang/spec#22) have default values and named arguments, which are evaluated in the order written, and no RFC maps them. FR-5 of chapter 05 (barvak-lang/spec#23) lets `raise` take any value whose type is an error, such as `raise failure`, and RFC 0010 maps only `raise A(value)`. The rule of RFC 0010 that moves a variable at its last use does not compile for a variable that an anonymous function captures (E0507), because the closure is an `Fn`; FR-10 has the form that does. This RFC decides only the Rust form of these rules. It blocks barvak-lang/barvak#47 and none of the chapters: the chapters that are merged in barvak-lang/spec have the rules, and for the others their issues do, so it does not wait for them either. Where an FR leaves a point to the RFC, the agent proposes one answer with its reason and the alternatives, without applying the stop rule; the human decides in the review of the pull request (RFC 0000).",
     fr=["FR-1: The Rust form of a `map` literal. Two equal keys stop the program with a programming error, in every build profile. Starting point: a new function of the runtime module `map` of RFC 0017, called with the entries in the order written, such as `barvak_runtime::map::literal([(key, value)])`. The RFC gives its signature and its message. The message does not show the key, because a key can be personal data.",
         "FR-2: The Rust form of a `set` literal. Two equal items give one item, with the text of the first. Starting point: `barvak_runtime::set::literal([a, b])`, which adds the items in the order written with `insert`. `BTreeSet::from` and `collect` keep the last one, so neither can be used. Each item follows the rule of RFC 0019 on parentheses, whatever the Rust form is: an item whose outermost Rust operator is a binary `-` or `*` is written in parentheses.",
         "FR-3: The same form for every literal, or a different one when the compiler already knows that all the keys are different. Starting point: one form for all, because the generator is simpler and the Rust does not change when a literal key becomes a variable. The RFC covers an empty literal, a literal inside another one, and the value of a `const` (a `LazyLock` in RFC 0010, read as RFC 0018 says). Two equal keys in a `const` are a compile error (FR-11 of chapter 02), so for a `const` the RFC says only which Rust form it has. It says that every key, item and value is evaluated once, in the order written, before the check.",
         "FR-4: The Rust form of `in` and `not in` for `list`, `nonempty`, `set` and `map`. The left side is evaluated before the right one, and each one once. Starting point: a `let` for the left side, in a block, and then the call that RFC 0010 has. The RFC says if that form is always used, or only when the order can be seen. In that case it also covers a variable that is on both sides, such as `unit in same_units(unit)`, where RFC 0010 would move it before the last use in Rust. For a list literal on the right side, it decides only the order: barvak-lang/rfcs#54 decides whether the literal is a `vec![…]` or an array, and the form works with both.",
         "FR-5: The Rust form of a call that leaves out arguments with a default value. Starting point: the generator writes the default value at the call, so each call has its own copy. A default value is a constant value: a literal, a code, a `const`, a collection of them, or arithmetic on them, such as `3 * DAY_HOURS`. The RFC covers a function of another module whose default value uses a `const` or a code of that module.",
         "FR-6: The Rust form of a call with named arguments. The arguments are evaluated once, in the order written, also when it is not the order of the parameters. Starting point: a `let` for each argument when the two orders are different, and the plain call when they are the same. The RFC covers a named argument together with one that is left out, an argument that can raise an error, and `raise Name(…)` with named fields.",
         "FR-7: The Rust form of the value of an error, and of `raise` with a value that is not built there. `Name(…)` can be written wherever a value can be (FR-4 of chapter 05, barvak-lang/spec#23). Starting point: `Name { field: value }`, with the fields in the order written. For `raise`, starting point: `return Err(NameRaises::A(failure))`, and `return Err(NameRaises::A(barvak_runtime::optional::present(failure)))` when the value is a `T?` known to be present. The RFC covers a `raise` inside a `try` that has an `except` for that error, with `as` and without it: without it the error has no payload (RFC 0010), and the value is still evaluated once. It also covers a `raise` inside an `except`, in a `test` and in the block of an `expect`. It also says that the text of the condition of a `require` or an `ensure` is written on one line, as FR-2 of chapter 05 (barvak-lang/spec#23) sets it (human decision of 2026-12-24).",
         "FR-8: Every change to an accepted RFC is listed: at least the rows of RFC 0010 for the two literals, for `in` and for `raise`, and its examples, its rows for calls, its rule on moves and clones (FR-10), and its rules on names and parentheses if they change (the items of a `set` literal follow the rule of RFC 0019), the example of RFC 0014, the runtime additions and examples of RFC 0017, and the example `visits_by_unit` of RFC 0018. Accepted RFCs are not edited and stay Accepted; where they differ, this RFC governs. The new message gets its location as the others of `map`: `#[track_caller]` on the function (RFC 0018). It lists the roadmap issues to update once it is accepted, at least FR-1 and FR-2 of barvak-lang/barvak#47. A human applies those changes.",
         "FR-9: Rules for each `let` that FR-4 and FR-6 add. Its name can never be a name of the program nor hide one: `day in [item]` and `sub(first=second, second=first)` give the right result. Starting point: a name that starts with `_`, which no Barvak identifier can (chapter 01). The form works everywhere the expression can be written: in a `let`, a `return`, the last expression of a function, the short body of an anonymous function, an `if`, a `while`, on either side of `and` and `or`, and as an operand. Starting point: parentheses around the block when it starts a statement or a tail expression, because Rust reads `{ … } && is_open` as a statement. This changes the rule of RFC 0010 on the fewest parentheses (human decision of 2026-12-24).",
         "FR-10: The uses of a captured variable. Inside an anonymous function, each use of a captured variable is copied with `.clone()` when its Rust type is not `Copy`, also its last use. For example, `fn() -> list[str]: same_units(unit)`, with `unit` captured, gives `same_units(unit.clone())`. The parameters of the anonymous function and the variables declared in it do not change (human decision of 2026-12-24)."],
     nfr=["NFR-1: Every statement about the behavior of Rust names its source with a link and the date checked, or is marked unverified."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: FR-1 and FR-2 each have a fully typed example and its Rust. The agent builds and tests that Rust with the pinned toolchain (Rust 1.100.1), with a stand-in of the runtime, and it passes `cargo clippy --all-targets -- -D warnings` with the `allow` list in force (that of RFC 0019, barvak-lang/rfcs#54, accepted on 2026-12-24). The tests show that two equal keys stop the program, that a `set` with two texts of one `instant` keeps the first, and the three cases of FR-3. The RFC states how they were run. The examples are marked illustrative and not normative.",
         "AC-3: FR-4 has a fully typed example and its Rust for each of the four collections, built and tested as in AC-2. The two sides of the examples print a text, and the tests show that the left one is first, with `in` and with `not in`. Other tests cover FR-9: `return unit() in units() and is_open`, the same in the short body of an anonymous function, the condition of a `while`, the right side of `and`, which is not evaluated when the left one is `false`, and a variable of the program with a name close to the generated one.",
         "AC-4: FR-5 has a fully typed example and its Rust, built and tested as in AC-2, with a literal, a collection and a `const` of another module as default values. The tests show that a call that gives the argument and one that leaves it out both work.",
         "AC-5: FR-6 has a fully typed example and its Rust, built and tested as in AC-2, with the names in another order than the parameters, and one argument that raises an error. The tests show that the arguments are evaluated in the order written, and that those after the error are not evaluated. Other tests cover FR-9: a call whose arguments are variables with the names of the other parameters, `sub(first=second, second=first)`, and a call with names in another order as the first operand of a `return`.",
         "AC-6: FR-7 has a fully typed example and its Rust, built and tested as in AC-2: a loop that keeps the last error in a `T?` and raises it after the loop; a `raise` of the name bound by `except`; an error built in a `let` with named fields and raised later; and a `raise` inside a `try` with an `except` for that error, once with `as` and once without it. The tests show that the caller gets the same error with the same fields. Another one has a condition written on two lines, and its message has it on one.",
         "AC-7: The RFC covers FR-3, FR-8 and FR-9. For each of the literals, `in`, default values, named arguments and `raise`, it gives at least one alternative with the reason to reject it.",
         "AC-8: FR-10 has a fully typed example and its Rust, built and tested as in AC-2. The test calls the same function value twice, and both calls give the same result."],
     scope_out=["The rules of the language, which barvak-lang/spec#20, barvak-lang/spec#21, barvak-lang/spec#22 and barvak-lang/spec#23 have", "The literals of `list` and `nonempty`", "The TypeScript side"],
     interfaces=["text/NNNN-literals-in-and-calls.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="ls -d text/[0-9][0-9][0-9][0-9]-literals-in-and-calls.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-literals-in-and-calls.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nf=$(ls text/[0-9][0-9][0-9][0-9]-literals-in-and-calls.md) && sed -n 1p \"$f\" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p \"$f\" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' \"$f\") >/dev/null && grep -qF \"]($f) |\" README.md && grep -F \"]($f) |\" README.md | grep -qE \"\\| ${st#Status: } \\|\\$\"; echo \"structure=$?\"   # AC-1 structure and index: structure=0\nfor t in '`map`' '`set`' '`const`' 'instant' 'BTreeMap::from' 'BTreeSet::from' 'insert' '`in`' '`not in`' 'contains' 'contains_key' 'default value' 'named argument' 'RFC 0010' 'RFC 0014' 'RFC 0017' 'RFC 0016' 'RFC 0018' 'track_caller' 'optional::present' 'spec#20' 'spec#21' 'spec#22' 'spec#23' '`raise`' 'barvak#47' 'rfcs#11' 'clippy'; do grep -qF -- \"$t\" \"$f\" || echo \"missing: $t\"; done; echo \"template=$(grep -cxFf <(sed -n '6,$p' template.md | grep -E '^[A-Z]') \"$f\") rust=$(grep -c '^```rust' \"$f\")\"   # not an empty draft: no \"missing\" line, template=0, rust at least 6 (AC-2 to AC-6)\n# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of AC-2 to AC-7, NFR-1, the rendered Markdown on GitHub and every link.")

task("R-PERFLINTS", "rfcs", "v0.1.0-alpha", "E-RFC",
     "RFC: valid programs that fail the lint gate", ["type:rfc", "area:runtime"],
     size="S", priority="High", blocked_by=["R-PROCESS", "R-RUSTV01", "R-DIAG", "R-HEALTHPRIM", "R-EXPRSYNTAX", "R-COLLCHANGE"],
     context="RFC 0010 runs `cargo clippy --all-targets -- -D warnings` on the generated Rust. Four lints of the group `perf` reject the Rust of valid Barvak programs, and RFC 0018 (barvak-lang/rfcs#11) leaves them open: `clippy::cmp_owned`, `clippy::useless_vec`, `clippy::result_large_err` and `clippy::large_enum_variant`. RFC 0018 would report them as defects of the compiler, and they are not. The `allow` list changes only by an RFC. This RFC decides, for each lint, if the list or the mapping changes (human decision of 2026-12-24). Its Ready review (https://github.com/barvak-lang/rfcs/issues/54#issuecomment-8045064999) found two more lints, outside `perf`, that reject valid programs. Where an FR leaves a point to the RFC, the agent proposes one answer with its reason and the alternatives, without applying the stop rule; the human decides in the review of the pull request (RFC 0000).",
     fr=["FR-1: For each of the four lints, the RFC decides between adding it to the `allow` list and changing the mapping of RFC 0010. Starting point: add the four, because each one judges the form of the program and not an error, and the mapping stays simple. The RFC compares it with these changes of the mapping: comparing with `NAME` in place of `String::from(NAME)`; an array in place of `vec![…]` when a list literal is written directly in a `for` or on the right side of `in`; and `Box` for the errors in `raises` and in the local enums of `try`, because `TryNExit` fails with `clippy::large_enum_variant` even when the enum of `raises` has a `Box`.",
         "FR-2: The RFC says which other lints of the gate, at the pinned version of clippy, can reject a valid program with the mapping of RFC 0010 and the changes of RFC 0014, RFC 0016, RFC 0017 and RFC 0018. A lint that says something true about the Barvak program is outside this RFC: RFC 0018 reports it as a problem of the program, and that does not change.\n  - Group `perf`: a table with every lint that `clippy-driver +1.100.1 -W help` lists in `clippy::perf` (38), and one of these answers: allowed; the mapping changes; cannot appear, with the reason; or stays an error because it points to a defect. The RFC also considers allowing the whole group, which is simpler but hides defects of the generator.\n  - The other lints of the gate (rustc, `clippy::correctness` and `clippy::suspicious`): no full table. The RFC decides, as in FR-1, for each one that a valid program reproduces. At least two do: `double_negations`, with `- -delay`, which RFC 0010 writes as `--delay`; and `clippy::invisible_characters`, with a text that has U+200B written directly. Starting point: change the mapping, with `-(-delay)` and the escape `\\u{200b}`, because the `allow` list would hide defects. The agent also tries at least one program for each row of the mapping tables of RFC 0010, RFC 0016 and RFC 0017, and the RFC lists what it tried. (Human decision of 2026-12-24.)",
         "FR-3: The RFC has the complete `allow` attribute that results, and lists every change to an accepted RFC: at least the lint gate of RFC 0010 and the unresolved question of RFC 0018. Accepted RFCs are not edited and stay Accepted; where they differ, this RFC governs. It lists the roadmap issues to update, at least barvak-lang/barvak#47. A human applies those changes."],
     nfr=["NFR-1: Every statement about Rust or clippy names its source with a link and the date checked, or says that it was seen by running it."],
     ac=["AC-1: The RFC follows `template.md`. The agent delivers it with `Status: Proposed`. It changes the `Status:` line and the row in README.md only to match the decision that the person who reviews recorded as a comment on the pull request (RFC 0000, \"Pull request flow\").",
         "AC-2: Fully typed programs for the four lints: a text compared with a `const`; a `for` over a list literal, and `in` with one; a function that can raise an error with at least 6 `str` fields; a function that can raise an error with at least 9 `str` fields or one with a single `int`; and a `try` that catches that large error with `as`. Each has its Rust with the mapping in force, which fails the gate with the list of RFC 0018, and its Rust with the decision of FR-1, which passes, on Rust 1.100.1. The RFC states how it was run. The same for each lint of the second part of FR-2, at least `double_negations` and `clippy::invisible_characters`.",
         "AC-3: The RFC gives at least two alternatives, with the reason to reject each one."],
     scope_out=["The evaluation order of `in` and the literals of `map` and `set`, which barvak-lang/rfcs#52 decides. This RFC decides only whether the list literal is a `vec![…]` or an array"],
     interfaces=["text/NNNN-lint-gate-valid-programs.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="ls -d text/[0-9][0-9][0-9][0-9]-lint-gate-valid-programs.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-lint-gate-valid-programs.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nf=$(ls text/[0-9][0-9][0-9][0-9]-lint-gate-valid-programs.md) && sed -n 1p \"$f\" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p \"$f\" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' \"$f\") >/dev/null && grep -qF \"]($f) |\" README.md && grep -F \"]($f) |\" README.md | grep -qE \"\\| ${st#Status: } \\|\\$\"; echo \"structure=$?\"   # AC-1 structure and index: structure=0\nfor t in 'cmp_owned' 'useless_vec' 'result_large_err' 'large_enum_variant' '#![allow(' '`perf`' 'Box' 'RFC 0010' 'RFC 0016' 'RFC 0017' 'RFC 0018' 'barvak#47' 'cargo clippy --all-targets -- -D warnings'; do grep -qF -- \"$t\" \"$f\" || echo \"missing: $t\"; done; echo \"template=$(grep -cxFf <(sed -n '6,$p' template.md | grep -E '^[A-Z]') \"$f\") rust=$(grep -c '^```rust' \"$f\")\"   # not an empty draft: no \"missing\" line, template=0, rust at least 4 (AC-2)\nf=$(ls text/[0-9][0-9][0-9][0-9]-lint-gate-valid-programs.md); p=$(clippy-driver +1.100.1 -W help | sed -n 's/^ *clippy::perf  *//p' | tr -d ' ' | tr ',-' '\\n_'); for l in $p; do grep -qF -- \"$l\" \"$f\" || echo \"missing lint: $l\"; done; echo \"perf=$(echo \"$p\" | grep -c clippy::)\"   # FR-2: no \"missing lint\" line, perf=38\n# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of FR-1 to FR-3, AC-2 and AC-3, NFR-1, the rendered Markdown on GitHub and every link.")

task("R-DIAG", "rfcs", "v0.1.0-alpha", "E-RFC",
     "RFC: Diagnostics for generated Rust", ["type:rfc", "area:runtime"],
     size="S", priority="High", blocked_by=["R-RUSTV01", "R-EXPRSYNTAX", "R-COLLCHANGE"],
     context="Split from the Rust target RFC for v0.1 (barvak-lang/rfcs#9) by decision of 2026-12-10. Users must never have to read generated Rust to understand an error. Rust has no `#line` directive, so mapping compiler and runtime errors back to `.bvk` sources needs its own design. Blocks X-CODEGEN. RFC 0010 (barvak-lang/rfcs#9), accepted on 2026-12-16, defines what this RFC can build on (its FR-5, applied on 2026-12-17 by human decision): the comment `// barvak: <path>:<line>` before every generated item, statement and branch, and the messages of `barvak_runtime::contract` (`contract violated: require <condition> at <location>`) and `barvak_runtime::testing` (`fail(message, location)`). RFC 0010 uses the old names (`isthmos_runtime`, `// isthmos:`); RFC 0015 governs the names. RFC 0010 gives a line but no column, passes a location only to `contract` and `testing` (not to `collections` or `int`, nor to the overflow of `+`, `-`, `*`), does not fix the text that `testing::fail` prints, and leaves to this RFC how the output of cargo and of the program is mapped (its FR-3, step 6). The findings of its Ready review (https://github.com/barvak-lang/rfcs/issues/11#issuecomment-8001352828) are applied by human decision of 2026-12-23: B2 option (a) and B3 option (a). RFC 0016 (barvak-lang/rfcs#48), accepted on 2026-12-23, changes the operators and adds the mapping of `match`; the messages of its runtime modules `float`, `int` and `optional` have no location either. RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md) adds the runtime modules `list`, `nonempty`, `set` and `map`, whose messages have no location either. The findings of the second Ready review (https://github.com/barvak-lang/rfcs/issues/11#issuecomment-8013650811) are applied by human decision of 2026-12-23, with B1 option (a). FR-6 is new on the same day, with the texts of its short review (https://github.com/barvak-lang/rfcs/issues/11#issuecomment-8014325605), M1 option (a), a wider rule on the end of a block (human decision), and the two texts of its short check (https://github.com/barvak-lang/rfcs/issues/11#issuecomment-8014605206), m1 with option (a).",
     fr=["FR-1: Compile time: errors and warnings raised by rustc or the lint gate on generated code are reported against the `.bvk` file, line and column. Compare at least two approaches (for example a span table emitted next to the generated code, or post-processing of rustc JSON output). The RFC also says what the user sees for the messages of cargo itself, which are not in its JSON output (seen with Rust 1.100.1): at least an `extern` crate that cannot be found, and the warning `cargo::unused_dependencies` in a program that uses nothing of `barvak-runtime`.",
         "FR-2: Run time: panics and errors raised by generated code and by `barvak-runtime` point to the `.bvk` file and line.",
         "FR-3: The RFC defines how each diagnostic is classified: an error of the user's program, an error in an `extern` crate, or a defect of the code generator. A generator defect is reported as such, never as the user's error, even when a `.bvk` line is known; a failure of `barvak_runtime::optional::present` is always one (RFC 0016), and so is a failure of the function `literal` of the date and time types when Rust compiles (E0080, RFC 0017). A diagnostic from an `extern` crate names the crate and, when it is known, the `.bvk` line of the `extern` declaration or of the call. The class of a lint is decided by its cause, not by RFC 0010, which says that every warning it does not allow points to a defect of the generator: a `while` whose condition never changes fails `clippy::while_immutable_condition` because of the program (RFC 0017). The RFC says how such a case is reported.",
         "FR-4: The RFC lists every point where it adds to or changes RFC 0010, without editing that file, and the roadmap issues to update once it is accepted (at least barvak-lang/barvak#47, barvak-lang/barvak#48 and barvak-lang/barvak#49); a human applies those changes to the issues.",
         "FR-5: The RFC fixes a gap of RFC 0010: its mapping of `for`, `.iter().cloned()` or `.keys().cloned()`, fails its own lint gate (`clippy::unnecessary_to_owned`, reproduced with Rust 1.100.1) in a loop that needs no owned copy of its item, for example one that never reads the variable or only prints it. Starting point: add that lint to the fixed `allow` list of RFC 0010, to which RFC 0016 already added `clippy::manual_unwrap_or_default`. Alternative: the generator omits `.cloned()` when the loop needs no owned copy of its item. The RFC tests the `for` over `list`, `nonempty`, `map` and `set`, and the three valid programs that RFC 0017 names: a loop that copies its variable, changes the copy and then only reads the original; a loop that uses its variable as a key and to read the entry in one statement, such as `visits.put(unit, visits[unit] + 1)`; and a `for` whose block is only `pass`.",
         "FR-6: The RFC decides how a `while true` is written in Rust. RFC 0010 maps it to `while true { ... }`, which fails its own lint gate (`while_true`, reproduced with Rust 1.100.1), also in a function that returns `none`; in a function that returns a value, it does not compile without a value after it (E0308). Starting point: `loop { ... }` when the condition is `true` written literally, with or without parentheses around it. A `while true` with no `break` that leaves that loop never reaches the end of its function (human decision of 2026-12-23, barvak-lang/barvak#132). The RFC also says what the generator writes after a loop that never ends. RFC 0010 adds a value at the end of some blocks: `Ok(())` in a function that raises errors and returns `none`, `TryNExit::Completed` in the body of a `try`, `TryNFlow::Completed` in an `except`, and `ExpectNExit::Completed` in an `expect`. After such a loop that value fails the gate (`unreachable_code`), although the program is valid. Starting point: the generator leaves out that value, and every variant and `match` arm that is then never used. The same rule applies to every block whose end cannot be reached, with or without a loop: the generator writes that value, or the `match` that RFC 0010 puts after a `finally`, only when a path of the program reaches the end of the block. Only a `while true`, as defined above, counts as a loop that never ends; the generator does not work out the value of any other condition. Examples are a block that ends in `raise`, an `if` / `else` where every branch ends in `raise` or `return`, and a `match` where every case does. The RFC also says what happens with three programs that `loop` does not fix: a block with only `pass` (`clippy::empty_loop`), a statement of the program after a loop that never ends (`unreachable_code`), and a block that never starts a second turn (`clippy::never_loop`), because it always ends in its first turn or because its last statement is another loop that never ends."],
     nfr=["NFR-1: Compile-time diagnostics use the format of the compiler's own diagnostics, `<file>:<line>:<column>: <message>`, with a 1-based line and column. Run-time diagnostics give the `.bvk` file and line (FR-2) and keep the messages of RFC 0010; a column is optional."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: Worked examples: an error caught only by rustc and a runtime error, each with the `.bvk` source, the generated Rust, the output of the pinned toolchain (Rust 1.100.1, RFC 0010) reproduced by the agent, and the expected diagnostic. The RFC states how the output was reproduced; the examples are marked illustrative and not normative (`template.md`).",
         "AC-3: For each of `list`, `nonempty`, `map` and `set`, the RFC shows the generated Rust of three loops: one that never reads its variable, one that only prints it and one that needs an owned copy. It also shows the Rust of the three programs of RFC 0017 that FR-5 names. All of them pass the lint gate of RFC 0010 with the change of FR-5, and the RFC states how it was reproduced.",
         "AC-4: The RFC shows the generated Rust of eleven programs. Eight use `while true`. Four of them are in a function that raises no error: with a `return` inside, in a function that returns `none` and in one that returns a value; with a `break` of its own and a `return` after it; and with a `break` that leaves only an inner loop. In the other four, a `while true` with no `break` of its own is the last statement of a function that raises errors and returns `none`, of the body of a `try`, of an `except` and of an `expect` block. The last three have no loop, and are functions that raise errors and return `none`: one that ends in `raise`; one that ends in an `if` / `else` where one branch ends in `return` and the other in `raise`; and one that ends in a `match` where every case ends in `return` or `raise`. All eleven pass the lint gate of RFC 0010 with the decision of FR-6, and the RFC states how it was reproduced."],
     interfaces=["text/NNNN-diagnostics-generated-rust.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-diagnostics-generated-rust.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-diagnostics-generated-rust.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-diagnostics-generated-rust.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
echo "template=$(grep -cxFf <(sed -n '6,$p' template.md | grep -E '^[A-Z]') "$f") rust=$(grep -c '^```rust' "$f")"   # not an empty draft: template=0, rust at least 3 (AC-2 to AC-4)
for t in 'unnecessary_to_owned' 'while_true' 'loop {' 'optional::present' 'E0080' 'extern' 'NonEmpty' 'BTreeSet' '.keys()' 'barvak#47' 'barvak#48' 'barvak#49' 'RFC 0010' 'RFC 0016' 'RFC 0017' 'cargo clippy --all-targets -- -D warnings'; do grep -qF -- "$t" "$f" || echo "missing: $t"; done   # FR-3 to FR-6, AC-3 and AC-4 are covered: no "missing" line
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of FR-1 to FR-6, AC-2 to AC-4, the rendered Markdown on GitHub and every link.""")

task("R-VIEWAPI", "rfcs", "Foundations", "E-RFC",
     "RFC: Architecture of view and api — two build artifacts and a generated contract", ["type:rfc", "area:api", "area:view"],
     size="M", priority="High", blocked_by=["R-PROCESS", "R-REFDOC", "F-DOCVERIFY"],
     context="Decision of 2026-12-11: Barvak keeps class, interface, concurrency, api and view. The language core and the backend are generated in Rust; view is a higher-level layer that compiles to React, not a competitor to it. This RFC is design only: it fixes the architecture so the health-primitives RFC (barvak-lang/rfcs#8) and the future compiler stage contracts RFC (no issue yet) make the type system and the compiler stages support what view and api need. Implementation is planned in v0.4.0-alpha (api) and v0.5.0-alpha (view). Non-normative input: `reference/design-vision.md` (the original design document, barvak-lang/rfcs); follow its table of superseded sections. Requirements come only from this issue (AGENTS.md §1). Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision). Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/rfcs/issues/12#issuecomment-7787650891): B1 option (b), AC-3 checks only the FR-8 list and the link from barvak-lang/rfcs#8 moves to that task; the minor findings applied; the form of `dist/backend` (crate or workspace) is decided by the Rust target RFC (barvak-lang/rfcs#9) and this one refers to it, without being blocked by it (human decision of 2026-12-16: nothing in this RFC needs that answer). The minor findings of its second Ready review (https://github.com/barvak-lang/rfcs/issues/12#issuecomment-7788251720) were applied on 2026-12-16 by human decision; the review is not repeated. RFC 0010 (barvak-lang/rfcs#9), accepted on 2026-12-16, decided that `dist/backend` is a cargo workspace; FR-1 says so since 2026-12-17 (human decision), without changing what this RFC decides.",
     fr=["FR-1: `barvak build` output: `dist/backend`, the generated Rust as a cargo workspace (RFC 0010, barvak-lang/rfcs#9, FR-6), with the server, api handlers, validation, authorization and audit, deployable as a binary or a container; `dist/frontend`, a React and TypeScript project with the generated views and a typed API client, deployable as a static site or a container; `dist/contract`, the OpenAPI specification and the profile types.",
         "FR-2: One source of types: each profile generates one Rust type and one TypeScript type; neither is written by hand.",
         "FR-3: Validation on both sides from one definition: the frontend validates for the user experience and the backend for security; the backend has the last word.",
         "FR-4: Authorization is declared once; it yields the SMART on FHIR / OIDC flow with Keycloak in the frontend and the token and scope checks in the backend. A view that invokes an action its role is not authorized for is a compile error.",
         "FR-5: A clinical component library in React, published as its own package (working name `@barvak/clinical-ui`): patient banner, code picker bound to a ValueSet, quantity input with UCUM units, results table with reference ranges and a Questionnaire renderer (SDC). view compiles to uses of this library, and the library must be usable in React applications not built with Barvak.",
         "FR-6: Escape hatch: a view can declare a hand-written React component (for example `extern component`).",
         "FR-7: Generated code is never edited: it is regenerated on every build; customization goes through declared extension points (external components, hooks, themes). This holds while the project is built with Barvak; keeping the output without Barvak follows barvak-lang/rfcs#9 FR-6.",
         "FR-8: List what the type system and the compiler stages must support for FR-1 to FR-7, as input for barvak-lang/rfcs#8 and for the future compiler stage contracts RFC (no issue yet)."],
     nfr=["NFR-1: Design only: no syntax beyond what the examples need, and no implementation.", "NFR-2: No invented codes or units: every code and every UCUM unit in examples is validated against its source or marked unverified."],
     ac=["AC-1: The RFC follows `template.md` and is merged with its final `Status:` line after the person who reviews records the decision as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: Fully typed Barvak examples of one api and one view, with the expected content of `dist/backend`, `dist/frontend` and `dist/contract` described, marked illustrative and not normative (`template.md`).",
         "AC-3: The RFC has a section that lists what the type system and the compiler stages must support for FR-1 to FR-7 (FR-8)."],
     scope_out=["Syntax of api and view (spec chapters 15 and 16)", "Rust server and React target details (their own RFCs in v0.4.0-alpha)"],
     interfaces=["text/NNNN-view-and-api-architecture.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-view-and-api-architecture.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-view-and-api-architecture.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-view-and-api-architecture.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), AC-2 (examples and expected dist/* content), AC-3 (the FR-8 list), NFR-2 (codes and units in examples validated or marked unverified), the rendered Markdown on GitHub and every link.""")

task("A-XREVIEW", ".github", "Foundations", "E-AGENTSPEC",
     "Add the cross-model review rule", ["type:docs", "area:governance"],
     size="XS", priority="Medium", blocked_by=["A-ROLES"],
     context="A model reviewing its own work misses its own blind spots; a model from another provider reviews before the human. Every agent uses the same GitHub account, so the record lives in the PR. Decision of 2026-12-09: the review is triggered by hand for now. Minimum version (tier 2): the CI check moves to A-PROTOMATURE.",
     fr=["FR-1: Every agent PR is reviewed, before `needs:review`, by a model from a different provider than the implementer (Claude and Codex), acting as the reviewer role.",
         "FR-2: The PR template gains an Agents section with `Implemented by: <model id>` and `Reviewed by: <model id>`; the review is posted as a PR comment starting with `Cross-model review:`.",
         "FR-3: New label `needs:cross-review`. Flow: PR opened, `needs:cross-review`, review posted, `needs:review`.",
         "FR-4: The human triggers the review by running the other model (Codex CLI or Claude Code) in the reviewer role against the PR branch; it posts with `gh pr comment`."],
     nfr=["NFR-1: No commit trailers naming models."],
     ac=["AC-1: AGENTS.md §3 describes the flow and the template has the Agents section.",
         "AC-2: The label exists in the four repositories."],
     scope_out=["CI enforcement (A-PROTOMATURE)", "Automatic triggering"],
     interfaces=["AGENTS.md §3 and §7", ".github/pull_request_template.md", "labels in the four repositories"],
     verify="for r in .github spec rfcs barvak; do gh label list -R barvak-lang/$r | grep needs:cross-review; done")

task("A-LEARN", ".github", "Foundations", "E-AGENTSPEC",
     "Add Lessons learned to the PR template and the protocol maintenance loop", ["type:docs", "area:governance"],
     size="S", priority="Medium",
     context="Models do not learn between sessions; the project accumulates knowledge only if lessons are written into the repository, preferably as checks and tests. Minimum version (tier 2): the CI check of the section moves to A-PROTOMATURE.",
     fr=["FR-1: The PR template gains a Lessons learned section; 'None' is a valid answer.",
         "FR-2: Create the permanent epic 'Epic: Protocol maintenance' (no milestone, never closed).",
         "FR-3: Each actionable lesson becomes an issue under that epic, materialized in this order of preference: CI check, test, rule in the role file, rule in the common contract.",
         "FR-4: A recurring pruning issue, one per milestone: remove obsolete, redundant or contradictory instructions and check the line limits of the role files.",
         "FR-5: AGENTS.md describes the loop in a new section."],
     nfr=["NFR-1: The maintenance epic and the pruning issues are declared in the setup script, not created by hand."],
     ac=["AC-1: The template has the section in the four repositories (through A-DISTRIB).",
         "AC-2: The maintenance epic exists with one pruning issue.",
         "AC-3: AGENTS.md has the learning-loop section."],
     scope_out=["Processing real lessons", "CI enforcement (A-PROTOMATURE)"],
     interfaces=[".github/pull_request_template.md", "AGENTS.md", "scripts/barvak-roadmap-setup.py"],
     verify="gh issue list -R barvak-lang/.github --search \"Protocol maintenance\"")

task("A-CONTRACT", ".github", "Foundations", "E-AGENTSPEC",
     "Add the contract-change label and RFC requirement for stage contracts", ["type:docs", "area:governance"],
     size="XS", priority="Medium", blocked_by=["R-PROCESS"],
     context="Each compiler stage consumes the output of the previous one (AST, typed AST, code generation input). An unannounced change to a contract breaks the work of other roles. Minimum version (tier 2): the CI check moves to A-PROTOMATURE.",
     fr=["FR-1: Label `contract-change` in barvak and rfcs.",
         "FR-2: AGENTS.md §7: never change a stage contract without an accepted RFC; label the PR `contract-change` and link the RFC.",
         "FR-3: Open an RFC issue 'Compiler stage contracts' that defines the contracts and their paths; it is blocked by RFC 0009 (compiler implementation language) and by the RFC 'Architecture of view and api'. The RFC issue states these principles as requirements: compiler passes are pure functions over a simple data representation, separate from the Langium AST; the typed representation feeds two code generation backends (Rust and React with TypeScript) and the generated contract, and supports the needs listed by the view and api architecture RFC."],
     ac=["AC-1: The label exists, the rule is in AGENTS.md and the RFC issue exists."],
     scope_out=["The content of the contracts", "CI enforcement (A-PROTOMATURE)"],
     interfaces=["AGENTS.md §7", "labels in barvak and rfcs"],
     verify="gh label list -R barvak-lang/barvak | grep contract-change")

_LINK_ONLY_FR = ("FR-3: Content (human decision of 2026-12-17, B1 option (a) of the Ready reviews of barvak-lang/.github#34 and #35): "
                 "Purpose, Owns and Never hold only the link line; Reference material, Must pass and Stop triggers hold only `None.`. "
                 "{later}")
_LATER = {"A-ROLE-REVIEWER": ("The reviewer role belongs to no stage; role-specific content, if any, is added by a later task.",
                              "Role-specific content (a later task, FR-3)"),
          "A-ROLE-QA": ("The content specific to qa-conformance is added by the first task that writes golden or conformance tests in barvak-lang/barvak (none in the registry yet).",
                        "The content specific to qa-conformance (the first task that writes golden or conformance tests in barvak-lang/barvak, FR-3)")}
_LATER_DEFAULT = ("The content specific to the stage is added by the first task of that stage.",
                  "The content specific to the stage (the first task of that stage, FR-3)")


def _link_only_check(role):
    return r'''for s in 'Reference material' 'Must pass' 'Stop triggers'; do [ "$(sed -n "/^## $s\$/,/^## /p" agents/roles/{role}.md | grep -vE '^(## |$)')" = "None." ] || echo "NOT NONE $s {role}"; done   # FR-3: prints nothing
for s in Purpose Owns Never; do [ "$(sed -n "/^## $s\$/,/^## /p" agents/roles/{role}.md | grep -vE '^(## |$)')" = 'See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#{role}).' ] || echo "NOT ONLY LINK $s {role}"; done   # FR-3, NFR-2: prints nothing'''.replace("{role}", role)


_EXEC_FR = ("FR-3: The conventions of the runtime crate from RFC 0010 (barvak-lang/rfcs#9, accepted on 2026-12-16; its FR-5, applied on 2026-12-17 by human decision): "
            "Reference material lists RFC 0010 by its absolute URL `https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md`, Rust 1.100.1 and edition 2024; "
            "Must pass holds one bullet, `` `cargo clippy --all-targets -- -D warnings` ``; Never adds, after the link line and a blank line, the bullet "
            "`- Adds to the barvak-runtime crate a dependency outside the Rust standard library, or an allow attribute.`. "
            "Purpose and Owns hold only the link line; Never holds only the link line and that bullet; Reference material holds exactly three bullets, one for each item; "
            "Stop triggers holds only `None.` (human decision of 2026-12-17, B1 option (a) of the Ready review of barvak-lang/.github#36).")
_EXEC_CHECK = r'''v=$(sed -n '/^## Reference material$/,/^## /p' agents/roles/execution.md | tr '\n' ' ' | tr -s ' '); for x in https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md 1.100.1 2024; do printf '%s' "$v" | grep -qF -- "$x" || echo "NO $x execution"; done   # FR-3: prints nothing
[ "$(sed -n '/^## Must pass$/,/^## /p' agents/roles/execution.md | grep -vE '^(## |$)')" = '- `cargo clippy --all-targets -- -D warnings`' ] || echo "BAD MUST PASS execution"   # FR-3: prints nothing
f=agents/roles/execution.md; L='See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#execution).'; sec() { sed -n "/^## $1\$/,/^## /p" "$f" | grep -vE '^(## |$)'; }
for s in Purpose Owns; do [ "$(sec "$s")" = "$L" ] || echo "NOT ONLY LINK $s"; done   # FR-3, NFR-2: prints nothing
[ "$(sec Never | head -1)" = "$L" ] && [ "$(sec Never | sed 1d | tr '\n' ' ' | tr -s ' ' | sed 's/ $//')" = '- Adds to the barvak-runtime crate a dependency outside the Rust standard library, or an allow attribute.' ] || echo "BAD NEVER"   # FR-3, NFR-2: prints nothing
r=$(sec 'Reference material' | sed -E 's/^ +/ /' | tr '\n' '\a' | sed 's/\a / /g' | tr '\a' '\n'); [ "$(printf '%s\n' "$r" | grep -c '^- ')" = 3 ] && ! printf '%s\n' "$r" | grep -vF -e https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md -e 1.100.1 -e 2024 | grep -q . || echo "BAD REFERENCES"   # FR-3: prints nothing
[ "$(sec 'Stop triggers')" = "None." ] || echo "NOT NONE Stop triggers"   # FR-3: prints nothing'''

for key, role, purpose, extra_blockers in [
    ("A-ROLE-GRAMMAR", "grammar-parser", "Owns the Langium grammar, the AST and syntax errors.", []),
    ("A-ROLE-SEMANTICS", "semantics-types", "Owns scoping, the type system and validations.", []),
    ("A-ROLE-EXEC", "execution", "Owns code generation to Rust, the runtime and the standard library, as defined by RFC 0010 (Rust target for v0.1, barvak-lang/rfcs#9, accepted on 2026-12-16).", ["R-RUSTV01"]),
    ("A-ROLE-QA", "qa-conformance", "Maintains the golden and conformance tests of the compiler, and owns `tests/golden/**` and `tests/conformance/**` in barvak-lang/barvak, the protected paths of barvak-lang/.github#26.", []),
    ("A-ROLE-REVIEWER", "reviewer", "Does the Ready review of issues and reviews pull requests against the issue, the RFCs and the stage contracts, always in a session that never worked on that task (AGENTS.md §2); owns no paths and only comments (human decision of 2026-12-16, barvak-lang/.github#22).", []),
]:
    task(key, ".github", "Foundations", "E-AGENTSPEC",
         f"Role instructions: {role}", ["type:docs", "area:governance"],
         size="S", priority="High", blocked_by=list(extra_blockers),
         context=f"Role {role}. {purpose} Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27 (https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157, B3 corrected the same day, and B4): the role file format is fixed in the registry, so this task is not blocked by barvak-lang/.github#27; it belongs to the batch of #27 and #34 to #38, whose pull requests are reviewed as they arrive and merged together once the batch is complete; then A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS copy the files to spec, rfcs and barvak. `agents/roles/README.md` is the source of Purpose, Owns and Never. " + _BATCH_ORDER,
         fr=[f"FR-1: `agents/roles/{role}.md` and `.claude/agents/{role}.md`. " + ROLE_FORMAT,
             "FR-2: Owned paths stay in `agents/roles/README.md`; the Owns section adds only role-specific detail, if any" + (", and the reviewer role owns no paths." if key == "A-ROLE-REVIEWER" else ".")] + ([_EXEC_FR] if key == "A-ROLE-EXEC" else [_LINK_ONLY_FR.replace("{later}", _LATER.get(key, _LATER_DEFAULT)[0])]),
         nfr=["NFR-1: " + ROLE_LIMIT, "NFR-2: No rule is duplicated from the common contract."],
         ac=["AC-1: The subagent appears in Claude Code `/agents` in a checkout of the branch; checked by the person who reviews the pull request.",
             ("AC-2: Both files follow FR-1 and FR-3, NFR-1 and NFR-2 hold, and markdownlint passes on the role file." if key == "A-ROLE-EXEC" else
              "AC-2: Both files follow the format of FR-1 and the content of FR-3, NFR-1 and NFR-2 hold, and markdownlint passes on the role file.")],
         scope_out=["Copying the files to spec, rfcs and barvak (A-SYNC3-SPEC, A-SYNC3-RFCS and A-SYNC3-ISTHMOS)", "Changes to `agents/roles/README.md`" + ("" if key == "A-ROLE-QA" else " (the exact owned paths come with A-ROLEPATHS, barvak-lang/.github#81)")] + ([] if key == "A-ROLE-EXEC" else [_LATER.get(key, _LATER_DEFAULT)[1]]),
         interfaces=[f"agents/roles/{role}.md (new)", f".claude/agents/{role}.md (new)"],
         verify=_role_check(role) + "\n" + (_EXEC_CHECK if key == "A-ROLE-EXEC" else _link_only_check(role)) + f"\nnpx markdownlint-cli2@0.24.2 agents/roles/{role}.md; echo \"exit=$?\"   # AC-2: \"Linting: 1 file\", \"Summary: 0 issues in 0 files\", exit=0 (the wrapper is left out: its one-line body fails MD041)" + f"\n# AC-1: the person who reviews the pull request opens /agents in Claude Code in a checkout of the branch and sees {role}.")

task("A-RECAL", ".github", "Foundations", "E-FOUND",
     "Recalibrate the schedule with the measured review velocity", ["type:chore", "area:governance"],
     size="S", priority="High",
     context="The schedule (scripts/barvak-roadmap-schedule.py) assumes the human has 3 slots a week (about 5 hours), that reviewing an agent pull request takes 1 slot (2 for an RFC), that Human tasks take slots by size, and 5 business days to decide on each critical-path RFC. Decision of 2026-12-10: after 6 weeks of Foundations (not before 2027-02-15), replace those assumptions with measured values.",
     fr=["FR-1: Measure from GitHub, from 2027-01-04 to the run date: agent pull requests reviewed and merged per week, business days from 'In review' to merge, Human tasks closed, and business days from RFC review to decision.",
         "FR-2: Compare the measurements with HUMAN_SLOTS_PER_WEEK, REVIEW_SLOTS, HUMAN_TASK_SLOTS, DECISION_MARGIN and PACE, and propose new values marked `[MINE]`.",
         "FR-3: Open a PR that changes only those constants, with the plan the script prints before and after the change and the milestone dates that move.",
         "FR-4: The human runs `barvak-roadmap-schedule.py --apply` after merging; agents do not change date fields (AGENTS.md §7.3)."],
     nfr=["NFR-1: The measurement is reproducible: the PR includes the commands or queries used."],
     ac=["AC-1: The PR shows the measured values next to the assumed ones.",
         "AC-2: The before and after plans are attached and the milestones that move are listed."],
     interfaces=["scripts/barvak-roadmap-schedule.py (constants only)"],
     verify="python3 scripts/barvak-roadmap-schedule.py")

# ===================================================== v0.1.0-alpha

epic("E-SPEC01", "spec", "v0.1.0-alpha",
     "Epic: Core language specification (v0.1)", ["type:spec"],
     goal="Normative description of every v0.1 feature, precise enough for agents to implement and test.",
     scope=["Lexical structure, types, operators and control flow, functions, errors and contracts, modules, testing"],
     exit_criteria=["Chapters 01–07 merged", "Every rule that a program can break has at least one valid and one invalid example"])

task("S-MVPRFC16", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Update MVP.md with what RFC 0016 decided", ["type:spec"],
     size="XS", priority="High", blocked_by=["S-MVP", "R-EXPRSYNTAX"],
     context="MVP.md (barvak-lang/spec#17) lists as pending the syntax that barvak-lang/rfcs#48 had to decide. RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md) decides it, so those items move to the scope. Chapters 01 and 02 start from MVP.md, so this task goes first.",
     fr=["FR-1: The section `### Pending RFC` of MVP.md is removed, with its paragraph and its table.",
         "FR-2: In the table of `### Language`, the first cell of four rows changes to these texts, and the links of their second cell stay, except in the row of `match`:\n"
         "  - the row of the basic types: The basic types that chapter 02 defines, including `float` (RFC 0016) and `date`, `instant`, `partial_date` and `partial_datetime` (RFC 0014).\n"
         "  - the row of the operators: Arithmetic, with integer division (`//`), and comparison, with `int` and `float` together as RFC 0016 allows; logical (`and` / `or` / `not`); membership (`in`); string operators.\n"
         "  - the row of `match`: `match` as a statement and as an expression, with every case covered. Its second cell links, in this order, barvak-lang/spec#21, barvak-lang/barvak#35, barvak-lang/barvak#42, barvak-lang/barvak#45 and barvak-lang/barvak#47.\n"
         "  - the row of functions: Functions (`fn`) with typed parameters and return type, default values, named arguments, `-> none` and typed anonymous functions.",
         "FR-3: The same table gets two rows. After the row of the operators: Compound assignment (`+=`, `-=`, `*=`, `/=`, `//=`, `%=`), with links to barvak-lang/spec#21, barvak-lang/barvak#34, barvak-lang/barvak#42 and barvak-lang/barvak#47. After the row of `T?`: `value.is_none()`, and reading a `T?` as a `T` where it is known to be present, with links to barvak-lang/spec#20, barvak-lang/barvak#42 and barvak-lang/barvak#47.",
         "FR-4: Nothing else changes in MVP.md. The final period of each text of FR-2 is not part of the cell, and the links have the form of the other rows."],
     ac=["AC-1: MVP.md has no `Pending RFC` and no `rfcs#48`, and every row of `## In scope` links at least one Task of the milestone v0.1.0-alpha.",
         "AC-2: The table of `### Language` has the texts of FR-2 and FR-3, and the diff changes nothing else; checked by the person who reviews the pull request."],
     scope_out=["Writing or changing a chapter", "The section `## Out of scope` of MVP.md"],
     interfaces=["MVP.md"],
     verify="""npx markdownlint-cli2@0.24.2 MVP.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
grep -nE 'Pending RFC|rfcs(#|/issues/)48' MVP.md; echo "pending=$?"   # AC-1: prints only pending=1
awk '/^## In scope/{on=1;next} /^## /{on=0} on' MVP.md | grep -oE 'barvak-lang/[a-z.]+/issues/[0-9]+' | sort -u | while read -r issue; do gh api "repos/$issue" --jq 'if .milestone.title == "v0.1.0-alpha" and (.labels | any(.name == "type:epic") | not) then "ok" else "WRONG" end + " " + .html_url'; done   # AC-1: only "ok" lines
awk '/^## In scope/{on=1;next} /^## /{on=0} on' MVP.md | grep -E '^\\| ' | grep -vE '^\\| (Item|---)' | grep -v '/issues/'   # AC-1: prints nothing (no row without a link)
awk '/^### Language/{on=1;next} /^###? /{on=0} on' MVP.md | grep -E '^\\| ' | grep -cvE '^\\| (Item|---)'   # FR-3: prints 17 (15 rows and the two new ones)
grep -cF -e '| The basic types that chapter 02 defines, including `float` (RFC 0016) and `date`, `instant`, `partial_date` and `partial_datetime` (RFC 0014) |' -e '| Arithmetic, with integer division (`//`), and comparison, with `int` and `float` together as RFC 0016 allows; logical (`and` / `or` / `not`); membership (`in`); string operators |' -e '| Compound assignment (`+=`, `-=`, `*=`, `/=`, `//=`, `%=`) |' -e '| `match` as a statement and as an expression, with every case covered |' -e '| Functions (`fn`) with typed parameters and return type, default values, named arguments, `-> none` and typed anonymous functions |' -e '| `value.is_none()`, and reading a `T?` as a `T` where it is known to be present |' MVP.md   # FR-2, FR-3: prints 6 (the exact text of the six cells)
git fetch -q origin && git diff --name-only origin/develop...HEAD   # FR-4: prints only MVP.md
# Reviewed by the person who reviews the pull request: AC-2, the rendered Markdown on GitHub and every link.""")

SPEC_CHAPTERS = [
    ("S-LEX", "Chapter 01: lexical structure and syntax", "area:grammar",
     ["FR-1: The chapter defines source files, lines and blocks, line continuation, comments, literals (integer, float, text, boolean, none) and identifiers, with the rules of FR-8 to FR-13. A form that these rules do not allow is an error. The chapter says that v0.1 has no literal for the date and time types yet, and that barvak-lang/rfcs#50 decides it; until then a date is written as `parse_date(\"2026-03-01\")`, whose type is `date?`. This task does not wait for that RFC: the chapter stays a draft and is adjusted later (human decision of 2026-12-23).",
      "FR-2: Reserved keywords, all reserved from v0.1 although most are implemented later (decision of 2026-12-11); using one as an identifier is an error. Implemented in v0.1: `let`, `const`, `fn`, `if`, `elif`, `else`, `for`, `while`, `match`, `case`, `return`, `break`, `continue`, `and`, `or`, `not`, `in`, `true`, `false`, `none`, `import`, `from`, `as`, `error`, `raises`, `try`, `except`, `finally`, `raise`, `require`, `ensure`, `test`, `expect`, `valueset`. Implemented in v0.2: `class`, `interface`, `method`, `constructor`, `this`, `extends`, `implements`, `public`, `private`, `protected`, `abstract`, `override`, `static`, `readonly`, `async`, `await`. Reserved for later milestones or not yet planned: `conforms`, `profile`, `extension`, `slice`, `invariant`, `bind`, `api`, `roles`, `requires`, `authorization`, `audit`, `view`, `component`, `extern`, `query`, `archetype`, `dataset`, `model`, `consent`, `is`, `pass`, `type`, `super`, `workflow`, `rule`, `mapping`, `on`, `codesystem`, `conceptmap`, `isa`, `via`, `within`, `before`, `after`, `during`, `sign`, `measure`, `questionnaire`, `pathway`, `emergency`, `mcp`, `transaction`, `with`; the text prefix `aql` (openEHR, not planned), which is not a keyword: FR-11 already makes a name that touches the opening quote an error. The words `system`, `project`, `url` and `version` of a `valueset` have a meaning only inside that declaration and are not reserved. Reserved with no use: `function`; writing it is an error that suggests `fn` (RFC 0016). `pass` is reserved in any case, and is implemented in v0.1 if barvak-lang/rfcs#50 is accepted with it. Until that RFC is accepted, the chapter lists `pass` only with the words reserved for later, gives it no meaning, and says that a block with no action cannot be written yet and that barvak-lang/rfcs#50 decides how. This task does not wait for that RFC, as in FR-1. The keyword of the structured parallelism block is added when the chapter 09 RFC decides it.",
      "FR-3: Reserved keywords are allowed as member names after `.`, as field names (including the fields of an `error`) and as the names of named arguments that set a field, so FHIR element names such as `type`, `class` or `extension` stay usable. The parameter of a `fn` and the name of a code cannot be a keyword. The chapter lists the FHIR R5 element names that collide.",
      "FR-4: `map[K, V]` is the map type; the declaration of data mappings uses the keyword `mapping`.",
      "FR-5: The standard namespaces `fhir`, `snomed`, `loinc`, `icd10`, `icd11`, `ucum`, `atc`, `whodrug`, `meddra`, `openehr`, `openhie`, `ihe`, `smart`, `db`, `dicom`, `hl7v2` and `gs1` are predeclared names that cannot be redefined; they are not keywords. The names of the basic types and of the built-in functions of chapter 02 cannot be redefined either. Here the basic types include `list`, `nonempty`, `map`, `set` and `Code`; an operation written with a dot, such as `length`, is not a built-in function, so its name is free. A built-in name that a later version adds never breaks a program that already uses that name: only the names in the list of v0.1 are protected. That list is in chapter 02 (barvak-lang/spec#20); this chapter links it and does not copy it, and a built-in name that is not in it is treated as added later. To redefine a name is to declare it (a variable, constant, parameter, loop variable, name bound by `case` or `except`, function, type, error, value set or code) or to import it, under its own name or after `as`. This is only about the protected names: two value sets of one module can have a code with the same name, such as `unknown`. If a module declares or imports a name that became built-in later, that module uses its own wherever it is visible, and the compiler gives a warning, at the declaration or the import, that suggests another name. All these names can be a member, a field or a named argument, as in FR-3.",
      "FR-6: File extension `.bvk` and MIME type `text/x-barvak`.",
      "FR-7: The symbols of RFC 0016: `//`, `+=`, `-=`, `*=`, `/=`, `//=` and `%=`. `//` is an operator and cannot start a comment. Where two symbols could be read, the longest one is. `++` and `--` do not exist: outside a text literal and a comment, the two characters written together are always an error. `_` alone is the name that ignores a value (RFC 0002, Design, item 4). In v0.1 its only use is the wildcard of `case _:` (RFC 0016); anywhere else it is an error, and a later RFC may allow more uses.",
      "FR-8: Source file. It is UTF-8; an invalid byte sequence is an error and is never replaced. A byte order mark is ignored as the first character. A line ends with LF or CRLF; a CR alone is an error. The last line may have no line end, and the end of the file ends the statement and every open block. An empty file is valid. Outside text literals and comments, only spaces, line ends and the characters of the tokens are allowed: a tab, a no-break space or `;` is an error. A tab is allowed only inside a comment.",
      "FR-9: Lines and blocks. The end of a line ends the statement, and a line has at most one statement. A block header ends with `:`; its block starts on the next line, is indented exactly 4 spaces more, and has at least one statement. The exceptions are those of RFC 0016: the short body of an anonymous function and the cases of a `match` expression. A line with less indentation must return to the level of an open block. The first statement of a file is not indented. A comment starts with `#` and ends at the end of the line; there is no block comment. Blank lines and lines with only a comment are ignored, whatever their indentation.",
      "FR-10: Line continuation. A statement continues on the next line in two cases only: inside `( )`, `[ ]` or `{ }`, where indentation has no meaning and comments are allowed; and when the next line starts with `raises`, which is indented 8 spaces more than its `fn`. There is no continuation with `\\`. A block cannot start inside brackets: an anonymous function there has only its short body.",
      "FR-11: Text literals. They use `\"` and stay on one line; `'` and `\"\"\"` are errors. The escapes are `\\\"`, `\\\\`, `\\n`, `\\t` and `\\u{...}`, with 1 to 6 hexadecimal digits of a valid Unicode character; any other use of `\\` is an error. Two text literals with only spaces, line ends or comments between them are an error, and so is a name or a keyword that touches the opening quote, with no space. Inside a text, `#` and every bracket, `{` and `}` included, are plain characters: they do not start a comment or continue a line. Control characters, the byte order mark (U+FEFF) and the characters U+202A to U+202E and U+2066 to U+2069 are errors in texts and comments, except the tab of FR-8; a text writes them with an escape. Control characters are those of the Unicode category Cc (U+0000 to U+001F and U+007F to U+009F). The text keeps its characters, with no normalization.",
      "FR-12: Number literals. An `int` is one or more digits, with no leading zero except `0`, up to 9223372036854775807. A `float` is one or more digits, with no leading zero except `0`, a dot and one or more digits; the limit of `int` does not apply to it. A `float` literal too large for binary64 (RFC 0010) is an error. There is no exponent, no digit separator and no other base. The sign is the operator `-`. A number directly followed by a letter, by `_`, or by a dot with no name after it is an error.",
      "FR-13: Identifiers. One ASCII letter followed by one or more ASCII letters, digits or `_`; upper and lower case are different. The rule against single-letter identifiers (RFC 0002) applies to every name that a program declares. The case conventions are SHOULD and the compiler does not check them: `UPPER_CASE` for constants; `snake_case` for variables, parameters, functions, fields and codes; `PascalCase` for types, errors and value sets. A code is written with its bare name, which is an identifier; chapter 02 says where a name is read as a code."]),
    ("S-TYPES", "Chapter 02: type system (v0.1 subset)", "area:types",
     ["FR-1: Mandatory type annotations, as in RFC 0002: on every variable, constant, parameter (also of an anonymous function), loop variable, field, return type and variable bound in a `case`; no implicit any and no inferred type. The name bound by `except ErrorName as name` has no annotation: its type is the error named there.",
      "FR-2: Basic types and the compact notation T?, list[T], nonempty[T], map[K, V], set[T]; assignability and none-safety rules. A value is assignable to a type in these cases only: its type is the same type, with the same arguments; or the type is `T?` and the value is `none` or is assignable to `T`. A name declared `T?` is also read as a `T` where it is known to be present. So a `nonempty[T]` is not assignable to a `list[T]`, nor a `list[T]` to a `nonempty[T]` or to a `list[T?]`; the program builds the other collection with a `for`. `T??` is an error. `none` is a type only as the result of a function. In `fn(T) -> R?` the `?` belongs to `R`; v0.1 has no parentheses in types, so an optional function type cannot be written (human decision of 2026-12-24). The basic types are exactly `bool`, `int`, `float`, `str`, `date`, `instant`, `partial_date` and `partial_datetime`; the four date and time types have the rules of \"Dates and times\" of RFC 0014 (valid values, kept as written, equality and order, no order on partial types, explicit precision). The rules of \"Absent values\" of RFC 0016: `is_none()`, where a value is present, what `==`, `!=` and `in` do not accept, and that the items of a `set` and the keys of a `map` cannot be or contain a `T?`; they cannot be or contain a `float` either (RFC 0010 leaves it to this chapter; human decision of 2026-12-23). The chapter has one table with what each type allows (human decision of 2026-12-24):\n\n  | Type | `==`, `!=` | `<`, `<=`, `>`, `>=` | Item of a `set`, key of a `map` |\n  | --- | --- | --- | --- |\n  | `int`, `date`, `instant` | yes | yes | yes |\n  | `float` | yes | yes | no |\n  | `bool`, `str`, `Code[ValueSet]` | yes | no | yes |\n  | `partial_date`, `partial_datetime` | yes | no | no |\n  | `list`, `nonempty`, `set`, `map` | when everything in it allows it | no | when everything in it allows it |\n  | an error | when every field allows it | no | no |\n  | a function type | no | no | no |\n  | `T?` | as \"Absent values\" of RFC 0016 says | no | no |\n\n  `in` needs items or keys that allow `==`. The order in which a `map` or a `set` iterates is: `false` before `true`; a `str` by Unicode code point; a code by its declaration; a collection item by item, and the shorter one first when the rest is equal.\n\n  The rules of \"`int` and `float` together\" of RFC 0016; an `int` where a `float` is expected is an error, as that RFC leaves it. The relation of `T`, `T?`, `list[T]` and `nonempty[T]` with FHIR cardinality, and bounds other than 0, 1 and `*` as constraints, as in \"Cardinality\" of RFC 0014. Which names can be changed, as RFC 0017 sets it: only a `let` variable, also when it is a `T?` known to be present; the error for any other name suggests a copy. The types of the four date and time literals of RFC 0017: each has the type its prefix names, never its `T?`, and there is no conversion between the four. This chapter defines which types can be compared, and when an `int` becomes a `float`. Chapter 03 has the operands and the result of each operator, and links here for the rest.",
      "FR-3: Typed anonymous functions `fn(name: T) -> R: …`, with the two bodies of RFC 0016 (an expression on the same line, or an indented block with `return`), and function types `fn(T) -> R`. A function value is an anonymous function, or a name that holds one. The name of a declared `fn` is only called: using it as a value is an error that suggests an anonymous function that calls it. A function type has no `raises`, so an error cannot escape from the body of an anonymous function: the body handles it with `try`, or it is a compile error (RFC 0005, item 4). A function value is called with its arguments in order, with no names and no default values (human decision of 2026-12-24).",
      "FR-4: The chapter confirms or changes the semantics that RFC 0010 (barvak-lang/rfcs#9, accepted on 2026-12-16) assumes for it: value semantics (assigning or passing a value gives the receiver its own value), which RFC 0017 confirms: a change through one name is never visible through another; `int` is a signed 64-bit integer and an overflow is a programming error; `float` is an IEEE 754 binary64 number; `str` is UTF-8 text; `map[K, V]` and `set[T]` iterate in ascending order of their keys or items, whose types have a total order. A change is raised as `needs:human-decision`, because it requires an amendment of RFC 0010 (its FR-5, applied on 2026-12-17 by human decision). It also confirms or changes the semantics that RFC 0014 assumes for the four date and time types; a change is raised as `needs:human-decision`, because it requires an amendment of RFC 0014.",
      "FR-5: The `valueset` declaration of enumerated value sets and `Code[ValueSet]`, with the rules of \"Coded values\" of RFC 0014: URLs that match `absolute-URI` of RFC 3986, an optional version, identity without the code system version, compile-time membership, exact equality and declaration order; a code system of the project is declared with an explicit mark in the `system` block, is complete by definition and has its codes checked locally from v0.1; codes of a `CodeSystem` from an installed FHIR package are checked locally from v0.3; codes of external code systems listed in a value set stay unverified, with a compiler warning (rule 6). The form is that of the examples of RFC 0014: at the top level of a file, `valueset Name:` and an indented block with, in this order, one line `url: \"…\"`, at most one line `version: \"…\"`, and one or more blocks `system \"…\":`. The mark of a code system of the project is the word `project` before `system`. Each block has one or more lines `code_name: \"code text\"`. The same code system URL cannot have two blocks. Any other line or order is an error. `Name` is not a type by itself: the type is `Code[Name]`. The URL of a value set declared with `valueset` is the project's own, so v0.1 gives no warning about it (human decision of 2026-12-24).",
      "FR-6: Type arguments may name a declaration that is not a type (a value set in v0.1), extending RFC 0003 item 6.",
      "FR-7: The wire form and the validation of each core primitive, as RFC 0014 sets them, as input for `api` and `view`. On the TypeScript side, equality, `map` keys, `set` items and the iteration order of codes and of the date and time types go through the generated module; the conformance cases cover the elements of `set` as well as the keys of `map` (decision on RFC 0014, 2026-12-19). Only the types in the table of RFC 0014 have a wire form here. The chapter says that the one of `bool`, `int`, `float`, `str`, `map` and `set` is not decided yet.",
      "FR-8: One table with the operations written with a dot of each basic type, by the style rule of RFC 0016, with their parameters and result. Exactly these (RFC 0014, RFC 0016, RFC 0017, barvak-lang/barvak#48; human decision of 2026-12-23):\n"
      "  - `T?`: `is_none() -> bool`.\n"
      "  - `str`: `length() -> int`, `trim() -> str`, `upper() -> str`, `lower() -> str`, `contains(part: str) -> bool`, `split(separator: str) -> list[str]`, `is_empty() -> bool`.\n"
      "  - `int`: `abs() -> int`, `to_str() -> str`. `float`: `abs() -> float`, `round() -> int`, `floor() -> int`, `ceil() -> int`, `to_str(decimals: int) -> str`; a negative `decimals` is a programming error.\n"
      "  - `partial_date`: `year() -> int`, `to_date() -> date?`. `partial_datetime`: `year() -> int`, `to_instant() -> instant?`. `date`, `instant`, `partial_date` and `partial_datetime`: `to_str() -> str`, the wire form of RFC 0014.\n"
      "  - `list[T]`, `nonempty[T]`, `map[K, V]` and `set[T]`: `length() -> int`. `list[T]`, `map[K, V]` and `set[T]`: `is_empty() -> bool`; `nonempty[T]` does not have it, because it is never empty. `list[str]` and `nonempty[str]`: `join(separator: str) -> str`.\n"
      "  - The operations that change a collection, with the table and the rules of \"Operations that change a collection\" of RFC 0017. All of them give `none` and are statements on the name of a variable. `list[T]` and `nonempty[T]`: `append(item: T)`, `replace(index: int, item: T)`, `remove_at(index: int)`. `set[T]`: `add(item: T)`, `remove(item: T)`. `map[K, V]`: `put(key: K, value: V)`, `remove(key: K)`. The table says when each one stops the program. There is no assignment to an item.\n"
      "  - `bool` and `Code[ValueSet]`: none.\n"
      "  The chapter says that these are functions and not operations with a dot: `today()`, `now()`, `min(first, second)`, `max(first, second)`, `print(value)` and the four `parse_` functions of RFC 0014. `today()` gives a `date`, `now()` an `instant`, and each `parse_` function takes a `str` and gives the `T?` of its type. The types that `min`, `max` and `print` accept are left to barvak-lang/barvak#48. A result of `round`, `floor`, `ceil` or `abs` that is not a valid `int` is a programming error, as an overflow is. The table fixes names and types only; what no RFC fixes, such as how `length` counts the characters of a text or how `round` and `to_str` treat a tie, and the names for formatting a text and for adding to and subtracting dates, is left to barvak-lang/barvak#48. The chapter gives, in one list, the names of the basic types (with `list`, `nonempty`, `map`, `set` and `Code`) and of these functions, as the names of v0.1 that a program cannot redefine (barvak-lang/spec#19, FR-5).",
      "FR-9: Where a type is expected, and where a name is read as a code. A type is expected in: the value of a `let`, a `const` or an assignment; an argument, also of an operation with a dot; a `return` value, and the expression of the short body of an anonymous function (its return type); a field; a default value; a case of a `match` expression; an item, key or value of a collection literal whose type is known; the index of a `map` (the type of its keys); the other side of `==` or `!=`; the left side of `in` (the type of the items or keys); and a list literal on the right side of `in` or in a `for` (a list of the type of the left side, or of the loop variable). Parentheses around a value do not change the type expected. On a side of `==` or `!=`, and on the left side of `in`, the expected type only says how a bare name of a code or a collection literal is read. RFC 0016 says which operands are valid, so `score == 1` with a `float`, and a `T?` compared with a `T`, stay valid. Where a `Code[ValueSet]` or a `Code[ValueSet]?` is expected, a bare name that is a code of that value set is read as that code, and the value set does not have to be imported for it. If any name of the list in FR-11 that is the same is also visible there, it is a compile error that suggests to rename it. In a `case`, a bare name is always a code (RFC 0016). A bare name of a code anywhere else is an error (human decision of 2026-12-24).",
      "FR-10: Collection literals and indexing. `[a, b]` is a `list` or a `nonempty`, `{key: value}` is a `map` and `{a, b}` is a `set`. The literal takes the type expected where it is written (FR-9), or the `T` when that type is a `T?`, and each item, key and value must be assignable to the types in it. `[]` is an empty `list` and an error for a `nonempty`; `{}` is an empty `map` or `set`, by the expected type. Where no type is expected, such as `[1, 2].length()`, a collection literal is an error that suggests a `let`. One comma is allowed after the last item. Two keys of a `map` literal, or two items of a `set` literal, that are written with the same literal, code or constant are a compile error. Here a `-` before a number is part of the literal, and literals are compared as they are written in the file. Any other two that are equal, such as `1` and a constant that is 1, or `\"a\"` and `\"\\u{61}\"`, count as equal only when the program runs. Two keys of a map literal that are equal only when the program runs are a programming error, because one value would be lost. Two such items of a set literal are the same item: the set has it once, with the text of the first. `items[index]` on a `list[T]` or `nonempty[T]` takes an `int` and gives a `T`; `table[key]` on a `map[K, V]` takes a `K` and gives a `V`. Both give a copy, and an index out of range, a negative one included, or a missing key is a programming error (RFC 0010, RFC 0017). No other type has an index: `label[0]` on a `str` is an error (human decision of 2026-12-24).",
      "FR-11: `let` and `const`. Both always have a type and a value. `let` is written only inside a block, and its name exists from the next statement to the end of that block. `const` is written only at the top level of a file. A name declared or imported at the top level is visible in the whole file, also above its line, so a constant can use one declared later. To declare a name that is already visible (a variable, parameter, loop variable, bound name, constant, function, error, value set or imported name) is an error, also in an inner block or an anonymous function; two blocks that are not one inside the other can use the same name. The names of codes and of fields do not count here. The value of a `const` is a constant value: a literal; a code; another constant; a collection literal whose items, keys and values are constant values; or `+`, `-`, `*`, `/`, `//`, `%` or the unary `-` on constant values that are `int` or `float`, as in `const LOWEST_CHANGE: int = -5`. These can be nested and can have parentheses, as in `[-5, 7 * 24]`. A call, a function value and `+` on texts are errors there, and so are constants that need each other and a value that would stop the program, such as `1 // 0` or a `map` literal with two equal keys (human decision of 2026-12-24)."]),
    ("S-FLOW", "Chapter 03: operators and control flow", "area:grammar",
     ["FR-1: Precedence and associativity. The chapter has this table, from the highest precedence to the lowest (human decision of 2026-12-24):\n\n  | Level | Operators | Associativity |\n  | --- | --- | --- |\n  | 1 | a call, a dot and an index | left |\n  | 2 | unary `-` | right |\n  | 3 | `*`, `/`, `//`, `%` | left |\n  | 4 | `+`, `-` | left |\n  | 5 | `==`, `!=`, `<`, `<=`, `>`, `>=`, `in`, `not in` | none |\n  | 6 | `not` | right |\n  | 7 | `and` | left |\n  | 8 | `or` | left |\n\n  Two operators of level 5 cannot be together without parentheses: `first_day <= visit_day <= last_day` is an error that suggests `and`, and `is_open == is_late == true` is an error too. A `not` that is an operand of levels 1 to 5 needs parentheses: `is_open == not is_late` is an error. Parentheses group, and change nothing else. The short body of an anonymous function takes the whole expression that follows its `:`. There is no other operator: `**`, unary `+`, `is` and a conditional expression do not exist. The examples show that `-7 // 2` is `-4`, and that `not visit_day == first_day` is `not (visit_day == first_day)`. A `-` before a number literal that is followed by a dot and an operation, such as `-5.abs()`, is an error that suggests `(-5).abs()` or `-(5.abs())`, because the two give different results. `-delay.abs()`, with a name, is valid and means `-(delay.abs())` (human decision of 2026-12-24).",
      "FR-2: One table with the operands and the result of each operator:\n  - unary `-`: an `int` or a `float`; the same type.\n  - `+`, `-`, `*`: two `int` give an `int`; a `float` with a `float` or an `int` gives a `float`. `+` also joins two `str`, and is the only operator that gives a text: `\"visits: \" + 3` is an error that suggests `to_str()`.\n  - `/`: `int` or `float`, also mixed; always a `float`. `//` and `%`: two `int`; an `int`. They round as \"Division and remainder\" of RFC 0016 says, with its table of signs.\n  - `==`, `!=`, `<`, `<=`, `>`, `>=`, `in`, `not in`: a `bool`. Chapter 02 says which types each one accepts, and when an `int` becomes a `float`; this chapter links to it. `\"lab\" in unit_label` is an error that suggests `contains`.\n  - `and`, `or`, `not`: only `bool`; a `bool`.\n\n  The programming errors are: an overflow of `int`, also with the unary `-` and in the smallest `int` with `//` or `%` by `-1`; a zero divisor in `/`, `//` and `%`, also `0.0`; and an `int` over 2^53 that must become a `float`. Any other `float` result is that of IEEE 754 (RFC 0010). The chapter says that RFC 0016 leaves open whether a result that is too large is a programming error, and decides nothing on it.",
      "FR-3: Evaluation. The operands of an operator, the arguments of a call, and the items, keys and values of a literal are evaluated once, from left to right, also in `in` and `not in`. `and` and `or` evaluate the right side only when the left one does not decide the result. The value of an assignment is evaluated before the variable changes (human decision of 2026-12-24).",
      "FR-4: Assignment. `name = value` gives a variable another value, assignable to its declared type. `name op= value`, with `+=`, `-=`, `*=`, `/=`, `//=` and `%=`, means `name = name op (value)`, with the types of the table of RFC 0016. So `delay_hours += 1` is valid on an `int?` that is known to be present, and `/=` on an `int` is an error that suggests `//=`. Both are statements and give no value: `visit_count = last_count = 3` and `if visit_count = 3:` are errors, and the second one suggests `==`. The left side is only the name of a `let` variable; chapter 02 has that rule and the error for an item, and this chapter links to it.",
      "FR-5: An expression can be a statement only when it is the call of a function: a declared one, also written `module.name(…)`, a built-in one or a function value. Its result, if it has one, is ignored. An operation that changes a collection is a statement too (chapter 02). Any other expression alone on a line is an error, such as `visit_count + 1` or a name. So is an operation with a dot that gives a value, such as `unit_label.trim()`: the error says that the result is lost and suggests to assign it (human decision of 2026-12-24).",
      "FR-6: `if`, with any number of `elif` and at most one `else`, which is the last; and `while`, whose condition is evaluated before each turn. A condition is a `bool`. No other type is one: `if units:` is an error that suggests `not units.is_empty()`, and `if reviewer:` on a `T?` suggests `is_none()`. `for` and `while` have no `else`. `pass` can be the block of these statements, of `for` and of a `case` in a `match` statement; chapter 01 has its rules, and this chapter links to them and has one example.",
      "FR-7: `for name: T in collection:` goes through a `list`, a `nonempty`, a `set` or the keys of a `map`, in the order that chapter 02 gives. Any other type is an error, such as a `str`, an `int` or a `T?` that may be absent. There is no form to count: a program counts with `while`, and the chapter has that example. `T` is exactly the type of the items or keys: `for delay: int? in delays:` is an error when `delays` is a `list[int]` (human decision of 2026-12-24). The collection is evaluated once, before the first turn, and an empty one gives no turn. When it is the name of a variable, with or without parentheses around it, a statement of the block, at any depth, that changes that variable or gives it another value is an error that suggests a copy with `let` before the loop, also when a `break` follows (RFC 0017). When it is another expression, the loop goes through a copy.",
      "FR-8: `break` ends the nearest loop around it, and `continue` starts its next turn. There are no labels. Without a loop around them they are an error, and a loop outside an anonymous function does not count inside it. Inside a `case`, an `if` or a `try` they act on the loop around that statement; for a `finally`, the chapter links to chapter 05. `return` ends the function, or the anonymous function, where it is written. In a function that returns `none`, it is written alone: `return none` is an error that suggests `return`. In any other, it always has a value; when the function returns a `T?`, `return` alone is an error that suggests `return none` (human decision of 2026-12-24). Where a `return` is needed belongs to chapter 04, and the chapter links to it.",
      "FR-9: The table of \"`while true` and the end of a block\" of RFC 0018, which says when the end of a statement is reached, for `return`, `raise`, `break`, `continue`, `while true`, `if`, `match`, `try` and the rest. `while true` counts only with `true` written literally, with or without parentheses. A statement after one whose end is never reached is valid and gives a warning, as RFC 0018 says.",
      "FR-10: `match`, in the two forms of RFC 0016 (statement and expression), with everything its section \"`match`\" sets: the three places of the expression form, its patterns, every case covered, and the wildcard rule. The value after `match` is evaluated once. These are errors: a type other than `Code[ValueSet]` and `T?`, which suggests `if`; `none` or a binding in a case with other patterns; the same code twice, also in one case; a `case _:` that is not the last, that is the only one, that is over codes, or after cases that already cover everything; and a `match` expression between parentheses or as an operand. A name declared `T?` that is known to be present is matched as a `T`: `case none` is an error there, and so is the `match` when `T` is not a `Code[ValueSet]` (human decision of 2026-12-24). A `match` expression has the type of the place where it is written, so after `let label: str? = match …` the name `label` is not known to be present."]),
    ("S-FUNC", "Chapter 04: functions", "area:types",
     ["FR-1: The declaration `fn name(parameter: T, other_parameter: T = value) -> R:`, with zero or more parameters, a return type that is always written (`-> none` when it gives nothing), an optional `raises` after it, and an indented block. One comma is allowed after the last parameter (human decision of 2026-12-24). `fn` is written only at the top level of a file; inside a block it is an error that suggests an anonymous function in a `let` (human decision of 2026-12-24). The chapter links to chapter 01 for a signature over several lines, the line of `raises`, and `pass` as the body; to chapter 02 for types, anonymous functions and names; and to chapter 05 for `raises`. From the rule on names of chapter 02 it shows, with examples: a function can be called above its declaration; two functions of one file with the same name are an error, also with other parameters; and so are two parameters with the same name, and a parameter with the name of a function. A function has no type parameters and no variable number of parameters. `extern fn` and `async fn` are not part of v0.1 (MVP.md), and the chapter does not define them.",
      "FR-2: A parameter has the value of its argument, as a value of its own, and cannot be changed, neither its content nor its value (RFC 0017). Chapter 02 has both rules: this chapter links to them and has one example, with a copy in a `let`.",
      "FR-3: Default values. A default value is a constant value, as chapter 02 defines it for a `const`, assignable to the type of the parameter: a literal, a code, a constant, a collection of them, or arithmetic on them. Anything else is an error, such as a call (`today()` included), another parameter or a function value. Each call that uses it gets its own copy. After a parameter with a default value, every other parameter has one too; if not, it is an error. A call can leave out only a parameter with a default value: a `T?` without one must be given, also when it is `none`. The chapter shows `reviewer: str? = none`, and `review_day: date? = none` for a default that depends on the day (human decision of 2026-12-24).",
      "FR-4: The call of a declared function. Arguments without a name come first and fill the parameters in order. Named arguments, `name=value`, follow in any order. Each argument is assignable to the type of its parameter. These are errors: an argument without a name after a named one; a name that is not a parameter; two values for one parameter, both named or one of each kind; too many arguments; and a parameter with no default value and no argument, which the error names. The name before `=` is only that of the parameter, so `review_days(priority=priority)` is valid. The arguments are evaluated once, in the order written, also when the names are in another order. One comma is allowed after the last argument of any call. A built-in function and an operation with a dot take no named arguments: `min(first=3, second=5)` and `label.contains(part=\"late\")` are errors. Nor does a function value (chapter 02). The examples declare `fn weekend_delay(delay_hours: int, extra_hours: int) -> int`, and have as invalid `weekend_delay(delay_hours=3, night_hours=48)`, with a name that is not a parameter, and `weekend_delay(delay_hours=3)`, without an argument that is needed. Named arguments that set the fields of an error belong to chapter 05 (human decision of 2026-12-24).",
      "FR-5: What can be called, and the result. Only a name is called: a declared `fn`, also as `module.name`, a built-in function, or a name that holds a function value. To call an item, a field, the result of a call or an anonymous function where it is written, such as `adjusts[0](3)`, is an error that suggests to give it a name with `let`. The call of a function that returns `none` gives no value: it is a statement, or the short body of an anonymous function that returns `none`. Anywhere else it is an error, such as `let label: str? = print(\"late\")` or an argument (human decision of 2026-12-24). A result that is ignored belongs to chapter 03, and the chapter links to it.",
      "FR-6: In a function that returns a value, the end of the body is never reached: each path ends in a `return` or a `raise`, or never ends. If a path reaches the end, it is a compile error, with `pass` or without it (RFC 0017; human decision of 2026-12-23). RFC 0018 says when the end of each statement is reached (\"`while true` and the end of a block\", item 2); chapter 03 has its table, and this chapter links to it. The examples show these cases. An `if` without `else` reaches its end. A `for` always does, also over a `nonempty`, and so does every `while` that is not `while true`. A `while true` with no `break` that leaves that loop never does, so it needs no `return` after it; this is only for `true` written literally, with or without parentheses around it (human decision of 2026-12-23). An `if` with `else`, or a `match`, where every branch ends in `return` or `raise` never does. When the function returns a `T?`, the error suggests `return none`, which is never added by itself. When it returns a `T`, the error says which path has no `return`, and suggests to add it or to change the type to `T?` if the value can be missing. The same rule holds for the indented block of an anonymous function that returns a value, with a valid and an invalid example; a `return` in it ends only the anonymous function (human decision of 2026-12-24). In the examples, the comment of this error is on the line of the `fn` whose end is reached, as in RFC 0017. A function that returns `none` ends at the end of its body or at a `return`; chapter 03 has the forms of `return`. The chapter has this valid example, and as invalid the same function without `return none`:\n  ```barvak\n  fn visit_label(is_late: bool) -> str?:\n      if is_late:\n          return \"late\"\n      return none\n  ```",
      "FR-7: A function can call itself, directly or through other functions, in any order of declaration. An anonymous function cannot call itself, because its name exists only from the next statement (chapter 02). v0.1 sets no limit to the depth of the calls and promises none. When the calls fill the memory for them, the program is stopped with a message that has no `.bvk` line, and `except` does not catch it (RFC 0018, \"Limits\"); the depth can change with the computer and the build profile. A function that always calls itself is valid and gives a warning (RFC 0018), with an example.",
      "FR-8: The entry point. `barvak run` runs the `fn main` declared in the file that it receives. Without one, `barvak run` gives an error; a `main` that the file imports does not count. A file with no `fn main` is valid for `barvak check` and `barvak test`. Every `fn main`, in any file, is `fn main() -> none`: with a parameter, another return type or a `raises`, it is an error, and `main` handles its errors with `try`. In everything else it is a function like the others. The invalid examples have these three headers, each in a block of its own: `fn main(unit_name: str) -> none:`, `fn main() -> int:` and `fn main() -> none raises ReportNotSent:` (human decision of 2026-12-24).",
      "FR-9: For the use of a top-level function from another module, the chapter links to chapter 06 (barvak-lang/spec#24), which has the rules, and adds none."]),
    ("S-ERR", "Chapter 05: errors and contracts", "area:types",
     ["FR-1: The declaration `error Name(field: T, other_field: U)`, only at the top level of a file. It has zero or more fields, and the parentheses are always written: `error ArchiveClosed()`. One comma is allowed after the last field. A field has a name and a type, and no default value. Two fields with the same name are an error. Chapter 01 says which names a field can have. A field has any type of chapter 02, also a `T?`, a collection or another error, with two exceptions: a function type or a type that contains one; and the error itself, directly or through other errors, also inside a `T?` or a collection (human decision of 2026-12-24).",
      "FR-2: `require condition` and `ensure condition` are statements, not part of the signature. They are checked where they are written, each time that the program gets there, in every build profile. Both check in the same way: `require` says what the code needs, and `ensure` what it promises. They are written in any block of a `fn`, of an anonymous function or of a `test`, any number of times. The chapter recommends (SHOULD) `require` at the start of a function and `ensure` just before a `return`. The condition is a `bool` expression, as in an `if`, and a call in it that can raise an error follows FR-6. It sees the names visible there. There is no name for the result nor for a previous value: the program gives them one with `let`. A function with several `return` needs an `ensure` before each one. `require condition, \"text\"` is an error. When the condition is false, it is a programming error: the program stops, and the message says `require` or `ensure`, the condition as written, the `.bvk` file and the line (RFC 0010). The condition is shown on one line: a line end inside its parentheses, with the comment and the spaces around it, is one space. The message MUST NOT show the value of a variable or of a field. Neither `except` nor `expect` catches it. In a test, it makes the test fail (chapter 07). For what is known to be present after a contract, the chapter links to chapter 02. A case that the program expects, such as wrong data that it receives, is an `error` and not a contract (RFC 0005; human decision of 2026-12-24).",
      "FR-3: Nothing leaves a `finally` (human decision of 2026-12-24). These are compile errors: a `raise` or a `return` that leaves the `finally`; a `break` or a `continue` in it whose loop is outside it; and a call in it that can raise an error that the `finally` does not handle with its own `try`. They are errors also where the `try` has no error on its way, so reading the program is enough to check them. A `break` or a `continue` whose loop is inside the `finally` is valid. So is a `return` in the body of an anonymous function written there, and, in a test, a call inside an `expect` written there, because neither leaves the `finally`. A contract is not one of these errors: it can be written there.",
      "FR-4: The value of an error. `Name(…)` gives a value whose type is that error, and is written wherever a value can be, not only after `raise`. Each field gets exactly one argument, assignable to its type; a `T?` too, also when it is `none`. Arguments without a name come first and fill the fields in order; named ones, `field=value`, follow in any order. These are errors: an argument without a name after a named one, a name that is not a field, two values for one field, a field with no value, and too many arguments. The arguments are evaluated once, in the order written, and one comma is allowed after the last one. `Name` without parentheses is not a value. `Name(…)` alone on a line is an error that suggests `raise`. `failure.cause` reads a field and gives a copy. A field cannot be changed, also in a `let` variable: the program builds another error. For how errors are compared and where they cannot be stored, the chapter links to chapter 02. RFC 0005 leaves open whether the compiler forbids personal data in an error: the chapter does not decide it, says that v0.1 does not check it, and says that an error SHOULD NOT have personal data (human decision of 2026-12-24).",
      "FR-5: `raise value` is a statement, and the type of the value is an `error`: `raise DelayTooLong(80)`, or a name that holds one, such as `raise failure` in an `except`. A `T?` that may be absent is an error, and so is any other type. `raise` alone is an error that suggests `except … as failure` and `raise failure`. `raise` is not part of an expression: `value or raise Name()` does not exist. The chapter has the example of a loop that keeps the last error in a `let` of type `DelayTooLong?` and raises it after the loop (human decision of 2026-12-24).",
      "FR-6: `raises Name, OtherName` in the signature of a `fn`; chapter 01 has its place. Each name is an `error`, also written `module.Name` (chapter 06), and any other name is an error. The order has no meaning. The same error twice is an error. A name that the body never raises is valid (human decision of 2026-12-24). What a statement can raise is read from the program, without the value of any condition: a `raise` can raise the type of its value, and a call can raise every error in the `raises` of its function. An error that can leave a function has to be in its `raises`; if not, it is a compile error on the line of the `raise` or of the call, which suggests a `try` or `raises` (RFC 0005, items 2 and 4). It has the invalid example of RFC 0005, a `return` with a call whose error is not handled. An anonymous function has no `raises`: its body handles every error, and a `try` around the anonymous function does not count (chapter 02). An error can escape from a test (chapter 07).",
      "FR-7: `try:`, then zero or more `except Name:` or `except Name as failure:`, then at most one `finally:`, each with an indented block. There is at least one `except` or a `finally`. Each `except` has exactly one error, also written `module.Name`: `except:` and `except UnitClosed, LateReport:` are errors. So are a `try` with an `else`, the same error twice in one `try`, and an `except` for an error that cannot leave the body. What can leave the body is read as in FR-6: an error that an inner `try` handles does not leave it, and in a test no error of the block of an `expect` does. An error that leaves an `except` or a `finally` of an inner `try` can leave the body; in a `finally` it is also an error by itself (FR-3). The chapter has an invalid example with an inner `try` and one with an `expect`. The order of the `except` has no meaning (human decision of 2026-12-24). Chapter 02 says that `failure` has the type of its error and cannot be changed, that a `let` of one block does not exist in the others, and which names are known to be present after a `try`; chapter 01 has `pass`. The chapter links to them, with one example in which `pass` discards an error.",
      "FR-8: What happens when an error is raised. The statement that raises it does not finish, and what was done before stays done: with `result = count_images(…)`, `result` keeps its value. The error goes to the nearest `try` that has it in its body and has an `except` for it. A `raise` or a call in an `except` or in a `finally` is not in the body of that `try`. After the `except`, the program goes on after the `try`. If no `try` has an `except` for it, the error leaves the function, and the call raises it in the caller. A `finally` runs once, each time that its `try` is left: at the end of the body or of an `except`, by an error, or by a `return`, a `break` or a `continue`; the inner one runs first. The value of a `return` is worked out before the `finally`, which cannot change it. After a programming error, `finally` does not run and no `except` catches it: the program stops there, in every build profile. The chapter has an example of it, with a comment `# stops the program` (human decision of 2026-12-24). For where the end of a `try` is reached, the chapter links to chapter 03."]),
    ("S-MOD", "Chapter 06: modules and imports", "area:grammar",
     ["FR-1: One `.bvk` file is one module. Its name is its path from the source root (FR-3), without the extension and with `.` between the parts: `scheduling/slots.bvk` is `scheduling.slots`. The top level of a file has only imports and declarations, so importing a module runs nothing.",
      "FR-2: The import forms are exactly these, each on one line:\n\n  ```barvak\n  import scheduling.slots\n  import scheduling.slots as clinic_slots\n  from scheduling.slots import next_slot\n  from scheduling.slots import next_slot as following_slot\n  from scheduling.slots import SlotTaken, next_slot\n  ```\n\n  In a list, each name can have its own `as`. Imports are written only at the top level, before every other declaration. These are errors: `*`, parentheses around the list, a comma at the end, a path that starts with `.`, and `from scheduling import slots` when `scheduling` is a directory; the last one suggests `import scheduling.slots` (human decision of 2026-12-24).",
      "FR-3: The source root is where every path starts. When a command receives a directory, the source root is the `src` directory inside it, if there is one, or else that directory. When a command receives a file, the root of the project is the nearest directory with a file `barvak.toml`, from the directory of the file upward, and the source root is the one that this directory would have if the command received it. If there is no `barvak.toml`, or the file is not inside that source root, the source root is the directory of the file. `barvak.toml` is the project manifest (RFC 0015). In v0.1 only its existence counts, not its content, so it can be empty. The search is only for a file: a command that receives `src/scheduling` has that directory as its source root, with a `barvak.toml` above it or without one. A command that receives a file checks that file and the modules it imports, directly or through other modules, and nothing else, with a `barvak.toml` or without it. A command that receives a directory checks every `.bvk` file under the source root. Those files are the program. A directory with no `.bvk` file under its source root is an error that names the source root. A path always starts at the source root, never at the file that has the import. So `src/scheduling/slots.bvk` can have `import labels`, for `src/labels.bvk`, when the command receives the project directory, and also when it receives only that file and the project directory has a `barvak.toml`; without one, that line is an error in the second case. A path with no `.bvk` file is an error, also when it is a directory. A symbolic link to a directory is never followed, so its files are not part of the program, and an import that needs them is an error. A symbolic link to a `.bvk` file counts as a file with the name of the link, so a file and a link to it are two modules, each with its own declarations. These two rules are for what is below the directory received or the root of the project, so a `src` that is a link does not count as the `src` directory. In the path that a command receives, the links to directories are resolved first, and the search of `barvak.toml` starts at the real directory. A file received that is itself a link keeps the name and the directory of the link (human decision of 2026-12-24).",
      "FR-4: The names of the files of the program are checked, and no others (FR-3). The name of each one, without the extension, and of each directory between the source root and it, is an identifier that a program can declare: chapter 01 has its form, the keywords and the protected names. Any other name is an error. For example, `src/visit-notes.bvk` gives one when a command receives the project directory, although no file can import it, and when a command receives that file; it gives none when a command receives `src/main.bvk`. A file of the program cannot have the same name as a directory in the same place that has files of the program, directly or in a directory inside it: `scheduling.bvk` with `scheduling/slots.bvk` is an error. Upper and lower case in a path must match the names of the directories and of the file, on every operating system (human decision of 2026-12-24).",
      "FR-5: `import scheduling.slots` makes only the name `slots` visible, not `scheduling`; with `as`, only the name after it. `slots.name` is valid wherever a declaration of that module could be written with its name alone: a call, a constant (also in the value of a `const`), an error in `raises`, `raise`, `except` and `expect`, and a value set in `Code[slots.Name]`. The name of a module is not a value or a type by itself. `from … import` makes the listed names visible, or the name after `as` in its place, and not the name of the module. `as` gives another name to the same declaration: `Code[VisitStatus]` and `Code[Status]` are the same type after `from visit_status import VisitStatus as Status` (human decision of 2026-12-24).",
      "FR-6: Every `fn`, `const`, `error` and `valueset` at the top level of a module can be used from other modules; v0.1 has no private declarations (RFC 0010). A `test` and a code cannot be imported. A name that a module only imports cannot be used from it: the error names the module that declares it. A name that the module does not have is an error. This chapter has these rules also for functions; chapter 04 links here (human decision of 2026-12-24).",
      "FR-7: An imported name is visible in the whole file and follows the rule of chapter 02 (barvak-lang/spec#20, FR-11): to declare or import a name that is already visible is an error, also inside a function. So after `import labels`, a parameter `labels` is an error, and so are two modules with the same last name without `as`. `import scheduling.slots` and `from scheduling.slots import next_slot` can be together (RFC 0010). An imported name that is not used is not an error. A declaration has to be visible only where its name is written: a file can call a function that returns a `Code[VisitStatus]`, and use the codes of that value set, without importing it (barvak-lang/spec#20, FR-9). Importing a protected name is an error, as chapter 01 says.",
      "FR-8: Circular imports are an error. A circle exists when a module imports itself, directly or through other modules, with any form of import, also when only a `test` uses the name. The error lists the modules of the circle in order, such as `scheduling.slots`, `labels`, `scheduling.slots`, and suggests moving what they share to another module.",
      "FR-9: In MVP.md, four rows of the table of `### Language` get one more link. Three of them link barvak-lang/barvak#136, in the form of the other links: `let` / `const` with explicit types, after barvak-lang/barvak#43; `T?`, `list[T]`, `nonempty[T]`, `map[K, V]`, `set[T]`, with their literals and indexing, after barvak-lang/barvak#42; and `valueset` declarations, after barvak-lang/barvak#114. The row of `import` between files links barvak-lang/barvak#137, after barvak-lang/barvak#39. Nothing else changes in MVP.md (human decision of 2026-12-24)."]),
    ("S-TEST", "Chapter 07: testing", "area:grammar",
     ["FR-1: `test \"description\":` with an indented block, only at the top level of a file. Any `.bvk` file can have tests, next to its other declarations; no file name is special. The description is one text literal of chapter 01. It is an error when it is empty or has only spaces, and when two tests of one file have the same one; two files can have the same. Two descriptions are the same when they give the same text, also when they are written differently, such as `\"a\"` and `\"\\u{61}\"` (human decision of 2026-12-24). A test has no parameters, no result and no `raises`. It cannot be called, and chapter 06 says that it cannot be imported. `pass` can be its block, and the test then passes (RFC 0017).",
      "FR-2: `expect Name:` with an indented block is the only form of `expect`. `Name` is a declared `error`, also written `module.Name` as chapter 06 allows; any other name is an error. A condition is checked with `ensure condition`, as in a function. These are errors: `expect condition`, which suggests `ensure`; `expect … raises Name`; more than one name; and `expect Name as failure:`, because `expect` does not look at the fields. `expect` is written anywhere in the block of a test, also inside another block or another `expect`, but not in a `fn` or an anonymous function (human decision of 2026-12-24). The chapter has this valid example:\n  ```barvak\n  error StudyWithoutImages(study_identifier: str)\n\n  fn count_images(study_identifier: str) -> int\n          raises StudyWithoutImages:\n      if study_identifier == \"study-without-images\":\n          raise StudyWithoutImages(study_identifier)\n      return 3\n\n  test \"a study with images reports three\":\n      let image_count: int = count_images(\"study-with-images\")\n      ensure image_count == 3\n\n  test \"a study without images raises StudyWithoutImages\":\n      expect StudyWithoutImages:\n          count_images(\"study-without-images\")\n  ```",
      "FR-3: The block of an `expect` stops at the first error that leaves it. If the error is `Name`, the test goes on after the block. If it is another one, or if the block reaches its end, the test fails there: the error does not reach a `try` or an `expect` around it. A block that cannot raise `Name` compiles, and the test fails when it runs, as RFC 0017 says for `pass`. A `break` or a `continue` whose loop is outside the block is an error. After an `expect`, the names assigned in its block are not known to be present, as after a `try` (RFC 0016, \"Where the value is present\", item 9). `expect` does not catch a programming error, such as a failed `require` or `ensure` or an index out of range: the test fails, so v0.1 cannot test that a `require` stops the program (RFC 0005, RFC 0010; human decision of 2026-12-24).",
      "FR-4: A test passes when it reaches its end, and only then. It fails at the first programming error, at the first `expect` that fails, or when an error escapes from it; the rest of its block does not run. An error can escape from a test without being handled or declared, which RFC 0005 does not allow in a function. `return` is an error in a test, except in the body of an anonymous function written there (human decision of 2026-12-24).",
      "FR-5: The block of a test follows the rules of names of chapter 02 (barvak-lang/spec#20, FR-11), as the body of a function does. It sees every name declared or imported at the top level of its file. Its variables exist only in it, so two tests can use the same names. The description is not a name.",
      "FR-6: `barvak test` runs every test of the program, once each. Chapter 06 says which files are the program, for a file and for a directory; this chapter links to it and does not repeat it. So the tests of an imported file run too. With no path, the command receives the current directory. The program does not need a `fn main`. An error of the compiler in any file of the program, also inside a test, stops every command before anything runs (RFC 0010). A program with no tests is not an error: the command says that it ran none, and its exit code is 0 (human decision of 2026-12-24).",
      "FR-7: The order of the tests is not defined, and they can run at the same time; a program MUST NOT depend on it. A test that fails does not stop the others. The exit code is 0 when every test passes, and another one when any fails. A failure shows which test failed, the `.bvk` file and the line where the program stopped, and what failed. That line can be outside the test, in a function that the test calls. What failed is the condition as written, the name of the error expected or the name of the error that escaped. It MUST NOT show the value of a variable or of a field. The description and the condition are shown as written, so they SHOULD NOT have personal data; tests use synthetic data. The rest of the format of the results belongs to barvak-lang/barvak#49 (human decision of 2026-12-24)."]),
]
task("A-ADVISORS", ".github", "v0.1.0-alpha", "E-AGENTSPEC",
     "Activate the advisory roles fhir and terminology", ["type:docs", "area:fhir", "area:terminology"],
     size="M", priority="High", blocked_by=["A-PROTOCHECK"],
     context="Decision of 2026-12-09: two domain roles advise; they draft RFCs and review PRs and never implement. They are activated for the RFC 'Health primitives in the core type system' (R-HEALTHPRIM), in draft and review mode only. Their domain is where invented codes and wrong versions do the most damage (AGENTS.md §6.2). Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#27 (https://github.com/barvak-lang/.github/issues/27#issuecomment-7789553157, B3 corrected the same day, and B4): the role file format is fixed in the registry, so this task is not blocked by barvak-lang/.github#27 and comes before the role batch (#27 and #34 to #38), so barvak-lang/rfcs#8, #18 and #26 do not wait for it; its own sync round, A-SYNCADV-SPEC, A-SYNCADV-RFCS and A-SYNCADV-ISTHMOS, copies its files and AGENTS.md to spec, rfcs and barvak after it is merged. `agents/roles/FORMAT.md` does not exist yet when this task runs. Human decisions of 2026-12-16 on the Ready review of this task (https://github.com/barvak-lang/.github/issues/31#issuecomment-7791441830): B1 option (b), the protocol check of advisory-role paths moves to its own task, A-ADVPATHS (barvak-lang/.github#91), with the former AC-1, and this task stays documentation; B2, M2 and M3 applied; B3 option (a), the known limit only in AGENTS.md §3.6, with a text that holds before and after A-ADVPATHS (human decision of 2026-12-16); B4, the reviewer's content for both role files, with FR-5 citing the decision record and the core package versions checked on https://packages.fhir.org on 2026-12-17. Human decisions of 2026-12-17 on the second Ready review (https://github.com/barvak-lang/.github/issues/31#issuecomment-7792633905): B1 option (a), the link line of every role file is an absolute link to the README of barvak-lang/.github, and the decision record is cited by its absolute URL; M1 to M4 applied; the review is not repeated, because these edits only apply what it asked for. Merge order: after the three A-SYNC2 tasks, which are merged.",
     fr=["FR-1: `agents/roles/fhir.md` and `agents/roles/terminology.md` plus the wrappers `.claude/agents/fhir.md` and `.claude/agents/terminology.md`. " + ROLE_FORMAT + " Content (human decisions of 2026-12-16): in both role files, Purpose, Owns and Never hold only the link line, except the terminology Never detail below; Must pass holds only `None.`. fhir: Reference material lists R5 by default, R4 supported and R6 experimental while in ballot, from the decision record, written as the absolute URL `https://github.com/barvak-lang/.github/blob/develop/docs/decisions/2026-12-11-fhir-version-support.md` and not as a relative link, and the core packages `hl7.fhir.r5.core` 5.0.0 and `hl7.fhir.r4.core` 4.0.1 (the only published versions on https://packages.fhir.org/hl7.fhir.r5.core and https://packages.fhir.org/hl7.fhir.r4.core, read on 2026-12-17); R4B is not listed and R6 gets no package; Stop triggers holds one bullet, `The RFC or pull request needs a FHIR version or package not listed in Reference material.`. terminology: Reference material holds only `None.`; Never adds, after the link line and a blank line, the bullet `- Asserts a code as verified while barvak-lang/rfcs#26 is not accepted: every code is marked unverified, and the open source or edition is recorded in the RFC's Unresolved questions.`; Stop triggers holds only `None.`. The wrappers' `description:` lines are `Writes RFC drafts and reviews on FHIR only, for the health primitives RFC.` and `Writes RFC drafts and reviews on terminology only, for the health primitives RFC.`.",
         "FR-2: Both own only RFC drafts (`text/**` of barvak-lang/rfcs, status Proposed), the row of their own RFC in the index of `README.md` of barvak-lang/rfcs, and PR review comments (human decision of 2026-12-16 on the Ready review of barvak-lang/rfcs#8, https://github.com/barvak-lang/rfcs/issues/8#issuecomment-7787553291: RFC 0000 makes the index row part of every RFC pull request).",
         "FR-3: In `agents/roles/README.md`, the `Status:` of fhir and terminology changes from planned to active (the `Agent role` field follows the README through barvak-lang/.github#78; human decisions of 2026-12-16).",
         "FR-4: terminology validates every code against a terminology source and never asserts a code from memory. While the choice of sources and editions (SNOMED CT edition, ICD-10 WHO or a national modification, ICD-11, LOINC version) is open, it marks every code as unverified and records the question in the RFC's Unresolved questions.",
         "FR-5: fhir reviews against the FHIR versions and packages of its Reference material (FR-1), taken from `docs/decisions/2026-12-11-fhir-version-support.md` until barvak-lang/rfcs#18 is accepted.",
         "FR-6: This pull request changes only barvak-lang/.github; A-SYNCADV-SPEC, A-SYNCADV-RFCS and A-SYNCADV-ISTHMOS copy the four files of FR-1 and AGENTS.md to spec, rfcs and barvak after it is merged.",
         "FR-7: Known limit, written only in AGENTS.md: in §3.6, as a continuation line of the bullet that asks to declare the model and the role in the Agent section, indented five spaces like that bullet, on one line, right after the line `attribution lines, such as \"Generated with …\".`, the text `Known limit: the declared role is not verified. Every agent shares one GitHub account, so a wrong role is caught only in human review.`"],
     nfr=["NFR-1: " + ROLE_LIMIT],
     ac=["AC-1: The diff of `agents/roles/README.md` against `develop` changes only the `Status:` lines of fhir and terminology (FR-3).",
         "AC-2: Both subagents appear in Claude Code `/agents`.",
         "AC-3: The four files of FR-1 follow the format of FR-1, NFR-1 holds, and markdownlint passes on the two role files and `agents/roles/README.md`.",
         "AC-4: The known limit of FR-7 is written in AGENTS.md §3.6 with its exact text and in the place FR-7 gives, and in no role file."],
     scope_out=["openehr (a planned advisory role, barvak-lang/.github#22)", "Implementation roles for FHIR", "Choosing terminology sources and editions", "Copying the files to spec, rfcs and barvak (A-SYNCADV-SPEC, A-SYNCADV-RFCS and A-SYNCADV-ISTHMOS)", "The protocol check of the paths an advisory role may touch (A-ADVPATHS, barvak-lang/.github#91)"],
     interfaces=["agents/roles/fhir.md", "agents/roles/terminology.md", ".claude/agents/fhir.md", ".claude/agents/terminology.md", "AGENTS.md (§3.6, the known limit of FR-7)", "agents/roles/README.md (status of fhir and terminology)"],
     verify="""for r in fhir terminology; do sed -n "/^## $r$/,/^## /p" agents/roles/README.md | grep -qx -- '- Status: active' || echo "NOT ACTIVE $r"; done   # FR-3: prints nothing
""" + _role_check("fhir") + "\n" + _role_check("terminology") + "\n" + r'''git fetch origin && git diff -U0 origin/develop...HEAD -- agents/roles/README.md | grep -E '^[-+]' | grep -vE '^(\+\+\+|---) '   # AC-1: prints only the two "- Status: planned" / "- Status: active" pairs
sed -n '/^## 3\. /,/^## 4\. /p' AGENTS.md | grep -A1 -xF '     attribution lines, such as "Generated with …".' | sed -n 2p | grep -qxF '     Known limit: the declared role is not verified. Every agent shares one GitHub account, so a wrong role is caught only in human review.' || echo "LIMIT NOT IN 3.6"   # AC-4: prints nothing
for f in agents/roles/fhir.md agents/roles/terminology.md; do grep -qF 'Known limit' "$f" && echo "LIMIT IN $f"; done   # AC-4: prints nothing
for s in Purpose Owns 'Must pass'; do for r in fhir terminology; do v=$(sed -n "/^## $s\$/,/^## /p" agents/roles/$r.md | grep -vE '^(## |$)'); case "$s" in 'Must pass') [ "$v" = "None." ] || echo "NOT NONE $s $r";; *) [ "$v" = "See [the role registry](https://github.com/barvak-lang/.github/blob/develop/agents/roles/README.md#$r)." ] || echo "NOT ONLY LINK $s $r";; esac; done; done   # FR-1: prints nothing
for s in 'Reference material' 'Stop triggers'; do [ "$(sed -n "/^## $s\$/,/^## /p" agents/roles/terminology.md | grep -vE '^(## |$)')" = "None." ] || echo "NOT NONE $s terminology"; done   # FR-1: prints nothing
tr '\n' ' ' < agents/roles/fhir.md | tr -s ' ' | grep -qF -- '- The RFC or pull request needs a FHIR version or package not listed in Reference material.' || echo "NO TRIGGER fhir"   # FR-1: prints nothing
for x in hl7.fhir.r5.core 5.0.0 hl7.fhir.r4.core 4.0.1; do grep -qF "$x" agents/roles/fhir.md || echo "NO $x"; done   # FR-1: prints nothing
v=$(sed -n '/^## Reference material$/,/^## /p' agents/roles/fhir.md | tr '\n' ' ' | tr -s ' '); for x in https://github.com/barvak-lang/.github/blob/develop/docs/decisions/2026-12-11-fhir-version-support.md R5 R4 R6; do printf '%s' "$v" | grep -qF -- "$x" || echo "NO $x fhir"; done; printf '%s' "$v" | grep -qiE 'R4B|r6\.core' && echo "EXTRA VERSION fhir"   # FR-1: prints nothing
tr '\n' ' ' < agents/roles/terminology.md | tr -s ' ' | grep -qF -- "- Asserts a code as verified while barvak-lang/rfcs#26 is not accepted: every code is marked unverified, and the open source or edition is recorded in the RFC's Unresolved questions." || echo "NO NEVER DETAIL terminology"   # FR-1: prints nothing
ls -d agents/roles/fhir.md agents/roles/terminology.md >/dev/null && npx markdownlint-cli2@0.24.2 agents/roles/fhir.md agents/roles/terminology.md agents/roles/README.md; echo "exit=$?"   # AC-3: "Summary: 0 issues", exit=0
# AC-2: the person who reviews the pull request opens /agents in Claude Code in a checkout of the branch and sees fhir and terminology.''')

task("A-ADVPATHS", ".github", "v0.1.0-alpha", "E-AGENTSPEC",
     "Protocol check: fail pull requests of an advisory role that touch paths outside its scope", ["type:chore", "area:ci", "area:governance"],
     size="S", priority="High",
     context="Human decisions of 2026-12-16 on the Ready review of barvak-lang/.github#31 (B1 option (b), https://github.com/barvak-lang/.github/issues/31#issuecomment-7791441830): the check of the paths an advisory role may touch, which A-PROTOCHECK left to A-ADVISORS, is its own task, and the former AC-1 of #31 moves here; a pull request of an advisory role fails in spec, barvak and barvak-lang/.github too. An advisory role owns only RFC drafts (`text/**` of barvak-lang/rfcs) and the row of its RFC in the index of `README.md` of barvak-lang/rfcs (barvak-lang/.github#31 FR-2). The declared role itself is not verified (the known limit in AGENTS.md §3.6, barvak-lang/.github#31 FR-7); this check uses it. Nothing waits for this task: until it is merged, human review catches a wrong path.",
     fr=["FR-1: A new script `tests/protocol-check/advisory_paths.py` reads the role from the `- Role:` line of the `## Agent` section of the pull request body, and the advisory roles from the `Kind: advisory` bullets of `.protocol/agents/roles/README.md`.",
         "FR-2: It reads the files the pull request changes from the checkout of the calling repository (`--caller`, default `.caller`), as `protected_paths.py` does; in barvak-lang/.github, where that checkout does not exist, from a checkout of the pull request's merge commit with its base parent.",
         "FR-3: For an advisory role, the pull request passes in barvak-lang/rfcs only if every changed file is under `text/` or is the root `README.md`; in spec, barvak and barvak-lang/.github it fails if it changes any file. A pull request whose role is not advisory, `none`, or missing passes.",
         "FR-4: Exit codes: 0 when the pull request passes, 1 when it fails (the message lists the offending files and the role), 2 on invalid input (usage on stderr).",
         "FR-5: A step `Advisory role paths` in `.github/workflows/protocol-check.yml` runs the script on every pull request, in the calling repositories and in barvak-lang/.github."],
     nfr=["NFR-1: Only the Python standard library; the tests use `unittest` and build their sample trees and bodies at run time, as the existing protocol-check tests do; no test calls GitHub."],
     ac=["AC-1: All protocol-check tests pass, the new ones included.",
         "AC-2: `tests/protocol-check/test_advisory_paths.py` has one test per case, named `test_case<n>_...`: (1) advisory role in rfcs changing only `text/**` and `README.md`, exit 0; (2) advisory role in rfcs changing another path, exit 1 with that path; (3) advisory role in spec, barvak or barvak-lang/.github changing any file, exit 1; (4) a role that is not advisory, exit 0; (5) no `- Role:` line or `none`, exit 0; (6) invalid input, exit 2.",
         "AC-3: The workflow has the step of FR-5.",
         "AC-4: A change to `README.md` of barvak-lang/rfcs by an advisory role is only the row of its RFC; checked by the person who reviews each such pull request, because the check allows the whole file.",
         "AC-5: After the merge, the person who merges opens a throwaway draft pull request in barvak-lang/rfcs declaring `Role: fhir` that touches a path outside `text/**`, sees the step fail, closes it and deletes its branch."],
     scope_out=["Verifying which role or model wrote a pull request (the known limit of AGENTS.md §3.6)", "The role files of fhir and terminology (barvak-lang/.github#31)", "Checking which README row an advisory role changed (AC-4, human review)"],
     interfaces=["tests/protocol-check/advisory_paths.py (new)", "tests/protocol-check/test_advisory_paths.py (new)", ".github/workflows/protocol-check.yml (the step of FR-5)"],
     verify=r'''python3 -m unittest discover -s tests/protocol-check -p 'test_*.py' 2>&1 | tail -1   # AC-1: prints OK
python3 -m unittest discover -s tests/protocol-check -p 'test_advisory_paths.py' -v 2>&1 | grep -cE '^test_case[1-6]_'   # AC-2: prints 6
grep -c 'name: Advisory role paths' .github/workflows/protocol-check.yml   # AC-3: prints 1
python3 tests/protocol-check/advisory_paths.py --bogus 2>&1 >/dev/null | grep -ci usage; python3 tests/protocol-check/advisory_paths.py --bogus >/dev/null 2>&1; echo "exit=$?"   # FR-4: prints 1 or more, then exit=2
# AC-4: the person who reviews each pull request of an advisory role in barvak-lang/rfcs checks that a README change is only the row of its RFC.
# AC-5: after the merge, the person who merges opens a throwaway draft pull request in barvak-lang/rfcs declaring Role: fhir that touches a path outside text/**, sees the step fail, closes it and deletes its branch.''')

task("R-HEALTHPRIM", "rfcs", "v0.1.0-alpha", "E-SPEC01",
     "RFC: Health primitives in the core type system", ["type:rfc", "area:types", "area:fhir", "area:terminology"],
     size="M", priority="High", blocked_by=["R-PROCESS", "R-RUSTV01", "A-ADVISORS", "R-VIEWAPI", "R-REFDOC", "F-DOCVERIFY"],
     context="Some health concepts may belong in the core type system instead of the v0.3 namespaces; if so, chapter 02 (S-TYPES) must define them in v0.1. Today chapter 10 (S-NS, v0.3) holds Quantity[dimension] with UCUM and Code[ValueSet]. Drafted by the advisory role fhir, which may also change the row of this RFC in the index (barvak-lang/.github#31); reviewed by terminology and by a cross-model review; accepted only by a human. Citing FHIR R5 for datatypes and cardinality does not pre-empt the FHIR version decision of barvak-lang/rfcs#18. Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/rfcs/issues/8#issuecomment-7787553291): B1 option (a), the advisory write scope of barvak-lang/.github#31 includes the index row; B2 option (b), the choice of terminology sources and editions goes to barvak-lang/rfcs#26; B3 and B4 as proposed; NFR-2 option (b); the structure check in the Verification; and, from the Ready review of barvak-lang/rfcs#12, the link to its FR-8 list moves here (AC-4). The minor findings of its second Ready review (https://github.com/barvak-lang/rfcs/issues/8#issuecomment-7788181533) were applied on 2026-12-16 by human decision (option (a) on codes and units; the fence-aware structure check); the review is not repeated. Non-normative input: `reference/design-vision.md` (the original design document, barvak-lang/rfcs); follow its table of superseded sections. Requirements come only from this issue (AGENTS.md §1). Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision); its Verification comes from the default of barvak-lang/.github#70, in Dependencies. RFC 0010 (barvak-lang/rfcs#9) was accepted on 2026-12-16; FR-2 names its Rust types for `T?`, `list[T]` and `nonempty[T]` since 2026-12-17 (human decision).",
     fr=["FR-1: For each candidate decide core (chapter 02, v0.1) or namespace (chapter 10, v0.3), with explicit criteria: quantities with UCUM units, including whether unit dimensions are checked at compile time; coded values; dates with partial precision (year, year-month, date, date-time); the relation between T? and FHIR cardinality (0..1, 1..1, 0..*, 1..*) and with list[T] / nonempty[T].",
         "FR-2: Fully typed Barvak examples for every primitive placed in the core, and their Rust mapping consistent with RFC 0010 (barvak-lang/rfcs#9), which maps `T?` to `Option<T>`, `list[T]` to `Vec<T>` and `nonempty[T]` to `barvak_runtime::NonEmpty<T>`.",
         "FR-3: Alternatives, and the consequences of leaving each candidate out of the core.",
         "FR-4: Unresolved questions record the choice of terminology sources and editions as an open question for a future RFC, and link barvak-lang/rfcs#26 (RFC: Terminology sources and editions).",
         "FR-5: Every primitive placed in the core meets the needs the view and api architecture RFC lists: it generates one Rust type and one TypeScript type, and its validation is defined once and runs on both sides."],
     nfr=["NFR-1: No invented codes or units: while barvak-lang/rfcs#26 (terminology sources and editions) is open, every SNOMED CT, LOINC or ICD code and every UCUM unit in examples is marked unverified, as barvak-lang/.github#31 FR-4 asks of the terminology role.",
          "NFR-2: FHIR datatypes and cardinality cite the FHIR R5 specification."],
     ac=["AC-1: The RFC follows `template.md` and is merged with its final `Status:` line after the person who reviews records the decision as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: The PR shows a terminology review and a cross-model review, each as a comment on the pull request; the cross-model review is by a model from a different provider than the drafter and starts with `Cross-model review:` (barvak-lang/.github#28).",
         "AC-3: The Design section lists the changes the RFC requires in S-TYPES (barvak-lang/spec#20) and, if affected, S-NS (barvak-lang/spec#30); a human applies them to those issues after the RFC is accepted.",
         "AC-4: The RFC links to the FR-8 list of the view and api architecture RFC (barvak-lang/rfcs#12)."],
     scope_out=["Namespace APIs", "Choosing terminology sources and editions"],
     interfaces=["text/NNNN-health-primitives.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-health-primitives.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-health-primitives.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-health-primitives.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: the terminology review and the cross-model review on the pull request (AC-2), the decision comment, the final Status: line and the matching README row before merge (AC-1), the content of AC-3 and AC-4, the rendered Markdown on GitHub and every link.""")

S_LEX_VERIFY = "ls -d chapters/01-lexical-structure.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/01-lexical-structure.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/01-lexical-structure.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and examples and invalid over 0\nfor word in let const fn if elif else for while match case return break continue and or not in true false none import from as error raises try except finally raise require ensure test expect valueset class interface method constructor this extends implements public private protected abstract override static readonly async await conforms profile extension slice invariant bind api roles requires authorization audit view component extern query archetype dataset model consent is pass type super workflow rule mapping on codesystem conceptmap isa via within before after during sign measure questionnaire pathway emergency mcp transaction with function fhir snomed loinc icd10 icd11 ucum atc whodrug meddra openehr openhie ihe smart db dicom hl7v2 gs1 // += -= '*=' /= //= %= ++ -- .bvk text/x-barvak; do grep -qF -- \"\\`$word\\`\" \"$chapter\" || echo \"missing: $word\"; done; echo \"words checked\"   # FR-2, FR-5, FR-6, FR-7: prints only \"words checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its two examples (AC-1), AC-2, AC-4, the rendered Markdown on GitHub and every link."
S_TYPES_VERIFY = "ls -d chapters/02-types.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/02-types.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/02-types.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and examples and invalid over 0\nfor word in bool int float str date instant partial_date partial_datetime list nonempty map set Code 'T?' 'list[T]' 'nonempty[T]' 'map[K, V]' 'set[T]' 'Code[ValueSet]' 'fn(T) -> R' valueset absolute-URI 0..1 1..1 '0..*' '1..*' 'is_none()' 'length()' 'trim()' 'upper()' 'lower()' 'contains(part: str)' 'split(separator: str)' 'is_empty()' 'abs()' 'to_str()' 'round()' 'floor()' 'ceil()' 'to_str(decimals: int)' 'year()' 'to_date()' 'to_instant()' 'join(separator: str)' 'append(item: T)' 'replace(index: int, item: T)' 'remove_at(index: int)' 'add(item: T)' 'remove(item: T)' 'put(key: K, value: V)' 'remove(key: K)' today now min max print parse_date parse_instant parse_partial_date parse_partial_datetime; do grep -qF -- \"\\`$word\\`\" \"$chapter\" || echo \"missing: $word\"; done; echo \"words checked\"   # FR-2, FR-3, FR-5, FR-8: each one is in the chapter between backquotes, with the result in its own column; prints only \"words checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the results in the table of FR-8, the rendered Markdown on GitHub and every link."
S_MOD_CONTEXT = "Normative chapter for the v0.1 subset defined in MVP.md, consistent with accepted RFCs 0001–0005. The import forms and their meaning come from \"Modules and imports\" of RFC 0010 (barvak-lang/rfcs#9, https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md) and its example \"modules, imports, extern and the entry point\"; `extern` is not part of v0.1 (MVP.md). The file extension is `.bvk` (RFC 0015). It is also consistent with RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md) and RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), which govern over the earlier RFCs where they differ. Its Ready review found points that no RFC decides; a human decided them in FR-2 to FR-6 (human decision of 2026-12-24)."
S_MOD_AC = ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example; the invalid line has a comment that starts with `# error`. Each `barvak` block is one file, and its first line is a comment with only the path of that file, such as `# src/scheduling/slots.bvk`. Where the error is in the name of a file, that comment is the invalid line, and the text before the block says so.",
            "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`.",
            "AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own.",
            "AC-4: The four rows of FR-9 have the new link, and nothing else changes in MVP.md."]
S_MOD_VERIFY = "ls -d chapters/06-modules.md README.md MVP.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/06-modules.md README.md MVP.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/06-modules.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and examples and invalid over 0\nawk '/^```barvak$/{getline; if($0 !~ /^# ([a-z0-9_]+\\/)*[a-z0-9_]+\\.bvk$/) print \"no file name: line \" NR}' \"$chapter\"; for line in 'import scheduling.slots' 'import scheduling.slots as clinic_slots' 'from scheduling.slots import next_slot' 'from scheduling.slots import next_slot as following_slot' 'from scheduling.slots import SlotTaken, next_slot'; do grep -qxF -- \"$line\" \"$chapter\" || echo \"missing: $line\"; done; echo \"forms checked\"   # AC-1, FR-2: the first line of each example is a file path, and each form is a line of an example; a \"no file name:\" line is valid only for an invalid file name of FR-4, and there is no \"missing:\" line\nfor pair in 'let` / `const` with:43:136' 'with their literals and indexing:42:136' 'declarations of enumerated value sets:114:136' 'import` between files:39:137'; do new=${pair##*:}; pair=${pair%:*}; n=${pair##*:}; grep -F \"${pair%:*}\" MVP.md | grep -qF \"barvak/issues/$n), [barvak#$new](https://github.com/barvak-lang/barvak/issues/$new)\" || echo \"missing link after barvak#$n\"; done; git diff --numstat origin/develop -- MVP.md   # AC-4: no \"missing\" line, and 4 lines added and 4 removed in MVP.md\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the rendered Markdown on GitHub and every link."
S_TEST_CONTEXT = "Normative chapter for the v0.1 subset defined in MVP.md, consistent with the accepted RFCs. The forms `test \"description\":` and `expect Name:`, `ensure` in a test and what makes a test fail come from \"Tests\" of RFC 0010 (barvak-lang/rfcs#9, https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md) and its example \"tests\". Declared errors come from RFC 0005, and the file extension `.bvk` from RFC 0015. It is also consistent with RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md) and RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), which govern over the earlier RFCs where they differ. Its Ready review found points that no RFC decides; a human decided them in FR-1 to FR-7 (human decision of 2026-12-24)."
S_TEST_AC = ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example; the invalid line has a comment that starts with `# error`. A rule that makes a test fail when it runs has an example with a comment that starts with `# fails the test`. FR-6 has an example with two files, each in its own block, whose first line is a comment with the path of the file.",
             "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`.",
             "AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own."]
S_TEST_VERIFY = "ls -d chapters/07-testing.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/07-testing.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/07-testing.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\") fails=$(grep -c '# fails the test' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and examples, invalid and fails over 0\nfor line in 'test \"a study with images reports three\":' '    ensure image_count == 3' 'test \"a study without images raises StudyWithoutImages\":' '    expect StudyWithoutImages:' '        count_images(\"study-without-images\")'; do awk -v want=\"$line\" '/^```barvak$/{code=1;next} /^```/{code=0} code&&$0==want{found=1} END{exit !found}' \"$chapter\" || echo \"missing: $line\"; done; for form in '^ +expect .*(==|raises).*# error' '^ +expect [A-Za-z_.]+ as .*# error' '^ +return.*# error' '^ *test \"\".*# error' '^ +expect [a-z_]+\\.[A-Za-z_]+:$'; do grep -qE -- \"$form\" \"$chapter\" || echo \"missing form: $form\"; done; echo \"forms checked\"   # FR-1 to FR-3: prints only \"forms checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the rendered Markdown on GitHub and every link."
S_FLOW_CONTEXT = "Normative chapter for the v0.1 subset defined in MVP.md, consistent with the accepted RFCs. The operators, the control flow and their Rust form come from RFC 0010 (barvak-lang/rfcs#9, https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md). These RFCs govern over the earlier ones where they differ: RFC 0016 (barvak-lang/rfcs#48, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md), on numbers, compound assignment, absent values and `match`; RFC 0017 (barvak-lang/rfcs#50, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), on changes to collections and `pass`; and RFC 0018 (barvak-lang/rfcs#11, https://github.com/barvak-lang/rfcs/blob/develop/text/0018-diagnostics-generated-rust.md), on where the end of a block is reached. Chapters 01 and 02 are merged: this chapter links to them and does not repeat their rules. Its Ready review found points that no RFC decides; a human decided them in FR-1, FR-3, FR-5, FR-7, FR-8 and FR-10 (human decision of 2026-12-24)."
S_FLOW_AC = ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example, among them the forms that the Verification looks for. The examples use the comments of chapter 02: `# error`, `# warning` and `# stops the program`, on the line that they speak of. A rule that stops the program has an example with that comment, and so does the warning of FR-9.",
            "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`.",
            "AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own; it is accepted only when the task 'Lightweight syntax test' (spec, v0.1.0-alpha) incorporates its findings (decision of 2026-12-11)."]
S_FLOW_VERIFY = "ls -d chapters/03-operators-and-control-flow.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/03-operators-and-control-flow.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/03-operators-and-control-flow.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\") stops=$(grep -c '# stops the program' \"$chapter\") warnings=$(grep -c '# warning' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and the four counts over 0\nfor row in '| 2 | unary `-` | right |' '| 3 | `*`, `/`, `//`, `%` | left |' '| 4 | `+`, `-` | left |' '| 5 | `==`, `!=`, `<`, `<=`, `>`, `>=`, `in`, `not in` | none |' '| 6 | `not` | right |' '| 7 | `and` | left |' '| 8 | `or` | left |'; do grep -qxF -- \"$row\" \"$chapter\" || echo \"missing: $row\"; done; for form in ' <=? [a-z0-9_]+ <=? .*# error' '-[0-9][0-9.]*\\.[a-z_]+\\(.*# error' '-[a-z_]+\\.abs\\(\\)' ' == not .*# error' '\" in [a-z_]+.*# error' '^ +[a-z_]+ /= .*# error' '^ +[a-z_]+ = [a-z_]+ = .*# error' '^ +if [a-z_]+ = .*# error' '^ +[a-z_]+ \\+ [a-z0-9_]+ +# error' '^ +[a-z_]+\\.trim\\(\\) +# error' '^ +if [a-z_]+: +# error' '^ +for [a-z_]+: int\\? in .*# error' '^ +[a-z_]+\\.append\\(.*# error' '^ +(break|continue) +# error' '^ +return none +# error' '^ +return +# error' '^ +case none:.*# error' '^ +case _:.*# error'; do awk '/^```barvak$/{code=1;next} /^```/{code=0} code' \"$chapter\" | grep -qE -- \"$form\" || echo \"missing form: $form\"; done; echo \"forms checked\"   # FR-1, FR-2, FR-4 to FR-8, FR-10: prints only \"forms checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the tables of FR-2 and FR-9, the rendered Markdown on GitHub and every link."
S_FUNC_CONTEXT = "Normative chapter for the v0.1 subset defined in MVP.md, consistent with the accepted RFCs. Functions, calls and the entry point come from RFC 0010 (barvak-lang/rfcs#9, https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md), and explicit types and `raises` from RFC 0002 and RFC 0005. These RFCs govern over the earlier ones where they differ: RFC 0016 (barvak-lang/rfcs#48, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md), on `fn`; RFC 0017 (barvak-lang/rfcs#50, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), on parameters that cannot be changed and `pass`; and RFC 0018 (barvak-lang/rfcs#11, https://github.com/barvak-lang/rfcs/blob/develop/text/0018-diagnostics-generated-rust.md), on where the end of a block is reached and on endless recursion. Chapters 01 and 02 are merged: this chapter links to them and does not repeat their rules. For chapters 03, 05 and 06 it links to the file, not to a section, because they may not be written yet. Its Ready review found points that no RFC decides; a human decided them in FR-1, FR-3 to FR-5 and FR-8 (human decision of 2026-12-24)."
S_FUNC_AC = ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example, among them the forms that the Verification looks for. The examples use the comments of chapter 02, `# error` and `# warning`, on the line that they speak of, and each block is a file of its own. A rule that this chapter only links to needs an example only where an FR asks for one.",
            "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`.",
            "AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own; it is accepted only when the task 'Lightweight syntax test' (spec, v0.1.0-alpha) incorporates its findings (decision of 2026-12-11)."]
S_FUNC_VERIFY = "ls -d chapters/04-functions.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/04-functions.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/04-functions.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\") warnings=$(grep -c '# warning' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and the three counts over 0\nfor form in '^fn visit_label\\(is_late: bool\\) -> str\\?:$' '^    return none$' '^fn visit_label\\(is_late: bool\\) -> str\\?: +# error' '^ +let .* = fn\\(.*\\) -> [a-z]+\\??: +# error' '^ +while \\(?true\\)?:$' '^fn main\\(\\) -> none:$' '^fn main\\([a-z_]+: .*# error' '^fn main\\(\\) -> int: +# error' '^fn main\\(\\) -> none raises .*# error' '^ +fn [a-z_]+\\(.*# error' '^fn .*: [a-z_]+\\?? = [a-z_]+\\(.*# error' '^fn .* = [^,]+, [a-z_]+: [a-z]+\\??\\) .*# error' '[(,] ?[a-z_]+=[^,]+, [a-z0-9_\"]+\\).*# error' '([a-z_]+)=[^,]+, \\1=.*# error' 'weekend_delay\\(delay_hours=3, night_hours=48\\).*# error' 'weekend_delay\\(delay_hours=3\\).*# error' '\\.contains\\(part=.*# error' '\\]\\(.*# error' ' let [a-z_]+: str\\? = [a-z_]+\\(.*# error' '^ .*[a-z_]+\\(.*# warning'; do awk '/^```barvak$/{code=1;next} /^```/{code=0} code' \"$chapter\" | grep -qE -- \"$form\" || echo \"missing form: $form\"; done; echo \"forms checked\"   # FR-1, FR-3 to FR-8: prints only \"forms checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the rendered Markdown on GitHub and every link."
S_ERR_CONTEXT = "Normative chapter for the v0.1 subset defined in MVP.md, consistent with the accepted RFCs. Declared errors, `raises` and `try` come from RFC 0005, and contracts and what a programming error does from RFC 0010 (barvak-lang/rfcs#9, https://github.com/barvak-lang/rfcs/blob/develop/text/0010-rust-target-v0-1.md). These RFCs govern over the earlier ones where they differ: RFC 0016 (barvak-lang/rfcs#48, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md), on where a value is present; RFC 0017 (barvak-lang/rfcs#50, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), on the names that cannot be changed and `pass`; and RFC 0018 (barvak-lang/rfcs#11, https://github.com/barvak-lang/rfcs/blob/develop/text/0018-diagnostics-generated-rust.md), on the end of a block and the messages. Chapters 01 and 02 are merged: this chapter links to them and does not repeat their rules. For chapters 03, 04, 06 and 07 it links to the file, not to a section, because they may not be written yet. Its Ready review found points that no RFC decides; a human decided them in FR-1, FR-2 and FR-4 to FR-8 (human decision of 2026-12-24)."
S_ERR_AC = ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example, among them the forms that the Verification looks for. The examples use the comments of chapter 02, `# error` and `# stops the program`, on the line that they speak of, and each block is a file of its own. A rule that only says what a program does, as in FR-8, has a valid example. A rule that this chapter only links to needs an example only where an FR asks for one.",
            "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`.",
            "AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own."]
S_ERR_VERIFY = "ls -d chapters/05-errors-and-contracts.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 chapters/05-errors-and-contracts.md README.md; echo \"exit=$?\"   # lint: \"Linting:\" counts every file above, \"Summary: 0 issues\", exit=0\nchapter=chapters/05-errors-and-contracts.md\nsed -n 3p \"$chapter\" | grep -xF 'Status: Draft'; awk '/^```/{code=!code;next} code{next} /^#+ /{level=index($0,\" \")-1; if(title!=\"\"&&!text&&level<=last) print \"empty: \" title; title=$0; last=level; text=0; next} NF{text=1} END{if(!text) print \"empty: \" title}' \"$chapter\"; echo \"examples=$(grep -c '^```barvak$' \"$chapter\") invalid=$(grep -c '# error' \"$chapter\") stops=$(grep -c '# stops the program' \"$chapter\")\"   # AC-1, AC-3: prints \"Status: Draft\", no \"empty:\" line, and the three counts over 0\nfor form in '^error [A-Za-z]+\\(\\)$' '^ +raise [a-z_]+$' '^ +finally:$' '^ +ensure [^#]+$' '^ +require .*# stops the program' '^error [A-Za-z]+ +# error' '^error .*: fn\\(.*# error' '^error ([A-Za-z]+)\\(.*: .*\\b\\1\\b.*\\) +# error' '^ +error [A-Z].*# error' '^ +[A-Z][A-Za-z]+\\(.*\\) +# error' '^ +raise [A-Z][A-Za-z]+\\([a-z_]+=[^,]+, [a-z0-9_\"]+\\) +# error' '^ +raise +# error' '^ +raises ([A-Za-z]+), \\1: +# error' '^ +return [a-z_]+\\(.*\\) +# error' '^ +except: +# error' '^ +except [A-Za-z]+, .*# error' '^ +except [A-Za-z]+: +# error' '^ +else: +# error' '^ +return [a-z0-9_]+ +# error' '^ +(break|continue) +# error' '^ +raise [A-Z][A-Za-z]+\\([^=]*\\) +# error' '^ +(require|ensure) .*, \".*\" +# error'; do awk '/^```barvak$/{code=1;next} /^```/{code=0} code' \"$chapter\" | grep -qE -- \"$form\" || echo \"missing form: $form\"; done; echo \"forms checked\"   # FR-1 to FR-8: prints only \"forms checked\"\n# Reviewed by the person who reviews the pull request: that every rule has its examples (AC-1), AC-2, the rendered Markdown on GitHub and every link."
for key, title, area, fr in SPEC_CHAPTERS:
    task(key, "spec", "v0.1.0-alpha", "E-SPEC01", title, ["type:spec", area],
         size="M", priority="High",
         blocked_by=["S-MVP", "R-BACKFILL"] + (["S-MVPRFC16"] if key in ("S-LEX", "S-TYPES") else []) + (["R-COLLCHANGE"] if key == "S-TYPES" else []) + (["R-HEALTHPRIM", "S-LEX", "S-LEXRFC17", "R-RUSTV01"] if key == "S-TYPES" else [])
                    + (["R-EXPRSYNTAX"] if key in ("S-LEX", "S-TYPES", "S-FLOW", "S-FUNC", "S-ERR", "S-MOD", "S-TEST") else [])
                    + (["S-TYPES"] if key in ("S-FLOW", "S-FUNC", "S-ERR") else [])
                    + (["S-TYPES", "S-LEX", "R-RUSTV01", "R-COLLCHANGE"] if key == "S-MOD" else [])
                    + (["S-TYPES", "S-LEX", "S-LEXRFC17", "R-RUSTV01", "R-COLLCHANGE"] if key == "S-TEST" else [])
                    + (["S-LEX", "S-LEXRFC17", "R-RUSTV01", "R-COLLCHANGE", "R-DIAG"] if key in ("S-FLOW", "S-FUNC", "S-ERR") else []),
         context=S_ERR_CONTEXT if key == "S-ERR" else S_FLOW_CONTEXT if key == "S-FLOW" else S_FUNC_CONTEXT if key == "S-FUNC" else S_MOD_CONTEXT if key == "S-MOD" else S_TEST_CONTEXT if key == "S-TEST" else "Normative chapter for the v0.1 subset defined in MVP.md, consistent with accepted RFCs 0001–0005." + (" It is also consistent with RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md), which governs over the earlier RFCs where they differ.") + (" It is also consistent with RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md), which governs over the earlier RFCs where they differ." if key in ("S-TYPES", "S-FLOW", "S-FUNC", "S-ERR") else "") + (" It is also consistent with RFC 0013 (terminology sources and editions, accepted on 2026-12-19: `icd` is split into `icd10` and `icd11`) and RFC 0014 (health primitives in the core type system, accepted on 2026-12-19); `dicom`, `hl7v2` and `gs1` stay predeclared and are reserved without content in chapter 10 (human decision of 2026-12-19). It is also consistent with RFC 0010 (how literals reach Rust) and RFC 0015 (file extension and MIME type)." if key == "S-LEX" else "") + (" RFC 0014 (barvak-lang/rfcs#8, accepted on 2026-12-19, https://github.com/barvak-lang/rfcs/pull/37#issuecomment-7875365097) sets the core health primitives this chapter defines; FR-2 and FR-4 to FR-7 apply its section \"Changes this RFC requires in S-TYPES and S-NS\". Its Ready review (https://github.com/barvak-lang/spec/issues/20#issuecomment-8014542618) found points that no RFC decides; a human decided them on 2026-12-24, in FR-2, FR-3, FR-5 and FR-9 to FR-11." if key == "S-TYPES" else ""),
         fr=fr,
         ac=S_ERR_AC if key == "S-ERR" else S_FLOW_AC if key == "S-FLOW" else S_FUNC_AC if key == "S-FUNC" else S_MOD_AC if key == "S-MOD" else S_TEST_AC if key == "S-TEST" else ["AC-1: Every rule that a program can break has a valid and an invalid fully typed example; the invalid line has a comment that starts with `# error`, or the line before it does when the error is a text that does not end on its line. A character that cannot be seen is written as `<TAB>`, `<CR>` or `<BOM>`, or with its code, such as `<U+202E>`, and an invalid byte as `<F1>`; never as the real character. The text says so." if key == "S-LEX" else "AC-1: Every rule that a program can break has a valid and an invalid fully typed example; the invalid line has a comment that starts with `# error`. A rule that stops the program when it runs has an example with a comment that says so." if key == "S-TYPES" else "AC-1: Every rule has a valid and an invalid fully typed example.",
             "AC-2: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`."]
            + (["AC-3: The chapter is merged as a draft, with the line `Status: Draft` right after its H1 as a paragraph of its own; it is accepted only when the task 'Lightweight syntax test' (spec, v0.1.0-alpha) incorporates its findings (decision of 2026-12-11)."] if key in ("S-LEX", "S-TYPES") else [])
            + (["AC-4: The chapter lists the FHIR R5 element names that collide with a reserved keyword (FR-3), with the source and the date read, and marks the list as not verified. Its review by the advisory role fhir belongs to barvak-lang/spec#37."] if key == "S-LEX" else []),
         verify=S_LEX_VERIFY if key == "S-LEX" else S_TYPES_VERIFY if key == "S-TYPES" else S_MOD_VERIFY if key == "S-MOD" else S_TEST_VERIFY if key == "S-TEST" else S_FLOW_VERIFY if key == "S-FLOW" else S_FUNC_VERIFY if key == "S-FUNC" else S_ERR_VERIFY if key == "S-ERR" else None)

task("S-LEXRFC17", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Update chapter 01 with RFC 0017", ["type:spec", "area:grammar"],
     size="S", priority="High", blocked_by=["S-LEX", "R-COLLCHANGE"],
     context="Chapter 01 (barvak-lang/spec#19) was merged as a draft on 2026-12-23, before RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md) was accepted. The chapter says that v0.1 has no date literal and no statement that does nothing, and that barvak-lang/rfcs#50 decides both. That RFC governs where it differs. The rows of MVP.md that it lists go here too, because no other open task changes that file. Two links of FR-5 differ from the list of the RFC, which is not edited: barvak-lang/barvak#42 was split on 2026-12-23, and barvak-lang/barvak#132 has the rules for changing a collection and for the end of a function (human decision). barvak-lang/barvak#130, which implements these rules in the lexer, waits for this task (human decision of 2026-12-23).",
     fr=["FR-1: The section \"Dates and times\" gives the four literals of RFC 0017, `date\"2026-03-01\"`, `instant\"…\"`, `partial_date\"…\"` and `partial_datetime\"…\"`, in place of the text that says that they do not exist. It says the type of each one, never its `T?`; the text it accepts, with a link to \"Dates and times\" of RFC 0014 and no copy of its rules; that the value is kept as written; that a literal can be the value of a `const`; and that these are compile errors: an invalid text, a space between the prefix and the quote, and a `\\` inside, because there are no escapes. An error for a text that another of the four types accepts names each one, in the order of the table of RFC 0017, and says that the declared type changes too. An error for any other invalid text says what is wrong with it. No error suggests a completed date. `parse_date` and the other three functions stay for a text that the program receives, and give a `T?`.",
         "FR-2: The rule of \"Text literals\" that a name cannot touch the opening quote gets its only exception: these four prefixes, written exactly so. `update\"2026-03-01\"` is still an error. The chapter says that the prefixes are not reserved keywords: they are names of basic types, which a program cannot redefine but can use as a member, a field or a named argument, such as `VisitMissed(date=date\"2026-03-01\")`. The note about the `aql` prefix stays true with this exception.",
         "FR-3: `pass` moves from the words reserved for later to the words implemented in v0.1. The text that says that a block with no action cannot be written is replaced by the rules of \"A statement that does nothing\" of RFC 0017: `pass` does nothing, gives no value and is the only statement of its block; comments are allowed next to it. The chapter says in which blocks it is allowed, and that it is an error as the short body of an anonymous function and as a case of a `match` expression.",
         "FR-4: No other text of the chapter says that barvak-lang/rfcs#50 decides something, and no other rule or example contradicts RFC 0017. For example, no valid example changes a parameter, the variable of a `for`, the collection a `for` goes through or an item (`items[0] = value`). A valid example that does is corrected, and nothing else changes.",
         "FR-5: In MVP.md, the table of `### Language` gets the three rows of RFC 0017, with links in the form of the other rows. A period at the end of a text below is not part of the cell:\n  - after the row of `value.is_none()`: Adding, replacing and removing items of a collection; only `let` variables can be changed. Its second cell links, in this order, barvak-lang/spec#20, barvak-lang/spec#21, barvak-lang/spec#22, barvak-lang/barvak#34, barvak-lang/barvak#37, barvak-lang/barvak#42, barvak-lang/barvak#132, barvak-lang/barvak#47.\n  - after the row of the basic types: Literals of `date`, `instant`, `partial_date` and `partial_datetime`. Its second cell links, in this order, barvak-lang/spec#62, barvak-lang/spec#20, barvak-lang/barvak#130, barvak-lang/barvak#32, barvak-lang/barvak#42, barvak-lang/barvak#47.\n  - after the row of `for … in`: `pass`. Its second cell links, in this order, barvak-lang/spec#62, barvak-lang/spec#21, barvak-lang/spec#22, barvak-lang/spec#23, barvak-lang/spec#25, barvak-lang/barvak#33, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#38, barvak-lang/barvak#40, barvak-lang/barvak#132, barvak-lang/barvak#47.\n  The first row, of the lexical structure, also links barvak-lang/barvak#130, after barvak-lang/barvak#30. Nothing else changes in MVP.md."],
     ac=["AC-1: Each rule of FR-1 to FR-3 that a program can break has a valid and an invalid fully typed example, and the invalid line has a comment that starts with `# error`. They include each of the four literals, a space before the quote, a `\\` inside, `date\"2026-02-30\"`, `date\"2026-03\"`, `update\"2026-03-01\"`, `date` as a field and as a named argument, and `pass` next to another statement.",
         "AC-2: The chapter keeps the line `Status: Draft`, has no mention of barvak-lang/rfcs#50, and lists `pass` once, with the words implemented in v0.1.",
         "AC-3: The table of `### Language` of MVP.md has the three rows of FR-5 and the new link of the first row, and nothing else changes there.",
         "AC-4: No contradiction with accepted RFCs; any conflict is raised as `needs:human-decision`."],
     scope_out=["The rules for changing a collection and for which names can be changed (barvak-lang/spec#20, barvak-lang/spec#21 and barvak-lang/spec#22)", "What a function does when it reaches its end through `pass` (barvak-lang/spec#22)", "The section `## Out of scope` of MVP.md"],
     interfaces=["chapters/01-lexical-structure.md", "MVP.md (FR-5)"],
     verify=r"""npx markdownlint-cli2@0.24.2 chapters/01-lexical-structure.md MVP.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
chapter=chapters/01-lexical-structure.md
sed -n 3p "$chapter" | grep -xF 'Status: Draft'; grep -nE 'rfcs(#|/issues/)50' "$chapter"; echo "pending=$?"   # AC-2: prints only "Status: Draft" and pending=1
awk '/^\*\*Implemented in v0.1/{on=1} on&&/^$/{on=0} on' "$chapter" | grep -cF '`pass`'; awk '/^\*\*Reserved for later/{on=1} on&&/^$/{on=0} on' "$chapter" | grep -cF '`pass`'   # AC-2: prints 1 and then 0
for text in 'date"2026-03-01"' 'instant"' 'partial_date"' 'partial_datetime"' 'date "2026-03-01"' 'date"2026-02-30"' 'date"2026-03"' 'update"2026-03-01"' 'date=date"' 'RFC 0017'; do grep -qP -- "(?<![a-z_])\Q$text\E" "$chapter" || echo "missing: $text"; done; grep -qxE ' +pass( +#.*)?' "$chapter" || echo "missing: pass"; echo "texts checked"   # AC-1: prints only "texts checked"
awk '/^### Language/{on=1;next} /^###? /{on=0} on' MVP.md | grep -cF -e '| Adding, replacing and removing items of a collection; only `let` variables can be changed |' -e '| Literals of `date`, `instant`, `partial_date` and `partial_datetime` |' -e '| `pass` |'   # AC-3: prints 3
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-3: only the two files of Interfaces; MVP.md has "4 1"
# Reviewed by the person who reviews the pull request: AC-1, FR-4, the links of AC-3, AC-4, the rendered Markdown on GitHub and every link.""")

task("S-TESTTRY", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Update an example of chapter 07: a try around an expect", ["type:spec", "area:grammar"],
     size="XS", priority="High", blocked_by=["S-TEST"],
     context="Chapter 07 (barvak-lang/spec#25) is merged as a draft. In its section \"How the block of `expect` ends\", the test \"a try around an expect\" has an `except ArchiveUnavailable` around an `expect`, and no error leaves the block of an `expect`. A human decided on 2026-12-24 that an `except` is an error when its error cannot leave the body of the `try`, also when an `expect` stops it (FR-7 of chapter 05, barvak-lang/spec#23). So that test, which the chapter gives as valid, would be an error of the compiler.",
     fr=["FR-1: The test \"a try around an expect\" gets one more line, `count_images(\"\")`, inside the `try` and after the block of the `expect`:\n  ```barvak\n  test \"a try around an expect\":\n      try:\n          expect StudyWithoutImages:    # fails the test: 'ArchiveUnavailable' does not reach the 'except'\n              count_images(\"\")\n          count_images(\"\")\n      except ArchiveUnavailable:\n          print(\"no archive\")\n  ```\n  That call can raise `ArchiveUnavailable` in the body, so the `except` is valid. The test still fails at the `expect`, so the new line does not run (human decision of 2026-12-24).",
         "FR-2: Nothing else changes in the chapter."],
     ac=["AC-1: The test is as FR-1 writes it.",
         "AC-2: The diff against `develop` adds one line to `chapters/07-testing.md`, removes none and touches no other file.",
         "AC-3: The chapter keeps the line `Status: Draft` right after its H1."],
     interfaces=["chapters/07-testing.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 chapters/07-testing.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
sed -n 3p chapters/07-testing.md | grep -xF 'Status: Draft'   # AC-3: prints "Status: Draft"
diff <(grep -A 7 -xF 'test "a try around an expect":' chapters/07-testing.md) <(printf '%s\n' 'test "a try around an expect":' '    try:' "        expect StudyWithoutImages:    # fails the test: 'ArchiveUnavailable' does not reach the 'except'" '            count_images("")' '        count_images("")' '    except ArchiveUnavailable:' '        print("no archive")' '```'); echo "test=$?"   # AC-1: prints only test=0
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: prints one line, with 1, 0 and chapters/07-testing.md
# Reviewed by the person who reviews the pull request: FR-1 and the rendered Markdown on GitHub.""")

task("T-SYNTAX", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Lightweight syntax test", ["type:spec", "area:grammar"],
     executor="Human", size="S", priority="High", blocked_by=["S-LEX", "S-LEXRFC17", "S-TYPES", "S-FLOW", "S-FUNC", "S-ANONCOMMA", "S-RULEEX", "S-WHILEKNOWN"],
     context="Decision of 2026-12-11: test the syntax with developers before the v0.1 grammar is frozen. Chapters 01 to 04 are merged as drafts; this task tests them, incorporates the findings and marks them accepted. The test can wait until the grammar and the validators of v0.1 are done, but it goes before the code generation: barvak-lang/barvak#47 is blocked by this task. Until the test is done, the grammar is not frozen and can change (human decision of 2026-12-24). It replaces the usability test of the original design document with a lighter one. The person who runs the test makes the pull request, or asks an AI session to write it. The review of AC-4 is a comment on it, by a session in the role fhir.",
     fr=["FR-1: 3 to 5 developers solve short tasks using the syntax of chapters 01 to 04. The tasks include counting with a `map` and replacing one item of a list, and the notes of FR-2 say how much each participant misses `delays[0] = 7` and `+=` on an item, which RFC 0017 does not allow (human decision of 2026-12-23). The tasks also give each participant a reason to pass a function to another one, and to use a `nonempty` where a `list` is expected. The notes of FR-2 say who tries to pass a declared function by its name, or the `nonempty` as it is; chapter 02 allows neither (human decision of 2026-12-24).",
         "FR-2: One comment on this issue for each participant, with the record sheet of the material: a row for each task, also when there is nothing to record. Participants are P1, P2, and so on. The comment has no name, contact, employer, programming background, photo, handwriting or any other data about the person, and no list that links a label to a person is kept. Before the session, each participant is told what will be public and agrees, and can stop at any moment. A finding is one of these: an answer that the chapters reject, or that does something else than the task asks (error); a question, a `?` in an answer, or more than one minute without progress (doubt); a form that the participant tried or asked for and the chapters do not allow (missed form). For each missed form, the sheet has a number: 0, did not try it; 1, tried it and accepted the other form; 2, would prefer it; 3, could not go on without help.",
         "FR-3: The person who runs the test decides one result for each finding: (1) a change in the chapter it affects; (2) not applicable, with the reason; or (3) it needs an RFC, because the change contradicts an accepted RFC or needs something that no RFC has, such as a Rust form. A finding with result 3 gets an RFC task, linked from the finding, and the chapter keeps its current rule. If that change would make invalid something that is valid today, the chapter is not accepted until the RFC is decided. If participants disagree, both views are recorded and the person decides; with no decision, the current rule stays. Results 1 and 2 are in a pull request that references this issue. It also changes the status line of chapters 01 to 04 to `Status: Accepted` (decision of 2026-12-16: chapters have the states Draft and Accepted, defined in CONVENTIONS.md). In chapters 01 to 04, the sentence \"The examples are illustrative and not normative until the syntax RFCs are accepted.\" becomes: \"The examples are illustrative. Where an example and a rule differ, the rule governs.\" The rest of the paragraph stays (human decision of 2026-12-24). When a finding changes a rule that the grammar or a validator of barvak-lang/barvak already has, it also gets a task in that repository, linked from the finding, and barvak-lang/barvak#47 is blocked by that task (human decision of 2026-12-24).",
         "FR-4: The material is a comment on this issue before the first session: the sheets, the tasks and the reference solutions. If it changes after a session, the comment says what changed. Each session lasts 45 to 60 minutes and has two rounds: first with a short sheet, then with the rules, so that the notes show what each participant writes before knowing the rule. The participant chooses the language of the session and of the sheets; the code and the public record are in English. The record is only notes: no audio, video or screen is recorded (human decision of 2026-12-24). Before the first session, the reference solutions are checked with the grammar of `develop`, and the material says so in place of the sentence that says that no compiler accepts this syntax yet (human decision of 2026-12-24).",
         "FR-5: A participant is a developer who has written programs in any language, has not read chapters 01 to 04 and has not worked on Barvak. The pilot of 2026-12-23 does not count. After the third participant, the test ends if that session gave no new finding that asks for a change. If it did, it goes on, up to five (human decision of 2026-12-24).",
         "FR-6: The answers are checked by reading, also when the compiler already accepts this syntax: the chapters decide if an answer is right, not the compiler. The person who runs the session compares each answer with the reference solution and with chapters 01 to 04; a different answer is right when no rule rejects it and it does what the task asks. Then a fresh AI session reads the copied answers against the chapters, and the person decides each difference (human decision of 2026-12-24)."],
     ac=["AC-1: There is one comment for each participant, three to five in total, with every row of the sheet filled in.",
         "AC-2: Every finding has one result of FR-3, with the link to the chapter change or to the RFC task, or the reason. It also has the link to the task of barvak-lang/barvak, when FR-3 asks for one.",
         "AC-3: Chapters 01 to 04 have the line `Status: Accepted` right after their H1.",
         "AC-4: Before chapter 01 is accepted, the advisory role fhir verifies against FHIR R5 its list of element names that collide with reserved keywords (barvak-lang/spec#19, FR-3); the pull request shows that review. In the same pull request, the sentence of chapter 01 that says \"This list is **not verified**\" is replaced with: \"The advisory role fhir verified this list against FHIR R5, version 5.0.0, on <date>.\"",
         "AC-5: The material of FR-4 is on this issue, with a date before the first session, and its tasks cover every point of FR-1."],
     interfaces=["chapters/01-lexical-structure.md", "chapters/02-types.md", "chapters/03-operators-and-control-flow.md", "chapters/04-functions.md", "chapters/05-errors-and-contracts.md, chapters/06-modules.md and chapters/07-testing.md, only where a change of FR-3 makes their text or examples wrong", "Comments on this issue"],
     verify="# On the branch of the pull request.\nfor name in 01-lexical-structure 02-types 03-operators-and-control-flow 04-functions; do sed -n 3p \"chapters/$name.md\" | grep -xF 'Status: Accepted' || echo \"not accepted: $name\"; done   # AC-3: prints \"Status: Accepted\" four times\ngrep -n 'not verified' chapters/01-lexical-structure.md; echo \"pending=$?\"   # AC-4: prints only pending=1\ngrep -c 'until the syntax RFCs' chapters/0[1-4]-*.md   # FR-3: prints 0 for each of the four files\nnpx markdownlint-cli2@0.24.2 chapters/01-lexical-structure.md chapters/02-types.md chapters/03-operators-and-control-flow.md chapters/04-functions.md; echo \"exit=$?\"   # lint: exit=0\n# Read by the person who runs the test, who has the record of each session: AC-1, AC-2 and AC-5, on this issue.\n# Reviewed by the person who merges the pull request: AC-2, the review comment of the role fhir (AC-4), the rendered Markdown and every link.")

task("S-MVPNAMES", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Link the task on visible names in MVP.md", ["type:spec"],
     size="XS", priority="Medium", blocked_by=["S-MVP"],
     context="A human approved on 2026-12-24 the new task \"Validator: names that are visible\" (barvak-lang/barvak#138). It has the errors for a name that an import does not make visible, so the row of the imports in MVP.md has to link it.",
     fr=["FR-1: In the table of `### Language` of MVP.md, the row \"`import` between files\" gets the link of barvak-lang/barvak#138 after the one of barvak-lang/barvak#137 and before the one of barvak-lang/barvak#47, in the form of the other links.",
         "FR-2: Nothing else changes in MVP.md."],
     ac=["AC-1: The row has, in this order, the links of barvak-lang/spec#24, barvak-lang/barvak#39, barvak-lang/barvak#137, barvak-lang/barvak#138 and barvak-lang/barvak#47.",
         "AC-2: The diff against `develop` changes one line, of MVP.md."],
     scope_out=["The other rows of MVP.md", "Writing or changing a chapter"],
     interfaces=["MVP.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 MVP.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
grep -F '| `import` between files |' MVP.md | grep -oE '\[(spec|barvak)#[0-9]+\]\(https://github.com/barvak-lang/(spec|barvak)/issues/[0-9]+\)' | sed -E 's#^\[([a-z]+)\#([0-9]+)\]\(.*/([a-z]+)/issues/([0-9]+)\)$#\1 \2 \3 \4#' | awk '$1 != $3 || $2 != $4 { print "wrong link" } { printf "%s#%s ", $1, $2 } END { print "" }'   # AC-1: prints only "spec#24 barvak#39 barvak#137 barvak#138 barvak#47 "
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: prints only "1 1 MVP.md"
# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub and the new link.""")

task("S-EXAMPLES", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Update the sentence on examples in CONVENTIONS.md and chapters 05 to 07", ["type:spec", "area:grammar"],
     size="XS", priority="Medium", blocked_by=["S-ERR", "S-MOD", "S-TEST"],
     context="CONVENTIONS.md and chapters 01 to 07 say that the examples are not normative \"until the syntax RFCs are accepted\". The syntax RFCs that they follow are already accepted, so the sentence no longer says anything useful. A human decided on 2026-12-24 the new sentence. barvak-lang/spec#37 changes it in chapters 01 to 04; this task changes the other files. The two tasks do not wait for each other.",
     fr=["FR-1: In chapters 05, 06 and 07, the sentence \"The examples are illustrative and not normative until the syntax RFCs are accepted.\" becomes \"The examples are illustrative. Where an example and a rule differ, the rule governs.\" The rest of its paragraph keeps its words, and only its line breaks can change.",
         "FR-2: In CONVENTIONS.md, the item \"- Examples are illustrative and not normative until the syntax RFCs are accepted.\" becomes \"- Examples are illustrative. Where an example and a rule differ, the rule governs.\"",
         "FR-3: Nothing else changes in the four files."],
     ac=["AC-1: The four files have the new sentence and none has the old one.",
         "AC-2: The diff against `develop` touches only the four files of Interfaces, and only the paragraph or the item of FR-1 and FR-2."],
     scope_out=["Chapters 01 to 04, which barvak-lang/spec#37 changes", "Chapters 08 to 17, which do not have the sentence"],
     interfaces=["CONVENTIONS.md", "chapters/05-errors-and-contracts.md", "chapters/06-modules.md", "chapters/07-testing.md"],
     verify=r"""files='CONVENTIONS.md chapters/05-errors-and-contracts.md chapters/06-modules.md chapters/07-testing.md'
npx markdownlint-cli2@0.24.2 $files; echo "exit=$?"   # lint: "Linting: 4 files", "Summary: 0 issues", exit=0
for file in $files; do text=$(tr '\n' ' ' < "$file" | tr -s ' '); case "$text" in *'xamples are illustrative. Where an example and a rule differ, the rule governs.'*) ;; *) echo "missing: $file";; esac; case "$text" in *'until the syntax RFCs'*) echo "old: $file";; esac; done; echo "sentence checked"   # AC-1: prints only "sentence checked"
git fetch -q origin && git diff --stat origin/develop...HEAD   # AC-2: only the four files
# Reviewed by the person who reviews the pull request: AC-2 and the rendered Markdown on GitHub.""")

task("S-ERRTYPE", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Say that an error of another module can be a type", ["type:spec", "area:grammar"],
     size="XS", priority="Medium", blocked_by=["S-MOD"],
     context="Chapter 06 (barvak-lang/spec#24) is merged as a draft. Its section \"The name of a module\" says that `slots.name` is valid wherever the name alone could be written, and an error can be a type (chapter 02). But its list has an error only in `raises`, `raise`, `except` and `expect`, so the chapter can be read in two ways. A human decided on 2026-12-26 that an error of another module can be a type (m2 of the Ready review of barvak-lang/barvak#32, decided in https://github.com/barvak-lang/barvak/issues/32#issuecomment-8099061476).",
     fr=["FR-1: In the section \"The name of a module\", the line\n  ```markdown\n  - an error, in `raises`, `raise`, `except` and `expect`;\n  ```\n  becomes\n  ```markdown\n  - an error, in `raises`, `raise`, `except` and `expect`, and as a type, as in `failure: slots.SlotTaken`;\n  ```\n  (human decision of 2026-12-26).",
         "FR-2: After that line, this one is added: ``- the value of an error, as in `return slots.SlotTaken(3)`;``. Nothing else changes in the chapter (human decision of 2026-12-26)."],
     ac=["AC-1: The lines are as FR-1 and FR-2 write them, and the old line is not in the chapter.",
         "AC-2: The diff against `develop` adds two lines and removes one, all in `chapters/06-modules.md`.",
         "AC-3: The chapter keeps the line `Status: Draft` right after its H1."],
     interfaces=["chapters/06-modules.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 chapters/06-modules.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
sed -n 3p chapters/06-modules.md | grep -xF 'Status: Draft'   # AC-3: prints "Status: Draft"
awk '/^### The name of a module$/{on=1;next} /^###? /{on=0} on' chapters/06-modules.md | grep -cxF -- '- an error, in `raises`, `raise`, `except` and `expect`, and as a type, as in `failure: slots.SlotTaken`;'   # AC-1: prints 1
grep -A1 -xF -- '- an error, in `raises`, `raise`, `except` and `expect`, and as a type, as in `failure: slots.SlotTaken`;' chapters/06-modules.md | grep -cxF -- '- the value of an error, as in `return slots.SlotTaken(3)`;'   # AC-1: prints 1
grep -cxF -- '- an error, in `raises`, `raise`, `except` and `expect`;' chapters/06-modules.md   # AC-1: prints 0
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: prints one line, with 2, 1 and chapters/06-modules.md
# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub.""")

task("S-ANONCOMMA", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Allow a comma after the last parameter of an anonymous function", ["type:spec", "area:grammar"],
     size="XS", priority="Medium", blocked_by=["S-TYPES"],
     context="Chapter 02 (barvak-lang/spec#20) is merged as a draft. Chapters 02 and 04 allow one comma after the last item, the last argument and the last parameter of a declaration, but chapter 02 does not say if it is allowed after the last parameter of an anonymous function. A human decided on 2026-12-26 that it is: `fn(hours: int,) -> int: hours` is valid (D2 of the Ready review of barvak-lang/barvak#33, https://github.com/barvak-lang/barvak/issues/33#issuecomment-8100157857, decided in https://github.com/barvak-lang/barvak/issues/33#issuecomment-8100713057). barvak-lang/barvak#33 does not wait for this task.",
     fr=["FR-1: In the section \"Typed anonymous functions\", after rule 3, this rule is added: `4. One comma is allowed after the last parameter of an anonymous function.` Nothing else changes in the chapter (human decision of 2026-12-26)."],
     ac=["AC-1: The rule is as FR-1 writes it, on the line after rule 3.",
         "AC-2: The diff against `develop` adds one line and removes none, in `chapters/02-types.md`.",
         "AC-3: The chapter keeps the line `Status: Draft` right after its H1."],
     interfaces=["chapters/02-types.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 chapters/02-types.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
sed -n 3p chapters/02-types.md | grep -xF 'Status: Draft'   # AC-3: prints "Status: Draft"
awk '/^## Typed anonymous functions$/{on=1;next} /^##? /{on=0} on' chapters/02-types.md | grep -A1 -xF -- '   named arguments and no default values.' | grep -cxF -- '4. One comma is allowed after the last parameter of an anonymous function.'   # AC-1: prints 1
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: prints one line, with 1, 0 and chapters/02-types.md
# Reviewed by the person who reviews the pull request: the rendered Markdown on GitHub.""")

task("S-RULEEX", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Add the missing examples of the rules of chapters 01 to 04", ["type:spec", "area:grammar"],
     size="S", priority="High", blocked_by=["S-ANONCOMMA"],
     context="The epic barvak-lang/spec#18 asks for a valid and an invalid example of every rule, and no task checks it. A count of 2026-12-26, at b926234, read the 602 rules of chapters 01 to 07. Of the 367 that a program can break, 20 have no valid or no invalid example, all in chapters 01 to 04. By human decision of 2026-12-26, the criterion is that of the tasks of the chapters: every rule that a program can break has a valid and an invalid example. The rule of chapter 04 on calls that fill the memory is left out, because the depth at which the program stops is different on each computer, so no line can have the mark `# stops the program`.",
     fr=["FR-1: Each of these 19 rules gets what it lacks (human decision of 2026-12-26). A rule is named by its section and its words, not by its line.\n  - Chapter 01:\n    - \"In a `match` expression, each case is one line, `case pattern: expression`, with no block\": an invalid example.\n    - \"The cases are indented 4 spaces more than the line where the `match` expression starts\": an invalid example.\n    - \"They are predeclared names, not keywords, and a program cannot redefine them\", on the standard namespaces: a valid example, such as a field called `ucum`, because v0.1 has no content for them. It goes into the valid block of \"What redefining a name is\", where the invalid ones of this rule are.\n    - a protected name cannot be imported (\"What redefining a name is\"): a valid import.\n  - Chapter 02:\n    - an `int` literal over 2^53 that becomes a `float`: an invalid example, with `# stops the program`.\n    - \"A time has hours 00 to 23, minutes 00 to 59 and seconds 00 to 60\": an invalid example of a value out of its range.\n    - \"The fraction of a second, when there is one, has 1 to 9 digits\": a valid example.\n    - \"The block of a loop, and what follows the loop, start without the names that the block assigns\": a valid example.\n    - \"The condition of a `while` is checked in that same state\": a valid and an invalid example.\n    - \"What that condition gives when false is not known after the loop\": a valid and an invalid example.\n    - \"In a `try`, each `except`, the `finally` and what follows start without the names assigned in any part of the statement before that point\": a valid example.\n    - a short body whose result is `none` is a call that gives `none`: a valid and an invalid example.\n    - \"A function type is written `fn(T) -> R`, with the types of the parameters in order and no names\": an invalid example.\n    - \"One comma is allowed after the last parameter of an anonymous function\": a valid and an invalid example.\n    - \"at most one line `version`\": an invalid example.\n    - \"one or more lines `code_name: \"code text\"`\" in each `system` block: an invalid example, with a block that has no line. Its comment is on the next line with code, as in the examples of chapter 01 for a block with no statement.\n  - Chapter 03:\n    - \"The left side is only the name of a `let` variable\": an invalid example.\n    - \"The name exists only in its case\", on a name bound in a case: an invalid example.\n  - Chapter 04:\n    - a `return` in an anonymous function does not count for the function around it: an invalid example.",
         "FR-2: Each example is fully typed, follows CONVENTIONS.md, uses synthetic data, and is in the section of its rule. It goes into a code block that exists when it fits there. An invalid line has the comment `# error`, which says what is wrong, and what to write when there is one right form. The line with `# stops the program` compiles, so it goes into the valid block of its section, as in the rest of chapters 02 and 03.",
         "FR-3: Only examples are added. No rule and no line that exists changes. If a rule and a possible example do not agree, the stop rule applies."],
     ac=["AC-1: The pull request has a table with a row for each rule of FR-1, with the line of its valid example and the line of its invalid one.",
         "AC-2: The diff against `develop` only adds lines, in the four files of Interfaces.",
         "AC-3: Each chapter keeps the line `Status: Draft` right after its H1."],
     interfaces=["chapters/01-lexical-structure.md", "chapters/02-types.md", "chapters/03-operators-and-control-flow.md", "chapters/04-functions.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 "chapters/0[1-4]-*.md"; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
for file in chapters/0[1-4]-*.md; do sed -n 3p "$file"; done | grep -cxF 'Status: Draft'   # AC-3: prints 4
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: four lines, each one with 0 in the second column
# Reviewed by the person who reviews the pull request: AC-1, that each example shows its rule, and the rendered Markdown on GitHub.""")

task("S-WHILEKNOWN", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Chapter 02: a name that a while checks and assigns is known in its block", ["type:spec", "area:types"],
     size="XS", priority="Medium", blocked_by=["S-TYPES", "S-RULEEX"],
     context="Chapter 02 (barvak-lang/spec#20) is merged as a draft. In \"Where a value is present\", rule 4 says that the block of a `while` starts with what its condition gives when true, and rule 8 says that the block of a loop starts without the names that the block assigns. For a name that the condition checks and the block assigns, as in `while not current_note.is_none():` with `current_note = next_note` in its block, the chapter does not give the order (m3 of the Ready review of barvak-lang/spec#81, https://github.com/barvak-lang/spec/issues/81#issuecomment-8101934813). A human decided on 2026-12-26 that rule 8 applies first and the condition after it, so the name is known when the block starts. This task goes after barvak-lang/spec#81, because both change chapter 02 (human decision of 2026-12-26).",
     fr=["FR-1: In the section \"Where a value is present\", rule 8 gets two more lines after its last one, `not known after the loop.`, which does not change. Each has 3 spaces before it, as the other lines of the rule (human decision of 2026-12-26):\n  ```text\n     For a `while`, this rule applies before rule 4. So a name that the block assigns is known when\n     the block starts if the condition gives it when true.\n  ```",
         "FR-2: The valid block of that section gets one more function, fully typed and with synthetic data, that shows it: its `while` has the condition `not name.is_none()`, and its block reads `name` as a `T` and then assigns a `T?` to it. It can have one more function, which gives that `T?`. Their names are not in that block yet.",
         "FR-3: Nothing else changes in the chapter."],
     ac=["AC-1: Rule 8 has the two lines of FR-1, right after `not known after the loop.`.",
         "AC-2: The diff against `develop` adds lines and removes none, in `chapters/02-types.md`.",
         "AC-3: The chapter keeps the line `Status: Draft` right after its H1.",
         "AC-4: The function of FR-2 is in the valid block of the section, and none of its lines has `# error`."],
     interfaces=["chapters/02-types.md"],
     verify=r"""npx markdownlint-cli2@0.24.2 chapters/02-types.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
sed -n 3p chapters/02-types.md | grep -xF 'Status: Draft'   # AC-3: prints "Status: Draft"
awk '/^### Where a value is present$/{on=1;next} /^#+ /{on=0} on' chapters/02-types.md | grep -A2 -xF -- '   not known after the loop.' | tail -2 | paste -sd'|' | grep -cxF -- '   For a `while`, this rule applies before rule 4. So a name that the block assigns is known when|   the block starts if the condition gives it when true.'   # AC-1: prints 1
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-2: prints one line, with 0 in the second column and chapters/02-types.md
# Reviewed by the person who reviews the pull request: AC-4, and the rendered Markdown on GitHub.""")

task("S-ACCEPT", "spec", "v0.1.0-alpha", "E-SPEC01",
     "Accept chapters 05 to 07", ["type:spec", "area:grammar"],
     size="S", priority="Medium", blocked_by=["T-SYNTAX", "S-TESTTRY", "S-EXAMPLES", "S-ERRTYPE", "S-ANONCOMMA", "S-RULEEX", "S-WHILEKNOWN"],
     context="Chapters 05, 06 and 07 are merged as drafts, and no task accepted them. barvak-lang/spec#37 tests chapters 01 to 04 with people and accepts those. A human decided on 2026-12-24 that a small task accepts chapters 05 to 07, with no test with people. It waits for barvak-lang/spec#37, because a finding there can change a rule that these chapters use.",
     fr=["FR-1: Chapters 05, 06 and 07 are read from start to end against chapters 01 to 04 as accepted, against each other and against the accepted RFCs. The pull request has a table with each difference found, with the chapter and the section, or says that there is none.",
         "FR-2: A difference that an accepted chapter or an accepted RFC already decides is corrected in the chapter. Any other one is a question for the stop rule, and nothing is chosen.",
         "FR-3: The line `Status: Draft` of the three chapters becomes `Status: Accepted` (CONVENTIONS.md). The person who merges the pull request accepts them."],
     ac=["AC-1: The pull request has the table of FR-1, and each difference has its correction or the link to the answer of a human.",
         "AC-2: Chapters 05, 06 and 07 have the line `Status: Accepted` right after their H1.",
         "AC-3: The diff against `develop` touches only the files of Interfaces, and each change is in the table or is a status line."],
     scope_out=["A test with people", "New rules, and changes to chapters 01 to 04"],
     interfaces=["chapters/05-errors-and-contracts.md", "chapters/06-modules.md", "chapters/07-testing.md"],
     verify=r"""for name in 05-errors-and-contracts 06-modules 07-testing; do sed -n 3p "chapters/$name.md" | grep -xF 'Status: Accepted' || echo "not accepted: $name"; done   # AC-2: prints "Status: Accepted" three times
npx markdownlint-cli2@0.24.2 chapters/05-errors-and-contracts.md chapters/06-modules.md chapters/07-testing.md; echo "exit=$?"   # lint: "Summary: 0 issues", exit=0
git fetch -q origin && git diff --stat origin/develop...HEAD   # AC-3: only the three files
# Reviewed by the person who merges the pull request: AC-1, AC-3 and the rendered Markdown on GitHub.""")

epic("E-COMPILER", "barvak", "v0.1.0-alpha",
     "Epic: Compiler foundation", ["area:grammar", "area:ci"],
     goal="A Langium monorepo with CI where every later task can add grammar, validation and code generation.",
     scope=["Monorepo scaffold", "Indentation-aware lexer", "Continuous integration"],
     exit_criteria=["`pnpm test` runs in CI on every pull request", "Indentation-based blocks parse"])

task("C-SCAFFOLD", "barvak", "v0.1.0-alpha", "E-COMPILER",
     "Scaffold the monorepo with Langium and pnpm workspaces", ["type:chore", "area:grammar"],
     size="M", priority="High", blocked_by=["D-TASKKINDS", "F-AGENTS", "R-COMPLANG", "A-COPY-ISTHMOS", "A-PUSHGUARD", "A-QAGUARD", "A-SYNC2-ISTHMOS", "A-PROTPATHS"],
     context="Base for every compiler task (RFC 0009, barvak-lang/rfcs#7: compiler and LSP implementation language). The package list is set here; RFC 0010 FR-4 builds on it. AGENTS.md, CLAUDE.md and hooks are copied to this repository by A-COPY-ISTHMOS; nested per-package AGENTS.md files are created by A-PKGAGENTS (barvak-lang/barvak#103) once the packages exist. Human decisions of 2026-12-17: the npm scope `@barvak` for the packages, also followed by the code generation package of X-SKELETON (RFC 0010 FR-4); exact versions of Node.js, pnpm, Langium and the Langium generator, checked against their official sources with link and date, with `engines.node` as `>=26.15.0 <27` and the exact Node.js version in `.node-version`; complete Interfaces; a named test for AC-2. Human decisions of 2026-12-17 on the Ready review (https://github.com/barvak-lang/barvak/issues/28#issuecomment-7809811281): B1 option (a), RFC 0009 covers the Langium stack (`langium`, `vscode-languageserver`, `vscode-languageclient`) as runtime dependencies, and the CLI uses `node:util` (`parseArgs`, `styleText`) instead of `commander` and `chalk`; B2 option (a); B3, the generator's `tsconfig.build.json` and `.vscode/extensions.json`, `launch.json` and `tasks.json` are kept and `.vscode/settings.json` is dropped; M3 option (a); M4, one named smoke test per package; M1, M2 and M5 to M8 as the review proposed; M9, the shared requirements of the task kind are numbered after the task's own; and pnpm's strict engine mode, so that the `engines.node` range stops an install with another Node.js version. Human decisions of 2026-12-17 on the second Ready review (https://github.com/barvak-lang/barvak/issues/28#issuecomment-7810556230, verdict Ready): M1 option (a), `pnpm lint` runs `eslint . && prettier --check packages`; M2 to M5 as the review proposed; the review is not repeated, because these edits only apply what it asked for.",
     fr=["FR-1: pnpm workspace with packages: `language` (grammar, AST, validators), `cli`, `lsp` and `vscode-extension`. Their npm names are `@barvak/language`, `@barvak/cli` and `@barvak/lsp`; `vscode-extension` uses its VS Code Marketplace identifier: `\"publisher\": \"barvak\"` and `\"name\": \"barvak\"` in its `package.json`, so the identifier is `barvak.barvak`. `language` holds the grammar, the AST and the validators; `cli` holds the generator's CLI; `lsp` holds the language server entry point, moved from the generator's `packages/extension/src/language/main.ts` to `packages/lsp/src/main.ts`; `vscode-extension` holds the client and bundles the server from `lsp` with esbuild. Runtime dependencies (`dependencies`), and no others: `language` `langium`; `cli` `@barvak/language` and `langium`; `lsp` `@barvak/language`, `langium` and `vscode-languageserver`; `vscode-extension` `vscode-languageclient`. RFC 0009 covers the Langium stack (human decision of 2026-12-17); the CLI parses arguments and styles output with `node:util` (`parseArgs`, `styleText`), without `commander` or `chalk`, and reports each diagnostic as `<file>:<line>:<column>: <message>`. The code generation package (`packages/codegen-rust/`, npm name `@barvak/codegen-rust`) and the `barvak-runtime` crate are not created here: the walking skeleton (X-SKELETON) creates them (RFC 0010, barvak-lang/rfcs#9, FR-4).",
         "FR-2: Langium generated with `npx -p yo@8.1.0 -p generator-langium@4.5.0 yo langium`, with these answers: extension name `barvak`, language name `Barvak`, file extension `.bvk`, entry rule `Model`, VS Code extension Yes, example project No, CLI Yes, tests Yes; reorganized into the packages above; grammar file `packages/language/src/barvak.langium`. The generator's `tsconfig.build.json` and `.vscode/extensions.json`, `.vscode/launch.json` and `.vscode/tasks.json` are kept; `.vscode/settings.json` is not; `.vscode/launch.json` and `.vscode/tasks.json` are updated to the paths `packages/vscode-extension` and `packages/lsp` and to pnpm instead of npm. The root `package.json` has no `workspaces` and no `allowScripts` field. `pnpm-workspace.yaml` has `allowBuilds:` with only `esbuild: true`, so pnpm runs the build script of esbuild and of no other package, and `engineStrict: true`, so `pnpm install` fails when Node.js is outside `engines.node` (pnpm 12 reads this setting from `pnpm-workspace.yaml`, not from `.npmrc`: https://pnpm.io/settings and https://pnpm.io/settings/cli#enginestrict, read on 2026-12-17).",
         "FR-3: Vitest configured in every package; `cli`, `lsp` and `vscode-extension` each have one smoke test, `test/smoke.test.ts`, that reads the package's `package.json` and asserts its name (and, in `vscode-extension`, its publisher); ESLint and Prettier at the root; the root `lint` script is `eslint . && prettier --check packages`.",
         "FR-4: README with build and test commands, the setup step `git config core.hooksPath .githooks`, and how to install Node.js 26.15.0 (`.node-version`) and pnpm 12.29.0, which Node.js 26 does not ship (no Corepack).",
         "FR-5: Exact versions (human decision of 2026-12-17), checked on 2026-12-17 against their official sources: Node.js 26.15.0, the newest LTS release (https://nodejs.org/dist/index.json); pnpm 12.29.0 (https://registry.npmjs.org/pnpm); `langium` 4.5.0 and `langium-cli` 4.5.0 (https://registry.npmjs.org/langium, https://registry.npmjs.org/langium-cli); `generator-langium` 4.5.0 run by `yo` 8.1.0 (https://registry.npmjs.org/generator-langium, https://registry.npmjs.org/yo). The root `package.json` has `\"packageManager\": \"pnpm@12.29.0\"` and `\"engines\": {\"node\": \">=26.15.0 <27\"}`; the file `.node-version` at the repository root holds `26.15.0`, the exact version for CI and development; `packages/language/package.json` has `langium` 4.5.0 in `dependencies` and `langium-cli` 4.5.0 in `devDependencies`, both without a range. Only the root `package.json` has `engines.node`; `vscode-extension` keeps `engines.vscode` and no package has `engines.npm`. The root `package.json` has, as exact `devDependencies`, ESLint 10.17.0, `@eslint/js` 10.0.1, typescript-eslint 8.76.0 and Prettier 3.10.3, each the `latest` on https://registry.npmjs.org on 2026-12-17; dependencies between the workspace packages use `workspace:*`; `langium` is 4.5.0, without a range, in every package that depends on it; every other dependency keeps the version specifier generator-langium 4.5.0 writes, as written (for example `~5.9.3`).",
         "FR-6: CHANGELOG.md is created with an Unreleased section that records the scaffold."],
     ac=["AC-1: `pnpm install && pnpm build && pnpm lint && pnpm test` succeeds on a clean clone.",
         "AC-2: The test `packages/language/test/parsing/empty-file.test.ts` parses an empty `.bvk` file with the placeholder grammar and asserts that there are no lexer or parser errors.",
         "AC-3: The package names of FR-1 and the versions of FR-5 are in the `package.json` files and in `.node-version`.",
         "AC-4: Each package has exactly the runtime dependencies FR-1 lists, only the root `package.json` has `engines.node`, `allowBuilds` holds only `esbuild: true`, `pnpm-workspace.yaml` has `engineStrict: true`, the smoke tests of FR-3 pass, the `lint` script is the one of FR-3, workspace dependencies use `workspace:*`, the root `package.json` has no `workspaces` or `allowScripts`, and `.vscode/launch.json` and `.vscode/tasks.json` name no `packages/extension` and no `npm run`."],
     interfaces=["package.json", "pnpm-workspace.yaml", "pnpm-lock.yaml", ".node-version (new)", "eslint.config.js", ".prettierrc.json", "tsconfig.json", "tsconfig.build.json", ".vscode/extensions.json", ".vscode/launch.json", ".vscode/tasks.json", ".gitignore", "CHANGELOG.md (new)", "packages/*", "README.md"],
     verify="""node --version   # FR-5: v26.15.0
pnpm --version   # FR-5: 12.29.0
d=$(mktemp -d) && (git clone -q . "$d" && cd "$d" && pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test); echo "exit=$?"; rm -rf "$d"   # AC-1, on a fresh clone of the committed tree, removed afterwards: exit=0
pnpm build >/dev/null && pnpm --filter @barvak/language exec vitest run test/parsing/empty-file.test.ts   # AC-2: "Test Files  1 passed (1)"
node -p "const r = require('./package.json'), l = require('./packages/language/package.json'); [r.packageManager, r.engines.node, l.dependencies.langium, l.devDependencies['langium-cli']].join(' ')"   # AC-3: pnpm@12.29.0 >=26.15.0 <27 4.5.0 4.5.0
cat .node-version   # AC-3: 26.15.0
for p in language cli lsp; do node -p "require('./packages/$p/package.json').name"; done   # AC-3: @barvak/language, @barvak/cli, @barvak/lsp
node -p "const e = require('./packages/vscode-extension/package.json'); e.publisher + '.' + e.name"   # AC-3: barvak.barvak
node -p "const d = require('./package.json').devDependencies; ['eslint', '@eslint/js', 'typescript-eslint', 'prettier'].map(k => d[k]).join(' ')"   # AC-3: 10.17.0 10.0.1 8.76.0 3.10.3
for p in language cli lsp vscode-extension; do node -p "'$p: ' + Object.keys(require('./packages/$p/package.json').dependencies || {}).sort().join(' ')"; done   # AC-4: language: langium / cli: @barvak/language langium / lsp: @barvak/language langium vscode-languageserver / vscode-extension: vscode-languageclient
for p in language cli lsp vscode-extension; do node -p "'$p: ' + Object.keys(require('./packages/$p/package.json').engines || {}).join(' ')"; done   # AC-4: language: / cli: / lsp: / vscode-extension: vscode
awk '/^allowBuilds:/ {f = 1; next} f && /^[^ ]/ {f = 0} f' pnpm-workspace.yaml   # AC-4: prints only "  esbuild: true"
grep -x 'engineStrict: true' pnpm-workspace.yaml   # AC-4: engineStrict: true
for p in cli lsp vscode-extension; do pnpm --filter "./packages/$p" exec vitest run test/smoke.test.ts >/dev/null 2>&1 || echo "NO SMOKE $p"; done   # AC-4: prints nothing
node -p "require('./package.json').scripts.lint"   # AC-4: eslint . && prettier --check packages
for p in cli lsp; do node -p "const d = require('./packages/$p/package.json').dependencies; '$p: ' + d['@barvak/language'] + ' ' + d.langium"; done   # AC-4: cli: workspace:* 4.5.0 / lsp: workspace:* 4.5.0
node -p "['workspaces', 'allowScripts'].filter(k => k in require('./package.json')).join(' ') || 'none'"   # AC-4: none
grep -nE 'packages/extension|npm run' .vscode/launch.json .vscode/tasks.json   # AC-4: prints nothing
# Reviewed by the person who reviews the pull request: the AC-2 test and the smoke tests assert what AC-2 and FR-3 say, and the README covers FR-4.""")

task("C-CI", "barvak", "v0.1.0-alpha", "E-COMPILER",
     "CI: build, lint and test with GitHub Actions", ["type:chore", "area:ci", "good first issue"],
     size="S", priority="High", blocked_by=["C-SCAFFOLD", "R-RUSTV01"],
     context="Agents rely on CI as the objective signal that a task is done. Barvak transpiles to Rust, so CI needs the Rust toolchain pinned by RFC 0010 (Rust target for v0.1, barvak-lang/rfcs#9, accepted on 2026-12-16). Its FR-5 corrections were applied on 2026-12-17 by human decision. Human decisions of 2026-12-17 on its Ready review (https://github.com/barvak-lang/barvak/issues/29#issuecomment-7812471178): B1, the Verification lines of the review without actionlint (the workflow syntax is proven by the real run and by the person who reviews the pull request); B2 option (a), a throwaway pull request; B3, the workflow values of the review; B4 option (a), the Rust steps run only when a root `Cargo.toml` exists, and this task blocks X-SKELETON (barvak-lang/barvak#64), which adds the generated-workspace job to `ci.yml`; B5, `CHANGELOG.md` in Interfaces; M1 to M5, with `--locked` and `cargo fmt --check` in M3; this task also blocks C-INDENT (barvak-lang/barvak#30). These only apply what the review asked for, so the review is not repeated (AGENTS.md §2). The job name `ci`, `timeout-minutes: 10` and the removal of the failing test in the second commit of AC-3 were proposed by the orchestrator for what the review left open and approved by a human on 2026-12-17.",
     fr=["FR-1: `.github/workflows/ci.yml` defines the workflow `CI` with one job `ci` on `ubuntu-latest` with `timeout-minutes: 10`, `permissions: contents: read`, and `concurrency` per ref with `cancel-in-progress: true`. Triggers: `push` on `develop` and `main`, and `pull_request` on every base branch with the default activity types (not `edited`). Steps, in order: `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`; `pnpm/action-setup@73e46992e05b19abd31f2f3c20e0e7370d762115 # v6.1.1` without `version`, so it reads `packageManager`; `actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0` with `node-version-file: .node-version` and `cache: pnpm`; then the four steps `pnpm install --frozen-lockfile`, `pnpm build`, `pnpm lint` and `pnpm test`, each as its own `run:` line.",
         "FR-2: Every action is pinned by its full commit SHA with a version comment, as `protocol-check.yml` in barvak-lang/.github does. The `CI` job fails when any step fails.",
         "FR-3: Rust steps, each with `if: hashFiles('Cargo.toml') != ''`, so they turn on when X-SKELETON adds the root `Cargo.toml`: `rustup toolchain install` with no arguments at the repository root, which reads `rust-toolchain.toml` (1.100.1 with `clippy` and `rustfmt`, RFC 0010); `Swatinem/rust-cache@d1527c8f67ef9af357290475d4af4b0fab8f12e0 # v2.9.3`; then `cargo build --locked`, `cargo test --locked`, the lint gate `cargo clippy --locked --all-targets -- -D warnings` and `cargo fmt --check`.",
         "FR-4: `@types/node` is pinned to exactly `26.6.12` in the root `package.json`, aligned with Node.js 26 (human decision of 2026-12-17; C-SCAFFOLD, barvak-lang/barvak#28, delivered `~22.20.6` from the Langium generator), and `pnpm-lock.yaml` is updated with it."],
     nfr=["NFR-1: The wall-clock duration of the `ci` job on the task pull request, first run with a cold cache, as shown on the run page, is under 5 minutes; the run URL is recorded on this issue."],
     ac=["AC-1: The `CI` workflow's job `ci` fails on a throwaway pull request whose base is the task branch, which adds one failing Vitest test under `packages/language/test/` and has no `Closes` line, and passes on the task pull request. The agent records the URL of the red run on this issue and closes the throwaway pull request without merging it.",
         "AC-2: The root `package.json` declares `\"@types/node\": \"26.6.12\"`, and `pnpm install --frozen-lockfile`, build, lint and test pass with it.",
         "AC-3: On the same throwaway pull request, a second commit removes the failing test and adds a minimal root `Cargo.toml`, `Cargo.lock`, `rust-toolchain.toml` (channel 1.100.1, components `clippy` and `rustfmt`, profile `minimal`) and one crate; the job passes and its Rust steps run; on the task pull request they are skipped. The run URL is recorded on this issue."],
     scope_out=["Blocking merges on a red check: barvak-lang/barvak has no rulesets on its plan, so merging only on green stays with the person who merges (AGENTS.md §3.9)",
                "The generated-workspace job (X-SKELETON, barvak-lang/barvak#64)"],
     interfaces=[".github/workflows/ci.yml", "package.json (the `@types/node` version, FR-4)", "pnpm-lock.yaml (FR-4)"],
     verify="""grep -c -E 'pnpm (install --frozen-lockfile|build|lint|test)$' .github/workflows/ci.yml   # FR-1: prints 4
grep -n '"@types/node": "26.6.12"' package.json   # FR-4, AC-2: prints one line
rm -rf node_modules packages/*/node_modules && pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-2: exit=0
pnpm ls @types/node --depth 0   # FR-4: @types/node@26.6.12
# AC-1, AC-3, NFR-1: the run URLs are recorded on this issue; checked by the person who reviews the pull request, who also checks the workflow syntax and the values of FR-1 to FR-3 in `ci.yml`.""")

task("C-INDENT", "barvak", "v0.1.0-alpha", "E-COMPILER",
     "Indentation-sensitive lexer (INDENT / DEDENT tokens)", ["type:feature", "area:grammar"],
     size="M", priority="High", blocked_by=["C-SCAFFOLD", "C-CI", "S-LEX", "A-ROLE-GRAMMAR", "C-FN"],
     context="Python-like blocks (RFC 0001). Langium needs a custom token builder to emit INDENT and DEDENT. The lexer extends the classes that `langium` 4.5.0 exports (`DefaultTokenBuilder` and `DefaultLexer`, or `IndentationAwareTokenBuilder` and `IndentationAwareLexer`). It does not import `chevrotain`, which is not a dependency of `@barvak/language`; the token types come from `LexerResult`. Human decisions of 2026-12-23 on its Ready review (https://github.com/barvak-lang/barvak/issues/30#issuecomment-8008416254) and its addendum (https://github.com/barvak-lang/barvak/issues/30#issuecomment-8008517443), option (a) of D1 to D4: the lexical rules that are not about lines and blocks go to C-LEXICAL (barvak-lang/barvak#130); no block rule is added to the product grammar, which replaces the human decision of 2026-12-17 on FR-3; a text accepts only four escapes until that task; and the first statement of a file is not indented. B1 to B5 and M1 to M3 are applied as written, so the review is not repeated (AGENTS.md §2).",
     fr=["FR-1: The lexer of `@barvak/language` (a custom token builder and a custom lexer) follows the sections \"Line ends and end of the file\" and \"Lines and blocks\" of chapter 01. It emits three tokens with no text, declared in the grammar as the terminals `NEWLINE`, `INDENT` and `DEDENT`:\n  - `NEWLINE` after the last token of each statement line, block headers included, also when the last line has no line end. Blank lines and lines with only a comment give no token.\n  - `INDENT` before the first token of a line that is deeper than the line before, and one `DEDENT` for each block that a line closes. The end of the file closes every open block.\n  - Inside `( )`, `[ ]` and `{ }` there is none of the three. This works for the three pairs, although the provisional grammar has only `( )`.\n  - A line that starts with the word `raises`, outside brackets, continues the statement: it gives none of the three. It must be exactly 8 spaces deeper than the line where its `fn` starts.\n  - A byte order mark as the first character is ignored and is not indentation.\n  - After the `DEDENT` that closes a block there is no `NEWLINE`, also when the block belongs to a `let` or a `return`. A comment at the top of `indentation-token-builder.ts` explains these rules for the grammar tasks.",
         "FR-2: Outside texts and comments, the lexer skips only spaces and line ends, not every character of `\\s`. These are errors of the lexer: a tab outside a comment, in any place of the line; a byte order mark outside texts and comments that is not the first character of the file; a CR without LF; a block that is not exactly 4 spaces deeper; a line with less indentation that is not the level of an open block; and a `raises` line with other indentation. Each gives one lexer diagnostic: at the character, for the tab, the byte order mark and the CR; at column 1 of the line, for the indentation. A line that has another character in its indentation, such as a tab or a byte order mark, gives only the diagnostic of that character. The messages say what to write, such as \"use 4 spaces\" for a tab. The first statement of a file is not indented. What a statement or a header needs, such as the `:` or a block with a statement, is checked by the grammar with these tokens.",
         "FR-3: Replace the example grammar that the Langium generator wrote in `packages/language/src/barvak.langium` (C-SCAFFOLD, barvak-lang/barvak#28; human decision of 2026-12-17):\n  - remove the `TODO` comment and its documentation link, the `Element` rule with its `'element'` keyword, and the comment terminals `SL_COMMENT` (`//`) and `ML_COMMENT` (`/* */`);\n  - add the comment of chapter 01, which starts with `#`;\n  - the text terminal accepts only `\"`, on one line, with the escapes `\\\"`, `\\\\`, `\\n` and `\\t`; any other `\\` is an error until C-LEXICAL (barvak-lang/barvak#130) adds `\\u{...}`. A `#` or a bracket inside a text is part of the text;\n  - the provisional fragment of X-SKELETON (barvak-lang/barvak#64) stays, marked as provisional, and its body becomes `NEWLINE INDENT body=PrintCall NEWLINE DEDENT`. The types `FunctionDeclaration` and `PrintCall` do not change, so code generation does not change. No other block rule is added: the grammar tasks (G-*) add them.",
         "FR-4: `packages/vscode-extension/language-configuration.json` follows chapter 01: the line comment is `#`, there is no block comment, and `\"` is the only quote that closes itself or surrounds a selection."],
     ac=["AC-1: Parser tests with the lexer of FR-1 and a small test grammar parse with no error: nested blocks of depth 3; a last line with no line end; an empty file; a file with only a comment; CRLF; a byte order mark; blank and comment lines with any indentation; the three bracket pairs over several lines, with comments; a signature over several lines followed by a `raises` line; the cases of a `match` expression; and a name that starts with `raises`, such as `raises_count`, at the start of a line.",
         "AC-2: Tests check the line and the column of one lexer diagnostic for each error of FR-2, with a tab at the start of a line, after 4 spaces and between two tokens, a byte order mark in the indentation and between two tokens, and blocks of 2 and of 8 spaces. Other tests check that these give an error of the parser: two statements on one line, a statement that goes on in the next line outside brackets, a block on the line of its header, more indentation with no header, a block with only a comment, a block inside brackets, and a first statement that is indented.",
         "AC-3: `packages/language/src/barvak.langium` has no `TODO`, no `'element'` keyword and no `//` or `/* */` comment terminal, and the fragment is marked as provisional. Parser tests of the product grammar cover a comment, a text with a `#` and a bracket, the four escapes with their values, and the errors for `'`, for another `\\` and for a text that does not end on its line.",
         "AC-4: `packages/vscode-extension/language-configuration.json` has `#` as its only comment and `\"` as its only quote, and the generated TextMate grammar has no `//`, `/*` or `'`.",
         "AC-5: `barvak run examples/hello/hello.bvk` still prints `Hello, Barvak!`, and the snapshots of `packages/codegen-rust` do not change."],
     interfaces=["packages/language/src/indentation-token-builder.ts (the token builder and the lexer of FR-1)", "packages/language/test/lexing/indentation.test.ts (new; its small test grammar is inside the test)", "packages/language/src/barvak-module.ts", "packages/language/src/barvak.langium (FR-3)", "packages/vscode-extension/language-configuration.json (FR-4)"],
     verify=r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1, AC-2, AC-3 (tests), AC-5 (snapshots): exit=0
test -f packages/language/test/lexing/indentation.test.ts && ! git diff --name-only origin/develop...HEAD | grep -E '^packages/(codegen-rust|cli)/'; echo "exit=$?"   # AC-1, AC-5: exit=0
g=packages/language/src/barvak.langium; ! grep -nE "TODO|'element'|SL_COMMENT|ML_COMMENT" "$g" && grep -qi '^// Provisional' "$g"; echo "exit=$?"   # AC-3: exit=0
node -e 'const fs=require("node:fs");const c=JSON.parse(fs.readFileSync("packages/vscode-extension/language-configuration.json","utf8").replace(/^\s*\/\/.*$/gm,""));const q=[...c.autoClosingPairs,...c.surroundingPairs].flat();process.exit(JSON.stringify(c.comments)==="{\"lineComment\":\"#\"}"&&!q.includes("\u0027")&&q.includes("\"")?0:1)'; echo "exit=$?"   # AC-4: exit=0
node -e 'const s=require("node:fs").readFileSync("packages/language/syntaxes/barvak.tmLanguage.json","utf8");process.exit(s.includes("\"begin\": \"#\"")&&!s.includes("quoted.single")&&!s.includes("comment.block")?0:1)'; echo "exit=$?"   # AC-4, after pnpm build: exit=0
test "$(node packages/cli/bin/cli.js run examples/hello/hello.bvk)" = "Hello, Barvak!"; echo "exit=$?"   # AC-5, needs cargo: exit=0
d=$(mktemp -d) && printf 'fn main() -> none:\n\tprint("late")\n' > "$d/tab.bvk" && node packages/cli/bin/cli.js run "$d/tab.bvk" 2>&1 | grep -F "tab.bvk:2:1:"; echo "exit=$?"   # AC-2: one line, exit=0
# Reviewed by the person who reviews the pull request: that the tests cover every case of AC-1, AC-2 and AC-3.""")

task("C-LEXICAL", "barvak", "v0.1.0-alpha", "E-COMPILER",
     "Lexer: characters, texts, numbers, names and reserved keywords", ["type:feature", "area:grammar"],
     size="M", priority="High", blocked_by=["C-INDENT", "S-LEXRFC17"],
     context="Chapter 01 (barvak-lang/spec#19) has lexical rules that are not about lines and blocks, and no task had them: C-INDENT (barvak-lang/barvak#30) keeps lines, blocks and comments, and this task has the rest (human decision of 2026-12-23, D1 option (a) of its Ready review, B5 of https://github.com/barvak-lang/barvak/issues/30#issuecomment-8008416254 and its addendum, https://github.com/barvak-lang/barvak/issues/30#issuecomment-8008517443). It starts from the lexer and the token contract that C-INDENT leaves, and the grammar tasks (G-*) use its terminals. Like C-INDENT, it imports only from `langium` and not from `chevrotain`, which is not a dependency of `@barvak/language`. RFC 0017 (barvak-lang/rfcs#50, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0017-collections-and-date-literals.md) adds the date and time literals; barvak-lang/spec#62 writes them in chapter 01 first. Human decisions of 2026-12-23 on the Ready review of this task (https://github.com/barvak-lang/barvak/issues/130#issuecomment-8013014553): D1 option (a), this task fixes the direction characters in the generated Rust; B1 to B3 and M1 to M4 are applied as written, with M4 also in barvak-lang/barvak#113. The date and time literals are not part of that review: they get a short review of their own.",
     fr=["FR-1: The compiler and the language server read a source file as UTF-8. Each byte that is not part of a valid UTF-8 character is an error, which names the byte, such as `F1`, and is never replaced by a valid character. It takes one column. Columns count as Langium counts them, in UTF-16 units. A file system provider that extends `NodeFileSystemProvider` can do it: it marks each invalid byte with a lone surrogate, which valid UTF-8 never gives, and the lexer reports it. The provider keeps a byte order mark at the start, because the lexer of C-INDENT handles it.",
         "FR-2: Control characters, except a tab in a comment, the byte order mark (U+FEFF), and U+202A to U+202E and U+2066 to U+2069 are errors in texts and comments. Any character that is not of a token is an error outside them. The diagnostic names the character by its code, with at least four digits in upper case, such as `U+00A0`, and, in a text, suggests its escape: `\\t` for a tab, and `\\u{FEFF}` and similar for the others. Inside a date literal it suggests no escape, because there are none. The check of tabs in a text that barvak-lang/barvak#30 added becomes part of this one: a tab in a text or in a date literal gives one error, which names `U+0009`.",
         "FR-3: Text literals follow chapter 01: `\\u{...}` with its limits, and its value in the syntax tree; errors for `'`, `\"\"\"`, any other `\\`, two texts together, and a name or a keyword that touches the opening quote. The date and time literals of RFC 0017 are the one exception to the last rule: `date`, `instant`, `partial_date` and `partial_datetime`, written exactly so. The prefix and its text are one token, on one line, with the terminals `DATE`, `INSTANT`, `PARTIAL_DATE` and `PARTIAL_DATETIME`, and its value in the syntax tree is the text between the quotes, as written. Spaces between the prefix and the quote are an error that suggests to remove them, and a `\\` inside the literal is an error, also when it starts a valid escape. There are no escapes, so the first `\"` after the opening quote ends the literal, also after a `\\`: `date\"2026\\\"` is a whole literal with one error, at its `\\`. barvak-lang/barvak#32 checks that the text is a valid date or time.",
         "FR-4: Number literals follow chapter 01, with their digits kept as written in the syntax tree (RFC 0010), the limit of `int`, the error for a `float` too large for binary64, and the errors for what follows a number. A `float` is too large when its nearest binary64 value is infinite: in the compiler, when `Number` of its digits gives `Infinity`.",
         "FR-5: The terminal of names is that of chapter 01: it starts with an ASCII letter. The rule against single letters stays in barvak-lang/barvak#43. `_` is a token of its own.",
         "FR-6: Every reserved keyword of chapter 01 is an error as a name, also when v0.1 does not implement it. One grammar rule accepts a name or any keyword, for members, fields and named arguments; barvak-lang/barvak#33, barvak-lang/barvak#34 and barvak-lang/barvak#38 use it. The rule is called `MemberName`, and the terminals are `ID`, `INT`, `FLOAT`, `STRING`, `UNDERSCORE` and the four of FR-3. Langium makes tokens only from the rules that the entry rule reaches, so the token builder adds the tokens of every rule of the grammar: a keyword is reserved also when no other rule uses it. The provisional rules and the types of the syntax tree that code generation uses do not change. `date`, `instant`, `partial_date` and `partial_datetime` are not keywords: with no text that touches them they are an `ID`, and `MemberName` accepts them.",
         "FR-7: `rustStringLiteral` in `packages/codegen-rust/src/generator.ts` writes the characters that FR-2 does not allow in a text as Rust escapes, such as `\\u{202e}`. Without this, `rustc` rejects a text with a direction character. Nothing else in code generation changes.",
         "FR-8: Each error of FR-2 to FR-4 gives a lexer diagnostic that starts at:\n  - a character that is not allowed: that character;\n  - a wrong escape: its `\\`;\n  - `'` or `\"\"\"`: its first quote, also after a prefix of a date literal, as in `date\"\"\"2026-03-01\"\"\"`;\n  - two texts together: the opening quote of the second text. A date literal is not a text here: the grammar rejects one that is next to another literal;\n  - a name or a keyword that touches a text: the opening quote;\n  - spaces between the prefix of a date literal and its quote: the first space;\n  - a `\\` in a date literal: that `\\`;\n  - a leading zero, an `int` over the limit or a `float` too large: the first digit;\n  - a letter or `_` directly after a number: that letter or `_`;\n  - a dot directly after a number whose next token is not a name or a keyword, or a dot directly before a digit, such as `.5`: that dot. So `1.2.3` has its error at the second dot, and `5.class` has none.\n\n  Other diagnostics on the same line, such as those of the parser, are allowed."],
     ac=["AC-1: Tests of the reading of files cover a valid file, a byte that is not valid UTF-8 in a text, in a comment and at the end of the file, a character of four bytes that is cut after the third, which gives three errors, two byte order marks at the start, where the second is an error, and a file that already has the character U+FFFD, which is valid. Each invalid byte gives one error at its line and column, and the program does not run. The command line and the language server use the same code to read files.",
         "AC-2: Tests check the line, the column and the code in the message for these characters, in a text and in a comment: U+0007, U+007F, U+0085, U+FEFF, U+202A, U+202E, U+2066 and U+2069. They also check a tab in a text, a tab and U+202E in a date literal, whose messages suggest no escape, a no-break space and `;` outside texts, and that a tab in a comment has no error.",
         "AC-3: Tests check the value in the syntax tree of the five escapes, with `\\u{...}` of 1 and of 6 digits, and that `\"\\u{E9}\"` and `\"e\\u{301}\"` have different values. They check an error at the position of FR-8 for `\\u{}`, 7 digits, a digit that is not hexadecimal, `\\u{D800}`, `\\u{110000}`, any other `\\`, `'`, `\"\"\"`, two texts together with a space, a line end or a comment between them, and a name and a keyword that touch the opening quote. They check the token and the value of the four date and time literals, such as `date\"2026-03-01\"` and `instant\"2026-03-31T23:59:59.50-05:00\"`, and an error at the position of FR-8 for `date \"2026-03-01\"`, `date\"2026\\u{2D}03-01\"`, `date\"2026\\\"` and `update\"2026-03-01\"`, whose name only ends like a prefix.",
         "AC-4: Tests check that every valid number of chapter 01 keeps its digits as written in the syntax tree, 9223372036854775807 and 10000000000000000000.0 included, and that `5.abs` is a number, a dot and a name. They check an error at the position of FR-8 for every invalid number of the chapter, with the `float` too large for binary64 built in the test, and that the largest finite `float` has no error.",
         "AC-5: Tests check that a name can have digits, `_` and upper case after its first letter; that a name that starts with a digit or with `_`, or that has a letter that is not ASCII, is an error; and that `_` alone is a token different from a name.",
         "AC-6: Tests go through every reserved keyword of chapter 01, `function` included: each one is an error as a name, and each one is accepted by the rule for members, fields and named arguments. The standard namespaces, such as `fhir`, and the words `system`, `project`, `url` and `version` are not keywords. Neither are `date`, `instant`, `partial_date` and `partial_datetime`: each one alone is an `ID`, `MemberName` accepts each one, and `date=date\"2026-03-01\"` is a name, `=` and a literal.",
         "AC-7: `barvak run examples/hello/hello.bvk` still prints `Hello, Barvak!`, and the snapshots of `packages/codegen-rust` do not change.",
         "AC-8: A test in `packages/codegen-rust/test/names.test.ts` checks the Rust escape of U+0085, U+FEFF, U+202A, U+202E, U+2066 and U+2069. A program that prints `\"Unit\\tVisits\\u{202E}\"` compiles and prints those characters."],
     scope_out=["The literals as values of an expression, `true`, `false` and `none` included (barvak-lang/barvak#32)",
                "The rule against single-letter names and the protected names (barvak-lang/barvak#43)",
                "The use of `_` in `case _:` (barvak-lang/barvak#35)",
                "The error that suggests `fn` for `function` (barvak-lang/barvak#33)",
                "That the text of a date literal is a valid date or time, and what its error suggests (barvak-lang/barvak#32)",
                "The bytes of a file that is open in an editor: the editor decodes them and sends characters to the language server"],
     interfaces=["packages/language/src/barvak.langium", "packages/language/src/barvak-module.ts", "packages/language/src/indentation-token-builder.ts", "packages/language/src/value-converter.ts (new)", "packages/language/src/source-file.ts (new; the reading of files of FR-1)", "packages/language/src/index.ts (its export)", "packages/language/test/lexing/*.test.ts (source-file, characters, texts, numbers and names are new; a test that needs more grammar takes the text of `packages/language/src/barvak.langium` and replaces only its entry rule, with `createServicesForGrammar` of `langium/grammar`: it never copies a terminal or `MemberName`)", "packages/cli/src/main.ts, packages/cli/src/run.ts and packages/cli/src/util.ts (the reading of files)", "packages/cli/test/*.test.ts", "packages/lsp/src/main.ts (the reading of files)", "packages/codegen-rust/src/generator.ts (only `rustStringLiteral`) and packages/codegen-rust/test/names.test.ts (FR-7)"],
     verify=r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1 to AC-6 (tests), AC-7 (snapshots): exit=0
for name in source-file characters texts numbers names; do test -f "packages/language/test/lexing/$name.test.ts" || echo "missing: $name"; done; echo "tests checked"   # AC-1 to AC-6: prints only "tests checked"
node --input-type=module -e 'const { EmptyFileSystem } = await import(process.cwd() + "/packages/language/node_modules/langium/lib/index.js"); const { createBarvakServices } = await import(process.cwd() + "/packages/language/out/index.js"); const lexer = createBarvakServices(EmptyFileSystem).Barvak.parser.Lexer; for (const word of process.argv.slice(1)) if (lexer.tokenize(word).tokens[0]?.tokenType.name !== word) console.log("not a keyword: " + word); console.log("keywords checked")' let const fn if elif else for while match case return break continue and or not in true false none import from as error raises try except finally raise require ensure test expect valueset class interface method constructor this extends implements public private protected abstract override static readonly async await conforms profile extension slice invariant bind api roles requires authorization audit view component extern query archetype dataset model consent is pass type super workflow rule mapping on codesystem conceptmap isa via within before after during sign measure questionnaire pathway emergency mcp transaction with function   # AC-6, after pnpm build: prints only "keywords checked"
node --input-type=module -e 'const { EmptyFileSystem } = await import(process.cwd() + "/packages/language/node_modules/langium/lib/index.js"); const { createBarvakServices } = await import(process.cwd() + "/packages/language/out/index.js"); const lexer = createBarvakServices(EmptyFileSystem).Barvak.parser.Lexer; for (const prefix of ["date", "instant", "partial_date", "partial_datetime"]) { const type = (text) => lexer.tokenize(text).tokens[0]?.tokenType.name; if (type(prefix) !== "ID") console.log("not a name: " + prefix); if (type(prefix + "\"2026-03-01\"") !== prefix.toUpperCase()) console.log("not a literal: " + prefix); } console.log("prefixes checked")'   # AC-3, AC-6, after pnpm build: prints only "prefixes checked"
! grep -rnw "NodeFileSystem" packages/cli/src packages/lsp/src; echo "exit=$?"   # AC-1, the default reader is not used: only exit=0
git fetch -q origin && ! git diff --name-only origin/develop...HEAD | grep -E '^packages/codegen-rust/' | grep -vE '^packages/codegen-rust/(src/generator|test/names\.test)\.ts$'; echo "exit=$?"   # AC-7: only exit=0
test "$(node packages/cli/bin/cli.js run examples/hello/hello.bvk)" = "Hello, Barvak!"; echo "exit=$?"   # AC-7, needs cargo: exit=0
d=$(mktemp -d); rejects() { printf "$3" > "$d/$1.bvk"; node packages/cli/bin/cli.js run "$d/$1.bvk" 2>&1 | grep -qF "$1.bvk:$2:" || echo "not rejected: $1"; }
rejects bad_byte 2:17 'fn main() -> none:\n    print("El Ni\361o")\n'
rejects text_mark 2:18 'fn main() -> none:\n    print("Visits\357\273\277")\n'
rejects text_tab 2:16 'fn main() -> none:\n    print("Unit\tVisits")\n'
rejects comment_direction 2:13 'fn main() -> none:\n    # Visits\342\200\256\n    print("Late")\n'
rejects hidden_space 2:11 'fn main() -> none:\n    print(\302\240"Late")\n'
rejects bad_escape 2:12 'fn main() -> none:\n    print("\\u{110000}")\n'
rejects date_space 2:15 'fn main() -> none:\n    print(date "2026-03-01")\n'
rejects date_escape 2:20 'fn main() -> none:\n    print(date"2026\\u{2D}03-01")\n'
rejects date_prefix 2:17 'fn main() -> none:\n    print(update"2026-03-01")\n'
rejects keyword_name 1:4 'fn class() -> none:\n    print("Late")\n'
echo "errors checked"   # AC-1, AC-2, AC-3, AC-6: prints only "errors checked"
printf 'fn main() -> none:\n    print("20\\u{B0}C")\n' > "$d/escape.bvk" && test "$(node packages/cli/bin/cli.js run "$d/escape.bvk")" = "20°C"; echo "exit=$?"   # AC-3, needs cargo: exit=0
printf 'fn main() -> none:\n    print("Unit\\tVisits\\u{202E}")\n' > "$d/direction.bvk" && test "$(node packages/cli/bin/cli.js run "$d/direction.bvk")" = "$(printf 'Unit\tVisits\342\200\256')"; echo "exit=$?"   # AC-8, needs cargo: exit=0
# Reviewed by the person who reviews the pull request: that the tests cover every case of AC-1 to AC-6, that `packages/cli` and `packages/lsp` use the provider of `source-file.ts`, and that the list of keywords in the tests is that of chapter 01.""")

task("C-MESSAGES", "barvak", "v0.1.0-alpha", "E-COMPILER",
     "Name the tokens of lines and blocks in the parser messages", ["type:feature", "area:grammar"],
     size="S", priority="Medium", blocked_by=["C-INDENT"],
     context="The lexer of barvak-lang/barvak#30 adds the tokens `NEWLINE`, `INDENT` and `DEDENT`, which have no text. So the messages of the parser name a token that no program shows, or nothing, as in ``Expecting token of type 'DEDENT' but found ``.`` The agent of that task proposed this change and the cleanup of FR-3, and a human approved both on 2026-12-23.",
     fr=["FR-1: The messages of the parser name these tokens in words, both as what it expects and as what it found: `NEWLINE` is \"the end of the line\", `INDENT` is \"an indented block\", `DEDENT` is \"the end of the block\" and `EOF` is \"the end of the file\". For example: ``Expecting the end of the line but found `print`.`` The words have no quotes around them, also in the messages that list sequences of tokens: `1. [the end of the line, an indented block]` and `but found: the end of the block`. No message shows the names `NEWLINE`, `INDENT`, `DEDENT` or `EOF`, or an empty name.",
         "FR-2: This covers the four messages of the parser of Langium: a token that does not match, text left after the end, no alternative that matches, and a repetition with no element. Messages about other tokens keep their text, and no error changes its position.",
         "FR-3: `packages/language/src/barvak-validator.ts` has no comments of the Langium generator: the `TODO` lines and the examples of `Element`, which is no longer a rule. Its code does not change."],
     ac=["AC-1: Tests check each of the four messages of FR-2, with a small grammar inside the test for those that the product grammar does not give, and each of the four names of FR-1 as expected and as found.",
         "AC-2: The tests of `packages/language/test/lexing/indentation.test.ts` pass with no change.",
         "AC-3: `barvak-validator.ts` has no `TODO` and no `Element`."],
     scope_out=["The messages of the lexer", "other wording of the parser, such as `token of type 'ID'`", "suggestions for a fix"],
     interfaces=["packages/language/src/parser-messages.ts (new)", "packages/language/src/barvak-module.ts (its registration)", "packages/language/src/barvak-validator.ts (only comments, FR-3)", "packages/language/test/parsing/messages.test.ts (new)"],
     verify=r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1, AC-2: exit=0
d=$(mktemp -d); says() { printf "$2" > "$d/a.bvk"; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -qF "a.bvk:$1" || echo "missing: $1"; }
says '2:19: Expecting the end of the line but found `print`.' 'fn main() -> none:\n    print("Late") print("Late")\n'
says '2:1: Expecting an indented block but found `print`.' 'fn main() -> none:\nprint("Late")\n'
says '3:5: Expecting the end of the block but found `print`.' 'fn main() -> none:\n    print("Late")\n    print("Late")\n'
says '3:9: Expecting the end of the block but found an indented block.' 'fn main() -> none:\n    print("Late")\n        print("Late")\n'
says '1:13: Expecting token of type '"'none'"' but found the end of the line.' 'fn main() ->\n    none:\n    print("Late")\n'
says '1:9: Expecting token of type '"')'"' but found the end of the line.' 'fn main('
says '1:1: Expecting the end of the file but found `print`.' 'print("Late")\n'
says '1:19: Expecting an indented block but found the end of the file.' 'fn main() -> none:\n'
says '2:22: Expecting the end of the file but found the end of the block.' '    fn main() -> none:\n        print("Late")\n'
echo "messages checked"   # AC-1: prints only "messages checked"
! grep -nE 'TODO|Element' packages/language/src/barvak-validator.ts; echo "exit=$?"   # AC-3: only exit=0
git fetch -q origin && git diff --name-only origin/develop...HEAD   # AC-2: only the files of Interfaces
# Reviewed by the person who reviews the pull request: that packages/language/test/parsing/messages.test.ts covers the four messages and the four names of AC-1.""")

epic("E-GRAMMAR", "barvak", "v0.1.0-alpha",
     "Epic: Core grammar (v0.1)", ["area:grammar"],
     goal="Parse every v0.1 construct into a typed AST.",
     scope=["Declarations, functions, operators, control flow, collections, errors, modules, tests"],
     exit_criteria=["Every construct in MVP.md parses", "Parser tests cover valid and invalid input"])

# C-FN only renames a keyword of the provisional grammar: no new behavior.
PROFILE_OVERRIDES["C-FN"] = dict(
    drop_nfr=[STACKS["ts"]["nfr"][1]],
    dod={CODE_DOD[0]: "The existing tests and snapshots pass without changes."})
task("C-FN", "barvak", "v0.1.0-alpha", "E-GRAMMAR",
     "Use the `fn` keyword in the provisional grammar and the example", ["type:feature", "area:grammar"],
     size="XS", priority="High", stack=["ts", "rust"], blocked_by=["R-EXPRSYNTAX", "X-SKELETON"],
     context="RFC 0016 (barvak-lang/rfcs#48, accepted on 2026-12-23, https://github.com/barvak-lang/rfcs/blob/develop/text/0016-fn-numbers-none-match.md) decides that `fn` is the keyword of functions, in place of `function`, and lists the merged code that uses the old one: the provisional grammar and the example of the walking skeleton. This task goes before C-INDENT (barvak-lang/barvak#30), which edits the same grammar file.",
     fr=["FR-1: In `packages/language/src/barvak.langium`, the rule `FunctionDeclaration` uses the keyword `'fn'` in place of `'function'`. The rule keeps its name and the rest of the file does not change.",
         "FR-2: `examples/hello/hello.bvk` starts with `fn main() -> none:`.",
         "FR-3: CHANGELOG.md gets one entry under Unreleased, in `### Changed`, that names the keyword and RFC 0016; its existing entries do not change."],
     ac=["AC-1: `node packages/cli/bin/cli.js run examples/hello/hello.bvk` prints exactly `Hello, Barvak!`.",
         "AC-2: No `.bvk` or `.langium` file of the repository contains the word `function`.",
         "AC-3: A program that starts with `function main() -> none:` is rejected with an error at line 1, column 1.",
         "AC-4: The diff changes only the three files of Interfaces: one line in `barvak.langium`, one line in `hello.bvk`, and only added lines in CHANGELOG.md. The new entry is in `### Changed` under Unreleased and names `fn` and RFC 0016."],
     scope_out=["The error that suggests `fn` when `function` is written (barvak-lang/barvak#33)", "The `//` comment terminal of the grammar (barvak-lang/barvak#30)", "The other syntax of RFC 0016"],
     interfaces=["packages/language/src/barvak.langium", "examples/hello/hello.bvk", "CHANGELOG.md (one entry under Unreleased)"],
     verify="""pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # exit=0
cargo build --locked && cargo test --locked && cargo clippy --locked --all-targets -- -D warnings && cargo fmt --check; echo "rust=$?"   # rust=0
node packages/cli/bin/cli.js run examples/hello/hello.bvk   # AC-1: prints Hello, Barvak!
git grep -nw function -- '*.bvk' '*.langium'; echo "old=$?"   # AC-2: prints only old=1
f=$(mktemp -d)/old.bvk && printf 'function main() -> none:\\n    print("Hello")\\n' > "$f" && node packages/cli/bin/cli.js run "$f"; echo "rejected=$?"   # AC-3: an error at old.bvk:1:1 and rejected=1
git fetch -q origin && git diff --numstat origin/develop...HEAD   # AC-4, after the commit: only the three files of Interfaces; "1 1" for barvak.langium and hello.bvk; the second number of CHANGELOG.md is 0
sed -n '/^### Changed/,$p' CHANGELOG.md   # AC-4: shows the new entry, with `fn` and RFC 0016""")

GRAMMAR = [
    ("G-DECL", "Grammar: let / const declarations with explicit types", ["S-TYPES"],
     ["FR-1: `let name: Type = value` and `const name: Type = value`; both always have a type and a value. A `const` is written only at the top level of a file, and it is in the rule `Declaration`, so another file can import it (chapter 06). A `let` is written only inside a block: it is one of the statements of the rule that barvak-lang/barvak#40 creates. The body of a `fn` does not change here (barvak-lang/barvak#33). The value of a `const` is the same rule as the value of a `let`: barvak-lang/barvak#136 gives the errors for a value that is not constant. The symbols that this task adds to the grammar are also added to the rule `OtherToken` (barvak-lang/barvak#40), so that a wrong `test` or `expect` that has them still gives one error.",
      "FR-2: Type expressions: named types, T?, list[T], nonempty[T], map[K, V], set[T], the function type `fn(T) -> R` of chapter 02, and a named type with type arguments, `Name[Arg]`, where an argument may name a declaration that is not a type (`Code[ValueSet]`, chapter 02, RFC 0014). The name of a value set can also be `module.Name`, as in `Code[status.VisitStatus]` (chapter 06). `list`, `nonempty` and `set` take one type, `map` takes two, `Code` takes one name, and no other type takes any. A name in a type is text in the syntax tree; barvak-lang/barvak#138 makes it a reference. The grammar accepts `module.Name` wherever a type has a name; barvak-lang/barvak#138 says what it refers to.",
      "FR-3: A value is one rule of the grammar, which the other grammar tasks extend. Here it is a name alone, which is text in the syntax tree, or a literal of C-LEXICAL (barvak-lang/barvak#130): `int`, `float`, text, `true`, `false`, `none` and the four date and time literals of RFC 0017. A date literal whose text is not valid by RFC 0014 is one error, at its prefix, which says what item 8 of \"Literals of the date and time types\" of RFC 0017 asks. A date literal that already has an error of barvak-lang/barvak#130 does not get this one. `True`, `False` and `None` are names here: barvak-lang/barvak#138 gives their error (human decision of 2026-12-26).",
      "FR-4: Each of these is one error, which says what to write, at the place given here (human decision of 2026-12-26): a `let` or a `const` with no type, at its name; a `let` at the top level of a file, at `let`, which suggests `const`; a `const` inside a block, at `const`; `T??`, at the second `?`; `none` as a type that is not the result of a function, at `none`; a type in parentheses, at `(`; and a wrong number of types in brackets, at the name of the type. A declaration with no type keeps its value in the syntax tree, for the quick fix of barvak-lang/barvak#43."]),
    ("G-VALUESET", "Grammar: `valueset` declarations", ["S-TYPES"],
     ["FR-1: The `valueset` declaration of enumerated value sets as written in chapter 02 (RFC 0014, \"Coded values\"): URL, optional version, `system` blocks with their codes, and the explicit mark of a code system of the project.",
      "FR-2: References to a code of a declared value set where a `Code[ValueSet]` is expected.",
      "FR-3: `system`, `project`, `url` and `version` have a meaning only inside a `valueset`: they stay valid as names everywhere else, as chapter 01 says. A parser test covers variables called `url`, `version` and `project`, and also parameters with those names if barvak-lang/barvak#33 is done."]),
    ("G-FUNC", "Grammar: functions with typed parameters and return type", ["S-FUNC"],
     ["FR-1: `fn name(parameter: Type, other_parameter: Type = value) -> ReturnType:` with an indented body, also with `-> none`, at the top level of a file. It has zero or more parameters, and one comma is allowed after the last one (chapter 04, barvak-lang/spec#22). A default value is the rule `Value`: barvak-lang/barvak#136 gives the errors for one that is not constant, and for a parameter after it that has none. The body is the rule `Block` of barvak-lang/barvak#40, so `pass`, `let`, and the errors of an `import`, a `test` and a `const` in a block work as in a `test`.",
      "FR-2: An anonymous function is a value: `fn(parameter: Type) -> ReturnType:` and one of the two bodies of RFC 0016, a value on the same line or an indented block, which is also the rule `Block`. One comma is allowed after the last parameter (human decision of 2026-12-26). After a block there is no NEWLINE, so a `let` or a `const` ends with NEWLINE or with a block, never with both; two statements on one line are still an error. Calls, with their named arguments, belong to barvak-lang/barvak#34 (human decision of 2026-12-26).",
      "FR-3: Each of these is one error, which says what to write, at the place given here (human decision of 2026-12-26):\n  - in a declaration and in an anonymous function: a parameter with no type, at its name; no result, at the `)` that closes the parameters; a second comma after a parameter, at that comma; `*` before a parameter, at `*`; and a parameter whose name is a reserved keyword, at the keyword;\n  - `function` in place of `fn`, at `function`, in a declaration, an anonymous function or a function type (RFC 0016);\n  - type parameters, at `[`;\n  - a `fn` with a name inside any block, at `fn`, which suggests an anonymous function in a `let`;\n  - a default value in an anonymous function, at `=` (chapter 02);\n  - `return` or `pass` as the short body of an anonymous function, at that word; for `pass`, it suggests the indented body;\n  - an anonymous function with a block inside brackets, at the `:` before the block, which suggests a `let` (chapter 01, \"Line continuation\");\n  - a header with no block, also when another declaration follows: as today, at the next word of the same level, or at the end of the header when there is none.\n\n  A parameter with no type keeps its default value in the syntax tree, and a function with no result keeps its body, for the quick fix of barvak-lang/barvak#43.",
      "FR-4: Until barvak-lang/barvak#47, the generated Rust function has each `print` written directly in the body of the `fn`, in order. Its parameters, with their default values, and its result are ignored, because no program can call it with them yet. `pass` writes only its source comment (RFC 0017). A `let` is ignored when its value is a literal of chapter 01, a name, or an anonymous function, whatever its body has, because it changes nothing that the program shows. For any other statement or value in the body of a `fn`, also of one that is not `main`, `barvak run` generates nothing and ends with exit code 1. It gives one error for each, in the order of the file and in the form of the errors that it prints today, `<file>:<line>:<column>: <message>`, which says that it cannot run it yet. The error is at the start of the statement, and what is inside that statement gives no other one; when only a value cannot run, such as the one of a `let`, it is at the start of the value. What it accepts is a closed list, so a statement or a value that a later task adds to the grammar gives this error too. A `const` and a `test` at the top level are ignored, as today (human decision of 2026-12-26)."]),
    ("G-OPS", "Grammar: operators with precedence", ["S-FLOW"],
     ["FR-1: All operators of chapter 03 with the exact precedence and associativity table, including `//`, `in` and `not in`; and the assignment `name = value` and the compound assignments `+=`, `-=`, `*=`, `/=`, `//=` and `%=` as statements (RFC 0016). The value of an assignment ends as the one of a `let` does, also with the block of an anonymous function. The symbols that this task adds to the grammar are also added to the rule `OtherToken` (barvak-lang/barvak#40), and to any rule of barvak-lang/barvak#33 that reads the tokens of a wrong form, so that a wrong `test`, `expect` or short body that has them still gives one error.",
      "FR-2: Parenthesized expressions, calls, member access, indexing. An argument of a call is a value, with a name before it or without one: `name=value`, where the name is the rule `MemberName`. The grammar accepts them in any order, and after anything that can be called or not: barvak-lang/barvak#42 gives those errors. One comma is allowed after the last argument of any call, also of one with a dot. A second one is one error, at that comma (chapter 04, barvak-lang/spec#22; human decision of 2026-12-26). The grammar accepts any value as a statement, such as `delays.append(5)` (RFC 0017) or `visit_count + 1`: barvak-lang/barvak#132 gives the error for one that is not used. `print` is a keyword only while the provisional rule `PrintCall` of the walking skeleton exists. The change that replaces `PrintCall` with these calls also removes `'print'` from the rule `MemberName` (barvak-lang/barvak#130); if not, `print` stays reserved, which chapter 01 does not say (human decision of 2026-12-24). Until barvak-lang/barvak#47, a call of `print` whose only argument is a text literal with no name, also with a comma after it, takes the place of `PrintCall` in the closed list of FR-4 of barvak-lang/barvak#33, and the generator writes it as it writes `PrintCall` today. Everything else that this task adds to the grammar gives the error of that FR-4 in the body of a `fn`: any other call, an assignment, another value as a statement, and a `let` whose value has an operator, parentheses, a call, a dot or an index. For a call of `print` with other arguments, the error is at the start of the statement (human decision of 2026-12-26).",
      "FR-3: Each of these is one error, which says what to write, at the place given here (human decision of 2026-12-26):\n  - a second operator of level 5 with no parentheses, at that operator, and only once in a longer chain; it suggests `and` between two comparisons, or parentheses;\n  - a `not` that is an operand of an operator of levels 1 to 5, at `not`; it suggests parentheses;\n  - a `-` before a number literal that is followed by a dot and an operation, such as `-5.abs()`, at `-`; it suggests `(-5).abs()` or `-(5.abs())` (barvak-lang/spec#21; human decision of 2026-12-24);\n  - `++` and `--`, at the symbol; after a value and with nothing after them, they suggest `+= 1` and `-= 1`; in any other place, `--` suggests `- -` (chapter 01);\n  - `**`, at its first `*`; a unary `+`, at `+`; `is`, at that word, which suggests `is_none()`; and a conditional expression, at its `if`;\n  - `=` or a compound assignment inside an expression, at that symbol; `=` suggests `==`, and in the value of another assignment, such as `visit_count = last_count = 3`, it suggests two statements. In an argument, `name=value` is a named argument, and for any other `=` the error of the parser at `=` is enough;\n  - the left side of an assignment that is not a name, at its start; for an item it suggests `replace` or `put` (RFC 0017), and for a field it says that a field cannot be changed (chapter 05);\n  - a second comma after an argument, or a comma with no argument before it, at that comma;\n  - a line that ends with an operator, outside brackets, at the end of that line, also when the next line has more indentation; it suggests parentheses (chapter 01, \"Line continuation\");\n  - a comment written with `//` or `/*`, outside brackets, at the symbol where the comment starts, as the only error that the comment gives; it suggests `#` (chapter 01), and after a value it also says that what follows is not valid as a division. `/*` is always a comment. A `//` is one when it starts a line, or when, read as a division, there is a mistake at it or after it on its line: `print(\"late\")    // the visit is late`, `pass    // weeks`, `test \"a visit\":    // weeks`, and the second `//` of `day_count // 7    // the first week`. `let total: int = 3    // weeks` is a division, so it has no error here, and neither does a valid division whose second value continues inside brackets on the next lines. When the rest of the line has another form of this list, the error is the one of the comment, except when an operator at the end of the line has no second value: `let total: int = 3 //` and `day_count // 7 +` have the error of the item before."]),
    ("G-FLOW", "Grammar: if / elif / else and match", ["S-FLOW"],
     ["FR-1: if / elif / else blocks, which can be `pass`. `pass` is one rule of the grammar for barvak-lang/barvak#33, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#38 and barvak-lang/barvak#40: the first of these tasks that is done adds it, with the error for `pass` next to another statement (RFC 0017).",
      "FR-2: match as a statement and as an expression, with the patterns of RFC 0016: several codes in one case, `none`, typed bindings and the wildcard `_`. The binding form is tried before the bare name. `pass` can be the block of a case of the statement; in the expression it is an error that says that each case gives a value (RFC 0017)."]),
    ("G-LOOPS", "Grammar: for … in, while, break, continue, return", ["S-FLOW"],
     ["FR-1: `for item: Type in collection:` and `while condition:` blocks, which can be `pass`; break, continue, return. `pass` is one rule of the grammar for barvak-lang/barvak#33, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#38 and barvak-lang/barvak#40: the first of these tasks that is done adds it, with the error for `pass` next to another statement (RFC 0017)."]),
    ("G-COLL", "Grammar: collection literals and access", ["S-TYPES"],
     ["FR-1: List `[a, b]`, map `{key: value}`, set literals as defined in chapter 02. Indexing, `in`, and the error for an assignment to an item belong to barvak-lang/barvak#34 (human decision of 2026-12-26). The symbols that this task adds to the grammar are also added to the rule `OtherToken` (barvak-lang/barvak#40), so that a wrong `test` or `expect` that has them still gives one error."]),
    ("G-ERR", "Grammar: error declarations, raises and try / except / finally", ["S-ERR"],
     ["FR-1: `error Name(field: Type)`, also with no fields, `error Name()`; `raise` with any value; `raises A, B` in signatures, try / except Name as binding / finally. In `raises` and `except`, an error can also be `module.Name` (chapter 06). The blocks of `try`, `except` and `finally` can be `pass`. `pass` is one rule of the grammar for barvak-lang/barvak#33, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#38 and barvak-lang/barvak#40: the first of these tasks that is done adds it, with the error for `pass` next to another statement (RFC 0017).",
      "FR-2: require and ensure statements."]),
    ("G-MOD", "Grammar: imports between .bvk files", ["S-MOD"],
     ["FR-1: The import forms of chapter 06, and no others, only at the top level and before every other declaration. The parts of a path, the names and the names after `as` are identifiers, so a keyword there is an error of syntax.",
      "FR-2: Each import line refers to what it imports. A path refers to the file that it names from the source root, and each name of a `from` import refers to a declaration at the top level of that file. The source root is a value that the resolution receives; barvak-lang/barvak#137 calculates it for the commands. A name that the file only imports is not a declaration of it, and a declaration of another file is never found. What can be imported is one rule of the grammar, `Declaration`, to which barvak-lang/barvak#32, barvak-lang/barvak#38 and barvak-lang/barvak#113 add theirs; a `test` is not in it.",
      "FR-3: Each wrong form of an import that chapter 06 lists gives one error, which says what to write."]),
    ("G-TEST", "Grammar: test blocks with expect", ["S-TEST"],
     ["FR-1: `test \"description\":` blocks and `expect` statements as defined in chapter 07. A block has one or more statements. The statements are one rule of the grammar, which the other grammar tasks extend, and `expect` is one of them: the grammar accepts it in every block of statements, and barvak-lang/barvak#44 gives the error for one outside a `test`. The body of a `fn` does not change here (barvak-lang/barvak#33). A `test` is not in the rule `Declaration`, because it cannot be imported (chapter 06). The blocks of `test` and `expect Name:` can be `pass`. `pass` is one rule of the grammar for barvak-lang/barvak#33, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#38 and barvak-lang/barvak#40: the first of these tasks that is done adds it, with the error for `pass` next to another statement (RFC 0017).",
      "FR-2: Each of these is one error, which says what to write (human decision of 2026-12-24): a `test` with no description, or with one that is not one text literal; a `test` with parameters, a result or `raises`; a `test` or an `import` in the block of a `test` or of an `expect`; `expect` with a condition, also when it is only a name or a call, which suggests `ensure`; `expect … raises Name`; `expect` with more than one name; and `expect Name as failure:`. For an `import`, the message is the one of barvak-lang/barvak#39, and a reference with no target is not counted."]),
]
G_MOD_AC = ["AC-1: Parser tests cover the five forms of an import, a list where only some names have `as`, several imports in one file, and a file that has only imports, with the declarations that the grammar has when this task is done. The complete examples of chapter 06 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
            "AC-2: Each of these errors of chapter 06 gives a diagnostic at the right line and column, tested with the declarations that the grammar has: `*`; parentheses around the list; a comma at the end of it; a path that starts with `.`; several modules in one `import`; a text in place of a name, as in the import of a `test`; an import after a declaration; an import inside a `fn`; and a call at the top level of a file. The first five give exactly one error each, without counting a reference with no target. The other invalid examples belong to barvak-lang/barvak#137, barvak-lang/barvak#42, barvak-lang/barvak#43 and barvak-lang/barvak#138.",
            "AC-3: Tests with several files, in memory and with a given source root, cover: a path with one part and one with two; a name with `as` and without it; two files that declare the same name, where each import finds its own; and a module that imports itself, which ends with no exception. These have no target: a path with no file, a path that is a directory, a name that only another file declares, and a name that the file only imports."]
G_TEST_AC = ["AC-1: Parser tests cover `test` and `expect Name:`, also `expect module.Name:` and an `expect` inside another one, with `pass` and with the statements that the grammar has when this task is done. The complete examples of chapter 07 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
             "AC-2: Parser tests cover each error of FR-2, with exactly one error at the right line and column, and with the declarations and statements that the grammar has when this task is done. For `expect` with a condition, they use `expect is_late` and `expect is_late(73)`. They also cover `pass` before and after another statement, in a `test` and in an `expect`; an `import` after a `test`, which is an error; and a `test` inside a `fn`, which gives an error at its position and can give others, because the body of a `fn` has no statements yet. `test \"late \" + \"reviews\":` and `expect image_count == 3` are tests of barvak-lang/barvak#38, because they need the symbols of barvak-lang/barvak#34 (human decision of 2026-12-24). The import of a `test` is done (barvak-lang/barvak#39). The other invalid examples of chapter 07 belong to barvak-lang/barvak#42 (with the call of a test), barvak-lang/barvak#43, barvak-lang/barvak#44 and barvak-lang/barvak#138."]
GRAMMAR_AC = {"G-MOD": G_MOD_AC, "G-TEST": G_TEST_AC,
              "G-DECL": ["AC-1: Parser tests cover each form of a type of FR-2, also one inside another; a `const` with each kind of literal of FR-3 and with a name; and a `let` with a literal and with a name, in a `test`. A test with two files covers the import of a `const`. The complete valid examples of chapter 02, and those of \"Literals\" of chapter 01, are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-26).",
                         "AC-2: Parser tests cover each error of FR-4 and each date literal of chapters 01 and 02 whose text is not valid, with exactly one error at the right line and column; a block here is the one of a `test`. A wrong `test` or `expect` with the new symbols gives only the error of barvak-lang/barvak#40, at its position: `test \"a visit\"(delays: list[int], reviewer: str? = none):`, `expect delays[0]` and `expect is_late(hours=73)`. A declaration with no value, `pass` as a value and `mapping[str, int]` as a type each give an error at the right position. Each invalid text and number of \"Literals\" of chapter 01, as the value of a `const`, keeps the position of FR-8 of barvak-lang/barvak#130; the parser can give another error on the same line. The other invalid examples of chapters 01 and 02 belong to other tasks: barvak-lang/barvak#30 and barvak-lang/barvak#130 (done), barvak-lang/barvak#33 to barvak-lang/barvak#38, barvak-lang/barvak#42 to barvak-lang/barvak#44, barvak-lang/barvak#113, barvak-lang/barvak#114, barvak-lang/barvak#132, barvak-lang/barvak#136 and barvak-lang/barvak#138."],
              "G-OPS": ["AC-1: Parser tests cover each form of the operators and assignments of chapter 03, with the statements that the grammar has when this task is done. For every pair of operators, and for each operator with `not`, `-`, a call, a dot and an index, a test compares the syntax tree with the table of chapter 03. They also cover each form of a call of chapter 04: with no arguments, with and without names, with a comma after the last argument, with `module.name` and with a dot; and `print` after a dot and as the name of an argument. The output has no warning of Langium about a rule that is ambiguous. The complete examples of chapter 03 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
                        "AC-2: Parser tests cover each error of FR-3, with exactly one error at the right line and column. They include the lines of chapters 01 to 05 that have those errors. Where the line has a statement that the grammar does not have yet, such as `return`, its value is tested in a `let`; `if visit_count = 3:` belongs to barvak-lang/barvak#35. Each symbol of FR-1 is also tested in a wrong `test` and in a wrong `expect`, with exactly one error, the one of barvak-lang/barvak#40. The other errors of chapter 03 belong to barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#42, barvak-lang/barvak#45 and barvak-lang/barvak#132. A comment with `//` is tested at the start of a line, and after a `print`, a `let`, a `const`, a `pass`, an `import` and the headers of a `fn` and of a `test`; after the last four, also with one word, such as `// weeks`. One with `/*` is tested at the start of a line and after a `let`. `let week: int = day_count // 7    // the first week` has one error, at the second `//`. `let total: int = 3    // weeks`, and a division whose second value is in brackets over several lines, have none.",
                        "AC-3: The snapshots of `examples/hello` do not change, and `barvak run examples/hello/hello.bvk` prints `Hello, Barvak!`. The tests of `packages/cli` for FR-4 of barvak-lang/barvak#33 use `let total: int = 1 + 2` and `print(5)` in place of each `expect`, because barvak-lang/barvak#138 and barvak-lang/barvak#44 make that `expect` an error of the compiler.",
                        "AC-4: A mistake that gives one error before this task still gives one, at the same line and column, unless FR-3 gives another place. The tests of `packages/language` change only where they read `PrintCall`, where they expect `print` to be a keyword, or where they use a value alone as a wrong statement."],
              "G-FLOW": ["AC-1: Parser tests cover each form of `if` and `match` of chapter 03, with the statements that the grammar has when this task is done. The complete examples of chapter 03 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
                         "AC-2: Every invalid example of chapter 03 whose error is in the form of `if` and `match` produces a syntax diagnostic at the right position. The other errors belong to barvak-lang/barvak#42, barvak-lang/barvak#45 and barvak-lang/barvak#132. The line `case booked: fn(hours: int) -> int: hours` is tested in barvak-lang/barvak#38, because it also needs barvak-lang/barvak#33 (human decision of 2026-12-26). The line `if visit_count = 3:` is here too, with exactly one error, at `=`, which suggests `==` (barvak-lang/barvak#34; human decision of 2026-12-26). A `match` expression whose cases do not have 4 spaces more than its line is one error too (chapter 01, \"Block headers and indentation\")."],
              "G-LOOPS": ["AC-1: Parser tests cover each form of `for`, `while`, `break`, `continue` and `return` of chapter 03, with the statements that the grammar has when this task is done. The complete examples of chapter 03 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
                          "AC-2: Every invalid example of chapter 03 whose error is in the form of `for`, `while`, `break`, `continue` and `return` produces a syntax diagnostic at the right position. The other errors belong to barvak-lang/barvak#42, barvak-lang/barvak#45 and barvak-lang/barvak#132. A `for` whose variable has no type (chapter 02) is here too."],
              "G-FUNC": ["AC-1: Parser tests cover each form of a declaration of chapter 04 and of an anonymous function of chapter 02, with the types, values and statements that the grammar has when this task is done: with no parameters and with several, with default values, over several lines, with a comma after the last parameter, and with `none` and a function type as the result. An anonymous function is tested with both bodies, as the value of a `let` and of a `const`, inside another one, and as a default value with a short body. `pass` is tested as both indented bodies. The output has no warning of Langium about a rule that is ambiguous. The complete examples of chapter 04 are parser tests of barvak-lang/barvak#38 (human decision of 2026-12-24).",
                         "AC-2: Parser tests cover each error of FR-3, with exactly one error at the right line and column, and with a body that the grammar has when this task is done, such as `pass`. They include the headers of the invalid examples of \"Form\" and \"Where a function is declared\" of chapter 04. The block inside brackets is tested in a default value. The header with no block is tested for a `fn`, a `test` and an anonymous function, each before a `fn`, and for a `fn` also before a `const` and a `test` and at the end of the file. The other invalid examples of chapter 04 belong to barvak-lang/barvak#34 (a second comma after the last argument), barvak-lang/barvak#42, barvak-lang/barvak#43, barvak-lang/barvak#132 and barvak-lang/barvak#136.",
                         "AC-3: An `import` and a `test`, before, between and after the statements of a `fn` and of every other kind of block that the grammar has when this task is done, give exactly one error each, at its position, without counting a reference with no target. This includes an `import` with a wrong form, such as `from slots import *`. A reserved keyword in place of a name in an import belongs to barvak-lang/barvak#141.",
                         "AC-4: A test of `packages/codegen-rust` covers a `fn` with two `print` and, between them, a `let` with a literal, one with a name and one with an anonymous function whose body has a `print`; and a `fn` with only `pass`. The snapshots of `examples/hello` do not change, and `barvak run examples/hello/hello.bvk` prints `Hello, Barvak!`. A test of `packages/cli` covers a `fn` that is not `main` with two `expect` in its body: each one gives the error of FR-4 at its line and column, the exit code is 1, and no file is generated. An `expect` in a `test` does not give that error."]}
# What a grammar task leaves out, and its files when they are not only the grammar and the parsing tests.
GRAMMAR_OUT = {"G-OPS": ["The literals of `list`, `map` and `set` (barvak-lang/barvak#37). `match` as a value (barvak-lang/barvak#35). `raise` in an expression (barvak-lang/barvak#38). The arguments and the types of a call and of an operator (barvak-lang/barvak#42). What a name refers to (barvak-lang/barvak#138). A value that is not used, and which names can be changed (barvak-lang/barvak#132). A bracket that is never closed. Anything not listed above."],
               "G-FUNC": ["Calls and parentheses (barvak-lang/barvak#34). `return` as a statement (barvak-lang/barvak#36). `raises` (barvak-lang/barvak#38). An `expect` in a `fn`, which the grammar accepts (barvak-lang/barvak#44). Repeated names (barvak-lang/barvak#43). The rules of `main` and the end of a function (barvak-lang/barvak#132). Anything not listed above."],
               "G-DECL": ["What a name in a type or in a value refers to (barvak-lang/barvak#138). If the value has the type written (barvak-lang/barvak#42). Protected names and names that are already visible (barvak-lang/barvak#43). Code generation (barvak-lang/barvak#47): `barvak run` ignores a `const`. Anything not listed above."],
               "G-TEST": ["What the name of an `expect` refers to: here it is a text, and barvak-lang/barvak#138 makes it a reference. The rules of chapter 07 that need more than the form, such as an empty or repeated description (barvak-lang/barvak#44). Running the tests (barvak-lang/barvak#47, barvak-lang/barvak#49): `barvak run` ignores them. Anything not listed above."],
               "G-MOD": ["The use of an imported name in the rest of the file (barvak-lang/barvak#138). The source root, the loading of the imported files by the commands, and the final messages for a path or a name with no target (barvak-lang/barvak#137): until then, `barvak run` of a file with an import gives an error. Anything not listed above."]}
GRAMMAR_FILES = {"G-OPS": ["packages/language/src/barvak.langium",
                           "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-3)",
                           "packages/language/src/barvak-module.ts and packages/language/src/indentation-token-builder.ts (only if AC-4, or a comment with `//` or `/*`, needs them)",
                           "packages/language/test/parsing/*.test.ts",
                           "packages/language/test/lexing/*.test.ts (where they read `PrintCall`, or expect `print` to be a keyword)",
                           "packages/codegen-rust/src/generator.ts and packages/codegen-rust/test/generate.test.ts (the call of `print`)",
                           "packages/cli/test/*.test.ts (the error of FR-4 of barvak-lang/barvak#33)"],
                 "G-FUNC": ["packages/language/src/barvak.langium",
                            "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-3)",
                            "packages/language/test/parsing/*.test.ts",
                            "packages/language/test/lexing/indentation.test.ts and packages/language/test/lexing/source-file.test.ts (only where they read the body of a `fn` as one `print`)",
                            "packages/codegen-rust/src/generator.ts and packages/codegen-rust/test/generate.test.ts (FR-4)",
                            "`packages/cli/src/*.ts` and `packages/cli/test/*.test.ts` (the error of FR-4)"],
                 "G-DECL": ["packages/language/src/barvak.langium",
                            "packages/language/src/date-literal.ts (new; the valid texts of FR-3)",
                            "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-3 and FR-4)",
                            "packages/language/test/parsing/*.test.ts",
                            "packages/language/test/linking.test.ts (the import of a `const`)",
                            "packages/language/test/lexing/characters.test.ts (one test uses `?` as a character that is not allowed: it uses another one, such as `$`)",
                            "packages/language/test/lexing/indentation.test.ts and packages/language/test/lexing/source-file.test.ts (only if they still read the first element of a file as a `fn`)"],
                 "G-TEST": ["packages/language/src/barvak.langium",
                            "packages/language/src/barvak-scope.ts (only where it reads every element of a file as a declaration that can be imported)",
                            "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-1 and FR-2)",
                            "packages/language/test/parsing/*.test.ts (in imports.test.ts, five tests use `test` as a keyword in an import: they use another keyword, such as `rule`; human decision of 2026-12-24)",
                            "packages/language/test/lexing/indentation.test.ts and packages/language/test/lexing/source-file.test.ts (only where they read the first element of a file as a `fn`)"],
                 "G-MOD": ["packages/language/src/barvak.langium",
                           "packages/language/src/barvak-scope.ts (new; FR-2)",
                           "packages/language/src/barvak-module.ts (registers it)",
                           "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-3)",
                           "packages/language/test/parsing/*.test.ts",
                           "packages/language/test/linking.test.ts (AC-3; it has only a `todo` today)"]}
GRAMMAR_VERIFY = {"G-OPS": r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1 to AC-4: exit=0
node packages/cli/bin/cli.js run examples/hello/hello.bvk   # AC-3: the last line is "Hello, Barvak!"; needs cargo""",
                  "G-FUNC": r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1 to AC-4: exit=0
node packages/cli/bin/cli.js run examples/hello/hello.bvk   # AC-4: the last line is "Hello, Barvak!"; needs cargo"""}
for key, title, spec_dep, fr in GRAMMAR:
    task(key, "barvak", "v0.1.0-alpha", "E-GRAMMAR", title, ["type:feature", "area:grammar"],
         size="M", priority="High",
         blocked_by=["C-INDENT", "C-LEXICAL", *spec_dep]
                    + (["G-TEST"] if key == "G-DECL" else ["G-DECL"] if key in ("G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-VALUESET") else [])
                    + ({"G-OPS": ["G-FUNC"], "G-FLOW": ["G-OPS"], "G-VALUESET": ["S-RULEEX"]}.get(key, []))
                    + (["S-RULEEX", "G-DECL", "G-FUNC", "G-OPS", "G-FLOW", "G-LOOPS", "G-COLL", "G-TEST", "G-MOD", "G-VALUESET"] if key == "G-ERR" else []),
         context="Implements the syntax exactly as written in the referenced specification chapter.",
         fr=fr,
         ac=GRAMMAR_AC[key] if key in GRAMMAR_AC else ["AC-1: Every valid example of the referenced chapter parses without diagnostics (parser test per example).",
             "AC-2: Every invalid example of chapter 05 whose error is in the form of a declaration, `raise`, `raises`, `try`, `require` or `ensure` produces a syntax diagnostic at the right position. The other errors belong to barvak-lang/barvak#42, barvak-lang/barvak#44 and barvak-lang/barvak#132." if key == "G-ERR" else "AC-2: Every invalid example of the chapter produces a syntax diagnostic at the right position."]
            + (["AC-3: The complete valid examples of chapters 02, 03, 04, 06 and 07, and those of \"Literals\" of chapter 01, parse without diagnostics too (parser test per example); barvak-lang/barvak#32, barvak-lang/barvak#33, barvak-lang/barvak#34, barvak-lang/barvak#35, barvak-lang/barvak#36, barvak-lang/barvak#39 and barvak-lang/barvak#40 leave them to this task (human decision of 2026-12-24). Two invalid lines of chapter 07 are tested here too, because they need the symbols of barvak-lang/barvak#34: `test \"late \" + \"reviews\":` and `expect image_count == 3`. Each gives only the error of barvak-lang/barvak#40, and the second one suggests `ensure`. Three more invalid lines are tested here, because each one needs two tasks: the block inside brackets of \"Line continuation\" of chapter 01, as an argument (barvak-lang/barvak#33 and barvak-lang/barvak#34); `fn check_delay(delay_hours: int)` of chapter 02, with `raises` on the next line and no result; and `case booked: fn(hours: int) -> int: hours` of chapter 03, whose error suggests parentheses (barvak-lang/barvak#33 and barvak-lang/barvak#35). Each gives exactly one error (human decision of 2026-12-26)."] if key == "G-ERR" else []),
         scope_out=GRAMMAR_OUT.get(key, []),
         interfaces=GRAMMAR_FILES.get(key, ["packages/language/src/barvak.langium", "packages/language/test/parsing/*.test.ts"]),
         verify=GRAMMAR_VERIFY.get(key))

task("G-IMPORTWORD", "barvak", "v0.1.0-alpha", "E-GRAMMAR",
     "Grammar: one error for a keyword in an import, a let, a const or a fn", ["type:feature", "area:grammar"],
     size="S", priority="High", blocked_by=["G-TEST", "G-FUNC"],
     context="A reserved keyword in place of a name in an import can give several errors, because a keyword that starts a declaration makes the parser read one there. With barvak-lang/barvak#140, `import test` gives four errors, and five when another import follows; `import fn` gives two. Each task that adds a declaration to the grammar adds one more case (human decision of 2026-12-26). The name of a `let`, of a `const` or of a `fn` has the same problem. With barvak-lang/barvak#33, 10 of the 95 keywords, such as `test`, give two or three errors there with a simple type, and `let test: str = visit_type` is an invalid example of chapter 01. With a function type, none gives one error: `let rule: fn(int) -> int = fn(day: int) -> int: day` gives eight, because the parser reads a declaration at each `fn`. And the error does not say that the word is a reserved keyword. `fn model(first: int) -> int:` gives one error, which does not say it either (human decision of 2026-12-26).",
     fr=["FR-1: A reserved keyword in place of a name in an import (in the path, in the list of names or after `as`) gives exactly one error, at the keyword, which says that it is a reserved keyword. It covers every keyword of the rule `Keyword`.",
         "FR-2: When the name is missing before the `import` or the `as` of the line, as in `from import next_slot`, `import as visits` and `from slots import as other_slot`, there is still only one error, at that keyword, and it says that a name is missing.",
         "FR-3: A reserved keyword in place of the name of a `let`, of a `const` or of a `fn` gives exactly one error, at the keyword, which says that it is a reserved keyword and that the name must be another one, as the error of a parameter does (barvak-lang/barvak#33). It covers every keyword of the rule `Keyword`, with any type and any value that the grammar has when this task is done: also a function type, and an anonymous function with a short body or with a block (human decision of 2026-12-26)."],
     ac=["AC-1: A test takes the list of keywords from the rule `Keyword` of the grammar, so that a keyword added later is covered too. For each one, it checks exactly one error, at the keyword, with another import after it, in each of these places: the only part, the first part and the last part of the path of an `import`; the same in the path of a `from`; the only name, the first name and the last name of a list; and after `as`, of a module and of a name.",
         "AC-2: The keyword does not also give the error of a reference with no target. When it is in the path of a `from`, neither do the names of that import. The other references with no target are not counted.",
         "AC-3: Tests cover the three lines of FR-2; an import with two keywords, such as `from slots import test, fn`, which gives one error for each; and `import test` in the block of a `test`, which gives only the error of its place (barvak-lang/barvak#40).",
         "AC-4: The other wrong forms of an import keep their error and its position, and the output has no warning of Langium about a rule that is ambiguous. In `imports.test.ts`, only the tests with a keyword in place of a name change their message.",
         "AC-5: A test takes the list of keywords from the rule `Keyword` of the grammar. For each one, as the name of a `let` in a block and of a `const` at the top level, with another statement or declaration after it, it checks exactly one error, at the keyword, with each of these: a basic type and a literal; a function type and a name; a function type and an anonymous function with a short body; and a function type and an anonymous function with a block. The lines `let test`, `let class` and `let workflow` of \"Reserved keywords\" of chapter 01 are tested too. The same for each one as the name of a `fn` at the top level, with no parameters and with one, with another declaration after it.",
         "AC-6: The other wrong forms of a `let`, of a `const` and of a `fn` keep their error and its position. In the tests that exist, only those with a keyword in place of the name of a `let`, of a `const` and of a `fn` change their message or their number of errors."],
     scope_out=["The name of a file that is a keyword, such as `src/test.bvk` (barvak-lang/barvak#137). A keyword in place of any other name: the one of a parameter has its error (barvak-lang/barvak#33). A keyword used as a value. The word `print`, which is in the rule `Keyword` until barvak-lang/barvak#34: until then it gives this error too. Anything not listed above."],
     interfaces=["packages/language/src/barvak.langium (the rules of the imports, and the name of a `let`, of a `const` and of a `fn`)",
                 "packages/language/src/barvak-validator.ts and packages/language/src/parser-messages.ts (the errors of FR-1 to FR-3)",
                 "packages/language/src/barvak-module.ts and packages/language/src/barvak-scope.ts (only for AC-2)",
                 "packages/language/test/parsing/imports.test.ts",
                 "packages/language/test/parsing/declarations.test.ts and packages/language/test/parsing/functions.test.ts (FR-3), and the other tests of packages/language/test/parsing only where they expect the old error of a keyword as the name of a `let`, of a `const` or of a `fn`"],
     verify=r"""pnpm install && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-1 to AC-6: exit=0
d=$(mktemp -d); count() { printf '%s\n\nfn main() -> none:\n    print("Late")\n' "$1" > "$d/a.bvk"; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -c 'a\.bvk:'; }
for line in 'import test' 'import fn' 'import import' 'import scheduling.test' 'from test import next_slot' 'import as visits'; do echo "$(count "$line") $line"; done   # AC-1, AC-2, AC-3: prints 1 before each line
printf 'import test\n\nfn main() -> none:\n    print("Late")\n' > "$d/a.bvk"; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -c 'a\.bvk:1:8: .*reserved keyword'   # AC-1: prints 1
for line in 'const rule: int = 3' 'const test: fn(int) -> int = fn(day: int) -> int: day' 'const fn: fn(int) -> int = fn(day: int) -> int: day'; do echo "$(count "$line") $line"; done   # AC-5: prints 1 before each line
block() { printf 'test "a visit":\n    %s\n\nfn main() -> none:\n    print("Late")\n' "$1" > "$d/a.bvk"; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -c 'a\.bvk:'; }
for line in 'let test: str = "late"' 'let rule: fn(int) -> int = fn(day: int) -> int: day' 'let fn: fn(int) -> int = fn(day: int) -> int: day'; do echo "$(block "$line") $line"; done; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -c 'a\.bvk:2:9: .*reserved keyword'   # AC-5: prints 1 before each line, and 1
count $'fn model(first: int) -> int:\n    pass'; node packages/cli/bin/cli.js run "$d/a.bvk" 2>&1 | grep -c 'a\.bvk:1:4: .*reserved keyword'   # AC-5: prints 1 and 1
count $'fn test() -> none:\n    pass'   # AC-5: prints 1
git fetch -q origin && git diff --name-only origin/develop...HEAD   # only the files of Interfaces""")

epic("E-VALID", "barvak", "v0.1.0-alpha",
     "Epic: Semantic validation (v0.1)", ["area:validation", "area:types"],
     goal="Reject every ill-typed or ambiguous program before it runs.",
     scope=["Type checking", "Explicit types and identifier rules", "raises checking", "match exhaustiveness"],
     exit_criteria=["All invalid examples of chapters 02–06 are rejected with clear diagnostics"])

VALID = [
    ("V-TYPES", "Type checker: assignability, none-safety and collections",
     ["G-DECL", "G-FUNC", "G-OPS", "G-COLL", "G-FLOW", "G-LOOPS", "G-ERR", "V-NAMES", "S-WHILEKNOWN"],
     ["FR-1: Type of every expression computed; assignment, argument and return compatibility checked per chapter 02, with the types of each operator and `int` with `float` as RFC 0016 defines them, and the types of the date and time literals and of the operations that change a collection as RFC 0017 defines them. A condition and the operands of `and`, `or` and `not` are `bool`; the variable of a `for` has exactly the type of the items or keys; and chapter 03 (barvak-lang/spec#21) says which form of `return` a function accepts. A visible name of the wrong kind is an error: a declaration that is not a type used as a type, a name that is not a value set in `Code[…]`, and a type, an error or a value set used as a value. A name with an error of barvak-lang/barvak#138 has no type, and gives no second error.",
      "FR-2: The rules of \"Absent values\" of RFC 0016: where a value is known to be present, and reading a `T?` as a `T` anywhere else is an error; errors for `== none` and `!= none`, for `==` and `!=` between two `T?` with none known to be present, for `==`, `!=` and `in` on a type that contains a `T?`, and for a `T?` in the items of a `set` or the keys of a `map`. After an `expect`, the names assigned in its block are not known to be present, as after a `try` (FR-3 of chapter 07, barvak-lang/spec#25).",
      "FR-3: The calls of chapter 04 (barvak-lang/spec#22, FR-4 and FR-5): the errors of matching arguments with parameters, also an argument without a name after a named one, named arguments where there are none, what can be called, and a call that gives `none` used as a value. The name of a declared `fn` used as a value is an error (chapter 02)."]),
    ("V-CHANGES", "Validator: changes to variables and collections",
     ["V-TYPES", "G-FLOW", "G-LOOPS", "G-ERR"],
     ["FR-1: Which names can be changed (RFC 0017): an operation that changes a collection, `name = value` or a compound assignment on a name that is not a `let` variable is an error that suggests a copy. This covers a `const`, a parameter, the variable of a `for`, a name bound by `case` or by `except ... as`, and a captured variable. An operation on a `T?` that is not known to be present is an error that suggests `is_none()`.",
      "FR-2: An operation that changes a collection is a statement on a name (RFC 0017): using it as a value, or on an item, a field, a literal or the result of a call, is an error that suggests what to write. An operation of another type suggests the right one, such as `add` for `append` on a `set`.",
      "FR-3: A statement in the block of a `for`, at any depth, that changes the variable the `for` goes through is an error that suggests a copy before the loop (RFC 0017).",
      "FR-4: In a function that returns a value, every path that reaches the end without a `return` is an error, with `pass` or without it (RFC 0017; human decision of 2026-12-23). An `if` without `else` has such a path; a path that ends in `raise` is valid. When the function returns a `T?`, the error suggests `return none`, which the compiler never adds. When it returns a `T`, the error says which path has no `return`, and suggests to add it or to change the type to `T?` if the value can be missing. A `while true` with no `break` that leaves that loop never reaches the end, so it needs no `return` after it. This is only for `true` written literally, with or without parentheses around it: any other condition can end the loop (human decision of 2026-12-23). All of this holds also for the indented block of an anonymous function that returns a value: a `return` in it does not count for the function around it, and the error is on its own `fn` (human decision of 2026-12-24).",
      "FR-5: These are errors (chapter 03, barvak-lang/spec#21): a `break` or a `continue` with no loop around it in the same function, and an expression used as a statement that is not the call of a function or an operation that changes a collection. For an error that is built there and not raised, such as `UnitClosed(\"radiology\", 3)`, the message suggests `raise` (FR-4 of chapter 05, barvak-lang/spec#23).",
      "FR-6: Every `fn main` is `fn main() -> none`, with no `raises` (FR-8 of chapter 04, barvak-lang/spec#22)."]),
    ("V-RULES", "Validator: explicit types and descriptive identifiers",
     ["G-DECL", "G-FUNC", "G-FLOW", "G-LOOPS", "G-ERR", "G-MOD", "G-VALUESET", "V-NAMES"],
     ["FR-1: A quick fix for the error of a missing type, which inserts the inferred type. The error itself belongs to the grammar tasks: barvak-lang/barvak#32 for `let` and `const`, barvak-lang/barvak#33 for a parameter and the result, barvak-lang/barvak#36 for the variable of a `for`, and barvak-lang/barvak#38 for a field.",
      "FR-2: Single-letter identifiers are an error (RFC 0002).",
      "FR-3: Declaring or importing a name of the list of v0.1 in chapter 02, or one of the standard namespaces, is an error, as FR-5 of chapter 01 sets it (barvak-lang/spec#19). It covers every declaration that FR-5 names, and an import under its own name or after `as`. The list is in one place in the compiler: barvak-lang/barvak#138 creates it with the basic types and the built-in functions, and this task adds the standard namespaces.",
      "FR-4: A built-in name that is not in that list never causes an error: the module uses its own name, and the compiler gives a warning, at the declaration or the import, that suggests another name.",
      "FR-5: Declaring or importing a name that is already visible is an error, as FR-11 of chapter 02 sets it (barvak-lang/spec#20), also in an inner block or an anonymous function; the error gives the line of the first declaration. A top-level name is visible in the whole file, also above its line; a `let` exists from the next statement to the end of its block, and using it before is an error."]),
    ("V-RAISES", "Validator: raises checking",
     ["G-ERR", "V-TYPES", "G-TEST"],
     ["FR-1: Every error that can escape a function is declared in its raises clause or handled; undeclared escapes are errors.",
      "FR-2: Nothing leaves a `finally`, as FR-3 of chapter 05 sets it (barvak-lang/spec#23). A `raise`, a `return`, or a `break` or `continue` of a loop outside the `finally` is an error, also where the `try` has no error on its way. So is a call in it that can raise an error that the `finally` does not handle with its own `try`, even when the function declares that error in its `raises`.",
      "FR-3: The rules of chapter 07 on tests (barvak-lang/spec#25). An error that escapes a `test` is not an error of the compiler. These are errors: an `expect` whose name is not an `error`; an `expect` outside a `test`, or in an anonymous function; a `return` in a `test`, except in the body of an anonymous function; a `break` or a `continue` that leaves the block of an `expect`; and a description that is empty, has only spaces or is repeated in the file. A name that nothing declares has only the error of barvak-lang/barvak#138.",
      "FR-4: The rules of chapter 05 on errors (barvak-lang/spec#23, FR-1 and FR-4 to FR-7). These are errors: a field of a type that is not allowed; arguments that do not fit the fields of an error; a `raise` whose value is not an error; a name in `raises` or `except` that is not an `error`, or is repeated; and an `except` for an error that cannot leave the body of its `try`, also when an inner `try` handles that error or an `expect` stops it. An error that leaves an `except` or a `finally` of an inner `try` counts as one that can leave the body, so the outer `except` for it gives no error (human decision of 2026-12-24). A name that nothing declares has only the error of barvak-lang/barvak#138.",
      "FR-5: The condition of `require` and `ensure` is a `bool` (barvak-lang/spec#23, FR-2)."]),
    ("V-MATCH", "Validator: match exhaustiveness",
     ["G-FLOW", "V-TYPES"],
     ["FR-1: match must cover every case, and the diagnostic lists the missing ones. A match over codes names every code, with no wildcard; the wildcard is only for a `T?` when no case names a code. A repeated case, a case that can never match and a match with only a wildcard are errors (RFC 0016). A name known to be present is matched as a `T` (FR-10 of chapter 03, barvak-lang/spec#21). A name in a `case` that is not a code of the value set is an error (chapter 03, \"Values and patterns\")."]),
    ("V-LITERALS", "Validator: codes by name, collection literals and constants",
     ["V-TYPES", "V-VALUESET", "V-RULES"],
     ["FR-1: A name read as a code (FR-9 of chapter 02, barvak-lang/spec#20). Where a `Code[ValueSet]` or a `Code[ValueSet]?` is expected, a bare name that is a code of that value set is that code, also when the value set is not imported. When a name of the program that is the same is also visible there, it is an error that suggests to rename it. A bare name of a code anywhere else is an error that says which value sets of the file have it. A bare name that is not a code of the value set expected, and that nothing declares, is an error that names the value set. It replaces the error of barvak-lang/barvak#138: one mistake gives one error.",
      "FR-2: A collection literal where no type is expected, such as `[1, 2].length()`, is an error that suggests a `let` with its type. `[]` where a `nonempty` is expected is an error (FR-10 of chapter 02).",
      "FR-3: Two keys of a `map` literal, or two items of a `set` literal, that are written with the same literal, code or constant are an error, which points to the second one and gives the line of the first. Two that are written differently give no error here, also when they are equal, except in a `const` (FR-4).",
      "FR-4: The value of a `const` is a constant value, as FR-11 of chapter 02 defines it. These are errors: a call, a function value, `+` on texts and the name of a variable; constants that need each other, with their names in the message; and a value that would stop the program, such as `1 // 0`, an `int` that overflows or a `map` literal with two equal keys. To check it, the compiler calculates the value with the rules of the program: 64-bit `int` (RFC 0010), the operators of RFC 0016 and the equality of dates and times of RFC 0014. A default value is a constant value too, with the same errors, and the parameters after one with a default have a default (FR-3 of chapter 04, barvak-lang/spec#22)."]),
    ("V-MODULES", "Validator: modules and imports",
     ["G-MOD", "V-NAMES"],
     ["FR-1: The files of the program (FR-3 of chapter 06, barvak-lang/spec#24). One function gives the root of the project, when there is one, the source root and the files of the program for the path that a command receives, a file or a directory, with the search of `barvak.toml` that FR-3 sets for a file, and `barvak run` uses it; `barvak check` and `barvak test` do not exist yet, and barvak-lang/barvak#49 connects them. An import whose path has no `.bvk` file is an error that says which file was looked for, also when the path is a directory. For `from scheduling import slots`, when `scheduling` is a directory, the error suggests `import scheduling.slots`. The errors of this task replace the ones that Langium gives for a reference with no target: one mistake gives one error. A symbolic link to a directory is never followed, so its files are not part of the program, and an import that needs them is an error. A symbolic link to a `.bvk` file counts as a file with the name of the link. The links to directories in the path received are resolved first, as FR-3 of chapter 06 says.",
      "FR-2: The names of those files, and of no others (FR-4 of chapter 06). These are errors: a file or a directory whose name a program cannot declare, reported at the start of the file, with a name that is valid when one can be suggested; a file with the same name as a directory in the same place, when that file is of the program and the directory has files of the program, directly or in a directory inside it; and an import whose upper and lower case differ from the names of the directories and of the file, on every operating system.",
      "FR-3: What can be imported (FR-6 of chapter 06). A code, a name that the module only imports and a name that it does not have are errors, with `from … import` and after the name of the module, as in `slots.next_slot`. For a name that the module only imports, the error names the module that declares it.",
      "FR-4: Circular imports (FR-8 of chapter 06). Each circle gives one error, at the import that closes it, with its modules in order, and suggests moving what they share to another module. The result does not depend on the order in which the files are read."]),
    ("V-VALUESET", "Validation: value sets and `Code[ValueSet]`",
     ["G-VALUESET", "G-DECL", "V-NAMES"],
     ["FR-1: Well-formed `valueset` declarations (URLs that match `absolute-URI` of RFC 3986, optional version), identity and exact equality, as RFC 0014 \"Coded values\" sets them.",
      "FR-2: Codes of a code system of the project are checked locally from v0.1; codes of external code systems are unverified, with a compiler warning (rule 6 of \"Coded values\"); codes of a `CodeSystem` from an installed FHIR package wait for v0.3 and are unverified, with a warning, before it."]),
]
for key, title, deps, fr in VALID:
    task(key, "barvak", "v0.1.0-alpha", "E-VALID", title, ["type:feature", "area:validation"],
         size="S" if key == "V-MODULES" else "M", priority="High", blocked_by=deps,
         context="Semantic rules from the v0.1 specification chapters." + (" barvak-lang/barvak#39 has the syntax of the imports and finds the names; this task has the rules of chapter 06 that need several files (human decision of 2026-12-24). The rule that an imported name must not be visible already belongs to barvak-lang/barvak#43, and the error for a name that is not visible to barvak-lang/barvak#138." if key == "V-MODULES" else "") + (" FR-3 to FR-6 of V-TYPES are this task since the split of 2026-12-23 (human decision)." if key == "V-CHANGES" else ""),
         fr=fr,
         ac=["AC-1: Validator tests cover each rule with a valid and an invalid case.",
             "AC-2: Diagnostics state the rule, the location and a suggested fix."]
           + (["AC-3: Tests cover each kind of declaration and both forms of import with a protected name; the warning of FR-4, with a built-in name added only for the test; and two value sets of one module that have a code with the same name, which is valid.",
               "AC-4: Tests of FR-5 cover each kind of name of the list in FR-11; a `let` with the name of a constant declared below it; a `let` used in its own value; and, as valid, two blocks that are not one inside the other with the same name, and a variable with the name of a field."] if key == "V-RULES" else [])
           + (["AC-3: Tests cover, as valid: a code whose value set is not imported; `[]` and `{}` with a type expected; a literal where a `T?` is expected; a `map` with the keys `1` and a constant that is 1, outside a `const`; a `const` with `[-5, 7 * 24]`; the `int` `-9223372036854775807 - 1`; and a constant that uses one declared below it. As invalid: each error of FR-1 to FR-4, `{-1: \"down\", -1: \"lower\"}`, that same `map` with `1` and the constant as the value of a `const`, two texts of one `instant` as keys in a `const`, and three constants that need each other."] if key == "V-LITERALS" else [])
           + (["AC-3: Tests of FR-2 cover each of these errors, and as valid a `break` and a `continue` of a loop inside the `finally`, and a call handled by a `try` inside it.",
               "AC-4: Tests of FR-4 cover, as invalid, an `except` for an error that nothing in the body raises, for one that an inner `try` handles, and for one raised in the block of an `expect`. As valid: an `except` for an error that an `except` of an inner `try` raises; one for an error that an inner `try` does not handle; and a `try` with a call inside an `expect` and the same call after it. For an error that leaves the `finally` of an inner `try`, the only error is the one of FR-2."] if key == "V-RAISES" else [])
           + (["AC-3: Tests with several files cover: a file whose neighbor with an invalid name is not imported, which gives no error, and the same directory received as a directory, which gives it; `src/` inside the directory received, and a directory without it; a directory with no `.bvk` file under its source root, which is an error; `src/scheduling/slots.bvk` received as a file, with an import of `src/labels.bvk`, which is valid when the project directory has a `barvak.toml` and an error when it does not, and in both cases a third file with an error that nobody imports gives none; two directories with a `barvak.toml`, one inside the other, where the nearest one counts; `tools/clean.bvk`, with `tools/` next to `src/`, received in a project with a `barvak.toml`, whose paths start at `tools/`; a file in a subdirectory of a project with a `barvak.toml` and no `src/`, whose paths start at the project directory; `src/scheduling` received as a directory in a project with a `barvak.toml`, where an import of `src/labels.bvk` is an error; a path received that goes through a symbolic link to a directory, with the same result as the real path; `scheduling.bvk` with `scheduling/slots.bvk`, and with only `scheduling/rooms/slots.bvk`; an import with another upper or lower case in the name of a directory; a symbolic link to a directory, whose files are not part of the program, and an import that needs one of them, which is an error; a symbolic link to a `.bvk` file, which is a module with the name of the link; a module that imports itself, a circle of three modules, and a circle made only by a `test`; and two modules that import a third one, which is valid."] if key == "V-MODULES" else [])
           + (["AC-3: Tests of FR-4 cover, for a function that returns a `T` and one that returns a `T?`: an `if` without `else`, a branch with only `pass`, a path with no `return` after a `for`, and a `while true` with a `break` of its own and no `return` after it. They also cover these valid cases, which give no error: an `if` / `else` where both paths have a `return`; a branch that ends in `raise`; a `match` where every case has a `return`; a `while true` with no `break` and with a `return` inside; the same with `while (true):`; and a `while true` whose only `break` leaves an inner loop. For an anonymous function with an indented block, they cover an `if` without `else`, which is an error; one where every path has a `return`, which is valid; and a function that returns a value whose only `return` is inside an anonymous function, which is an error."] if key == "V-CHANGES" else []),
         interfaces=(["packages/language/src/program-files.ts (new)"] if key == "V-MODULES" else ["packages/language/src/built-in-names.ts"] if key == "V-RULES" else []) + ["packages/language/src/validation/*.ts", "packages/language/test/validation/*.test.ts"]
                    + (["packages/cli/src/util.ts and packages/cli/src/run.ts (they load the files of the program)"] if key == "V-MODULES" else []))

task("V-NAMES", "barvak", "v0.1.0-alpha", "E-VALID",
     "Validator: names that are visible", ["type:feature", "area:validation"],
     size="M", priority="High", blocked_by=["G-ERR", "G-MOD"],
     context="Semantic rules from the v0.1 specification chapters. No task had the error for a name that is not visible, also for the names of one file. A human decided on 2026-12-24 that this task has it (D1 of the Ready review of barvak-lang/barvak#39, https://github.com/barvak-lang/barvak/issues/39#issuecomment-8047785708). barvak-lang/barvak#39 finds what each import line refers to; this task does it for every use of a name. It goes before the types (barvak-lang/barvak#42), the rules on names (barvak-lang/barvak#43) and the modules (barvak-lang/barvak#137), which need to know what each name is.",
     fr=["FR-1: Every use of a name refers to its declaration: a value, a call, the left side of an assignment, a type, `Code[…]`, `raises`, `raise`, `except` and `expect`. The rules are those of chapters 02 and 06: the names of the blocks around it, the declarations of the file and the imported names, in the whole file. No name of another file is visible without an import. The basic types and the built-in functions of the list in chapter 02, \"Built-in functions and protected names\", are visible in every file; the list is in one place in the compiler, and barvak-lang/barvak#43 uses it too. A standard namespace is not visible in v0.1. A parameter is visible in the default values of its function, where barvak-lang/barvak#136 gives the error. The names of an import with no target are visible, so their uses give no second error.",
         "FR-2: `module.Name` refers to a declaration of that module in a call, a constant, the value of an error, a type that is an error, `raises`, `raise`, `except`, `expect` and `Code[module.Name]`. The name of a module alone as a value, a type or a value set is an error.",
         "FR-3: A name that is not visible is one error, which replaces the one of Langium. It suggests the first of these that fits: (1) the name after `as`, when the file imports that declaration, or that module, with another name, as in `status` for `visit_status`; (2) `slots.next_slot`, when an imported module declares the name, or when the use has the whole path of an imported module, as in `scheduling.slots.next_slot`; (3) an import, when another file declares the name. When several fit in one step, it gives all of them: in (1) and (2) in the order of the imports, and in (3) in the order of the names of the modules (human decision of 2026-12-24). The files are the ones that are loaded; barvak-lang/barvak#137 decides which ones the commands load. A bare name used as a value that is a code of a value set of those files is left to barvak-lang/barvak#136. For `True`, `False` and `None`, when they are not visible, it suggests only `true`, `false` and `none` (chapter 01)."],
     ac=["AC-1: The invalid examples of \"The name of a module\", \"The names of a `from` import\" and \"Where a declaration has to be visible\" of chapter 06 give each error at its line, and the valid ones give none.",
         "AC-2: Tests with one file cover, as valid: a parameter, the variable of a `for`, a name bound by `case` and by `except … as`, and a variable of the function around, used inside an anonymous function; a declaration of the file used above its line; and a basic type and a built-in function of chapter 02, which need no import. As invalid: a name that nothing declares, as a value, a call, a type and the left side of an assignment, and in `Code[…]`, `raises`, `except` and `expect`; a variable used after the end of its block; and a variable of another function or of another `test`. A use of the names of an import with no target gives no error of this task.",
         "AC-3: Tests with several files cover each suggestion of FR-3, two that fit in the same step, and a module written with its whole path; two files that declare the same name, where each use finds its own; a bare name that is a code of a value set of the program, which gives no error of this task; and a `case` with the name of a parameter and one with a name that nothing declares, which give no error of this task.",
         "AC-4: Each mistake gives one error, with the rule, the location and the suggestion of FR-3 when there is one."],
     scope_out=["A `let` used before its declaration, and a name that is already visible (barvak-lang/barvak#43)",
                "A name that a module does not have or only imports, after the name of the module (barvak-lang/barvak#137)",
                "A bare name read as a code (barvak-lang/barvak#136)",
                "The names of codes in a `case`, which are never looked up here, also when a variable has that name (barvak-lang/barvak#45)",
                "A visible name of the wrong kind that is not a module, such as a value set used as a type (barvak-lang/barvak#42) or a function in `raises` (barvak-lang/barvak#44)",
                "What comes after the dot of a value, such as an operation or the field of an error, and the names of the arguments of a call, which need the types (barvak-lang/barvak#42)",
                "Anything not listed above"],
     interfaces=["packages/language/src/barvak.langium (the uses of a name become references)",
                 "packages/language/src/barvak-scope.ts",
                 "packages/language/src/barvak-module.ts and packages/language/src/barvak-validator.ts (they register the checks, and the errors that replace those of Langium)",
                 "packages/language/src/built-in-names.ts (new; the list of FR-1)",
                 "packages/language/src/validation/*.ts",
                 "packages/language/test/linking.test.ts",
                 "packages/language/test/validation/*.test.ts",
                 "packages/language/test/parsing/*.test.ts and packages/codegen-rust/src/generator.ts (only where they read as text a name that is now a reference)"])

epic("E-EXEC", "barvak", "v0.1.0-alpha",
     "Epic: Execution and command line (v0.1)", ["area:runtime", "area:cli"],
     goal="Run Barvak programs and tests from the command line.",
     scope=["Rust code generation", "Runtime and minimal standard library", "barvak check / run / test"],
     exit_criteria=["`barvak run` executes every example program", "`barvak test` runs test blocks"])

task("X-SKELETON", "barvak", "v0.1.0-alpha", "E-EXEC",
     "Walking skeleton: from .bvk to Rust and cargo run", ["type:feature", "area:runtime"],
     size="M", priority="High", blocked_by=["D-TASKKINDS", "C-SCAFFOLD", "C-CI", "R-RUSTV01", "A-ROLE-EXEC"],
     context="Decision of 2026-12-10: validate Langium, the Rust target and the cargo pipeline end to end early, while the specification can still change. The smallest program goes through every stage; X-CODEGEN builds on this skeleton instead of starting from scratch. It is the first Rust code and sets the conventions X-CODEGEN inherits, so it is done in the execution role. Mapping, runtime boundary, pipeline and package layout follow RFC 0010 (Rust target for v0.1, barvak-lang/rfcs#9, accepted on 2026-12-16). Its FR-5 corrections were applied on 2026-12-17 by human decision. The example, `barvak run`, the generated workspace, the runtime copy, the CI job, Interfaces, Verification and size follow the Ready review of 2026-12-19 (https://github.com/barvak-lang/barvak/issues/64#issuecomment-7875683490), applied by human decisions of 2026-12-19.",
     fr=["FR-1: The example `examples/hello/hello.bvk` is exactly `function main() -> none:` followed by the line `    print(\"Hello, Barvak!\")`, with no comments; it is parsed, translated to Rust and run with cargo through `barvak run` (human decisions of 2026-12-19: the first executable program prints a text, `str`, UTF-8 text, RFC 0010). `barvak_runtime::console::print` writes the value followed by one newline (`\\n`).",
         "FR-2: The grammar fragment is provisional: one alternative of the entry rule, `'function' name=ID '(' ')' '->' 'none' ':' body=PrintCall`, with `PrintCall: 'print' '(' text=STRING ')'`, both under one comment that marks them as provisional (X-SKELETON) and replaced by the grammar tasks. `Element`, the terminals and the comment rules stay for C-INDENT (barvak-lang/barvak#30); if C-INDENT is merged first, the fragment uses its provisional block rule.",
         "FR-3: Create, in the layout of RFC 0010 FR-4 and with only what FR-1 needs: the code generation package `packages/codegen-rust/` (npm name `@barvak/codegen-rust`, C-SCAFFOLD), the `barvak-runtime` crate `crates/barvak-runtime/`, and at the repository root the Rust workspace `Cargo.toml` (`members = [\"crates/*\"]`, `resolver = \"3\"`), its versioned `Cargo.lock` and `rust-toolchain.toml`. `crates/barvak-runtime/Cargo.toml` uses no `workspace = true` inheritance, so its copy builds in the generated workspace; in this task the runtime contains only `console::print`.",
         "FR-4: The binary of the CLI is named `barvak`, matching `barvak run` and `barvak test` of RFC 0010 (human decision of 2026-12-17): the `bin` entry of `packages/cli/package.json`, the usage line of `packages/cli/src/main.ts` and the CLI row of `README.md` say `barvak` instead of `barvak-cli`, which C-SCAFFOLD (barvak-lang/barvak#28) delivered from the Langium generator.",
         "FR-5: `barvak run <file>`: the project directory is the directory that contains the file; the workspace is generated into `<project>/.barvak/build/rust/`, every file rewritten on each run (step 2 of RFC 0010 FR-3). The CLI spawns `cargo` from the `PATH` with `node:child_process` (no shell, no new dependency) with the arguments `run --manifest-path .barvak/build/rust/Cargo.toml`, in the project directory, passes standard output and standard error through and exits with the exit code of cargo (steps 4 and 6). When spawning fails with `ENOENT`, it prints `cargo not found: install the Rust toolchain from https://rustup.rs` and exits 1. Steps 3 and 5 (`barvak-cargo.lock`), `--locked` in the generated workspace, `barvak test` and deleting stale files are left to X-CODEGEN.",
         "FR-6: The generated workspace follows RFC 0010 FR-6 rules 1 to 6 for what FR-1 needs: a root `Cargo.toml` with `[workspace]`, `members`, `default-members` and `[profile.release] overflow-checks = true`; `rust-toolchain.toml` equal to the file at the repository root; the program crate `<package>/` with `Cargo.toml` (edition 2024, `rust-version = \"1.100\"`, `publish = false`, `barvak-runtime` as a path dependency), `src/lib.rs` with the fixed `allow` attribute of the lint gate, `src/main.rs` and one module per source file, with the header and the `// barvak: <path>:<line>` comments, already in the format of the pinned `rustfmt`; and `barvak-runtime/`, a copy of the crate. The generator emits no `Cargo.lock`: the lock comes with `barvak-cargo.lock` of X-CODEGEN, as RFC 0010 sets out.",
         "FR-7: The `build` script of `@barvak/codegen-rust` copies `crates/barvak-runtime/`, without `target/`, into `packages/codegen-rust/out/runtime/` (already ignored by `.gitignore` and ESLint), as RFC 0010 FR-4 requires.",
         "FR-8: A second job `generated-workspace` in `.github/workflows/ci.yml`, with the same `runs-on`, `timeout-minutes`, permissions and pinned setup steps as job `ci` (checkout, pnpm, Node, `pnpm install --frozen-lockfile`, `pnpm build`, `rustup toolchain install`) and no new action, checks that `node packages/cli/bin/cli.js run examples/hello/hello.bvk` prints exactly `Hello, Barvak!`, then copies `examples/hello/.barvak/build/rust`, without `target/`, to `$RUNNER_TEMP/generated` and runs there, outside the checkout, `cargo build`, `cargo test`, `cargo clippy --all-targets -- -D warnings` and `cargo fmt --check`, without `--locked`."],
     nfr=["NFR-1: Rust code passes the lint gate of RFC 0010, `cargo clippy --all-targets -- -D warnings`, run at the repository root for the runtime and at the root of the generated workspace for generated code.",
          "NFR-2: Code generation is deterministic: the same input produces byte-identical output (AC-2).",
          "NFR-3: Parse errors of the example keep the `<file>:<line>:<column>: <message>` format of C-SCAFFOLD (`formatDiagnostic`); there are no new diagnostics beyond the missing-cargo message of FR-5."],
     ac=["AC-1: `barvak run examples/hello/hello.bvk` writes exactly `Hello, Barvak!` and a newline to standard output and exits 0.",
         "AC-2: A snapshot test in `packages/codegen-rust/test/` covers every generated file except the runtime copy, and generating twice gives byte-identical files.",
         "AC-3: The CI job of FR-8 runs the example end to end.",
         "AC-4: The generated workspace builds with `cargo build` in the CI job of FR-8, outside the checkout and without the Barvak CLI, because the runtime is copied into it (adoption-risk mitigation, RFC 0010 FR-6).",
         "AC-5: `packages/cli/package.json` declares the binary `barvak`, and `git grep -n barvak-cli` prints nothing.",
         "AC-6: A Vitest test of `@barvak/codegen-rust` checks that `packages/codegen-rust/out/runtime/` equals `crates/barvak-runtime/` (FR-7)."],
     scope_out=["Any construct beyond FR-1", "Diagnostics beyond NFR-3 (X-CODEGEN, after the diagnostics RFC)", "`barvak-cargo.lock`, `--locked` in the generated workspace, `barvak test` and deleting stale files (X-CODEGEN)"],
     interfaces=["provisional fragment in packages/language/src/barvak.langium", "packages/codegen-rust/ (new)", "crates/barvak-runtime/ (new)", "Cargo.toml, Cargo.lock and rust-toolchain.toml (new, repository root)", "examples/hello/hello.bvk (new)", "packages/cli/ (the `run` command, the `bin` name and the usage line)", "README.md (the CLI row)", ".github/workflows/ci.yml (the `generated-workspace` job of FR-8)", ".gitignore (`target/` and `.barvak/`)", "tsconfig.build.json (the reference to the new package)", "pnpm-lock.yaml (the new workspace package)"],
     verify="""rm -rf node_modules packages/*/node_modules && pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-2, AC-6: exit=0
cargo build --locked && cargo test --locked && cargo clippy --locked --all-targets -- -D warnings && cargo fmt --check; echo "exit=$?"   # repository root, NFR-1: exit=0
test "$(node packages/cli/bin/cli.js run examples/hello/hello.bvk)" = "Hello, Barvak!"; echo "exit=$?"   # AC-1: exit=0
W=$(mktemp -d) && cp -r examples/hello/.barvak/build/rust/. "$W" && rm -rf "$W/target" && (cd "$W" && cargo build && cargo test && cargo clippy --all-targets -- -D warnings && cargo fmt --check); echo "exit=$?"   # AC-4, NFR-1 for generated code, outside the repository: exit=0
grep -n '"barvak": "./bin/cli.js"' packages/cli/package.json && ! git grep -n barvak-cli; echo "exit=$?"   # AC-5: exit=0
# AC-3 and AC-4 in CI: the run URL of the job of FR-8 on the task pull request is recorded on this issue; checked by the person who reviews the pull request, who also checks the job against FR-8.""")

task("X-CODEGEN", "barvak", "v0.1.0-alpha", "E-EXEC",
     "Code generation to Rust", ["type:feature", "area:runtime"],
     size="L", priority="High", blocked_by=["V-TYPES", "V-CHANGES", "V-RAISES", "V-MATCH", "V-LITERALS", "V-MODULES", "G-LOOPS", "G-MOD", "R-RUSTV01", "R-DIAG", "R-COLLLIT", "R-PERFLINTS", "X-SKELETON", "T-SYNTAX"],
     context="Barvak transpiles to Rust (decision of 2026-12-09). The construct mapping, the `barvak-runtime` boundary, the cargo pipeline and the package layout are defined by RFC 0010 (Rust target for v0.1, barvak-lang/rfcs#9, accepted on 2026-12-16); diagnostics by RFC 0018 (barvak-lang/rfcs#11, accepted on 2026-12-24); the `allow` list, two rules on parentheses and the escapes of a text by RFC 0019 (barvak-lang/rfcs#54, accepted on 2026-12-24). This task builds on the walking skeleton (X-SKELETON) and extends it; it does not start from scratch. Any detail those RFCs do not cover is a question for the stop rule, not a choice. Its FR-5 corrections were applied on 2026-12-17 by human decision.",
     fr=["FR-1: Every v0.1 construct is translated to Rust as RFC 0010 maps it, with the changes of RFC 0016 (its mapping tables and its addition to the lint gate), RFC 0017 (its mapping rows), RFC 0018 (its \"Changes to accepted RFCs\"), RFC 0019 (its `allow` attribute, its two rules on parentheses and its escapes) and RFC 0020 (its forms for the literals of `map` and `set`, `in`, default values, named arguments, the value of an error, `raise` with a value and captured variables), including errors, raise / raises and require / ensure. A literal of a `map` or a `set` follows FR-10 of chapter 02 (barvak-lang/spec#20): two keys of a `map` that are equal when the program runs are a programming error, and a `set` keeps the text of the first of two equal items (RFC 0014). `BTreeMap::from` and `BTreeSet::from`, which RFC 0010 uses, do neither: they keep the last one. RFC 0020 (barvak-lang/rfcs#52, accepted on 2026-12-24) has the form that does.",
         "FR-2: Extend the code generation package and the `barvak-runtime` crate created by the walking skeleton (X-SKELETON); replace its provisional pieces. The runtime includes `float::from_int`, `float::divide` and `optional::present`, and `int::divide` and `int::remainder` round as RFC 0016 says. It also includes the \"Runtime additions\" of RFC 0017: the modules `list`, `nonempty`, `set` and `map`, `NonEmpty::iter`, and `literal` for `Date`, `Instant`, `PartialDate` and `PartialDateTime`, whose `parse` is a `const fn`. It also includes the module `report` of RFC 0018, and `#[track_caller]` on the functions that can stop the program, as that RFC sets them. It also includes `map::literal`, with `#[track_caller]`, and `set::literal`, both of RFC 0020.",
         "FR-3: `barvak run` and `barvak test` build the generated workspace with cargo, with the steps of RFC 0010 FR-3 and the two steps of \"Compile time\" of RFC 0018: a build whose messages are translated, and then the run. `barvak test` also builds a program with no `fn main` (FR-6 of chapter 07, barvak-lang/spec#25).",
         "FR-4: Compile-time and run-time diagnostics point to `.bvk` sources, with the classes and the forms of RFC 0018.",
         "FR-5: The project directory. For a command that receives a file, it is the root of the project of FR-3 of chapter 06 (barvak-lang/spec#24): the nearest directory with a `barvak.toml`, from the directory of the file upward. For a directory, or when there is no `barvak.toml`, it is the one that contains the source root when the source root is named `src`, and otherwise the source root itself. `.barvak/` and `barvak-cargo.lock` are there, cargo runs from there, and the package name and the paths of the source comments come from it (RFC 0010). So `barvak run src/main.bvk` writes `.barvak/` next to `src/`, not inside it, when `barvak.toml` is also next to `src/` or does not exist, and `barvak run examples/hello/hello.bvk` does not change, because no directory above it has a `barvak.toml` (human decision of 2026-12-24).",
         "FR-6: The texts of the date and time literals. The compiler (`packages/language/src/date-literal.ts`, barvak-lang/barvak#32) and the runtime (`parse` and `literal` of `Date`, `Instant`, `PartialDate` and `PartialDateTime`) accept and reject the same texts, with the rules of \"Dates and times\" of RFC 0014. The texts are in one list, `crates/barvak-runtime/tests/date-texts.txt`. Each line has a text between quotes and then the types that accept it, or no type when none does: `\"2026-03\" partial_date partial_datetime` and `\"2026-02-30\"`. If the two differ, the one that does not follow RFC 0014 changes (human decision of 2026-12-26).",
         "FR-7: The error of a text that has the form of no type says \"the text of an 'instant'\"; before the other three types it says \"a\", as today (human decision of 2026-12-26)."],
     nfr=["NFR-1: Rust code passes the lint gate of RFC 0010, `cargo clippy --all-targets -- -D warnings`, run at the repository root for the runtime and at the root of the generated workspace for generated code. The `allow` list of the generated code is that of RFC 0019.",
          "NFR-2: Code generation is deterministic: the same input produces byte-identical output."],
     ac=["AC-1: Snapshot tests of the generated Rust for each construct. They include the programs of the Examples of RFC 0019 and RFC 0020, and their Rust passes the lint gate.",
         "AC-2: The generated workspace builds and its tests pass with cargo.",
         "AC-3: An error caught only by rustc and a runtime error each point to the original `.bvk` file and line. So does an error of an `extern` crate, and a defect of the compiler is shown as a defect (RFC 0018).",
         "AC-4: A test runs `src/main.bvk` of a project and checks that `.barvak/` is next to `src/`, that `src/` has no new file, and that the source comments say `src/main.bvk`. Another one runs `tools/clean.bvk` of a project with a `barvak.toml` and checks that `.barvak/` is in the project directory and that the source comments say `tools/clean.bvk`.",
         "AC-5: A test of `packages/language` and a test of `barvak-runtime` read the list of FR-6, and each one checks every text against the four types. In the runtime, `parse` gives a value or `None`, and `literal` gives the value or stops. The list has at least: both sides of each limit of the year, the month, the day, the hour, the minute, the second, the digits of the fraction and the offset; February 29 of 1900, 2000, 2024 and 2026; the second 60 at 23:59 in UTC and at another time, each with `Z` and with an offset; `0001-01-01T00:00:00+14:00` and `9999-12-31T23:59:59-14:00`, which are valid although their year in UTC is another one; an empty text, one with a space at its start, one with a space at its end, and one with digits that are not ASCII.",
         "AC-6: A test checks the whole message of `instant\"abc\"`, which starts with \"This is not the text of an 'instant':\"."],
     interfaces=["packages/codegen-rust/", "crates/barvak-runtime/", "packages/cli/ (where cargo is called; the error of FR-4 of barvak-lang/barvak#33, which this task removes; the project directory in packages/cli/src/run.ts)", "packages/language/src/date-literal.ts (FR-6, FR-7)", "packages/language/test/parsing/date-literals.test.ts (FR-6, FR-7)"])

task("X-VALUESET", "barvak", "v0.1.0-alpha", "E-EXEC",
     "Code generation: value sets to Rust", ["type:feature", "area:runtime"],
     size="S", priority="High", blocked_by=["V-VALUESET", "X-CODEGEN"],
     context="RFC 0014 (health primitives in the core type system, barvak-lang/rfcs#8, accepted on 2026-12-19) puts the `valueset` declaration and `Code[ValueSet]` in the core of v0.1 and fixes their Rust form. X-CODEGEN translates the constructs of RFC 0010, which does not cover value sets, so this task adds them on top of X-CODEGEN, in the execution role (human decision of 2026-12-19).",
     fr=["FR-1: Each `valueset` declaration is emitted as a Rust enum named after the value set, with one variant per code in declaration order, and the code table generated from the declaration, as RFC 0014 sets them (the `Code[ValueSet]` row of its FR-2 table and rule 3 of its Rust and TypeScript section).",
         "FR-2: Equality, order and iteration of `Code[ValueSet]` values in the generated Rust follow RFC 0014 (declaration order, exact equality)."],
     ac=["AC-1: A snapshot test of the generated Rust for an example value set.",
         "AC-2: A test written in Barvak checks membership and equality of codes; the generated workspace builds and the test passes with cargo."],
     scope_out=["The TypeScript form of a value set (U-CODEGEN, barvak-lang/barvak#81, v0.5.0-alpha: the TypeScript emitter writes it into `dist/frontend`)"],
     interfaces=["packages/codegen-rust/", "crates/barvak-runtime/"])

task("X-STDLIB", "barvak", "v0.1.0-alpha", "E-EXEC",
     "Minimal standard library: text, math, dates, console", ["type:feature", "area:stdlib"],
     size="M", priority="Medium", blocked_by=["X-CODEGEN"],
     context="Enough standard functionality to write real programs in v0.1. The runtime layout follows RFC 0010 (Rust target for v0.1, barvak-lang/rfcs#9, accepted on 2026-12-16); its FR-5 corrections were applied on 2026-12-17 by human decision. RFC 0017 makes the `parse` functions of the date and time types a `const fn` in Rust, in barvak-lang/barvak#47; what they do does not change. Before this task moves to Ready, a human decides how `today` and `now` handle local time: the Rust standard library has no calendar or time zone support, so local time needs a runtime dependency, which needs its own RFC (AGENTS.md §7.4), or the implementation stays limited to UTC (RFC 0010 FR-5). That person also decides what chapter 02 leaves to this task: how `length` counts the characters of a text, how `round` and `to_str` treat a tie, which types `min` and `max` accept, which ones `print` accepts besides `str` and `int` (FR-1), and the names for formatting a text and for adding to and subtracting dates.",
     fr=["FR-1: Names follow the style rule of RFC 0016: the operations with a dot are those of FR-8 of chapter 02 (barvak-lang/spec#20), and the rest are functions. Typed declarations in `.bvk` files with Rust implementations in the `barvak-runtime` crate (`crates/barvak-runtime/`, RFC 0010 FR-4) for: text (length, is_empty, split, join, trim, contains, upper, lower, format), conversion of numbers and dates to text (to_str), math (round, floor, ceil, min, max, abs), dates (today, now, parse, add, difference), console (print, as `barvak_runtime::console::print`; `print` writes the value followed by one newline, `\\n`, as fixed by X-SKELETON, human decision of 2026-12-19; it accepts at least `str` and `int`, as in the examples of the chapters, human decision of 2026-12-24). A function that can stop the program has `#[track_caller]` and checks its condition itself; code of the standard library of Rust that can stop runs inside `report::runtime_call`, as `print` does (RFC 0018)."],
     ac=["AC-1: Every stdlib function has a test written in Barvak."],
     interfaces=["stdlib `.bvk` declarations and their Rust implementation in `crates/barvak-runtime/`"])

task("X-CLI", "barvak", "v0.1.0-alpha", "E-EXEC",
     "CLI: barvak check, run and test", ["type:feature", "area:cli"],
     size="M", priority="High", blocked_by=["X-CODEGEN", "G-TEST"],
     context="The command line is the primary interface for humans, agents and CI.",
     fr=["FR-1: `barvak check <path>` validates and exits non-zero on errors. `barvak check` and `barvak test` get the files of the program from the function of barvak-lang/barvak#137, as `barvak run` does (FR-3 of chapter 06, barvak-lang/spec#24).",
         "FR-2: `barvak run <file>` compiles and executes, with the two steps of \"Compile time\" of RFC 0018 (barvak-lang/rfcs#11). A warning is shown and does not stop the program. A file with no `fn main` of its own is an error (FR-8 of chapter 04, barvak-lang/spec#22).",
         "FR-3: `barvak test [path]` discovers and runs test blocks and reports results, with the same two steps and the same rule for warnings. It shows the description of each test as written, and not the generated name `test_<n>_<slug>` of RFC 0010 (human decision of 2026-12-24)."],
     nfr=["NFR-1: `--format json` output for every command so agents can parse results. The JSON of each diagnostic has its class: `program`, `extern` or `defect` (RFC 0018)."],
     ac=["AC-1: End-to-end tests for the three commands, including exit codes and JSON output."],
     interfaces=["packages/cli/src/*.ts"])

task("X-EXAMPLES", "barvak", "v0.1.0-alpha", "E-EXEC",
     "Example programs for v0.1", ["type:docs", "area:runtime", "good first issue"],
     size="S", priority="Medium", blocked_by=["X-CLI", "X-STDLIB"],
     context="Examples are the acceptance test of the whole milestone.",
     fr=["FR-1: examples/ with at least: body mass index calculator with errors, appointment slot scheduler using collections and loops, simple vital-signs alert rules with match."],
     ac=["AC-1: CI runs `barvak test examples/` and `barvak run` on every example."],
     interfaces=["examples/**"])

epic("E-EDITOR", "barvak", "v0.1.0-alpha",
     "Epic: Editor support (v0.1)", ["area:lsp"],
     goal="Comfortable editing of .bvk files in VS Code.",
     scope=["Language server", "VS Code extension"],
     exit_criteria=["Extension installable from a .vsix with highlighting and diagnostics"])

task("L-VSCODE", "barvak", "v0.1.0-alpha", "E-EDITOR",
     "VS Code extension: highlighting, diagnostics, navigation", ["type:feature", "area:lsp"],
     size="M", priority="Medium", blocked_by=["V-TYPES", "G-MOD"],
     context="Langium provides the language server; the extension packages it. This task never runs at the same time as N-BRAND-VSCODE (barvak-lang/barvak#124), because both change `packages/vscode-extension/package.json` (human decision of 2026-12-22).",
     fr=["FR-1: TextMate grammar for highlighting, with `pass` and the date and time literals of RFC 0017 (the prefix and its text); diagnostics from validators; go to definition across modules; hover shows the declared type.",
         "FR-2: File association for `.bvk`."],
     ac=["AC-1: `pnpm --filter vscode-extension package` produces a .vsix that installs and works on the examples."],
     interfaces=["packages/vscode-extension/*", "packages/lsp/*"])

task("N-BRAND-VSCODE", "barvak", "v0.1.0-alpha", "E-EDITOR",
     "Add the Barvak icons to the VS Code extension", ["type:feature", "area:lsp"],
     size="XS", priority="Low", blocked_by=["N-BRAND"], stack=["ts"],
     context="N-BRAND adds the visual identity approved by the human on 2026-12-22 to `brand/` of barvak-lang/.github. This task copies three of its files into the VS Code extension. It never runs at the same time as L-VSCODE (barvak-lang/barvak#52), because both change `packages/vscode-extension/package.json` (human decision of 2026-12-22).",
     fr=["FR-1: These files are copied unchanged from `brand/` of barvak-lang/.github@develop to `packages/vscode-extension/icons/`: `avatar.png` as `barvak.png` (SHA-256 `d5466cc64edb4fec138c50db9045400a65e3bbf3cb72ef2c601135d675805f6e`); `bvk-light.png` (SHA-256 `635fc326bd29dd86ea57475b8faecb6edad1cef6cf6294852ed2d50b58ab8745`); `bvk-dark.png` (SHA-256 `156eeab9371f5fe3b65e2d2c144a1b0a7c93f54333272e95bcc41b40938307ba`).",
         "FR-2: In `packages/vscode-extension/package.json`, `icon` is `icons/barvak.png`, and the language `barvak` of `contributes.languages` has `icon.light` `./icons/bvk-light.png` and `icon.dark` `./icons/bvk-dark.png`.",
         "FR-3: `packages/vscode-extension/test/smoke.test.ts` checks that the three files that FR-2 names exist."],
     ac=["AC-1: The SHA-256 of the three files is the one of FR-1.",
         "AC-2: The manifest has the three paths of FR-2, the smoke test checks that the three files exist (FR-3), and build, lint and test pass.",
         "AC-3: The `.bvk` icon is visible in a light and in a dark theme of VS Code, with a file icon theme that shows language icons."],
     scope_out=["Highlighting, diagnostics and the `.vsix` package (L-VSCODE)", "A file icon theme", "Publishing the extension", "SVG files"],
     interfaces=["packages/vscode-extension/icons/barvak.png", "packages/vscode-extension/icons/bvk-light.png", "packages/vscode-extension/icons/bvk-dark.png", "packages/vscode-extension/package.json (`icon` and the icon of the language `barvak`)", "packages/vscode-extension/test/smoke.test.ts"],
     verify="""sha256sum -c - <<'SUMS'   # AC-1: three lines with OK
d5466cc64edb4fec138c50db9045400a65e3bbf3cb72ef2c601135d675805f6e  packages/vscode-extension/icons/barvak.png
635fc326bd29dd86ea57475b8faecb6edad1cef6cf6294852ed2d50b58ab8745  packages/vscode-extension/icons/bvk-light.png
156eeab9371f5fe3b65e2d2c144a1b0a7c93f54333272e95bcc41b40938307ba  packages/vscode-extension/icons/bvk-dark.png
SUMS
node -e 'const p = JSON.parse(require("fs").readFileSync("packages/vscode-extension/package.json", "utf8")); const l = p.contributes.languages.find((x) => x.id === "barvak"); console.log(p.icon, l.icon.light, l.icon.dark)'   # AC-2: icons/barvak.png ./icons/bvk-light.png ./icons/bvk-dark.png
pnpm install --frozen-lockfile && pnpm build && pnpm lint && pnpm test; echo "exit=$?"   # AC-2: exit=0
# AC-2, the test of FR-3: checked by the person who reviews the pull request.
# AC-3: checked by the person who reviews the pull request, in VS Code: after `pnpm build`, start the launch configuration "Run Extension", choose the file icon theme Seti and open `examples/hello/hello.bvk` in a light and in a dark color theme.""")

# ===================================================== v0.2.0-alpha

task("A-PROTOMATURE", ".github", "v0.1.0-alpha", "E-AGENTSPEC",
     "Enforce cross-review, Lessons learned and contract-change in CI", ["type:chore", "area:ci"],
     size="S", priority="Medium", blocked_by=["A-XREVIEW", "A-LEARN", "A-CONTRACT", "A-PROTOCHECK"],
     context="A-XREVIEW, A-CONTRACT and A-LEARN start as minimum versions in Foundations (tier 2). This task turns their rules into CI checks once compiler work is running and the first lessons exist.",
     fr=["FR-1: The protocol check fails a PR whose `Implemented by` or `Reviewed by` is missing, or names the same provider twice.",
         "FR-2: It fails a PR touching contract paths without the `contract-change` label; the paths come from the accepted 'Compiler stage contracts' RFC (if it is not accepted, apply the stop rule).",
         "FR-3: It fails a PR without a Lessons learned section."],
     nfr=["NFR-1: Each failure names the AGENTS.md rule it enforces."],
     ac=["AC-1: One throwaway draft PR per FR fails as expected, then is closed."],
     scope_out=["New rules"],
     interfaces=[".github/workflows/protocol-check.yml"],
     verify="Open throwaway draft PRs in barvak-lang/spec, one per FR, check each failure, close them.")

epic("E-SPEC02", "spec", "v0.2.0-alpha",
     "Epic: Classes and concurrency specification", ["type:spec"],
     goal="Normative chapters for classes and async / parallel execution.",
     scope=["Chapter 08 classes", "Chapter 09 concurrency"],
     exit_criteria=["Both chapters merged with valid and invalid examples"])

task("S-CLASS", "spec", "v0.2.0-alpha", "E-SPEC02",
     "Chapter 08: classes and modifiers", ["type:spec", "area:types"],
     size="M", priority="High", blocked_by=["S-FUNC"],
     context="Accepted RFC 0004: `method` inside classes, no dunder methods.",
     fr=["FR-1: class, `constructor(private readonly name: T)` parameter properties, this, method, extends (single inheritance), `interface` declarations and implements.",
         "FR-2: Modifiers public (default), private, protected, abstract, override (mandatory when overriding), static, readonly."],
     ac=["AC-1: Every rule has a valid and an invalid fully typed example."])

task("S-ASYNC", "spec", "v0.2.0-alpha", "E-SPEC02",
     "Chapter 09: async, Task[T] and structured parallelism", ["type:spec", "area:concurrency"],
     size="M", priority="High", blocked_by=["S-FUNC", "S-ERR"],
     context="Async functions return Task[T]; there are no user-facing promises. Parallel work is structured: tasks started in a block finish or are cancelled before the block ends.",
     fr=["FR-1: `async fn` returns Task[T]; `await` only inside async functions; errors propagate through raises.",
         "FR-2: A structured parallelism block whose keyword and semantics (cancellation on first error, result collection) are decided through an RFC drafted in this task."],
     ac=["AC-1: Chapter merged and the parallelism RFC is in Discussion or Accepted."])

task("R-RUSTV02", "rfcs", "v0.2.0-alpha", "E-RFC",
     "RFC: Rust target for v0.2 — inheritance, async and structured parallelism", ["type:rfc", "area:runtime", "area:concurrency"],
     size="M", priority="High", blocked_by=["R-RUSTV01"],
     context="Split from RFC 0009 (barvak-lang/rfcs#7). Rust has no inheritance and no built-in async runtime; the v0.2 constructs need an explicit mapping before they are implemented.",
     fr=["FR-1: Map single inheritance with extends, abstract and override (for example traits plus composition) and `implements`.",
         "FR-2: Map Task[T] / await and the structured parallelism block, including the choice of async runtime, cancellation and error propagation.",
         "FR-3: List every runtime dependency each choice adds (AGENTS.md §7.4)."],
     ac=["AC-1: RFC merged with status Accepted after human approval.",
         "AC-2: Fully typed Barvak examples next to the expected Rust output for every FR-1 and FR-2 construct."],
     interfaces=["text/NNNN-rust-target-v0-2.md (number assigned by the RFC process)"])

task("R-STDIO", "rfcs", "v0.2.0-alpha", "E-RFC",
     "RFC: Standard input and output — files, JSON, CSV, command-line arguments and environment variables", ["type:rfc", "area:stdlib", "area:security"],
     size="M", priority="High", blocked_by=["R-RUSTV01", "R-HEALTHPRIM"],
     context="Decision of 2026-12-11: programs need standard input and output with health-specific security restrictions. v0.1 keeps console output only (MVP.md); the api backend of v0.4.0-alpha needs configuration from files and environment variables.",
     fr=["FR-1: Typed API for files (read, write, list), JSON and CSV (parse and serialize to typed values), command-line arguments and environment variables.",
         "FR-2: Explicit permissions: a program declares the paths, environment variables and other resources it uses; anything undeclared is an error at compile time or at start-up. Consistent with the capability declarations of chapter 12.",
         "FR-3: No patient data in logs: define how patient data is recognized (for example `PHI[T]`, core or namespace as barvak-lang/rfcs#8 decides) and how writing it to logs, the console or error messages is rejected or redacted.",
         "FR-4: Rust mapping consistent with the Rust target RFC for v0.1, and every runtime dependency it adds (AGENTS.md §7.4)."],
     ac=["AC-1: RFC merged with status Accepted after human approval.",
         "AC-2: Fully typed examples: reading a CSV of synthetic data, a JSON configuration file, an argument and an environment variable, and a rejected attempt to log patient data."],
     interfaces=["text/NNNN-standard-input-output.md (number assigned by the RFC process)"])

epic("E-V02", "barvak", "v0.2.0-alpha",
     "Epic: Classes and concurrency implementation", ["area:grammar", "area:concurrency"],
     goal="Implement chapters 08 and 09 end to end (grammar, validation, code generation).",
     scope=["Classes", "async / await", "Structured parallelism"],
     exit_criteria=["Examples using classes and parallel FHIR-like calls run with `barvak run`"])

task("I-CLASS", "barvak", "v0.2.0-alpha", "E-V02",
     "Classes: grammar, validation and code generation", ["type:feature", "area:grammar", "area:types"],
     size="L", priority="High", blocked_by=["S-CLASS", "X-CODEGEN", "R-RUSTV02"],
     context="Implements chapter 08.",
     fr=["FR-1: Grammar, type rules (inheritance, override, abstract, visibility) and Rust generation for classes and interfaces as the Rust target RFC for v0.2 maps them."],
     ac=["AC-1: All chapter 08 examples behave as specified (parser, validator and run tests)."])

task("I-ASYNC", "barvak", "v0.2.0-alpha", "E-V02",
     "async / await with Task[T]", ["type:feature", "area:concurrency"],
     size="M", priority="High", blocked_by=["S-ASYNC", "X-CODEGEN", "R-RUSTV02"],
     context="Implements chapter 09, async part.",
     fr=["FR-1: Grammar, validation (await outside async is an error, Task[T] typing) and generation to Rust as the Rust target RFC for v0.2 maps it."],
     ac=["AC-1: All async examples of chapter 09 pass."])

task("I-PARALLEL", "barvak", "v0.2.0-alpha", "E-V02",
     "Structured parallelism block", ["type:feature", "area:concurrency"],
     size="M", priority="Medium", blocked_by=["I-ASYNC"],
     context="Implements the accepted parallelism RFC from chapter 09.",
     fr=["FR-1: Tasks started inside the block run concurrently; the first error cancels the others and propagates; results are typed."],
     ac=["AC-1: Tests prove cancellation on error and ordered, typed results."])

task("I-STDIO", "barvak", "v0.2.0-alpha", "E-V02",
     "Standard input and output: files, JSON, CSV, arguments and environment", ["type:feature", "area:stdlib", "area:security"],
     size="M", priority="Medium", blocked_by=["R-STDIO", "X-STDLIB"],
     context="Implements the accepted standard input and output RFC.",
     fr=["FR-1: The API, permissions and log restrictions exactly as the RFC defines them."],
     ac=["AC-1: Every example of the RFC passes; undeclared access and logging patient data fail as the RFC specifies."])

# ===================================================== v0.3.0-alpha

epic("E-SPEC03", "spec", "v0.3.0-alpha",
     "Epic: Health capabilities specification", ["type:spec", "area:fhir"],
     goal="Normative chapters for the health-specific parts of the language.",
     scope=["Standard namespaces", "Audit, provenance and consent", "Packages", "Authorization", "Data access"],
     exit_criteria=["Chapters 10–14 and 17 merged"], priority="Medium")

SPEC03 = [
    ("S-NS", "Chapter 10: built-in standard namespaces", ["area:fhir", "area:terminology"],
     ["FR-1: fhir (R5 by default, R4 supported, R6 experimental; versions as the FHIR version support RFC defines), snomed, loinc, icd10, icd11, ucum, openehr, openhie, ihe, smart, db: what each provides and how its server is configured. snomed, loinc, icd10, icd11 and ucum follow the declaration and service rules of RFC 0013 (terminology sources and editions); ICD-10 and ICD-11 MMS are declared separately. The `fhir` namespace maps FHIR `date`, `dateTime` and `instant` to `partial_date`, `partial_datetime` and `instant` (RFC 0014): the fraction of a second keeps 1 to 9 digits, and reading or converting from R4 a longer fraction is a declared error, with no rounding; a second 60 that is not at 23:59 UTC is a declared error on reading; it never rounds when it writes; it writes an empty `list[T]` as an absent element.",
      "FR-2: Id[T] / Ref[T], PHI[T]. Coded values and quantities are in FR-5 and FR-6.",
      "FR-3: Namespaces are predeclared names that cannot be redefined, not keywords (chapter 01, decision of 2026-12-11).",
      "FR-4: atc, whodrug, meddra, dicom, hl7v2 and gs1 are predeclared names without content in v0.3.0-alpha: they cannot be redefined, they have no declaration and no validation, and using one is a compile error that says it is not supported in v0.3.0-alpha (RFC 0013 for atc, whodrug and meddra; human decisions of 2026-12-19).",
      "FR-5: `Code[ValueSet]` is defined in chapter 02 (RFC 0014). This chapter extends it with what needs a terminology source: verifying codes of external code systems with the rules of RFC 0013 (unverified with a warning without a declared source or service; valid or an error with both); value sets defined by rules or loaded from packages; subsumption; `CodeableConcept`; and concept maps. The `fhir` namespace maps `Code[ValueSet]` to and from a FHIR `Coding`. A `fhir.r4` code follows the R4 grammar of `code`, `[^\\s]+(\\s[^\\s]+)*`; converting a code whose parts are separated by whitespace other than a single space to a core `Code` or to R5 raises the declared conversion error (decision on RFC 0014, 2026-12-19).",
      "FR-6: `Quantity[dimension]` with UCUM. Its dimension is a type argument as chapter 02 allows, checked only against the dimensions declared in the type, and it meets RFC 0011 FR-8 items 1 and 5. UCUM codes are validated by the declared terminology service (RFC 0013); the compiler bundles no UCUM tables in v0.3.0-alpha. At compile time, the unit of a literal is checked against the units its type declares; at run time, a quantity with a unit its type does not declare is a declared error, and there is no UCUM validation at run time (RFC 0014; decisions on RFC 0013 and RFC 0014, 2026-12-19). The chapter defines how it treats UCUM arbitrary units, UCUM annotations, and quantities whose unit system is not UCUM."]),
    ("S-AUDIT", "Chapter 11: audit, provenance and consent", ["area:security"],
     ["FR-1: AuditEvent (IHE BALP) and Provenance generated by default in development and production, adjusted by installed IG profiles.",
      "FR-2: Consent enforced only in production, only for patient data, requires a Consent profile; error ConsentDenied."]),
    ("S-PKG", "Chapter 12: packages and supply-chain security", ["area:packages", "area:security"],
     ["FR-1: barvak install / uninstall, barvak-packages.json and lock file, IG precedence institutional > national > international > base, barvak.toml for runtime configuration.",
      "FR-2: No install scripts, content-addressed store, minimum version selection, 7-day quarantine, provenance signatures, SBOM, capability declarations.",
      "FR-3: The chapter reviews the rule that a directory cannot have a reserved word as its name, such as `api`, `view` or `model` (FR-4 of chapter 06, barvak-lang/spec#24; human decision of 2026-12-24). It is reviewed before v0.4, which implements `api`, and a human decides if it stays."]),
    ("S-AUTH", "Chapter 13: authorization and scopes", ["area:security"],
     ["FR-1: Declarative authorization block applied to Keycloak (barvak auth plan / apply / check).",
      "FR-2: SMART v2 scopes and IHE transaction scopes as typed values (smart.patient(…), ihe.scope(ITI_78)); requires and token.permits."]),
    ("S-DATA", "Chapter 14: data access (db, SQL on FHIR)", ["area:fhir"],
     ["FR-1: db for legacy databases, read-only by default; dataset compiled to SQL on FHIR ViewDefinition.",
      "FR-2: Data access is defined as an abstraction with backends; SQL on FHIR is the first backend. Adding a backend (for example AQL for openEHR, epic 'openEHR capabilities') must not require changes to the language syntax or the type system.",
      "FR-3: AQL is out of scope for this chapter."]),
    ("S-PROFILE", "Chapter 17: profiles", ["area:fhir", "area:types"],
     ["FR-1: `profile` declarations: constraints on a base type (cardinality, fixed values, bindings to ValueSets, extensions, slices, invariants), fully typed.",
      "FR-2: One profile mechanism for both sources: StructureDefinitions of installed implementation guides and profiles declared in Barvak; both produce the same typed representation.",
      "FR-3: Profiles are nominal: a value of the base type becomes a value of the profile only through `conforms`, which narrows the type when validation succeeds.",
      "FR-4: Export of declared profiles to FHIR Shorthand (FSH) with `barvak export fsh`.",
      "FR-5: Which constraints are checked at compile time and which at run time."]),
]
task("R-FHIRVER", "rfcs", "v0.3.0-alpha", "E-SPEC03",
     "RFC: FHIR version support — R5 default, R4, ready for R6", ["type:rfc", "area:fhir", "area:types"],
     size="M", priority="High", blocked_by=["R-PROCESS", "A-ADVISORS", "F-DOCVERIFY"],
     context="Decision of 2026-12-11: Barvak supports FHIR R5 by default, also R4, and is ready for R6. This RFC fixes the design; chapters 10 and 17 depend on it. Drafted by the advisory role fhir, which may also change the row of this RFC in the index (barvak-lang/.github#31); accepted only by a human. Human decisions of 2026-12-16 on its Ready review (https://github.com/barvak-lang/rfcs/issues/18#issuecomment-7787651311): B1 resolved by the advisory write scope of barvak-lang/.github#31; B2, B3 and M2 applied as proposed. The minor findings M1 to M3 of its second Ready review (https://github.com/barvak-lang/rfcs/issues/18#issuecomment-7788252361) were applied on 2026-12-16 by human decision; the review is not repeated. Aligned on 2026-12-16 with the RFC process of barvak-lang/rfcs#5 (human decision); its Verification comes from the default of barvak-lang/.github#70, in Dependencies. Human decision of 2026-12-17 (B1 option (a) of the Ready review of barvak-lang/rfcs#26, https://github.com/barvak-lang/rfcs/issues/26#issuecomment-7814458860, applied here too): drafting this RFC is part of the health primitives work of the role fhir, because it fixes the FHIR version that barvak-lang/rfcs#8 needs.",
     fr=["FR-1: A project's FHIR version is determined by its installed implementation guides; without guides it is R5. Initial rule: guides of different FHIR versions in one project are an error; the RFC presents this rule as an open decision.",
         "FR-2: Types carry their version: `fhir.r4.Patient` and `fhir.r5.Patient` are distinct types; `fhir.Patient` is an alias for the project's version. Passing a resource of one version where another is expected is a compile error.",
         "FR-3: Conversion between versions is explicit, through declared functions backed by the cross-version maps published by HL7; there is never an implicit conversion.",
         "FR-4: Types are generated from StructureDefinition packages with no version-specific logic, so adding R6 means installing its package; R6 is experimental while it is in ballot.",
         "FR-5: Fully typed examples for FR-1 to FR-3.",
         "FR-6: States explicitly whether R4B (4.3.0) is supported, and why.",
         "FR-7: Documents the case of a project that uses a national R4 guide and sends an International Patient Summary in R5, and how explicit conversion (FR-3) resolves it."],
     nfr=["NFR-1: Cites the FHIR R4 (4.0.1), R4B (4.3.0) and R5 (5.0.0) specifications with links to the HL7 version directory on hl7.org, checked at drafting time; states R6's status (ballot or published) from the same source with the date checked; every package of the HL7 cross-version maps is named by package id and version validated against its published source, or marked unverified."],
     ac=["AC-1: The RFC follows `template.md` and is merged with its final `Status:` line after the person who reviews records the decision as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: The PR shows a review by a fhir session other than the one that drafted it, as a comment on the pull request that starts with `fhir review:` and states its model and role; the Agent section of the pull request declares the drafting session (mandatory, decision of 2026-12-11).",
         "AC-3: The RFC has a section that lists the changes it requires in chapter 10 (barvak-lang/spec#30) and chapter 17 (barvak-lang/spec#38)."],
     interfaces=["text/NNNN-fhir-version-support.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-fhir-version-support.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-fhir-version-support.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-fhir-version-support.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), AC-2 (a `fhir review:` comment from a session other than the drafting one, stating its model and role), AC-3, NFR-1 (hl7.org links, R6 status with the date checked, packages validated or marked unverified), the rendered Markdown on GitHub and every link.""")

task("R-TERMSRC", "rfcs", "v0.3.0-alpha", "E-RFC",
     "RFC: Terminology sources and editions", ["type:rfc", "area:terminology"],
     size="M", priority="Medium", blocked_by=["R-PROCESS", "A-ADVISORS", "F-DOCVERIFY"],
     context="Human decision of 2026-12-16 on the Ready review of barvak-lang/rfcs#8 (https://github.com/barvak-lang/rfcs/issues/8#issuecomment-7787553291, B2 option b): the health-primitives RFC records the choice of terminology sources and editions as an open question, and this RFC resolves it, so the question is not lost. Until it is accepted, the advisory role terminology marks every code as unverified (barvak-lang/.github#31 FR-4). Drafted by the advisory role terminology, which may also change the row of this RFC in the index (barvak-lang/.github#31); accepted only by a human. The right edition depends on the country and the project: the RFC assumes none. Human decisions of 2026-12-17 on its Ready review (https://github.com/barvak-lang/rfcs/issues/26#issuecomment-7814458860), applied without a new review: B1 option (a), drafting this RFC is part of the health primitives work of the role terminology, because it comes from B2 option (b) of barvak-lang/rfcs#8; M1, M2, M4 and M6 as proposed; M3 option (a); M5 option (a), barvak-lang/spec#30 is blocked by this RFC. In this RFC, the sources and editions it proposes go in Design; Unresolved questions lists only the ones it leaves open. If FR-3 proposes a FHIR terminology service, it follows the FHIR versions of https://github.com/barvak-lang/.github/blob/develop/docs/decisions/2026-12-11-fhir-version-support.md until barvak-lang/rfcs#18 is accepted; barvak-lang/rfcs#18 is a reference, not a blocker.",
     fr=["FR-1: Decide, with explicit criteria and without assuming a country, which terminology sources and editions Barvak supports and how they are chosen: SNOMED CT (International Edition or a national extension), ICD-10 (WHO or a national modification) and ICD-11, LOINC and UCUM. The list is closed: for each listed source, the RFC proposes whether and how it is supported; any other source goes only to Alternatives or Unresolved questions.",
         "FR-2: How a project declares and pins the sources, editions and versions it uses, and how the compiler and the advisory role terminology use that declaration.",
         "FR-3: Which terminology server or service validates codes, and how a project without access to one works (its codes are marked unverified).",
         "FR-4: The licence constraints of each source, including the sources with restricted licences ATC, WHODrug and MedDRA. The RFC treats them even if it decides to leave them out of v0.3.0-alpha, and then says why (human decision of 2026-12-16), and states how each licence depends on the country or territory and on the kind of user or use, without assuming one, and what that means for content distributed with Barvak (the compiler or packages) versus codes a project only references.",
         "FR-5: Examples of a project declaration, marked illustrative and not normative (`template.md`)."],
     nfr=["NFR-1: Every code in the RFC is marked unverified (role terminology, Never; barvak-lang/.github#31 FR-4). Every edition, release, version, licence term and terminology server cited names its published source with a link and the date checked, or is marked unverified (AGENTS.md §6.2)."],
     ac=["AC-1: The RFC follows `template.md`. Its `Status:` line matches the decision the person who reviews recorded as a comment on the pull request, and its row in README.md shows the same state (RFC process, barvak-lang/rfcs#5).",
         "AC-2: The RFC covers FR-1 to FR-5, including ATC, WHODrug and MedDRA (FR-4)."],
     scope_out=["Terminology namespace APIs (spec chapter 10)", "Implementing terminology validation in the compiler"],
     interfaces=["text/NNNN-terminology-sources-and-editions.md (number assigned by the RFC process)", "README.md (the row of this RFC in the index)"],
     verify="""ls -d text/[0-9][0-9][0-9][0-9]-terminology-sources-and-editions.md README.md >/dev/null && npx markdownlint-cli2@0.24.2 text/[0-9][0-9][0-9][0-9]-terminology-sources-and-editions.md README.md; echo "exit=$?"   # lint: "Linting:" counts every file above, "Summary: 0 issues", exit=0
f=$(ls text/[0-9][0-9][0-9][0-9]-terminology-sources-and-editions.md) && sed -n 1p "$f" | grep -qE '^# RFC [0-9]{4}: .+' && st=$(sed -n 3p "$f" | grep -xE 'Status: (Proposed|Accepted|Rejected|Withdrawn|Superseded)') && diff <(awk '/^```/{c=!c;next} !c && /^## /' template.md) <(awk '/^```/{c=!c;next} !c && /^## /' "$f") >/dev/null && grep -qF "]($f) |" README.md && grep -F "]($f) |" README.md | grep -qE "\\| ${st#Status: } \\|\\$"; echo "structure=$?"   # AC-1 structure and index: structure=0
# Reviewed by the person who reviews the pull request: AC-1 (decision comment, final Status: line and README row agree), the content of AC-2, NFR-1 (every code marked unverified; every edition, version, licence term and server with a link and the date checked, or marked unverified), the rendered Markdown on GitHub and every link.""")

for key, title, areas, fr in SPEC03:
    task(key, "spec", "v0.3.0-alpha", "E-SPEC03", title, ["type:spec", *areas],
         size="M", priority="Medium", blocked_by=["S-TYPES"] + (["R-FHIRVER"] if key in ("S-NS", "S-PROFILE") else []) + (["R-TERMSRC"] if key == "S-NS" else []),
         context="Health-specific chapter. Design decisions not yet covered by an accepted RFC must be drafted as RFCs within this task." + (" RFC 0013 (terminology sources and editions) was accepted on 2026-12-19 (https://github.com/barvak-lang/rfcs/pull/36#issuecomment-7873330083). Human decisions of 2026-12-19 apply its consequences for this chapter: icd is split into icd10 and icd11; atc, whodrug and meddra leave v0.3.0-alpha and are reserved as predeclared names without content (FR-4); the positions recorded with the decision on UCUM go in FR-6; every code in the examples stays unverified unless the chapter names its source (NFR-2). RFC 0014 (health primitives in the core type system) was accepted on 2026-12-19 (https://github.com/barvak-lang/rfcs/pull/37#issuecomment-7875365097); FR-1, FR-2, FR-5 and FR-6 apply its section \"Changes this RFC requires in S-TYPES and S-NS\"." if key == "S-NS" else ""),
         fr=fr,
         nfr=["NFR-2: Every code in the chapter's examples is marked unverified unless the chapter names the source, edition and version it was checked against (RFC 0013)."] if key == "S-NS" else [],
         ac=["AC-1: Every rule has a fully typed example.",
             "AC-2: New design decisions are filed as RFCs and linked."])

epic("E-OPENEHR", "barvak", None,
     "Epic: openEHR capabilities", ["area:openehr"], priority="Low",
     goal="Read openEHR data from Barvak programs through the data access abstraction of chapter 14, with openEHR expertise available as an advisory role. Not planned in any milestone yet; no milestone or dates until it is planned.",
     scope=["Activate an advisory role `openehr` in the same mode as fhir and terminology: RFC drafts and PR reviews only, never implementation",
            "AQL as a data access backend, added without changes to the language syntax or the type system (spec chapter 14)"],
     exit_criteria=["The openehr advisory role has instructions, a subagent and copies in every repository",
                    "A Barvak program runs a typed AQL query through the data access abstraction"])

epic("E-CQL", "barvak", None,
     "Epic: Portable clinical logic: CQL/ELM", ["area:fhir", "area:terminology"], priority="Low",
     goal="Compile rules marked `@portable` to CQL/ELM so they run in existing clinical decision support engines and quality measures. Not planned in any milestone yet; no milestone or dates until it is planned (decision of 2026-12-11). Depends on: an RFC for `rule` declarations and `@` annotations, chapter 17 (profiles), the import of profiles from installed implementation guides, and Code[ValueSet] bindings (barvak-lang/barvak#60).",
     scope=["RFC for `rule` declarations and `@` annotations, including `@portable`", "CQL/ELM output for portable rules"],
     exit_criteria=["A rule marked `@portable` compiles to CQL/ELM"])

epic("E-R6", "barvak", None,
     "Epic: FHIR R6 (experimental)", ["area:fhir"], priority="Low",
     goal="Use FHIR R6 by installing its package, with no compiler change (FHIR version support RFC). Experimental while R6 is in ballot. Not planned in any milestone yet; no milestone or dates until it is planned (decision of 2026-12-11).",
     scope=["Install the R6 core package and generate `fhir.r6.*` types, marked experimental", "Client and services support for R6 servers"],
     exit_criteria=["`fhir.r6.*` types are generated from the R6 package without changes to the generator"])

epic("E-FHIRCONV", "barvak", None,
     "Epic: Explicit FHIR version conversion (R4 and R5)", ["area:fhir"], priority="Low",
     goal="Declared conversion functions between R4 and R5 resources, backed by the HL7 cross-version maps, as the FHIR version support RFC defines. Not planned in any milestone yet; no milestone or dates until it is planned (decision of 2026-12-11).",
     scope=["Conversion functions R4 to R5 and R5 to R4 for the resources the maps cover", "Losses reported at compile time"],
     exit_criteria=["A program converts an R4 Patient to R5 and back with declared functions"])

epic("E-FHIR", "barvak", "v0.3.0-alpha",
     "Epic: FHIR R5 and R4 capabilities", ["area:fhir"],
     goal="Write programs that read, validate and write FHIR R5 (default) and R4 data, running unchanged on three servers.",
     scope=["R5 and R4 type generation", "FHIR client runtime", "Code[ValueSet]", "Profiles from installed implementation guides", "Local servers", "End-to-end example and interoperability tests"],
     exit_criteria=["The end-to-end example passes against HAPI FHIR, Firely Server and Microsoft FHIR Server", "The end-to-end example narrows a resource to a profile of an installed national implementation guide"])

task("H-TYPES", "barvak", "v0.3.0-alpha", "E-FHIR",
     "fhir namespace: generate R5 types from StructureDefinitions", ["type:feature", "area:fhir", "area:types"],
     size="L", priority="High", blocked_by=["S-NS", "I-CLASS", "R-FHIRVER"],
     context="Types come from the official package hl7.fhir.r5.core; the generator has no version-specific logic, so R4 (task 'fhir namespace: R4 types with the same generator') and R6 are packages, not code (FHIR version support RFC).",
     fr=["FR-1: Generator reads StructureDefinitions from an NPM FHIR package and emits Barvak type declarations for resources, datatypes and primitive types, with cardinality mapped to T?, list[T], nonempty[T].",
         "FR-2: Choice types ([x]) and references (Ref[T]) are typed.",
         "FR-3: Types are emitted under their version (`fhir.r5.*`); `fhir.*` is the alias for the project's version."],
     ac=["AC-1: Generated declarations for all R5 resources compile.",
         "AC-2: Snapshot tests for Patient, Observation and ImagingStudy.",
         "AC-3: The PR shows a review by the advisory role fhir (mandatory, decision of 2026-12-11)."],
     interfaces=["packages/fhir-codegen/*", "fhir R5 module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9"])

task("H-TYPESR4", "barvak", "v0.3.0-alpha", "E-FHIR",
     "fhir namespace: R4 types with the same generator", ["type:feature", "area:fhir", "area:types"],
     size="M", priority="High", blocked_by=["H-TYPES"],
     context="Decision of 2026-12-11: R4 is supported because most production systems and national guides still use it. Same mechanism as the R5 types, from the package hl7.fhir.r4.core.",
     fr=["FR-1: Generate `fhir.r4.*` types from hl7.fhir.r4.core with the R5 generator, without version-specific code.",
         "FR-2: A project whose installed guides are R4 gets `fhir.*` as the alias of `fhir.r4.*`; passing an R4 resource where an R5 one is expected is a compile error."],
     ac=["AC-1: Generated declarations for all R4 resources compile.",
         "AC-2: A test shows the compile error of FR-2.",
         "AC-3: The PR shows a review by the advisory role fhir (mandatory, decision of 2026-12-11)."],
     interfaces=["packages/fhir-codegen/*", "fhir R4 module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9"])

task("H-CLIENT", "barvak", "v0.3.0-alpha", "E-FHIR",
     "FHIR client runtime (R5 and R4): read, search, create, update, transaction", ["type:feature", "area:fhir"],
     size="L", priority="High", blocked_by=["H-TYPES", "H-TYPESR4", "I-ASYNC"],
     context="Async, typed FHIR REST operations behind the fhir namespace, for R5 and R4 servers.",
     fr=["FR-1: Operations read, search (typed parameters), create, update, transaction; OperationOutcome mapped to typed errors.",
         "FR-2: Server base URL from barvak.toml.",
         "FR-3: Supports R5 and R4 servers; reads the server's version from its CapabilityStatement (`fhirVersion`) and fails with a typed error when it differs from the version of the types used."],
     nfr=["NFR-1: No PHI in logs by default."],
     ac=["AC-1: Contract tests against a mock server cover every operation and error mapping, for R5 and R4.",
         "AC-2: A test shows the typed error of FR-3.",
         "AC-3: The PR shows a review by the advisory role fhir (mandatory, decision of 2026-12-11)."])

task("H-VALUESET", "barvak", "v0.3.0-alpha", "E-FHIR",
     "Code[ValueSet] bindings backed by a terminology server", ["type:feature", "area:terminology", "area:types"],
     size="M", priority="Medium", blocked_by=["H-TYPES"],
     context="Bindings are checked at build time when the ValueSet is closed.",
     fr=["FR-1: Expand ValueSets at build time ($expand), cache expansions, check exhaustive match over codes."],
     ac=["AC-1: A match missing a code of a closed ValueSet is a compile error listing the missing codes."])

task("H-PROFIMPORT", "barvak", "v0.3.0-alpha", "E-FHIR",
     "Profiles from installed implementation guides: StructureDefinitions as types and `conforms`", ["type:feature", "area:fhir", "area:types"],
     size="L", priority="High", blocked_by=["S-PROFILE", "H-TYPES", "H-TYPESR4", "H-VALUESET"],
     context="Implements the import half of chapter 17 (decision of 2026-12-11), so v0.3.0-alpha works with the profiles of national implementation guides and not only with base FHIR R5. Bindings become Code[ValueSet] types (barvak-lang/barvak#60).",
     fr=["FR-1: Load profile StructureDefinitions from installed implementation guide packages and convert their constraints into types.",
         "FR-2: `conforms` validates a base resource against a profile and narrows its type.",
         "FR-3: Guides for R4 and R5; a profile's type carries the version of its guide."],
     ac=["AC-1: Snapshot tests for at least two profiles of a published implementation guide, one R4 and one R5.",
         "AC-2: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."],
     interfaces=["profile loading module, at the path defined by the compiler stage contracts RFC"])

task("H-SERVICES", "barvak", "v0.3.0-alpha", "E-FHIR",
     "barvak services: local FHIR servers, R5 and R4 (HAPI, Firely, Microsoft)", ["type:feature", "area:cli", "area:fhir"],
     size="M", priority="High", blocked_by=["X-CLI"],
     context="Developers and agents need disposable FHIR servers to test against.",
     fr=["FR-1: `barvak services up fhir-server --engine hapi|firely|microsoft` starts the server in Docker configured for R5; `down` and `status` commands.",
         "FR-2: HAPI FHIR (hapiproject/hapi) is the default.",
         "FR-3: Firely Server (firely/server) requires the user's own license file path; the license is never bundled or committed.",
         "FR-4: Microsoft FHIR Server (mcr.microsoft.com/healthcareapis, R5 image) with its SQL Server container.",
         "FR-5: `--fhir-version r4|r5` (default r5); in v0.3.0-alpha R4 is supported only for HAPI FHIR."],
     ac=["AC-1: Each engine answers GET /metadata with fhirVersion 5.0.0.",
         "AC-2: `--fhir-version r4` starts HAPI FHIR for R4, which answers GET /metadata with fhirVersion 4.0.1."])

task("H-E2E", "barvak", "v0.3.0-alpha", "E-FHIR",
     "End-to-end example: read and validate a Patient on three FHIR servers", ["type:feature", "area:fhir"],
     size="M", priority="High", blocked_by=["H-CLIENT", "H-SERVICES", "H-PROFIMPORT"],
     context="First demonstrable health slice of Barvak. It must show the profiles of national implementation guides (decision of 2026-12-11).",
     fr=["FR-1: examples/patient-read.bvk creates a synthetic Patient, reads it back, checks its type and prints typed fields.",
         "FR-2: The same program runs unchanged against the three engines.",
         "FR-3: The example narrows the Patient with `conforms` to a profile of an installed national implementation guide; the PR names the guide and its version. The guide may be R4; FR-2 then applies only to HAPI FHIR, the one engine `barvak services` starts for R4 in v0.3.0-alpha."],
     ac=["AC-1: CI job runs the example against HAPI; a documented manual run covers Firely and Microsoft.",
         "AC-2: The CI job includes the `conforms` step of FR-3."])

task("H-INTEROP", "barvak", "v0.3.0-alpha", "E-FHIR",
     "Interoperability test suite across FHIR servers", ["type:chore", "area:fhir", "area:ci"],
     size="M", priority="Medium", blocked_by=["H-CLIENT", "H-SERVICES"],
     context="Servers differ in search, transactions and error responses; the language must hide or document those differences.",
     fr=["FR-1: Test suite for read, search, create, update and transaction executed against each engine for R5, and against HAPI FHIR for R4.",
         "FR-2: docs/fhir-server-differences.md records every behavioral difference found."],
     ac=["AC-1: Suite runs per engine and reports results in JSON."])

task("Q-GATE", "barvak", "v0.3.0-alpha", "E-FHIR",
     "Adoption gate: continue, redefine or stop", ["type:chore", "area:governance"],
     executor="Human", size="S", priority="High", blocked_by=["H-E2E", "H-INTEROP"],
     context="Decision of 2026-12-11: the original design document required each phase to be earned with evidence of adoption. This gate closes v0.3.0-alpha; the replanning of v0.4.0-alpha and v0.5.0-alpha starts only after it, so their first tasks are blocked by this issue.",
     fr=["FR-1: The human defines the adoption metrics in this issue before v0.3.0-alpha closes.",
         "FR-2: The human decides continue, redefine or stop, with the measured evidence.",
         "FR-3: The decision and its evidence are recorded in `docs/decisions/` of barvak-lang/.github."],
     ac=["AC-1: Metrics, evidence and decision are recorded."],
     interfaces=["This issue", "docs/decisions/ in barvak-lang/.github"],
     verify="Read the recorded decision.")

# ===================================================== v0.4.0-alpha

epic("E-API", "barvak", "v0.4.0-alpha",
     "Epic: api — Rust backend, OpenAPI contract and typed client", ["area:api", "area:security"],
     goal="`barvak build` turns api declarations into a deployable Rust backend and a generated contract, with a typed TypeScript client, SMART on FHIR / Keycloak authorization and audit by default, as the view and api architecture RFC defines.",
     scope=["Chapter 15 (api)", "Rust server RFC and React / TypeScript target RFC", "Generated contract: OpenAPI and profile types in Rust and TypeScript",
            "Validation from one definition on both sides", "Rust server crate in `dist/backend`", "Authorization and audit by default", "Typed TypeScript client", "`barvak build`"],
     exit_criteria=["An example api builds to `dist/backend` and `dist/contract`, runs as a container, rejects a request without the required scope and records an AuditEvent"])

task("S-API", "spec", "v0.4.0-alpha", "E-API",
     "Chapter 15: api declarations", ["type:spec", "area:api"],
     size="M", priority="High", blocked_by=["R-VIEWAPI", "S-AUTH", "S-AUDIT", "S-ASYNC", "Q-GATE"],
     context="Normative chapter for api, following the accepted view and api architecture RFC.",
     fr=["FR-1: api declarations: resources, actions and handlers with typed input and output from profiles.",
         "FR-2: How an action declares its required scopes (chapter 13) and its audit (chapter 11).",
         "FR-3: Validation rules defined once and applied on both sides."],
     ac=["AC-1: Every rule has a valid and an invalid fully typed example."])

task("R-RUSTAPI", "rfcs", "v0.4.0-alpha", "E-API",
     "RFC: Rust backend for api — server, handlers, deployment and runtime dependencies", ["type:rfc", "area:api", "area:runtime"],
     size="M", priority="High", blocked_by=["R-VIEWAPI", "R-RUSTV02", "Q-GATE"],
     context="The view and api architecture RFC fixes what `dist/backend` contains; this RFC decides how it is built in Rust.",
     fr=["FR-1: HTTP server and async runtime, consistent with the Rust target RFC for v0.2.",
         "FR-2: Mapping of api handlers, validation errors and authorization failures to HTTP responses and OperationOutcome.",
         "FR-3: Deployment as a binary and as a container image.",
         "FR-4: Every runtime dependency it adds (AGENTS.md §7.4)."],
     ac=["AC-1: RFC merged with status Accepted after human approval.",
         "AC-2: A fully typed api example next to the expected Rust output."],
     interfaces=["text/NNNN-rust-backend-api.md (number assigned by the RFC process)"])

task("R-REACT", "rfcs", "v0.4.0-alpha", "E-API",
     "RFC: React and TypeScript target — generated frontend, typed client and runtime dependencies", ["type:rfc", "area:view", "area:api"],
     size="M", priority="High", blocked_by=["R-VIEWAPI", "Q-GATE"],
     context="Second code generation backend (decision of 2026-12-11). Needed in v0.4.0-alpha for the typed client and in v0.5.0-alpha for view.",
     fr=["FR-1: Layout of `dist/frontend`: project structure, build tool, React and TypeScript versions, and how they are pinned.",
         "FR-2: Typed API client generated from the contract.",
         "FR-3: How view constructs map to React components and to the clinical component library, and how external components, hooks and themes plug in.",
         "FR-4: SMART on FHIR / OIDC library for the Keycloak flow, and every runtime dependency it adds (AGENTS.md §7.4)."],
     ac=["AC-1: RFC merged with status Accepted after human approval.",
         "AC-2: A fully typed view example next to the expected TSX output."],
     interfaces=["text/NNNN-react-typescript-target.md (number assigned by the RFC process)"])

task("A-ROLE-FRONTEND", ".github", "v0.4.0-alpha", "E-AGENTSPEC",
     "Role instructions: frontend-react", ["type:docs", "area:governance", "area:view"],
     size="S", priority="High", blocked_by=["A-ROLE-ORCH", "R-REACT"],
     context="Role frontend-react (decision of 2026-12-11: active from v0.4.0-alpha, after the React and TypeScript target RFC and before the typed client). Owns the React and TypeScript code generation backend, the typed API client and the clinical component library in `packages/clinical-ui`, as defined by the accepted React and TypeScript target RFC. Follows the format fixed by the orchestrator role task.",
     fr=["FR-1: `agents/roles/frontend-react.md` and `.claude/agents/frontend-react.md`. " + ROLE_FORMAT,
         "FR-2: Owned paths are listed.",
         "FR-3: This pull request changes only barvak-lang/.github; a sync round of v0.4.0-alpha, created later, copies both files to spec, rfcs and barvak (human decision of 2026-12-16 on the Ready review of barvak-lang/.github#27, B3 corrected the same day).",
         "FR-4: In `agents/roles/README.md`, the `Status:` of frontend-react changes from planned to active, and its `Owns:` line is replaced with the paths of FR-2 (the `Agent role` field follows the README through barvak-lang/.github#78; human decisions of 2026-12-16, the second on the Ready review of barvak-lang/.github#22, https://github.com/barvak-lang/.github/issues/22#issuecomment-7787685620)."],
     nfr=["NFR-1: " + ROLE_LIMIT, "NFR-2: No rule is duplicated from the common contract."],
     ac=["AC-1: The subagent appears in Claude Code `/agents`.", "AC-2: Both files follow the format of FR-1, and NFR-1 holds."],
     interfaces=["agents/roles/frontend-react.md", ".claude/agents/frontend-react.md", "agents/roles/README.md (status and Owns of frontend-react)"],
     verify=_role_check("frontend-react") + """
for r in frontend-react; do sed -n "/^## $r$/,/^## /p" agents/roles/README.md | grep -qx -- '- Status: active' || echo "NOT ACTIVE $r"; done   # FR-4: prints nothing""")

task("P-PROFDECL", "barvak", "v0.4.0-alpha", "E-API",
     "Declared profiles: `profile` grammar, validation and FSH export", ["type:feature", "area:fhir", "area:types"],
     size="M", priority="High", blocked_by=["H-PROFIMPORT", "Q-GATE"],
     context="Implements the declaration half of chapter 17 (decision of 2026-12-11). The generated contract depends on it.",
     fr=["FR-1: Grammar and validation of `profile` declarations, in the same typed representation as imported profiles.",
         "FR-2: `barvak export fsh` writes declared profiles as FSH."],
     ac=["AC-1: Exported FSH compiles with SUSHI and the result validates with the FHIR validator.",
         "AC-2: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."],
     interfaces=["packages/language/src/barvak.langium", "FSH export module, at the path defined by the compiler stage contracts RFC"])

task("P-CONTRACT", "barvak", "v0.4.0-alpha", "E-API",
     "Generated contract: OpenAPI and profile types in Rust and TypeScript", ["type:feature", "area:api", "area:types"],
     size="L", priority="High", blocked_by=["S-API", "R-RUSTAPI", "R-REACT", "H-TYPES", "P-PROFDECL"],
     context="One source of types (view and api architecture RFC): each profile generates one Rust type and one TypeScript type; neither is written by hand.",
     fr=["FR-1: `dist/contract` holds the OpenAPI specification of every api and the profile types.",
         "FR-2: Each profile used by an api generates one Rust type and one TypeScript type."],
     nfr=["NFR-1: Deterministic output."],
     ac=["AC-1: Snapshot tests of the OpenAPI document and of the Rust and TypeScript types for a profile of Patient.",
         "AC-2: The OpenAPI document passes an OpenAPI validator.",
         "AC-3: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."])

task("P-VALID", "barvak", "v0.4.0-alpha", "E-API",
     "Validation on both sides from one definition", ["type:feature", "area:api", "area:validation"],
     size="M", priority="High", blocked_by=["P-CONTRACT"],
     context="The frontend validates for the user experience and the backend for security; the backend has the last word.",
     fr=["FR-1: Validation rules of chapter 15 generate a Rust validator and a TypeScript validator from one definition."],
     ac=["AC-1: The same test cases give the same result in Rust and in TypeScript.",
         "AC-2: A request that skips frontend validation is rejected by the backend.",
         "AC-3: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."])

task("P-SERVER", "barvak", "v0.4.0-alpha", "E-API",
     "api backend: Rust server crate in dist/backend", ["type:feature", "area:api", "area:runtime"],
     size="L", priority="High", blocked_by=["P-CONTRACT", "I-ASYNC"],
     context="Implements the accepted Rust backend RFC for api.",
     fr=["FR-1: `dist/backend` is a Rust crate with the server and the api handlers, using the generated contract types.",
         "FR-2: Deployable as a binary and as a container image."],
     ac=["AC-1: End-to-end tests call every action of an example api over HTTP."])

task("P-AUTH", "barvak", "v0.4.0-alpha", "E-API",
     "api authorization: SMART on FHIR / OIDC token and scope checks with Keycloak", ["type:feature", "area:api", "area:security"],
     size="M", priority="High", blocked_by=["P-SERVER", "S-AUTH"],
     context="Authorization is declared once (chapter 13); the backend verifies tokens and scopes.",
     fr=["FR-1: Token verification and scope checks per action, generated from the declarations.",
         "FR-2: `barvak services up keycloak` starts a local Keycloak configured from the declarations."],
     ac=["AC-1: Requests without a token, with an invalid token and without the required scope are rejected; a request with it succeeds."])

task("P-AUDIT", "barvak", "v0.4.0-alpha", "E-API",
     "api audit by default: AuditEvent and Provenance", ["type:feature", "area:api", "area:security"],
     size="M", priority="High", blocked_by=["P-SERVER", "S-AUDIT"],
     context="Audit is on by default (chapter 11).",
     fr=["FR-1: Every action records an AuditEvent, and every write a Provenance, as chapter 11 defines."],
     nfr=["NFR-1: No patient data in logs."],
     ac=["AC-1: Tests check the AuditEvent and Provenance produced by a read and a write."])

task("P-CLIENT", "barvak", "v0.4.0-alpha", "E-API",
     "Generated typed TypeScript API client", ["type:feature", "area:api", "area:view"],
     size="M", priority="High", blocked_by=["P-CONTRACT", "A-ROLE-FRONTEND"],
     context="The frontend calls the backend only through a client generated from the contract.",
     fr=["FR-1: A typed TypeScript client for every api action, generated as the React and TypeScript target RFC defines."],
     ac=["AC-1: Type-check fails when a call does not match the contract; a test calls the example api."])

task("P-BUILD", "barvak", "v0.4.0-alpha", "E-API",
     "barvak build: dist/backend and dist/contract", ["type:feature", "area:cli", "area:api"],
     size="M", priority="High", blocked_by=["P-SERVER", "P-VALID", "P-CLIENT"],
     context="`barvak build` produces the artifacts of the view and api architecture RFC; `dist/frontend` is added in v0.5.0-alpha.",
     fr=["FR-1: `barvak build` writes `dist/backend` and `dist/contract`; generated code is regenerated on every build and never edited."],
     ac=["AC-1: Two builds of the same input are byte-identical; the backend container starts."])

task("P-E2E", "barvak", "v0.4.0-alpha", "E-API",
     "End-to-end api example with Keycloak and audit", ["type:feature", "area:api"],
     size="M", priority="High", blocked_by=["P-BUILD", "P-AUTH", "P-AUDIT", "H-SERVICES"],
     context="Acceptance test of the milestone.",
     fr=["FR-1: An example api over a FHIR server with synthetic data, built, deployed as a container, protected by Keycloak and audited."],
     ac=["AC-1: CI runs the example and checks a rejected request and a recorded AuditEvent."])

# ===================================================== v0.5.0-alpha

epic("E-VIEW", "barvak", "v0.5.0-alpha",
     "Epic: view — React generation, clinical components and escape hatch", ["area:view"],
     goal="`barvak build` turns view declarations into a React and TypeScript frontend built on a clinical component library, as the view and api architecture RFC defines.",
     scope=["Chapter 16 (view)", "Clinical component library (minimal set)", "Generation to React and TypeScript in `dist/frontend`",
            "SMART on FHIR / OIDC flow and compile-time authorization of view actions", "Escape hatch and extension points"],
     exit_criteria=["Radiology pilot (scheduling and reporting, following the medical imaging guide) built with Barvak, front and back"])

task("S-VIEW", "spec", "v0.5.0-alpha", "E-VIEW",
     "Chapter 16: view, components and extension points", ["type:spec", "area:view"],
     size="M", priority="High", blocked_by=["R-VIEWAPI", "S-API"],
     context="Normative chapter for view, following the accepted view and api architecture RFC.",
     fr=["FR-1: view declarations, use of clinical components, actions bound to api actions.",
         "FR-2: `extern component` and the extension points (hooks, themes).",
         "FR-3: A view that invokes an action its role is not authorized for is a compile error."],
     ac=["AC-1: Every rule has a valid and an invalid fully typed example."])

task("U-UILIB", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Clinical component library: package, patient banner, quantity input and results table", ["type:feature", "area:view"],
     size="L", priority="High", blocked_by=["R-REACT", "A-ROLE-FRONTEND"],
     context="The library is usable by any React application, with or without Barvak (view and api architecture RFC).",
     fr=["FR-1: Package `@barvak/clinical-ui` in `packages/clinical-ui` of the monorepo (decision of 2026-12-11), with its own versioning and public API.",
         "FR-2: Patient banner; quantity input with UCUM units; results table with reference ranges."],
     nfr=["NFR-1: Accessible (keyboard and screen reader); synthetic data in every story and test.", "NFR-2: No dependency on Barvak compiler packages."],
     ac=["AC-1: A plain React application uses the three components from the built package."],
     interfaces=["packages/clinical-ui/*"])

task("U-LICENSE", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Decide the license of @barvak/clinical-ui", ["type:chore", "area:governance", "area:view"],
     executor="Human", size="S", priority="Medium", blocked_by=["Q-GATE"],
     context="The clinical component library must be usable in React applications not built with Barvak (decision of 2026-12-11), so its license is decided on its own.",
     fr=["FR-1: Decide the license of `@barvak/clinical-ui` (`packages/clinical-ui`) and record it, with the reasons, on this issue."],
     ac=["AC-1: The decision and its reasons are recorded on this issue."])

task("U-CODEPICK", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Clinical component: code picker bound to a ValueSet", ["type:feature", "area:view", "area:terminology"],
     size="M", priority="Medium", blocked_by=["U-UILIB", "H-VALUESET"],
     context="Code selection backed by a terminology server ($expand).",
     fr=["FR-1: Picker bound to a ValueSet, searching through the terminology server."],
     nfr=["NFR-1: No invented codes: tests use a ValueSet from a published package or a synthetic one marked as such."],
     ac=["AC-1: Tests against a mock terminology server.",
         "AC-2: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."])

task("U-SDC", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Clinical component: Questionnaire renderer (SDC)", ["type:feature", "area:view", "area:fhir"],
     size="L", priority="Medium", blocked_by=["U-UILIB"],
     context="Renders FHIR Questionnaires following Structured Data Capture.",
     fr=["FR-1: Renders a Questionnaire and produces a QuestionnaireResponse, for the SDC subset the React and TypeScript target RFC lists."],
     ac=["AC-1: Tests with Questionnaires from the SDC specification examples.",
         "AC-2: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."])

task("U-CODEGEN", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Code generation from view to React and TypeScript in dist/frontend", ["type:feature", "area:view"],
     size="L", priority="High", blocked_by=["S-VIEW", "P-CLIENT", "U-UILIB", "P-BUILD"],
     context="Second code generation backend (decision of 2026-12-11).",
     fr=["FR-1: `barvak build` writes `dist/frontend`, a React and TypeScript project with the generated views using the clinical component library and the typed client.",
         "FR-2: Deployable as a static site and as a container.",
         "FR-3: For each `valueset`, the TypeScript emitter writes into the generated TypeScript module of `dist/frontend` (the counterpart of `barvak-runtime`) the TypeScript type of `Code[ValueSet]` (a union of `{ system, code }` object types with literal strings) and its code table, and emits equality, order, `map` keys, `set` items and iteration of codes through functions of that module, never through `===` or the identity of a JavaScript `Map` or `Set`, as RFC 0014 sets them (the `Code[ValueSet]` row of its FR-2 table and rules 1 and 2 of its Rust and TypeScript section; human decision of 2026-12-19)."],
     nfr=["NFR-1: Deterministic output; generated code passes the TypeScript type-check and lint the target RFC defines."],
     ac=["AC-1: Snapshot tests of the generated TSX; the generated project builds."])

task("U-AUTH", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Frontend SMART on FHIR / OIDC flow and compile-time authorization of view actions", ["type:feature", "area:view", "area:security"],
     size="M", priority="High", blocked_by=["U-CODEGEN", "P-AUTH"],
     context="Authorization is declared once; the frontend runs the Keycloak flow.",
     fr=["FR-1: Generated SMART on FHIR / OIDC launch and login with Keycloak.",
         "FR-2: A view that invokes an action its role is not authorized for is a compile error."],
     ac=["AC-1: Validator test for FR-2; end-to-end login against a local Keycloak."])

task("U-EXTERN", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Escape hatch and extension points: extern component, hooks and themes", ["type:feature", "area:view"],
     size="M", priority="Medium", blocked_by=["U-CODEGEN"],
     context="Generated code is never edited; customization goes through declared extension points.",
     fr=["FR-1: `extern component` binds a hand-written React component with a typed interface.",
         "FR-2: Hooks and themes as chapter 16 defines."],
     ac=["AC-1: An example uses an external component and a theme, and survives a rebuild unchanged."])

task("U-GUIDE", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Pin the medical imaging reports guide version for the radiology pilot", ["type:chore", "area:fhir"],
     executor="Human", size="S", priority="High", blocked_by=["Q-GATE"],
     context="The radiology pilot follows the HL7 FHIR Medical Imaging Reports Implementation Guide for Costa Rica, which is still in design and has no URL or version (2026-12-11).",
     fr=["FR-1: If the guide is published, record on this issue its canonical URL and its package id and version.",
         "FR-2: Check that the pinned version covers what the pilot reports need, and list any gap.",
         "FR-3: If the guide is not published when the pilot starts, record that the pilot uses plan B (see the pilot issue).",
         "FR-4: Record the FHIR version of the pinned guide (R4 or R5); the pilot runs entirely in that version (decision of 2026-12-11)."],
     ac=["AC-1: A comment on this issue records either the URL, package, version and FHIR version with the coverage check, or the decision to use plan B."],
     verify="Read the comment on this issue.")

task("U-PILOT", "barvak", "v0.5.0-alpha", "E-VIEW",
     "Radiology pilot: scheduling and reporting built with Barvak", ["type:feature", "area:view", "area:api", "area:fhir"],
     size="L", priority="High", blocked_by=["U-AUTH", "U-EXTERN", "U-CODEPICK", "U-SDC", "P-E2E", "U-GUIDE"],
     context="Success criterion of v0.5.0-alpha (decision of 2026-12-11): radiology scheduling and reporting, front and back, built with Barvak. Reports follow the HL7 FHIR Medical Imaging Reports Implementation Guide for Costa Rica, at the version pinned by U-GUIDE; the guide covers reports, not scheduling.",
     fr=["FR-1: Reporting follows the guide at the version pinned by U-GUIDE.",
         "FR-2: Plan B: if U-GUIDE records that the guide is not published, reporting uses the FHIR R5 base resources DiagnosticReport, ImagingStudy and Observation with profiles declared in Barvak.",
         "FR-3: Scheduling uses the base resources Appointment, Schedule, Slot and ServiceRequest.",
         "FR-4: Front and back generated by `barvak build`; no generated file edited by hand.",
         "FR-5: The pilot runs entirely in the FHIR version that U-GUIDE records, scheduling included (R5 under plan B), so it needs no version conversion (decision of 2026-12-11)."],
     nfr=["NFR-1: Synthetic data only."],
     ac=["AC-1: The pilot runs end to end against a local FHIR server and Keycloak, and its resources validate against the profiles in use (the guide's, or those declared in Barvak under plan B).",
         "AC-2: The PR shows a review by the advisory roles fhir and terminology (mandatory, decision of 2026-12-11)."])

# Decision of 2026-12-11: everything in v0.4.0-alpha and v0.5.0-alpha is provisional.
PROVISIONAL = "Provisional: replanned when v0.3.0-alpha closes (decision of 2026-12-11)."
for _item in ITEMS:
    if _item["milestone"] in ("v0.4.0-alpha", "v0.5.0-alpha"):
        _field = "goal" if _item["kind"] == "epic" else "context"
        _item[_field] = f"{PROVISIONAL} {_item[_field]}"

# ------------------------------------------------------------ rendering

def ref(item):
    return f"{ORG}/{item['repo']}#{item['number']}"


# ---------- task kinds and interfaces (decision of 2026-12-11)
_STACK = {'C-SCAFFOLD': 'ts', 'C-CI': 'ts rust', 'C-INDENT': 'ts', 'C-LEXICAL': 'ts', 'C-MESSAGES': 'ts', 'V-CHANGES': 'ts', 'V-LITERALS': 'ts', 'V-MODULES': 'ts', 'V-NAMES': 'ts', 'G-DECL': 'ts', 'G-FUNC': 'ts', 'G-OPS': 'ts', 'G-FLOW': 'ts', 'G-LOOPS': 'ts', 'G-COLL': 'ts', 'G-ERR': 'ts', 'G-MOD': 'ts', 'G-TEST': 'ts', 'G-IMPORTWORD': 'ts', 'G-VALUESET': 'ts', 'V-TYPES': 'ts', 'V-RULES': 'ts', 'V-RAISES': 'ts', 'V-MATCH': 'ts', 'V-VALUESET': 'ts', 'X-SKELETON': 'ts rust', 'X-CODEGEN': 'ts rust', 'X-VALUESET': 'ts rust', 'X-STDLIB': 'ts rust', 'X-CLI': 'ts rust', 'X-EXAMPLES': 'ts rust', 'L-VSCODE': 'ts', 'I-CLASS': 'ts rust', 'I-ASYNC': 'ts rust', 'I-PARALLEL': 'ts rust', 'I-STDIO': 'ts rust', 'H-TYPES': 'ts rust', 'H-TYPESR4': 'ts rust', 'H-CLIENT': 'ts rust', 'H-VALUESET': 'ts rust', 'H-PROFIMPORT': 'ts', 'H-SERVICES': 'ts', 'H-E2E': 'ts rust', 'H-INTEROP': 'rust', 'P-PROFDECL': 'ts', 'P-CONTRACT': 'ts rust react', 'P-VALID': 'ts rust react', 'P-SERVER': 'ts rust', 'P-AUTH': 'ts rust', 'P-AUDIT': 'ts rust', 'P-CLIENT': 'ts react', 'P-BUILD': 'ts rust', 'P-E2E': 'ts rust', 'U-UILIB': 'react', 'U-CODEPICK': 'react', 'U-SDC': 'react', 'U-CODEGEN': 'ts react', 'U-AUTH': 'ts react', 'U-EXTERN': 'ts react', 'U-PILOT': 'ts rust react'}
_IFACES = {'S-LEX': ['chapters/01-lexical-structure.md', 'README.md (table of contents)'], 'S-TYPES': ['chapters/02-types.md', 'README.md (table of contents)'], 'S-FLOW': ['chapters/03-operators-and-control-flow.md', 'README.md (table of contents)'], 'S-FUNC': ['chapters/04-functions.md', 'README.md (table of contents)'], 'S-ERR': ['chapters/05-errors-and-contracts.md', 'README.md (table of contents)'], 'S-MOD': ['chapters/06-modules.md', 'README.md (table of contents)', 'MVP.md (FR-9)'], 'S-TEST': ['chapters/07-testing.md', 'README.md (table of contents)'], 'S-CLASS': ['chapters/08-classes.md', 'README.md (table of contents)'], 'S-ASYNC': ['chapters/09-concurrency.md', 'README.md (table of contents)'], 'S-NS': ['chapters/10-standard-namespaces.md', 'README.md (table of contents)'], 'S-AUDIT': ['chapters/11-audit-provenance-consent.md', 'README.md (table of contents)'], 'S-PKG': ['chapters/12-packages.md', 'README.md (table of contents)'], 'S-AUTH': ['chapters/13-authorization.md', 'README.md (table of contents)'], 'S-DATA': ['chapters/14-data-access.md', 'README.md (table of contents)'], 'S-API': ['chapters/15-api.md', 'README.md (table of contents)'], 'S-VIEW': ['chapters/16-view.md', 'README.md (table of contents)'], 'S-PROFILE': ['chapters/17-profiles.md', 'README.md (table of contents)'], 'F-BOARD': ['Project 1 (Barvak Roadmap): fields, views and workflows'], 'I-CLASS': ['packages/language/src/barvak.langium', 'packages/language/src/validation/*.ts', 'code generation package, at the path defined by barvak-lang/rfcs#9', 'packages/language/test/**/*.test.ts'], 'I-ASYNC': ['packages/language/src/barvak.langium', 'packages/language/src/validation/*.ts', 'code generation package, at the path defined by barvak-lang/rfcs#9', 'async module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9'], 'I-PARALLEL': ['packages/language/src/barvak.langium', 'packages/language/src/validation/*.ts', 'code generation package, at the path defined by barvak-lang/rfcs#9', 'async module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9'], 'I-STDIO': ['stdlib `.bvk` declarations for files, JSON, CSV, arguments and environment', 'io module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9'], 'H-CLIENT': ['fhir client module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9', 'fhir namespace binding in the code generation package, at the path defined by barvak-lang/rfcs#9', '`barvak.toml` (FHIR server base URL)', "contract tests with a mock FHIR server in the crate's tests"], 'H-VALUESET': ['packages/language/src/validation/*.ts (Code[ValueSet] checks)', 'terminology client module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9', '`barvak.toml` (terminology server)'], 'H-SERVICES': ['packages/cli/src/*.ts (`barvak services`)', 'packages/cli/services/ (container definitions for HAPI FHIR, Firely Server and Microsoft FHIR Server)'], 'H-E2E': ['examples/fhir-patient/ (program and `barvak.toml`)', '.github/workflows/ci.yml (end-to-end job)'], 'H-INTEROP': ['interoperability tests in the `barvak-runtime` crate tests, at the path defined by barvak-lang/rfcs#9', '.github/workflows/interop.yml'], 'P-CONTRACT': ['OpenAPI and type emitters in the code generation package, at the paths defined by the compiler stage contracts RFC', '`dist/contract` layout defined by barvak-lang/rfcs#12'], 'P-VALID': ['validator emitters (Rust and TypeScript) in the code generation package', 'validation module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9'], 'P-SERVER': ['Rust server emitter in the code generation package', 'server module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9', '`dist/backend` layout defined by barvak-lang/rfcs#12'], 'P-AUTH': ['auth module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9', 'packages/language/src/validation/*.ts (scope checks)'], 'P-AUDIT': ['audit module of the `barvak-runtime` crate, at the path defined by barvak-lang/rfcs#9 (AuditEvent and Provenance)'], 'P-CLIENT': ['TypeScript client emitter in the code generation package', '`dist/contract` layout defined by barvak-lang/rfcs#12'], 'P-BUILD': ['packages/cli/src/*.ts (`barvak build`)'], 'P-E2E': ['examples/api-keycloak/ (program, `barvak.toml`, Keycloak realm with synthetic users)', '.github/workflows/ci.yml (end-to-end job)'], 'U-LICENSE': ['This issue', 'packages/clinical-ui/LICENSE', 'docs/decisions/ in barvak-lang/.github'], 'U-CODEPICK': ['packages/clinical-ui/src/code-picker/*'], 'U-SDC': ['packages/clinical-ui/src/questionnaire/*'], 'U-CODEGEN': ['React emitter in the code generation package, at the path defined by the React/TS target RFC', '`dist/frontend` layout defined by barvak-lang/rfcs#12'], 'U-AUTH': ['frontend auth module emitted into `dist/frontend`', 'packages/language/src/validation/*.ts (compile-time authorization)'], 'U-EXTERN': ['packages/language/src/barvak.langium (`extern component`, hooks, themes)', 'React emitter in the code generation package'], 'U-GUIDE': ['This issue (comment with the pinned guide)'], 'U-PILOT': ['examples/radiology-pilot/ (synthetic data only)']}
for _item in ITEMS:
    if _item["kind"] != "task":
        continue
    if _item["key"] in _STACK:
        _item["stack"] = _STACK[_item["key"]].split()
    if _item["key"] in _IFACES:
        assert not _item["interfaces"], _item["key"]
        _item["interfaces"] = _IFACES[_item["key"]]
    assert _item["interfaces"], f"{_item['key']}: Interfaces not defined"
    assert _item["executor"] == "Human" or _item["repo"] != "barvak" or _item["stack"] or _item["key"] in NO_CODE_TASKS, f"{_item['key']}: no stack"


def bullets(lines):
    return "\n".join(f"- {line}" for line in lines) if lines else "- None"


def render(item, index):
    parent = index.get(item["parent"]) if item.get("parent") else None
    blockers = [index[key] for key in item["blocked_by"]]
    lines = [f"<!-- isthmos-key: {item['key']} -->"]
    if item["kind"] == "epic":
        lines += ["## Goal", item["goal"], "",
                  "## Scope", bullets(item["scope"]), "",
                  "## Exit criteria", bullets(item["exit_criteria"]), "",
                  "## Tasks", "Tracked as sub-issues of this epic."]
        return "\n".join(lines)
    base_nfr, base_dod, verify = profile(item)
    if item["stack"]:  # shared requirements of the task kind follow the task's own, numbered (human decision of 2026-12-17)
        nfr = item["nfr"] + [f"NFR-{len(item['nfr']) + k}: {line}" for k, line in enumerate(base_nfr, 1)]
    else:
        nfr = base_nfr + item["nfr"]
    dod = base_dod
    lines += ["## Context", item["context"]]
    if parent:
        lines += ["", f"Parent epic: {ref(parent)}"]
    lines += ["", "## Functional requirements", bullets(item["fr"]),
              "", "## Non-functional requirements", bullets(nfr),
              "", "## Acceptance criteria", "\n".join(f"- [ ] {a}" for a in item["ac"]),
              "", "## Scope",
              "**In:** " + ("; ".join(item["scope_in"]) if item["scope_in"] else "Exactly the requirements above."),
              "",
              "**Out:** " + ("; ".join(item["scope_out"]) if item["scope_out"] else "Anything not listed above."),
              "", "## Interfaces", bullets(item["interfaces"] + ([CHANGELOG_INTERFACE] if item["stack"] and item["executor"] != "Human" and not any(entry.startswith("CHANGELOG.md") for entry in item["interfaces"]) else [])),
              "", "## Dependencies", bullets([f"Blocked by {ref(b)} — {b['title']}" for b in blockers]),
              "", "## Verification", "```bash", verify, "```",
              "", "## Definition of done", "\n".join(f"- [ ] {d}" for d in dod),
              "", "## Execution", f"Executor: **{item['executor']}** · Size: **{item['size']}** · Priority: see the project field"]
    return "\n".join(lines)

# ---------------------------------------------------------------- steps

def setup_labels():
    print("==> Labels")
    for repo in REPOS:
        for name, color, desc in LABELS:
            gh("label", "create", name, "-R", f"{ORG}/{repo}", "--color", color,
               "--description", desc, "--force")
        print(f"    {repo} ok")


def setup_milestones():
    print("==> Milestones")
    for repo in REPOS:
        existing = gh("api", f"repos/{ORG}/{repo}/milestones?state=all&per_page=100",
                      "--jq", ".[].title").splitlines()
        for title, desc in MILESTONES:
            if title not in existing:
                gh("api", f"repos/{ORG}/{repo}/milestones", "-f", f"title={title}",
                   "-f", f"description={desc}")
        print(f"    {repo} ok")


def setup_issue_types():
    print("==> Issue types")
    existing = {t["name"] for t in gh_json("api", f"orgs/{ORG}/issue-types")}
    for name, (desc, color) in ISSUE_TYPES.items():
        if name not in existing:
            gh("api", "-X", "POST", f"orgs/{ORG}/issue-types", "-f", f"name={name}",
               "-f", f"description={desc}", "-f", f"color={color}", "-F", "is_enabled=true")
    print("    ok")


def set_issue_types():
    print("==> Issue type per issue")
    for item in ITEMS:
        wanted = "Epic" if item["kind"] == "epic" else "Task"
        gh("api", "-X", "PATCH", f"repos/{ORG}/{item['repo']}/issues/{item['number']}",
           "-f", f"type={wanted}", "--silent")
    print("    ok")


def setup_project():
    print("==> Project")
    projects = gh_json("project", "list", "--owner", ORG, "--format", "json")["projects"]
    match = [p for p in projects if p["title"] == PROJECT]
    if not match:
        sys.exit(f'Project "{PROJECT}" not found in {ORG}. Create it first.')
    number, project_id = match[0]["number"], match[0]["id"]
    fields = gh_json("project", "field-list", str(number), "--owner", ORG, "--format", "json",
                     "--limit", "100")["fields"]
    names = {f["name"] for f in fields}
    for name, options in PROJECT_FIELDS.items():
        if name not in names:
            gh("project", "field-create", str(number), "--owner", ORG, "--name", name,
               "--data-type", "SINGLE_SELECT", "--single-select-options", ",".join(options))
    fields = gh_json("project", "field-list", str(number), "--owner", ORG, "--format", "json",
                     "--limit", "100")["fields"]
    field_map = {f["name"]: f for f in fields}
    print(f"    {PROJECT} = #{number}")
    return number, project_id, field_map


def existing_issues():
    found = {}
    for repo in REPOS:
        issues = gh_json("issue", "list", "-R", f"{ORG}/{repo}", "--state", "all",
                         "--limit", "500", "--json", "number,body,id")
        for issue in issues:
            body = issue.get("body") or ""
            if "<!-- isthmos-key: " in body:
                key = body.split("<!-- isthmos-key: ", 1)[1].split(" -->", 1)[0]
                found[key] = (repo, issue["number"])
    return found


def create_issues():
    print("==> Issues")
    index = {item["key"]: item for item in ITEMS}
    existing = existing_issues()
    for item in ITEMS:                       # ITEMS is ordered: blockers before dependents
        if item["key"] in existing:
            item["number"] = existing[item["key"]][1]
            item["new"] = False
            print(f"    skip  [{item['repo']}] {item['title']}")
            continue
        url = gh("issue", "create", "-R", f"{ORG}/{item['repo']}", "--title", item["title"],
                 "--body", render(item, index), "--label", ",".join(item["labels"]),
                 *(["--milestone", item["milestone"]] if item["milestone"] else []))
        item["number"] = int(url.rstrip("/").rsplit("/", 1)[1])
        item["url"] = url
        item["new"] = True
        print(f"    new   [{item['repo']}] #{item['number']} {item['title']}")
    for item in ITEMS:
        item.setdefault("url", f"https://github.com/{ORG}/{item['repo']}/issues/{item['number']}")
        item["db_id"] = int(gh("api", f"repos/{ORG}/{item['repo']}/issues/{item['number']}",
                               "--jq", ".id"))
    return index


def link_relations(index):
    print("==> Sub-issues and dependencies")
    for item in ITEMS:
        if not item.get("new"):
            continue
        if item.get("parent"):
            parent = index[item["parent"]]
            result = subprocess.run(
                ["gh", "api", "-X", "POST",
                 f"repos/{ORG}/{parent['repo']}/issues/{parent['number']}/sub_issues",
                 "-F", f"sub_issue_id={item['db_id']}"], capture_output=True, text=True)
            if result.returncode != 0:
                warn(f"sub-issue link failed for #{item['number']} ({result.stderr.strip()[:120]})")
        for key in item["blocked_by"]:
            blocker = index[key]
            result = subprocess.run(
                ["gh", "api", "-X", "POST",
                 f"repos/{ORG}/{item['repo']}/issues/{item['number']}/dependencies/blocked_by",
                 "-F", f"issue_id={blocker['db_id']}"], capture_output=True, text=True)
            if result.returncode != 0:
                warn(f"blocked-by link failed for #{item['number']} <- {key} "
                     "(the dependency is still written in the issue body)")
    print("    ok")


def add_to_project(number, project_id, field_map):
    print("==> Project items and fields")

    def option_id(field_name, option_name):
        field = field_map.get(field_name)
        if not field:
            return None, None
        for option in field.get("options", []):
            if option["name"].lower() == option_name.lower():
                return field["id"], option["id"]
        return field["id"], None

    for item in ITEMS:
        if not item.get("new"):
            continue
        added = gh_json("project", "item-add", str(number), "--owner", ORG,
                        "--url", item["url"], "--format", "json")
        values = {
            "Executor": item["executor"],
            "Size": item["size"],
            "Priority": item["priority"],
            "Status": "Backlog",
        }
        for field_name, option_name in values.items():
            if not option_name:
                continue
            field_id, opt_id = option_id(field_name, option_name)
            if field_id and opt_id:
                gh("project", "item-edit", "--id", added["id"], "--project-id", project_id,
                   "--field-id", field_id, "--single-select-option-id", opt_id)
    print("    ok")


def update_issues(keys):
    print("==> Update existing issues")
    index = {item["key"]: item for item in ITEMS}
    if keys == ["ALL"]:
        keys = [item["key"] for item in ITEMS]
    unknown = [key for key in keys if key not in index]
    if unknown:
        sys.exit(f"Unknown keys: {', '.join(unknown)}")
    existing = existing_issues()
    for item in ITEMS:
        if item["key"] in existing:
            item["number"] = existing[item["key"]][1]
    keyed = {(repo, number): key for key, (repo, number) in existing.items()}
    if keys == [item["key"] for item in ITEMS]:
        keys = [key for key in keys if "number" in index[key]]
    missing = [key for key in keys if "number" not in index[key]]
    if missing:
        sys.exit(f"Not created yet (run without --update first): {', '.join(missing)}")
    number, project_id, field_map = setup_project()
    listing = gh_json("project", "item-list", str(number), "--owner", ORG, "--format", "json",
                      "--limit", "500")["items"]
    project_item = {}
    for entry in listing:
        content = entry.get("content") or {}
        repo = (content.get("repository") or "").split("/")[-1]
        project_item[(repo, content.get("number"))] = entry["id"]

    ids = {}

    def db_id(item):
        if item["key"] not in ids:
            ids[item["key"]] = int(gh("api", f"repos/{ORG}/{item['repo']}/issues/{item['number']}",
                                      "--jq", ".id"))
        return ids[item["key"]]

    for key in keys:
        item = index[key]
        target = f"{ORG}/{item['repo']}"
        gh("issue", "edit", str(item["number"]), "-R", target, "--title", item["title"],
           "--body", render(item, index),
           *(["--milestone", item["milestone"]] if item["milestone"] else []))
        entry = project_item.get((item["repo"], item["number"]))
        for field_name in ("Executor", "Size", "Priority"):
            value = item[field_name.lower()]
            field = field_map.get(field_name)
            option = next((o["id"] for o in (field or {}).get("options", [])
                           if value and o["name"].lower() == value.lower()), None)
            if entry and field and option:
                gh("project", "item-edit", "--id", entry, "--project-id", project_id,
                   "--field-id", field["id"], "--single-select-option-id", option)
        current = gh_json("api", f"repos/{target}/issues/{item['number']}/dependencies/blocked_by") or []
        linked = {issue["id"] for issue in current}
        for issue in current:
            repo = issue["repository_url"].rsplit("/", 1)[-1]
            old_key = keyed.get((repo, issue["number"]))
            if old_key and old_key not in item["blocked_by"]:
                result = subprocess.run(
                    ["gh", "api", "-X", "DELETE",
                     f"repos/{target}/issues/{item['number']}/dependencies/blocked_by/{issue['id']}"],
                    capture_output=True, text=True)
                if result.returncode != 0:
                    warn(f"could not remove {key} <- {old_key} ({result.stderr.strip()[:120]})")
                else:
                    print(f"    removed {key} <- {old_key}")
        for blocker_key in item["blocked_by"]:
            blocker_id = db_id(index[blocker_key])
            if blocker_id in linked:
                continue
            result = subprocess.run(
                ["gh", "api", "-X", "POST",
                 f"repos/{target}/issues/{item['number']}/dependencies/blocked_by",
                 "-F", f"issue_id={blocker_id}"], capture_output=True, text=True)
            if result.returncode != 0:
                warn(f"blocked-by link failed for {key} <- {blocker_key} ({result.stderr.strip()[:120]})")
        print(f"    updated [{item['repo']}] #{item['number']} {item['title']}")


def main():
    if "--update" in sys.argv:
        position = sys.argv.index("--update")
        if position + 1 >= len(sys.argv):
            sys.exit("--update needs a comma-separated list of keys")
        update_issues([key for key in sys.argv[position + 1].split(",") if key])
        return
    setup_labels()
    setup_milestones()
    setup_issue_types()
    number, project_id, field_map = setup_project()
    index = create_issues()
    set_issue_types()
    link_relations(index)
    add_to_project(number, project_id, field_map)
    epics = sum(1 for i in ITEMS if i["kind"] == "epic")
    print(f"==> Done: {epics} epics, {len(ITEMS) - epics} tasks")


if __name__ == "__main__":
    main()
