# Publishing podverse-partytime

CI publishes. A merge into `develop` publishes `X.Y.Z-staging.N` on the npm
dist-tag `staging` when `src/`, `package.json`, or the lockfile changed. A merge
commit from `develop` into `main` publishes `X.Y.Z` on `latest`.

CI does not commit the version bump. The tag points at the commit that merged.
The published tarball carries the version CI calculated.

The workflow is `.github/workflows/publish.yml`. npm trusted publishing uses that
file. The operator registers it on npm before the first publish.

## Version

Leave `version` at `X.Y.Z` for a patch. CI publishes the next patch above
`package.json`, the newest stable tag, and the npm `latest` version.

Set `version` in a pull request, above that floor, for a minor or a major. That
version publishes as `X.Y.Z-staging.0` from `develop`, then as `X.Y.Z` from `main`.

## Stable release

On a clean `develop` that matches `origin/develop`:

```bash
./scripts/publish/open-release-pr.sh
```

That opens the pull request into `main`. It does not merge. Merge it with a
merge commit.

Write `release-notes/X.Y.Z.md` on `develop` before that merge when the GitHub
release should use it. A missing file uses generated notes. A notes-only change
does not publish a prerelease.

After the stable publish, bump `podverse-partytime` in the Podverse monorepo.

## Checks

Same-repo pull requests run `validate` (Node 26: install, lint, build, unit
tests, publish-plan tests). Node 24 runs the same commands and is not required.
A fork pull request runs when someone with write access comments `/test`.
