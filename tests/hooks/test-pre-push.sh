#!/bin/sh
# Tests for .githooks/pre-push (issue barvak-lang/.github#24, AC-1).
# Runs real pushes against a throwaway bare repository.
# Usage: sh tests/hooks/test-pre-push.sh
set -u

repo_root=$(cd "$(dirname "$0")/../.." && pwd)
hooks_dir="$repo_root/.githooks"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Isolate git from the user's own configuration and identity.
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

git init -q --bare "$work/remote.git"
git init -q -b feature/issue-1-x "$work/clone"
cd "$work/clone" || exit 1
git commit -q --allow-empty -m "Synthetic commit"
git remote add origin "$work/remote.git"
# Seed develop and main on the remote without the hook, so that deletion can be tested.
git push -q origin HEAD:refs/heads/develop HEAD:refs/heads/main
git branch -q develop
git branch -q main
git config core.hooksPath "$hooks_dir"

# expect_rejected <description> <git push arguments...>
expect_rejected() {
  description=$1
  shift
  if out=$(git push "$@" 2>&1); then
    fail "$description (push was accepted)"
  elif printf '%s' "$out" | grep -q 'AGENTS.md §7.1'; then
    pass "$description"
  else
    fail "$description (rejected without the §7.1 message: $out)"
  fi
}

# expect_allowed <description> <git push arguments...>
expect_allowed() {
  description=$1
  shift
  if out=$(git push "$@" 2>&1); then
    pass "$description"
  else
    fail "$description (push was rejected: $out)"
  fi
}

git commit -q --allow-empty -m "Second synthetic commit"
git branch -q -f develop HEAD
git branch -q -f main HEAD

expect_rejected "push to develop is rejected" origin develop
expect_rejected "push to main is rejected" origin main
expect_rejected "push of HEAD:develop is rejected" origin HEAD:develop
expect_rejected "force push to main is rejected" --force origin main
expect_rejected "deleting develop is rejected" origin --delete develop
expect_rejected "deleting main with :main is rejected" origin :main
expect_rejected "a protected ref among several is rejected" origin feature/issue-1-x develop
expect_allowed "push to feature/issue-1-x is allowed" origin feature/issue-1-x

if [ "$(git rev-parse develop)" = "$(git -C "$work/remote.git" rev-parse develop)" ]; then
  fail "remote develop was not changed"
else
  pass "remote develop was not changed"
fi

if [ "$failures" -ne 0 ]; then
  printf '%s test(s) failed\n' "$failures"
  exit 1
fi
printf 'All pre-push tests passed\n'
