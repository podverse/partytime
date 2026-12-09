#!/usr/bin/env bash
# Open the pull request that publishes the stable package. Does not merge or publish.
# Run from a clean develop that matches origin/develop.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

branch="$(git branch --show-current)"
if [[ "$branch" != "develop" ]]; then
  echo "Run this from develop. Current branch: $branch" >&2
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Commit or stash changes on develop first." >&2
  exit 1
fi

git fetch origin

if [[ "$(git rev-parse develop)" != "$(git rev-parse origin/develop)" ]]; then
  echo "develop does not match origin/develop." >&2
  exit 1
fi

if ! git merge-base --is-ancestor origin/main origin/develop; then
  echo "origin/main has commits that are not in origin/develop." >&2
  echo "Merge main into develop through a pull request, then run this again." >&2
  exit 1
fi

existing="$(gh pr list --repo podverse/partytime --base main --head develop --state open --json url --jq '.[0].url')"
if [[ -n "$existing" && "$existing" != "null" ]]; then
  echo "Release pull request is already open: $existing"
  exit 0
fi

plan="$(node scripts/publish/plan-release.mjs --channel latest)"
publish="$(node -e 'const plan = JSON.parse(process.argv[1]); if (!plan.ok) process.exit(1); process.stdout.write(plan.publish ? "yes" : "no")' "$plan")"

if [[ "$publish" == "yes" ]]; then
  version="$(node -e 'process.stdout.write(JSON.parse(process.argv[1]).version)' "$plan")"
  title="Release podverse-partytime ${version}"
  body="Merging with a merge commit publishes ${version} on the npm latest dist-tag.

Use a merge commit. The publish workflow tags this commit and creates the GitHub release from release-notes/${version}.md when that file has text."
else
  title="Sync develop into main"
  body="This merge publishes nothing. src, package.json, and the lockfile are unchanged since the latest stable tag.

Use a merge commit."
fi

url="$(gh pr create --repo podverse/partytime --base main --head develop --title "$title" --body "$body")"
echo "$url"
