import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(fileURLToPath(new URL('.', import.meta.url)), '../..');

const semverPattern = /^\d+\.\d+\.\d+$/;
const stagingPattern = /^(\d+\.\d+\.\d+)-staging\.(\d+)$/;

export function isSemver(version) {
  return semverPattern.test(version);
}

function parts(version) {
  return version.split('.').map((part) => Number(part));
}

export function compareSemver(left, right) {
  const a = parts(left);
  const b = parts(right);
  for (let index = 0; index < 3; index += 1) {
    if (a[index] !== b[index]) return a[index] - b[index];
  }
  return 0;
}

export function bumpPatch(version) {
  const [major, minor, patch] = parts(version);
  return `${major}.${minor}.${patch + 1}`;
}

export function isPublishPath(relativePath) {
  const path = relativePath.replaceAll('\\', '/');
  if (path === 'package.json' || path === 'package-lock.json') return true;
  return path === 'src' || path.startsWith('src/');
}

export function highestSemver(versions) {
  const valid = versions.filter((version) => isSemver(version));
  if (valid.length === 0) return null;
  return valid.reduce((best, version) => (compareSemver(version, best) > 0 ? version : best));
}

// Newest tag the channel measures changes against. `latest` uses stable tags.
// `staging` uses every release tag, so a docs commit after a prerelease does not publish again.
export function baseTag(channel, tags) {
  const pool = channel === 'latest' ? tags.filter((tag) => tag.stable) : tags;
  if (pool.length === 0) return null;
  return pool.reduce((best, tag) => (tag.time > best.time ? tag : best));
}

export function nextStableVersion(packageVersion, npmLatest, stableTags) {
  if (!isSemver(packageVersion)) {
    return { error: `package.json version must be X.Y.Z (got: ${packageVersion}).` };
  }
  const npm = npmLatest === null || npmLatest === undefined || npmLatest === '' ? null : npmLatest;
  if (npm !== null && !isSemver(npm)) {
    return { error: `npm latest must be X.Y.Z (got: ${npm}).` };
  }
  for (const tag of stableTags) {
    if (!isSemver(tag)) return { error: `stable tag must be X.Y.Z (got: ${tag}).` };
  }

  const floor = highestSemver([packageVersion, npm, ...stableTags].filter((version) => version !== null));
  const latestTag = highestSemver(stableTags);
  const aboveNpm = npm === null || compareSemver(packageVersion, npm) > 0;
  const aboveTag = latestTag === null || compareSemver(packageVersion, latestTag) > 0;
  if (aboveNpm && aboveTag) return { version: packageVersion };
  return { version: bumpPatch(floor) };
}

export function nextStagingNumber(stable, stagingTags) {
  let highest = -1;
  for (const tag of stagingTags) {
    const match = stagingPattern.exec(tag);
    if (match === null || match[1] !== stable) continue;
    highest = Math.max(highest, Number(match[2]));
  }
  return highest + 1;
}

export function planRelease({
  packageVersion,
  npmLatest,
  stableTags,
  stagingTags,
  channel,
  hasPublishChanges,
}) {
  if (channel !== 'staging' && channel !== 'latest') {
    return { ok: false, errors: [`channel must be staging or latest (got: ${channel}).`] };
  }
  const stable = nextStableVersion(packageVersion, npmLatest, stableTags);
  if (stable.error) return { ok: false, errors: [stable.error] };
  if (!hasPublishChanges) {
    return { ok: true, publish: false, stable: stable.version };
  }
  if (channel === 'latest') {
    return {
      ok: true,
      publish: true,
      stable: stable.version,
      version: stable.version,
      tag: `v${stable.version}`,
      distTag: 'latest',
      notesPath: `release-notes/${stable.version}.md`,
    };
  }
  const number = nextStagingNumber(stable.version, stagingTags);
  const version = `${stable.version}-staging.${number}`;
  return {
    ok: true,
    publish: true,
    stable: stable.version,
    version,
    tag: `v${version}`,
    distTag: 'staging',
    notesPath: `release-notes/${stable.version}.md`,
  };
}

function git(args) {
  return execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim();
}

function stripTag(name) {
  return name.startsWith('v') ? name.slice(1) : name;
}

function readTags() {
  const raw = git(['for-each-ref', '--format=%(creatordate:unix) %(refname:short)', 'refs/tags']);
  if (raw === '') return [];
  const tags = [];
  for (const line of raw.split('\n')) {
    const space = line.indexOf(' ');
    if (space === -1) continue;
    const time = Number(line.slice(0, space));
    const name = line.slice(space + 1);
    const version = stripTag(name);
    if (isSemver(version)) {
      tags.push({ name, version, stable: true, time });
      continue;
    }
    if (stagingPattern.test(version)) {
      tags.push({ name, version, stable: false, time });
    }
  }
  return tags;
}

function npmLatest(name) {
  try {
    const raw = execFileSync('npm', ['view', `${name}@latest`, 'version'], {
      cwd: root,
      encoding: 'utf8',
      stdio: ['ignore', 'pipe', 'pipe'],
    }).trim();
    return raw === '' ? null : raw;
  } catch (error) {
    const stderr = `${error.stderr ?? ''}`;
    if (stderr.includes('E404') || stderr.includes('404')) return null;
    throw error;
  }
}

function publishChanges(tagName) {
  if (tagName === null) return true;
  const diff = git(['diff', '--name-only', tagName, 'HEAD']);
  if (diff === '') return false;
  return diff.split('\n').some((path) => isPublishPath(path));
}

export function planFromGit(channel) {
  const manifest = JSON.parse(readFileSync(resolve(root, 'package.json'), 'utf8'));
  const tags = readTags();
  const base = baseTag(channel, tags);
  return planRelease({
    packageVersion: manifest.version,
    npmLatest: npmLatest(manifest.name),
    stableTags: tags.filter((tag) => tag.stable).map((tag) => tag.version),
    stagingTags: tags.filter((tag) => !tag.stable).map((tag) => tag.version),
    channel,
    hasPublishChanges: publishChanges(base === null ? null : base.name),
  });
}

function main() {
  const channelIndex = process.argv.indexOf('--channel');
  const channel = process.argv[channelIndex + 1];
  if (channelIndex === -1 || (channel !== 'staging' && channel !== 'latest')) {
    process.stderr.write('Usage: node scripts/publish/plan-release.mjs --channel staging|latest\n');
    process.exit(1);
  }

  let result;
  try {
    result = planFromGit(channel);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    process.stderr.write(`${message}\n`);
    process.exit(1);
  }

  if (!result.ok) {
    for (const message of result.errors) process.stderr.write(`${message}\n`);
  } else if (result.publish) {
    process.stderr.write(`${result.version} on ${result.distTag}\n`);
  } else {
    process.stderr.write('No publish. Package files are unchanged since the last tag.\n');
  }
  process.stdout.write(`${JSON.stringify(result)}\n`);
  process.exit(result.ok ? 0 : 1);
}

const entry = process.argv[1];
if (entry !== undefined && import.meta.url === pathToFileURL(resolve(entry)).href) {
  main();
}
