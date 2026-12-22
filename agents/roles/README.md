# Agent roles

This file is the registry of agent roles. Each role is an H2 section, named
after the role, with the bullets Kind, Purpose, Owns, Never and Status, in
that order. Kind is implementer, reviewer, advisory or coordinator. Status is
active or planned.

Roles are added, removed or activated only by changing this file in a pull
request, never by hand on the board. The `Agent role` project field and its
values are derived from this file by [barvak-lang/.github#78][g78]; they are
never set by hand.

Tasks with no stage (governance, documentation, RFCs, specification chapters)
have no role; their pull requests declare `Role: none`.

[g26]: https://github.com/barvak-lang/.github/issues/26
[g31]: https://github.com/barvak-lang/.github/issues/31
[g40]: https://github.com/barvak-lang/.github/issues/40
[g78]: https://github.com/barvak-lang/.github/issues/78
[g81]: https://github.com/barvak-lang/.github/issues/81
[i99]: https://github.com/barvak-lang/barvak/issues/99
[agents]: ../../AGENTS.md

## orchestrator

- Kind: coordinator
- Purpose: creates Tasks only in Backlog; launches agents on Ready tasks, at
  most two at a time and never two in the same repository; cleans up after
  merges; records lessons learned.
- Owns: the entries of the roadmap registry in
  `scripts/barvak-roadmap-setup.py`
- Never: moves a task to Ready; merges ([AGENTS.md][agents] §3.9); proposes
  a process improvement unless an agent stopped or failed because of it, and
  then it first explains what happened.
- Status: active

## grammar-parser

- Kind: implementer
- Purpose: implements the grammar and parser stage of the compiler.
- Owns: the grammar, the AST and syntax errors; the exact paths are added by
  [barvak-lang/.github#81][g81] once the compiler packages exist.
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: active

## semantics-types

- Kind: implementer
- Purpose: implements the semantics and types stage of the compiler.
- Owns: scoping, the type system and validations; the exact paths are added
  by [barvak-lang/.github#81][g81] once the compiler packages exist.
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: active

## execution

- Kind: implementer
- Purpose: implements the execution stage of the compiler.
- Owns: code generation to Rust, the runtime and the standard library; the
  exact paths are added by [barvak-lang/.github#81][g81] once the compiler
  packages exist.
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: active

## qa-conformance

- Kind: implementer
- Purpose: maintains the golden and conformance tests of the compiler.
- Owns: `tests/golden/**` and `tests/conformance/**` in barvak-lang/barvak, the
  protected paths of [barvak-lang/.github#26][g26] declared by
  [barvak-lang/barvak#99][i99]. Unit and snapshot tests under `packages/**`
  belong to the role of their stage and are not protected.
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: active

## reviewer

- Kind: reviewer
- Purpose: does the Ready review of issues and the review of pull requests,
  only by comments. The human review stays with the human.
- Owns: none
- Never: owns paths; reviews a task that its session worked on
  ([AGENTS.md][agents] §2); acts other than by comments; merges (§3.9).
- Status: active

## fhir

- Kind: advisory
- Purpose: writes RFC drafts and reviews on FHIR; made active by
  [barvak-lang/.github#31][g31].
- Owns: what [barvak-lang/.github#31][g31] gives it: RFC drafts under `text/**`
  of barvak-lang/rfcs with status Proposed, the row of its own RFC in the index
  of `README.md` of barvak-lang/rfcs, and pull request review comments.
- Never: makes design decisions, which exist only as RFCs accepted by a
  human ([AGENTS.md][agents] §1.4); writes anything other than RFC drafts and
  reviews; merges (§3.9).
- Status: active

## terminology

- Kind: advisory
- Purpose: writes RFC drafts and reviews on terminology; made active by
  [barvak-lang/.github#31][g31].
- Owns: what [barvak-lang/.github#31][g31] gives it: RFC drafts under `text/**`
  of barvak-lang/rfcs with status Proposed, the row of its own RFC in the index
  of `README.md` of barvak-lang/rfcs, and pull request review comments.
- Never: makes design decisions, which exist only as RFCs accepted by a
  human ([AGENTS.md][agents] §1.4); writes anything other than RFC drafts and
  reviews; merges (§3.9).
- Status: active

## tooling-lsp

- Kind: implementer
- Purpose: planned role for the language server tooling; its work is set by
  the task that makes it active.
- Owns: none until active
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: planned

## package-manager

- Kind: implementer
- Purpose: planned role for the package manager; its work is set by the task
  that makes it active.
- Owns: none until active
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: planned

## frontend-react

- Kind: implementer
- Purpose: planned role for the React frontend; made active by
  [barvak-lang/.github#40][g40].
- Owns: none until active
- Never: changes files outside the Interfaces section of its issue
  ([AGENTS.md][agents] §3.4); merges (§3.9); edits another agent's branch
  (§7.5).
- Status: planned

## openehr

- Kind: advisory
- Purpose: planned advisory role on openEHR; its work is set by the task
  that makes it active.
- Owns: none until active
- Never: makes design decisions, which exist only as RFCs accepted by a
  human ([AGENTS.md][agents] §1.4); merges (§3.9).
- Status: planned
