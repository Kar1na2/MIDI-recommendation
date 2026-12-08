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

module.exports = { ROOT, PATHS, repoPath, relPath };
