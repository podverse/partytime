# partytime

Library `podverse-partytime`. Pull requests target `develop`. The publish procedure is `scripts/publish/README.md`.

## Publish

A merge into `develop` publishes `X.Y.Z-staging.N` on the npm `staging` dist-tag when `src/`, `package.json`, or the lockfile changed. A merge commit from `develop` into `main` publishes `X.Y.Z` on `latest`. CI computes the version and does not commit a bump.

Leave `version` unchanged for a patch. Set `version` in the pull request, above the version on npm and the latest stable tag, for a minor or a major.

When the operator asks how to publish a stable version, give them `./scripts/publish/open-release-pr.sh` from a clean `develop` that matches `origin/develop`. That opens the pull request into `main`. It does not merge. Tell them to merge it with a merge commit. After npm publish, tell them to bump `podverse-partytime` in the Podverse monorepo.

Do not run `git push` of `develop` or `main`, `npm publish`, or `open-release-pr.sh` unless the operator explicitly asks for that command in that message.

`release-notes/X.Y.Z.md` is the GitHub release body when it exists and has text. Otherwise suggest notes from commits since the last stable tag that touch `src`: breaking changes, then added, changed, and fixed. Leave out refactors, tests, and tooling. Never describe a change the commits do not show. Say the notes are a suggestion to edit before the release pull request merges. A notes-only commit does not publish a prerelease.

## Tests

`npm test` from the repo root. `npm run test:plan` runs the publish-plan tests. Do not run lint or tests during implementation unless asked.

## Git identity

Commits must keep the operator's configured Git identity. Never override it (`-c user.name`/`user.email`, `--author`, `GIT_AUTHOR_*`, `GIT_COMMITTER_*`) or use an agent/tool name or placeholder email. Stop if identity is missing.

Same-repo pull requests run `validate` on their own. Comment `/test` only to re-run, or when the pull request comes from a fork. The comment body is exactly `/test`.
