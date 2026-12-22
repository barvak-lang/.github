# Barvak — Working Context

Copy of the working context kept in barvak-lang/.github/docs. It is non-authoritative (AGENTS.md §1):
issues, their epics and accepted RFCs win on any difference.

This file hands off the context of the design conversation held in Claude (December 2026) so that
any session (Claude Code, other agents, humans) can continue from the same point.
It is temporary: its content must end up in GitHub issues, RFCs and the `spec` repository.
Once that happens, delete this file.


---

## 1. What Barvak is

A strongly typed programming language for health software. Its purpose is to solve technical,
syntactic and semantic interoperability inside the language itself, so developers can build
health applications without being experts in HL7 FHIR, openEHR, IHE or clinical terminologies.

- Name: **Barvak** (previously "Isthmos", renamed by RFC 0015; before that
  "Istmo", renamed because of an existing Rust crate `istmo`).
- Intended domain: barvak.dev (not registered). GitHub organization: `barvak-lang`, display name "Barvak Health".
- Reservations (RFC 0015): only the organization `barvak-lang` is held; the npm scope `@barvak` and the domain `barvak.dev`, with `registry.barvak.dev`, are the intended names and are not reserved.
- Everything public is in **English**. All repositories are **private until the first beta**,
  except `.github`, made public on 2026-12-06 (organization profile and default community files).
- Legal home (Meddyg, personal, or a dedicated "Barvak" legal entity) is **not decided yet**.
- File extension `.bvk`, MIME type `text/x-barvak`.
- License chosen: **Apache-2.0**.

## 2. Language design decisions

### Syntax
- Python-like indentation, English keywords.
- **Explicit types everywhere**: `let name: Type = value`, `const`, parameters, return types,
  `-> none`, typed anonymous functions `function(item: T) -> bool: ...`, typed `match` bindings.
- **No single-letter identifiers**; names must be descriptive.
- `function` for free functions, `method` inside classes. **No dunder methods** (`__init__` etc.).
- Compact type notation (decided explicitly; a fully "declarative" notation like
  `list of Patient` was evaluated and **rejected** as less clear and pragmatic):
  `T?`, `list[T]`, `nonempty[T]`, `map[K, V]`, `set[T]`, `Code[ValueSet]`, `Task[T]`,
  `Quantity[dimension]` (UCUM), `Id[T]`, `Ref[T]`, `PHI[T]`.

### Classes
- `constructor(private readonly name: T)` parameter properties, `this`, `extends`, `implements`.
- Modifiers: `public` (default), `private`, `protected`, `abstract`, `override` (mandatory),
  `static`, `readonly`. Single inheritance.

### Errors and contracts
- `error Name(field: T)` declarations, `raise`, `raises` in signatures (compiler-enforced).
- `try` / `except` / `finally` (chosen over try/catch).
- `require` / `ensure` contracts; `expect` in tests.

### Concurrency (v0.2)
- `async function` returns `Task[T]`, consumed with `await`. **No user-facing promises.**
- Structured parallelism block (keyword to be decided by RFC) with cancellation and error propagation.

### Health-specific features
- FHIR versions (decision of 2026-12-11): R5 by default, R4 supported, ready for R6. The project's
  version comes from its installed guides (R5 without guides; guides of different versions are an
  error as an initial rule, open in the RFC). Types carry their version (`fhir.r4.Patient` and
  `fhir.r5.Patient` are distinct; `fhir.Patient` is the alias for the project's version); passing one
  version where another is expected does not compile. Conversion is always explicit, through declared
  functions backed by the HL7 cross-version maps. Types are generated from StructureDefinition
  packages without version-specific logic, so R6 is a package (experimental while in ballot).
  RFC barvak-lang/rfcs#18 (also decides R4B 4.3.0); R4 types barvak-lang/barvak#92; epics R6
  (barvak-lang/barvak#90) and explicit conversion (barvak-lang/barvak#91), both without milestone.
- Built-in namespaces that connect to preconfigured implementations:
  `fhir`, `snomed`, `loinc`, `icd`, `ucum`, `atc`, `whodrug`, `meddra`, `openehr`, `openhie`,
  `ihe`, `smart`, `db` (also `dicom`, `hl7v2`, `gs1`). They are predeclared names that cannot be
  redefined, not keywords (2026-12-11). Example intent: `meddra.smq.find(...)`.
- Reserved words: full list in chapter 01 (spec#19), all reserved from v0.1; allowed as member names
  after `.`, field names and named-argument names. `map[K, V]` is the map type; the mapping
  declaration is `mapping`.
- Profiles (chapter 17, spec#38): imported from installed IGs in v0.3 (barvak-lang/barvak#87),
  declared with `profile` and exported to FSH in v0.4 (barvak-lang/barvak#89). Nominal, narrowed with
  `conforms`; `Code[ValueSet]` with exhaustive `match`.
- Canonical `model` with `maps to fhir` / `maps to openehr` (maps without depending on either);
  compiled to FHIRconnect and run on openFHIR.
- Multi-storage: primary plus replicas through an outbox.
- **Audit and Provenance** (AuditEvent per IHE BALP) on by default in development and production;
  adjusted by installed IG profiles.
- **Consent** only in production, only for patient data, requires a Consent profile
  (even a local one); error `ConsentDenied`.
- IHE transactions with typed actors (PDQm ITI-78, PIXm ITI-83, MHD ITI-65/67/68).
- Declarative `authorization` block applied to Keycloak through its admin API:
  `barvak auth plan / apply / check`.
- Scopes: SMART v2 plus IHE transaction scopes, typed: `smart.patient(...)`, `ihe.scope(ITI_78)`;
  `requires`, `token.permits`.
- Data access: `db` for legacy databases (read-only by default); `dataset` compiled to
  SQL on FHIR ViewDefinition. Typed AQL (`query` / `aql"""..."""`) is deferred to the epic
  "openEHR capabilities" (barvak-lang/barvak#65), not scheduled.
- MCP: `barvak mcp` dev server; apps can expose `mcp` blocks with PHI denied by default.

### Packages and tooling
- `barvak install` / `uninstall`; `barvak-packages.json` + lock file; `barvak.toml` only for runtime config.
- IG precedence: institutional > national > international > base. FHIR version inferred from IGs; R6 as ballot.
- `barvak services` starts local servers (HAPI FHIR, Firely Server, Microsoft FHIR Server,
  Snowstorm, WHO ICD-API container, EHRbase, Keycloak, Orthanc).
- Supply-chain security: no install scripts, content-addressed store (no node_modules black hole),
  minimum version selection, 7-day quarantine, Sigstore-style provenance, SBOM, capability declarations.
- Third-party packages allowed; `extern` means Rust crates in the backend and `extern component` (React) in a view.

### Implementation
- Parser and language server: decided by RFC 0009 (barvak-lang/rfcs#7; RFC 0006 Langium withdrawn 2026-12-11); Tree-sitter grammar in parallel for editors and GitHub.
- Execution: **Barvak transpiles to Rust from the alpha onwards** (decision of 2026-12-09; replaces
  "TypeScript on Node.js for alpha"). Three RFCs: RFC 0009 compiler and LSP implementation language
  (barvak-lang/rfcs#7; the human leans toward TypeScript/Langium emitting Rust); Rust target for v0.1
  (mapping, `barvak-runtime` crate, cargo pipeline, diagnostics); Rust target for v0.2 (inheritance,
  async). rust-anything (incremental migration tool) was evaluated and **rejected** (2026-12-10);
  principle kept: any future migration uses the golden and conformance suites as equivalence oracle.
- Compiler passes are pure functions over a simple data representation, separate from the Langium
  AST (principle for the "Compiler stage contracts" RFC).
- **view and api** (decision of 2026-12-11): class, interface, concurrency, api and view are kept.
  The language core and the backend are generated in Rust; `view` is a higher-level layer that
  compiles to React. `barvak build` writes `dist/backend` (Rust crate), `dist/frontend` (React +
  TypeScript with a typed client) and `dist/contract` (OpenAPI and profile types). One source of
  types, validation on both sides (the backend has the last word), authorization declared once
  (SMART/OIDC with Keycloak; an unauthorized view action is a compile error), a clinical component
  library `@barvak/clinical-ui` in `packages/clinical-ui`, `extern component` as escape hatch,
  generated code never edited. Architecture RFC: barvak-lang/rfcs#12. `view`, `api`, `interface` and
  `component` are reserved from v0.1.

### Known risks
- MUMPS precedent (domain-specific languages that isolate their community). Mitigation: generated output
  can be kept without Barvak (normal cargo workspace and React project; barvak-lang/rfcs#9 FR-6).
- Software as a Medical Device (SaMD) regulation for clinical logic.
- Most production systems and national IGs are still FHIR R4: R4 is supported from v0.3 (HAPI FHIR only
  for R4 in v0.3). The radiology pilot runs entirely in the FHIR version of its guide, so it needs no conversion.

## 3. Roadmap

Schedule (2027, about 5 h/week of human review with Claude and Codex as implementers;
generated by `.github/scripts/barvak-roadmap-schedule.py`, which also sets project Start/Target dates).
Dates (applied 2026-12-11, barvak-lang/.github#51; no fixed windows, later milestones move as needed): Foundations
2026-12-14 → 2027-03-26 · v0.1.0-alpha → 08-20 · v0.2.0-alpha → 11-12 · v0.3.0-alpha → 2028-02-04 ·
v0.4.0-alpha → 2028-06-16 · v0.5.0-alpha → 2028-09-29 (v0.4 and v0.5 are provisional and are
replanned after the adoption gate that closes v0.3, barvak-lang/barvak#88).
The original design document is in barvak-lang/rfcs as `reference/design-vision.md` (non-normative).
Scaffold, CI, chapter 01, the lexer and the walking skeleton start early, in February-March 2027.
The model: 2 agent lanes, a pace per milestone, the human's 3 slots a week shared
by reviews and Human tasks (1 slot in the holiday weeks starting 2026-12-21 and 2026-12-28), 5 business days of decision margin on critical-path RFCs. The health
specification (spec#29) runs in the v0.2 period. barvak-lang/.github#39 recalibrates the model with the
measured review velocity, starting no earlier than 2027-02-08.
Public presentation and videos after v0.3.0-alpha (closes February 2028); first build-in-public videos
possible after v0.1.0-alpha.

| Milestone | Content |
|---|---|
| Foundations | Agent specialization (roles, protocol check, push hooks, distribution, test protection, role files), license, community files, board, governance, spec outline, MVP scope, RFC process, RFC 0009 and the Rust v0.1 target RFC |
| v0.1.0-alpha | Advisory roles and the health-primitives RFC, lightweight syntax test on chapters 01–04 (spec#37), executable sequential core: operators, if/elif/else, match, loops, collections, functions, errors, modules, stdlib (text, math, dates, console), test blocks, Rust code generation, `barvak check/run/test`, VS Code extension, CI |
| v0.2.0-alpha | Rust v0.2 target RFC, classes, async/await with `Task[T]`, structured parallelism (window also hosts the v0.3 health specification) |
| v0.3.0-alpha | FHIR version support RFC (in the v0.2 period), FHIR **R5** and **R4** types from the core packages, FHIR client for R5 and R4 (version read from the CapabilityStatement), `Code[ValueSet]`, profiles from installed R4 and R5 IGs, `barvak services` (R4 on HAPI FHIR), end-to-end example running unchanged on **HAPI FHIR, Firely Server and Microsoft FHIR Server** with a national IG profile, interoperability test suite, adoption gate |
| v0.4.0-alpha | api (barvak-lang/barvak#67): Rust backend, OpenAPI contract, typed TypeScript client, SMART/Keycloak authorization, audit by default; role frontend-react activated |
| v0.5.0-alpha | view (barvak-lang/barvak#76): React generation, minimal clinical component library, escape hatch; success criterion: radiology pilot (scheduling and reporting) built with Barvak, front and back |

## 4. Repositories (organization `barvak-lang`)

- `.github` (public since 2026-12-06) — community health files, AGENTS.md, issue forms, org profile, roadmap scripts.
- `spec` (private) — language specification (one Markdown file per chapter; output of issues).
- `rfcs` (private) — design proposals and recorded decisions.
- `barvak` (private) — monorepo (pnpm workspaces); package list follows RFC 0009 and the Rust v0.1 target RFC.
- openEHR (advisory role, AQL backend): epic barvak-lang/barvak#65 in Backlog, no
  milestone.
- Portable clinical logic (CQL/ELM, `@portable` rules): epic barvak-lang/barvak#86, no milestone.
- FHIR R6 (experimental): epic barvak-lang/barvak#90; explicit FHIR version conversion: epic barvak-lang/barvak#91; no milestone.
- Later: `tree-sitter-barvak`, `vscode-barvak` (if split), `registry`, `services`, `website`, `playground`.
- Role files and subagents are copied to every repository (drift-checked).
- The organization is on the GitHub **Free** plan: private repositories have no branch protection or
  rulesets. Guards are CI checks (protocol check) and local hooks (Claude Code PreToolUse, git pre-push).

Local layout: one clone per repository under the same parent folder.

## 5. Way of working: issues are the only source of truth

- Every requirement (functional and non-functional) lives in GitHub issues in the
  **"Barvak Roadmap"** organization project. Nothing is worked on outside an issue.
- Hierarchy: Epic → Task (native sub-issues), dependencies with "blocked by".
- Each Task has: Context, Functional requirements (FR-n), Non-functional requirements,
  Acceptance criteria (AC-n), Scope, Interfaces, Dependencies, Verification commands,
  Definition of done.
- Project fields: Status (Backlog, Ready, In progress, In review, Blocked, Done), Type (Epic/Task —
  native organization issue types; "Type" is a reserved project field name),
  Executor (Agent/Human), Size (XS–L), Priority (High/Medium/Low).
- Agent loop (AGENTS.md): take a Task with Status=Ready, Executor=Agent, no open blockers → label
  `agent:working` → branch `feature/issue-<number>-<slug>` from `develop` → PR into `develop` with
  `Closes <issue>` → Status=In review, label `needs:review`. Only humans merge.
- Agent roles (epic barvak-lang/.github#21): orchestrator, grammar-parser, semantics-types, execution,
  qa-conformance, reviewer; advisory fhir and terminology (RFC drafts and reviews only); planned
  tooling-lsp, package-manager; openEHR excluded until an epic requires it.
- Cross-model review (Claude ↔ Codex) before human review, triggered by hand for now.
- Protected tests: a PR that touches golden or conformance tests cannot touch any other path.
- Additions an agent makes on its own initiative are marked `[MINE]` and wait for human approval
  before they are applied on GitHub or committed (AGENTS.md §3.4, §7.6).
- Learning loop: PRs have a Lessons learned section; lessons become CI checks, tests or rules.
- Priority lives only in the project field, not in issue bodies.
- Stop rule: on any ambiguity in a claimed task, comment the question on the issue, add
  `needs:human-decision`, set Status=Blocked and stop. Never guess. A task that does not meet the
  conditions to be picked is not claimed: the agent reports it to the person running the session.
- Design decisions only through RFCs accepted by a human. Humans move Tasks to Ready and approve merges.
- Never real patient data: synthetic data only.

## 6. Current status (2026-12-11)

Done:
- Organization `isthmos` created; four repositories created and cloned.
- Logos: official (light and dark) and GitHub avatar — arch symbol, navy `#1E3A8A` and amber
  `#F59E0B`, Python-inspired "eyes" and rounded feet, Manrope 800 wordmark,
  tagline "HEALTH INTEROPERABILITY LANGUAGE".
- Gitflow in every repository (isthmos/.github#16, #18); head branches deleted automatically on merge.
- F-AGENTS done (AGENTS.md, issue forms, PR template).
- Roadmap applied on GitHub on 2026-12-11: 126 items (18 epics, 108 tasks) in the Isthmos Roadmap
  project, with sub-issues, blocked-by links, fields, Start/Target dates and milestone due dates
  through v0.5.0-alpha (section 3).
- isthmos/.github#20 / PR #33 (in review): six review rounds, all already applied on GitHub; the PR
  carries the roadmap scripts, AGENTS.md, the PR template and these documents.
- isthmos/rfcs#16 / PR rfcs#17: the original design document added as a non-normative reference
  (approved; merged by the human).

Next steps:
1. Merge PR #33.
2. Human tasks in Foundations: license (F-LICENSE), role list and field (A-ROLES), board (F-BOARD),
   governance (F-GOVERNANCE).
3. Recalibrate the schedule from 2027-02-08 (isthmos/.github#39); later adjustments
   enter through it or through new issues.
4. Decide terminology sources and editions (open; resolved in the RFC that needs it).

Reference material:
- The original design document (English header, Spanish body) is in isthmos/rfcs at
  `reference/design-vision.md`: non-normative input for the RFCs; follow its table of superseded sections.
