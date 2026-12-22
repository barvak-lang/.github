# barvak-lang/.github

Shared contract and tooling for the repositories of the `barvak-lang` organization:
[AGENTS.md](AGENTS.md), issue forms, the pull request template and the push guards.

## Push guards

The organization is on the Free plan, so `develop` and `main` have no server-side protection.
Two local hooks enforce [AGENTS.md](AGENTS.md) §7.1 (never push directly to `main` or `develop`):

| Hook | Stops | File |
|---|---|---|
| git pre-push | Any agent and any human pushing to, force-pushing to or deleting `develop` or `main`. | [`.githooks/pre-push`](.githooks/pre-push) |
| Claude Code PreToolUse | Claude Code before the command runs: pushes to `develop` or `main`, `git push --all` or `--mirror`, `--no-verify`, changes to `core.hooksPath` other than `.githooks`, and merges (`gh pr merge`, merges through `gh api`, AGENTS.md §3.9). | [`.claude/settings.json`](.claude/settings.json), [`.claude/hooks/block-protected-push.sh`](.claude/hooks/block-protected-push.sh) |

Neither hook has a bypass variable. Work reaches `develop` and `main` only through pull requests
merged by a human on GitHub.

### Setup

Run once in every clone:

```bash
git config core.hooksPath .githooks
```

The Claude Code hook warns when a push runs in a clone where this is not set.

Prerequisites: POSIX `sh` and `git`. The Claude Code hook also needs
[`jq`](https://jqlang.org/) to read its input; without `jq` it denies every Bash command.

### Known limit

Agents other than Claude Code, Codex included, can skip the git pre-push hook with
`git push --no-verify`. Only the Claude Code hook blocks that flag. For those agents the rule
rests on AGENTS.md §7.1 and on human review.

### Tests

```bash
sh tests/hooks/test-pre-push.sh && sh tests/hooks/test-claude-hook.sh
```
