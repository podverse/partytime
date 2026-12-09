# AI Agent Context

Guidance for coding assistants working in this repository
(`podverse-partytime`).

## Publish / release

Canonical steps: [scripts/publish/README.md](scripts/publish/README.md).

A merge into `develop` publishes `X.Y.Z-staging.N` on the npm `staging` dist-tag
when `src/`, `package.json`, or the lockfile changed. A merge commit from
`develop` into `main` publishes `X.Y.Z` on `latest`. CI computes the version and
does not commit a bump.

Leave `version` unchanged for a patch. Set `version` in the pull request, above
the version on npm and the latest stable tag, for a minor or a major.

When the operator asks how to publish a stable version, give them this from a
clean `develop` that matches `origin/develop`:

```bash
./scripts/publish/open-release-pr.sh
```

That opens the pull request into `main`. It does not merge. Tell them to merge
it with a merge commit. After npm publish, tell them to bump
`podverse-partytime` in the Podverse monorepo.

Do not run `git push` of `develop` or `main`, `npm publish`, or
`open-release-pr.sh` unless the operator explicitly asks for that command in
that message.

## Release notes

When you give the operator the stable-release step, include suggested release
notes. `release-notes/X.Y.Z.md` is the GitHub release body when it exists and
has text. npm has no separate notes field. Quote the file when it exists.
Otherwise derive the suggestion from the commits since the last stable tag:

```bash
LAST_TAG="$(git tag --list --sort=-v:refname | rg '^v[0-9]+\.[0-9]+\.[0-9]+$' | head -1)"
git log --no-merges --format='%s' "$LAST_TAG"..HEAD -- src
```

Partytime is a developer library, so notes are technical: breaking changes first,
then added, changed, and fixed (parsed tags, output shape, types). Leave out
refactors, tests, and tooling. Never describe a change the commits do not show.
Put the notes in a fenced `text` block and say they are a suggestion to edit
before the release pull request merges. A notes-only commit does not publish a
prerelease.

## Tests

Operator-run: `npm test` (or a focused path) from the partytime repo root.
`npm run test:plan` runs the publish-plan tests.
Do not run lint/test as a gate during implementation unless asked.

## Pull request checks

Same-repo pull requests run `validate` on their own. Comment `/test` only to
re-run, or when the pull request comes from a fork. The comment body is exactly
`/test`, and the commenter needs write access on this repo.
