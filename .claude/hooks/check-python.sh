#!/usr/bin/env bash
# PostToolUse hook on Write|Edit: formats the Python file Claude just changed and returns to Claude, with exit 2,
# what make check would reject in it. Registered in .claude/settings.json.
set -uo pipefail

file=$(jq -r '.tool_input.file_path // empty')
cd "${CLAUDE_PROJECT_DIR:?}" || exit 0
[[ "$file" == "$PWD"/*.py && -f "$file" ]] || exit 0
relative=${file#"$PWD"/}
# .venv, .claude/worktrees, .development/worktrees: not this checkout's code
[[ "$relative" == .* ]] && exit 0

findings=""
collect() {
  local label=$1 output
  shift
  output=$("$@" 2>&1) || findings+="[$label]"$'\n'"$output"$'\n'
}

uv run --frozen --quiet ruff format --quiet "$relative"
# F401 is left to make check: an import written one edit before its first use would be deleted
collect "ruff" uv run --frozen --quiet ruff check --fix --quiet --extend-ignore F401 --output-format concise "$relative"
if [[ "$relative" =~ ^((modules|infra|scripts)/|app\.py$) ]]; then
  collect "complexipy: cognitive complexity over 10" uv run --frozen --quiet complexipy --plain --failed "$relative"
  collect "scripts/check_conventions.py" uv run --frozen --quiet python scripts/check_conventions.py "$relative"
fi
# Only the broken contracts: the rest of lint-imports' report is a banner and the kept ones
collect "lint-imports" sh -c 'report=$(uv run --frozen --quiet lint-imports 2>&1) || { printf "%s\n" "$report" | sed -n "/^Broken contracts/,\$p"; exit 1; }'

[[ -z "$findings" ]] && exit 0
printf '%s\n%s' "make check would reject $relative:" "$findings" >&2
exit 2
