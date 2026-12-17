'use strict';
// Node counterpart of paths.py: reads /paths.toml (flat `key = "value"` entries under [tables]).
// CommonJS so both require() and ESM `import paths from '.../paths.cjs'` can use it.
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');
const PATHS = {};
for (const raw of fs.readFileSync(path.join(ROOT, 'paths.toml'), 'utf8').split(/\r?\n/)) {
  const line = raw.replace(/\s+#.*$/, '').trim();
  if (!line || line.startsWith('#') || line.startsWith('[')) continue;
  const m = line.match(/^([A-Za-z0-9_]+)\s*=\s*"([^"]*)"$/);
  if (!m) throw new Error(`paths.toml: cannot parse line: ${raw}`);
  if (m[1] in PATHS) throw new Error(`paths.toml: duplicate key ${m[1]}`);
  PATHS[m[1]] = m[2];
}

function repoPath(key, ...parts) {
  if (!(key in PATHS)) throw new Error(`${JSON.stringify(key)} is not defined in paths.toml`);
  const base = PATHS[key];
  return path.join(path.isAbsolute(base) ? base : path.join(ROOT, base), ...parts);
}

// Repo-relative form, for code that joins it onto a substitute root (test fixtures).
function relPath(key, ...parts) {
  if (!(key in PATHS)) throw new Error(`${JSON.stringify(key)} is not defined in paths.toml`);
  if (path.isAbsolute(PATHS[key])) throw new Error(`${JSON.stringify(key)} is absolute in paths.toml`);
  return path.join(PATHS[key], ...parts);
}

// Recorded old paths -> today's (same rules as paths.py remap(): both reorganisation passes in
// phase1_recommendation/reorg/path_map.json, longest prefix first; "unchanged" entries map to themselves).
let passes = null;
function passPairs(record) {
  const pairs = record.moves.map(m => [m.old, m.new]).concat(record.unchanged.map(u => [u.path, u.path]));
  return pairs.sort((a, b) => b[0].length - a[0].length);
}
function applyPass(p, pairs) {
  for (const [before, after] of pairs) {
    if (before.endsWith('/')) {
      if (p.startsWith(before)) return after + p.slice(before.length);
      if (p === before.slice(0, -1)) return after.slice(0, -1);
    } else if (p === before) return after;
  }
  return p;
}
function remap(old) {
  if (!passes) {
    const data = JSON.parse(fs.readFileSync(repoPath('path_map'), 'utf8'));
    passes = [passPairs(data), passPairs(data.second_pass)];
  }
  let p = String(old).replace(/\\/g, '/');
  for (const pairs of passes) p = applyPass(p, pairs);
  return p;
}
// Today's absolute path for an absolute path recorded under the repository root before the
// reorganisations (e.g. tuning.json source_audio_path); a path outside the repository is unchanged.
function currentPath(recorded) {
  const rel = path.relative(ROOT, recorded);
  if (!rel || rel.startsWith('..') || path.isAbsolute(rel)) return recorded;
  return path.join(ROOT, remap(rel.split(path.sep).join('/')));
}

module.exports = { ROOT, PATHS, repoPath, relPath, remap, currentPath };
