#!/bin/sh
# Claude Code PreToolUse hook for the Bash tool (issue barvak-lang/.github#24).
#
# Denies, before the command runs:
#   - pushes to develop or main, explicit or without a refspec while on them (AGENTS.md §7.1);
#   - git push --all, --branches or --mirror;
#   - --no-verify on any git command (it would skip the git pre-push hook);
#   - any change to core.hooksPath except setting it to exactly .githooks;
#   - gh pr merge and merges through gh api (AGENTS.md §3.9).
# Warns when a git push runs in a repository whose core.hooksPath is not .githooks.
#
# A denial exits 2 with the reason on stderr, which Claude Code shows to Claude.
# Requires jq to read the hook input; without jq every Bash command is denied.
# There is no bypass variable.
#
# The command is split into words without a full shell parser: quotes are removed and
# ; & | ( ) ` and newlines separate commands. A protected push written inside another
# command's text (for example a commit message) is denied too; rephrase that text.

set -f

deny() {
  echo "block-protected-push: denied: $1" >&2
  echo "$2" >&2
  exit 2
}

rule_push='AGENTS.md §7.1: never push directly to main or develop. Push a feature/issue-<number>-<slug> branch and open a pull request into develop.'
rule_merge='AGENTS.md §3.9: never merge. A human approves and merges every pull request.'

input=$(cat)
if ! command -v jq >/dev/null 2>&1; then
  deny "jq is not installed, so this hook cannot check the command." \
    "Install jq (see README.md, Push guards) and run the command again."
fi
[ "$(printf '%s' "$input" | jq -r '.tool_name // empty')" = Bash ] || exit 0
cmd=$(printf '%s' "$input" | jq -r '.tool_input.command // empty')
dir=$(printf '%s' "$input" | jq -r '.cwd // empty')
[ -n "$dir" ] || dir=$(pwd)

# resolve <base dir> <path>: prints <path> made absolute against <base dir>.
resolve() {
  case $2 in
    /*) printf '%s' "$2" ;;
    '~') printf '%s' "$HOME" ;;
    '~/'*) printf '%s/%s' "$HOME" "${2#??}" ;;
    *) printf '%s/%s' "$1" "$2" ;;
  esac
}

lower() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }

# current_branch <dir>: prints the checked-out branch, or nothing.
current_branch() { git -C "$1" symbolic-ref --quiet --short HEAD 2>/dev/null; }

warn_dir=""

# check_config_pair <key=value> (from git -c or --config-env)
check_config_pair() {
  case $(lower "${1%%=*}") in
    core.hookspath)
      [ "${1#*=}" = .githooks ] ||
        deny "core.hooksPath may only be set to .githooks ($1)." "$rule_push"
      ;;
  esac
}

# check_config <git config arguments...>
check_config() {
  key_seen=0 value_seen=0 value="" destructive=0 read_only=0 core_section=0
  for arg in "$@"; do
    larg=$(lower "$arg")
    case $larg in
      --unset | --unset-all | unset | --remove-section | remove-section | \
        --rename-section | rename-section) destructive=1 ;;
      --get | --get-all | --get-regexp | --get-urlmatch | get | -l | --list | list) read_only=1 ;;
      core) core_section=1 ;;
      core.hookspath) key_seen=1; continue ;;
    esac
    if [ "$key_seen" -eq 1 ] && [ "$value_seen" -eq 0 ]; then
      case $arg in
        -*) ;;
        *) value_seen=1; value=$arg ;;
      esac
    fi
  done
  if [ "$destructive" -eq 1 ] && { [ "$key_seen" -eq 1 ] || [ "$core_section" -eq 1 ]; }; then
    deny "core.hooksPath may not be removed or renamed." "$rule_push"
  fi
  if [ "$key_seen" -eq 1 ] && [ "$read_only" -eq 0 ] && [ "$value_seen" -eq 1 ] &&
    [ "$value" != .githooks ]; then
    deny "core.hooksPath may only be set to .githooks (got $value)." "$rule_push"
  fi
}

# check_refspec <dir> <refspec>
check_refspec() {
  ref=${2#+}
  case $ref in
    :) deny "git push : pushes every matching branch, develop and main included." "$rule_push" ;;
    *:*) dst=${ref##*:}; [ -n "$dst" ] || dst=${ref%%:*} ;;
    *) dst=$ref ;;
  esac
  dst=${dst#refs/heads/}
  case $dst in
    HEAD | @) dst=$(current_branch "$1") ;;
  esac
  case $dst in
    develop | main) deny "push to $dst ($2)." "$rule_push" ;;
  esac
}

# check_push <dir> <git push arguments...>
check_push() {
  push_dir=$1
  shift
  remote_seen=0 refspecs=0
  while [ $# -gt 0 ]; do
    case $1 in
      --all | --branches | --mirror)
        deny "git push $1 pushes every branch, develop and main included." "$rule_push" ;;
      -o | --push-option | --receive-pack | --exec) shift ;;
      --repo) shift; remote_seen=1 ;;
      --repo=*) remote_seen=1 ;;
      -*) ;;
      *)
        if [ "$remote_seen" -eq 0 ]; then
          remote_seen=1
        else
          refspecs=$((refspecs + 1))
          check_refspec "$push_dir" "$1"
        fi
        ;;
    esac
    [ $# -gt 0 ] && shift
  done
  if [ "$refspecs" -eq 0 ]; then
    branch=$(current_branch "$push_dir")
    case $branch in
      develop | main) deny "git push without a refspec while on $branch." "$rule_push" ;;
    esac
  fi
  warn_dir=$push_dir
}

# check_git <dir> <arguments after git...>
check_git() {
  git_dir=$1
  shift
  for arg in "$@"; do
    [ "$arg" = --no-verify ] &&
      deny "--no-verify would skip the git pre-push hook." "$rule_push"
  done
  while [ $# -gt 0 ]; do
    case $1 in
      -C) git_dir=$(resolve "$git_dir" "${2:-.}"); shift ;;
      -c) check_config_pair "${2:-}"; shift ;;
      -c*) check_config_pair "${1#-c}" ;;
      --config-env=*) check_config_pair "${1#--config-env=}" ;;
      --config-env) check_config_pair "${2:-}"; shift ;;
      --git-dir | --work-tree | --namespace) shift ;;
      -*) ;;
      *) break ;;
    esac
    [ $# -gt 0 ] && shift
  done
  [ $# -gt 0 ] || return 0
  sub=$1
  shift
  case $sub in
    push) check_push "$git_dir" "$@" ;;
    config) check_config "$@" ;;
  esac
}

# check_gh <arguments after gh...>
check_gh() {
  case "${1:-} ${2:-}" in
    "pr merge") deny "gh pr merge." "$rule_merge" ;;
  esac
  if [ "${1:-}" = api ] &&
    printf '%s' "$cmd" | grep -Eiq 'pulls/[^/ ]+/merge|/merges|mergePullRequest|mergeBranch|enablePullRequestAutoMerge'; then
    deny "merge through gh api." "$rule_merge"
  fi
}

segments=$(printf '%s\n' "$cmd" | tr -d "\"'" | tr ';&|()`' '\n\n\n\n\n\n')
while IFS= read -r segment; do
  # shellcheck disable=SC2086 # word splitting is intended
  set -- $segment
  [ $# -gt 0 ] || continue
  if [ "$1" = cd ]; then
    dir=$(resolve "$dir" "${2:-$HOME}")
    continue
  fi
  while [ $# -gt 0 ]; do
    word=$1
    shift
    case ${word##*/} in
      git) check_git "$dir" "$@" ;;
      gh) check_gh "$@" ;;
    esac
  done
done <<EOF
$segments
EOF

# FR-4: remind to enable the git pre-push hook in repositories that carry it.
if [ -n "$warn_dir" ]; then
  top=$(git -C "$warn_dir" rev-parse --show-toplevel 2>/dev/null)
  if [ -n "$top" ] && [ -d "$top/.githooks" ] &&
    [ "$(git -C "$warn_dir" config core.hooksPath)" != .githooks ]; then
    message="The git pre-push hook is not enabled in $top. Run: git config core.hooksPath .githooks"
    jq -n --arg m "$message" \
      '{systemMessage: $m, hookSpecificOutput: {hookEventName: "PreToolUse", additionalContext: $m}}'
  fi
fi
exit 0
