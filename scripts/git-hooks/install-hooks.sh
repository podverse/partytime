#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "${script_dir}/../.." && pwd)"

if ! hooks_dir="$(git -C "${repo_root}" rev-parse --git-path hooks 2>/dev/null)"; then
  printf '%s\n' "Skipping git hooks install: no usable git working tree at ${repo_root}."
  exit 0
fi

case "${hooks_dir}" in
  /*) ;;
  *) hooks_dir="${repo_root}/${hooks_dir}" ;;
esac

mkdir -p "${hooks_dir}"
cp "${script_dir}/pre-push" "${hooks_dir}/pre-push"
chmod +x "${hooks_dir}/pre-push"
printf '%s\n' "Git hooks installed (pre-push)"
