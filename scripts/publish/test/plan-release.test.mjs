import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  baseTag,
  bumpPatch,
  isPublishPath,
  nextStagingNumber,
  planRelease,
} from '../plan-release.mjs';

const current = {
  packageVersion: '5.2.0',
  npmLatest: '5.2.0',
  stableTags: ['5.2.0'],
  stagingTags: [],
  hasPublishChanges: true,
};

test('a patch is the next patch of the floor when package.json is not above npm and the stable tag', () => {
  assert.equal(bumpPatch('5.2.9'), '5.2.10');

  const planned = planRelease({ ...current, channel: 'latest' });
  assert.equal(planned.ok, true);
  assert.equal(planned.publish, true);
  assert.equal(planned.version, '5.2.1');
  assert.equal(planned.tag, 'v5.2.1');
  assert.equal(planned.distTag, 'latest');
  assert.equal(planned.notesPath, 'release-notes/5.2.1.md');
});

test('package.json wins when it is above npm and the newest stable tag', () => {
  const planned = planRelease({
    ...current,
    packageVersion: '5.3.0',
    channel: 'staging',
  });
  assert.equal(planned.version, '5.3.0-staging.0');
  assert.equal(planned.distTag, 'staging');
});

test('a package.json version that is not above npm publishes the next patch of npm', () => {
  const planned = planRelease({
    ...current,
    packageVersion: '5.3.0',
    npmLatest: '5.4.0',
    stableTags: ['5.4.0'],
    channel: 'latest',
  });
  assert.equal(planned.version, '5.4.1');
});

test('the staging number is one higher than the highest existing N for that version', () => {
  assert.equal(nextStagingNumber('5.2.1', ['5.2.1-staging.0', '5.2.1-staging.2']), 3);
  assert.equal(nextStagingNumber('5.2.1', ['5.2.0-staging.4']), 0);

  const planned = planRelease({
    ...current,
    stagingTags: ['5.2.1-staging.0'],
    channel: 'staging',
  });
  assert.equal(planned.version, '5.2.1-staging.1');
  assert.equal(planned.tag, 'v5.2.1-staging.1');
});

test('unchanged package files publish nothing and still name the stable version', () => {
  const planned = planRelease({ ...current, channel: 'latest', hasPublishChanges: false });
  assert.equal(planned.publish, false);
  assert.equal(planned.stable, '5.2.1');
});

test('a version that is not X.Y.Z is an error', () => {
  const planned = planRelease({
    ...current,
    packageVersion: '5.2.1-staging.0',
    channel: 'staging',
  });
  assert.equal(planned.ok, false);
  assert.match(planned.errors[0], /X\.Y\.Z/);
});

test('publish paths are the package manifest, the lockfile, and src', () => {
  assert.equal(isPublishPath('src/index.ts'), true);
  assert.equal(isPublishPath('package.json'), true);
  assert.equal(isPublishPath('package-lock.json'), true);
  assert.equal(isPublishPath('README.md'), false);
  assert.equal(isPublishPath('release-notes/5.2.1.md'), false);
});

test('latest measures changes from the newest stable tag', () => {
  const tags = [
    { name: 'v5.2.0', stable: true, time: 10 },
    { name: 'v5.2.1-staging.0', stable: false, time: 20 },
  ];
  assert.equal(baseTag('latest', tags).name, 'v5.2.0');
  assert.equal(baseTag('staging', tags).name, 'v5.2.1-staging.0');
  assert.equal(baseTag('latest', []), null);
});
