#!/bin/sh
# Tests for .claude/hooks/block-protected-push.sh (issue barvak-lang/.github#24, AC-2).
# Feeds sample PreToolUse input to the hook and checks its decision:
# exit code 2 with the rule on stderr means denied; exit code 0 means allowed.
# Requires jq, like the hook itself.
# Usage: sh tests/hooks/test-claude-hook.sh
set -u

repo_root=$(cd "$(dirname "$0")/../.." && pwd)
hook="$repo_root/.claude/hooks/block-protected-push.sh"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

GIT_CONFIG_GLOBAL=/dev/null
GIT_CONFIG_NOSYSTEM=1
GIT_AUTHOR_NAME=Test
GIT_AUTHOR_EMAIL=test@example.invalid
GIT_COMMITTER_NAME=Test
GIT_COMMITTER_EMAIL=test@example.invalid
export GIT_CONFIG_GLOBAL GIT_CONFIG_NOSYSTEM GIT_AUTHOR_NAME GIT_AUTHOR_EMAIL \
  GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL

failures=0
pass() { printf 'ok   - %s\n' "$1"; }
fail() { printf 'FAIL - %s\n' "$1"; failures=$((failures + 1)); }

# make_repo <dir> <branch> <set hooksPath: yes|no>
make_repo() {
  git init -q -b "$2" "$1"
  git -C "$1" commit -q --allow-empty -m "Synthetic commit"
  mkdir -p "$1/.githooks"
  if [ "$3" = yes ]; then git -C "$1" config core.hooksPath .githooks; fi
}
make_repo "$work/on-develop" develop yes
make_repo "$work/on-main" main yes
make_repo "$work/on-feature" feature/issue-1-x yes
make_repo "$work/no-hooks-path" feature/issue-1-x no

# run_hook <cwd> <command>: sets $code, $out (stdout) and $err (stderr).
run_hook() {
  jq -n --arg cwd "$1" --arg cmd "$2" \
    '{session_id: "test", hook_event_name: "PreToolUse", cwd: $cwd,
      tool_name: "Bash", tool_input: {command: $cmd}}' >"$work/input.json"
  "$hook" <"$work/input.json" >"$work/stdout" 2>"$work/stderr"
  code=$?
  out=$(cat "$work/stdout")
  err=$(cat "$work/stderr")
}

# denied <rule> <cwd> <command>
denied() {
  run_hook "$2" "$3"
  if [ "$code" -eq 2 ] && printf '%s' "$err" | grep -q "AGENTS.md $1"; then
    pass "denied ($1): $3"
  else
    fail "expected denial citing $1: $3 (exit $code, stderr: $err)"
  fi
}

# allowed <cwd> <command>
allowed() {
  run_hook "$1" "$2"
  if [ "$code" -eq 0 ]; then
    pass "allowed: $2"
  else
    fail "expected allowed: $2 (exit $code, stderr: $err)"
  fi
}

dev="$work/on-develop"
main="$work/on-main"
feat="$work/on-feature"

echo "# FR-2: pushes to develop or main"
denied §7.1 "$feat" "git push origin develop"
denied §7.1 "$feat" "git push origin main"
denied §7.1 "$feat" "git push -u origin HEAD:develop"
denied §7.1 "$feat" "git push --force origin main"
denied §7.1 "$feat" "git push origin +feature/issue-1-x:main"
denied §7.1 "$feat" "git push origin refs/heads/develop"
denied §7.1 "$feat" "git push origin --delete develop"
denied §7.1 "$feat" "git push origin :main"
denied §7.1 "$feat" "git push origin feature/issue-1-x develop"
denied §7.1 "$feat" "git -C $dev push origin develop"
denied §7.1 "$feat" "git fetch && git push origin develop"
denied §7.1 "$feat" "sh -c 'git push origin main'"

echo "# FR-2: pushes without refspec while on develop or main"
denied §7.1 "$dev" "git push"
denied §7.1 "$dev" "git push origin"
denied §7.1 "$main" "git push -u origin HEAD"
denied §7.1 "$feat" "cd $main && git push"

echo "# FR-2: --all, --mirror and --no-verify"
denied §7.1 "$feat" "git push --all"
denied §7.1 "$feat" "git push origin --branches"
denied §7.1 "$feat" "git push --mirror origin"
denied §7.1 "$feat" "git push --no-verify origin feature/issue-1-x"
denied §7.1 "$feat" "git commit --no-verify -m Synthetic"

echo "# FR-2: changes to core.hooksPath other than setting it to .githooks"
denied §7.1 "$feat" "git config core.hooksPath /dev/null"
denied §7.1 "$feat" "git config --local core.hookspath other-hooks"
denied §7.1 "$feat" "git config set core.hooksPath ./.githooks"
denied §7.1 "$feat" "git config --unset core.hooksPath"
denied §7.1 "$feat" "git config --unset-all core.hooksPath"
denied §7.1 "$feat" "git config unset core.hooksPath"
denied §7.1 "$feat" "git config --remove-section core"
denied §7.1 "$feat" "git config --rename-section core old-core"
denied §7.1 "$feat" "git -c core.hooksPath=/dev/null push origin feature/issue-1-x"

echo "# FR-3: merges"
denied §3.9 "$feat" "gh pr merge 5"
denied §3.9 "$feat" "gh pr merge --auto --squash 5"
denied §3.9 "$feat" "gh api -X PUT repos/barvak-lang/spec/pulls/5/merge"
denied §3.9 "$feat" "gh api repos/barvak-lang/spec/merges -f base=develop -f head=feature/issue-1-x"
denied §3.9 "$feat" "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"X\"}) { clientMutationId } }'"
denied §3.9 "$feat" "gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {pullRequestId: \"X\"}) { clientMutationId } }'"

echo "# Allowed"
allowed "$feat" "git push origin feature/issue-1-x"
allowed "$feat" "git push -u origin feature/issue-1-x"
allowed "$feat" "git push"
allowed "$feat" "git push origin HEAD"
allowed "$feat" "git config core.hooksPath .githooks"
allowed "$feat" "git config --get core.hooksPath"
allowed "$feat" "git config core.hooksPath"
allowed "$feat" "git merge origin/develop"
allowed "$feat" "git status && git log --oneline -1"
allowed "$feat" "gh pr create --base develop --fill"
allowed "$feat" "gh pr view 5"
allowed "$feat" "echo develop main"

echo "# FR-4: warning when core.hooksPath is not set"
run_hook "$work/no-hooks-path" "git push origin feature/issue-1-x"
if [ "$code" -eq 0 ] && printf '%s' "$out" | grep -q 'git config core.hooksPath .githooks'; then
  pass "warns when core.hooksPath is not set"
else
  fail "expected a warning when core.hooksPath is not set (exit $code, stdout: $out)"
fi
run_hook "$feat" "git push origin feature/issue-1-x"
if [ -z "$out" ]; then
  pass "no warning when core.hooksPath is .githooks"
else
  fail "unexpected output when core.hooksPath is .githooks: $out"
fi

echo "# Other tools are ignored"
jq -n '{hook_event_name: "PreToolUse", cwd: "/", tool_name: "Read", tool_input: {file_path: "/x"}}' \
  | "$hook" >/dev/null 2>&1
if [ $? -eq 0 ]; then pass "non-Bash tool is allowed"; else fail "non-Bash tool was not allowed"; fi

if [ "$failures" -ne 0 ]; then
  printf '%s test(s) failed\n' "$failures"
  exit 1
fi
printf 'All Claude Code hook tests passed\n'
