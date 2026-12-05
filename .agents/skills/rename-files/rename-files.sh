#!/usr/bin/env bash
set -o errexit -o nounset -o pipefail

usage() {
  cat <<'EOF'
Usage: rename-files.sh [--dry-run] <old-path> <new-path> [<old-path> <new-path> ...]
Renames one or more files or directories and updates textual references across the repo.
Each old/new pair is processed in order. The script stages only the affected paths.
It does not commit.
Use --dry-run to print the planned moves and reference updates without changing files.
EOF
  exit 2
}

dry_run=0
if [ "${1:-}" = "--dry-run" ]; then
  dry_run=1
  shift
fi

args=("$@")
if [ "${#args[@]}" -lt 2 ] || [ $(( ${#args[@]} % 2 )) -ne 0 ]; then
  usage
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Not a git repository. Run this from the repository root." >&2
  exit 1
fi

if [ "$dry_run" -eq 0 ] && [ -n "$(git status --porcelain)" ]; then
  echo "Git working tree is dirty. Commit or stash changes before running this script." >&2
  exit 1
fi

validate_path() {
  local path="$1"
  if [ -z "$path" ]; then
    echo "Empty path is not allowed." >&2
    exit 1
  fi
  case "$path" in
    /*)
      echo "Absolute path is not allowed: $path" >&2
      exit 1
      ;;
  esac
  case "/$path/" in
    */../*)
      echo "Parent traversal is not allowed: $path" >&2
      exit 1
      ;;
  esac
}

for ((index = 0; index < ${#args[@]}; index += 2)); do
  old="${args[$index]}"
  new="${args[$index + 1]}"
  validate_path "$old"
  validate_path "$new"
  if [ ! -e "$old" ]; then
    echo "Path not found: $old" >&2
    exit 1
  fi
  if [ "$old" = "$new" ]; then
    echo "Old and new paths are identical: $old" >&2
    exit 1
  fi
  if [ -e "$new" ]; then
    echo "Destination already exists: $new" >&2
    exit 1
  fi
done

staged=()

for ((index = 0; index < ${#args[@]}; index += 2)); do
  old="${args[$index]}"
  new="${args[$index + 1]}"
  old_basename=$(basename -- "$old")
  new_basename=$(basename -- "$new")
  old_dir=$(dirname -- "$old")

  if [ "$dry_run" -eq 1 ]; then
    echo "Would rename: $old -> $new"
    while IFS= read -r file; do
      [ -z "$file" ] && continue
      echo "  Would update references in: $file"
    done < <(git grep -I --files-with-matches -e "$old" -e "$old_basename" -- . ':(exclude).git' || true)
    continue
  fi

  echo "Renaming: $old -> $new"
  mkdir --parents "$(dirname -- "$new")"
  if git ls-files --error-unmatch "$old" >/dev/null 2>&1; then
    git mv -- "$old" "$new"
  else
    mv -- "$old" "$new"
    git add -- "$new"
  fi
  staged+=("$new")

  echo "Updating textual references to '$old' and '$old_basename'..."
  while IFS= read -r file; do
    [ -z "$file" ] && continue
    python3 .agents/skills/rename-files/replace-references.py "$file" "$old" "$new" "$old_basename" "$new_basename"
    staged+=("$file")
  done < <(git grep -I --files-with-matches -e "$old" -e "$old_basename" -- . ':(exclude).git' || true)

  if [ -d "$old_dir" ] && [ -z "$(ls --almost-all -- "$old_dir")" ]; then
    rmdir -- "$old_dir"
  fi
done

if [ "$dry_run" -eq 1 ]; then
  echo "Dry run complete. No files changed."
  exit 0
fi

if [ "${#staged[@]}" -gt 0 ]; then
  git add -- "${staged[@]}"
fi

echo "Done. Changes staged. Review with 'git status --porcelain' or 'git diff --staged'."
echo "This script does NOT commit changes. Commit manually with an appropriate Conventional Commit message."
