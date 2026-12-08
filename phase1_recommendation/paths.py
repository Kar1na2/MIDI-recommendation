"""Repository paths: the one loader for /paths.toml and /meta/path_map.json.

Every phase imports locations from here (`from phase1_recommendation.paths import ROOT, repo_path`)
instead of hard-coding them. Phase 1 holds it because every later phase may import from it.
"""
from functools import lru_cache
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

# paths.toml uses only flat `key = "value"` entries under [tables]. A strict parser for that
# subset (shared with paths.cjs) keeps this importable from every venv, including the
# Python 3.7 ADTLib env, which has no tomllib. Anything else in the file is an error.
PATHS = {}
for _raw in (ROOT / 'paths.toml').read_text(encoding='utf-8').splitlines():
    _line = re.sub(r'\s+#.*$', '', _raw).strip()
    if not _line or _line.startswith('#') or _line.startswith('['):
        continue
    _m = re.match(r'^([A-Za-z0-9_]+)\s*=\s*"([^"]*)"$', _line)
    if not _m:
        raise ValueError('paths.toml: cannot parse line: ' + _raw)
    if _m.group(1) in PATHS:
        raise KeyError('duplicate key {!r} in paths.toml'.format(_m.group(1)))
    PATHS[_m.group(1)] = _m.group(2)


def repo_path(key, *parts):
    """Absolute Path for a paths.toml key, optionally joined with sub-parts."""
    try:
        value = PATHS[key]
    except KeyError:
        raise KeyError('{!r} is not defined in paths.toml'.format(key)) from None
    base = Path(value)
    return (base if base.is_absolute() else ROOT / base).joinpath(*parts)


@lru_cache(maxsize=None)
def _moves():
    data = json.loads(repo_path('path_map').read_text(encoding='utf-8'))
    pairs = [(m['old'], m['new']) for m in data['moves']]
    # Paths that deliberately stayed (e.g. docs/audio/ under the moved docs/) map to themselves.
    pairs += [(u['path'], u['path']) for u in data['unchanged']]
    return sorted(pairs, key=lambda m: -len(m[0]))


def remap(old):
    """Map a pre-reorg repo-relative path (as recorded in snapshots before 2026-12-08) to today's."""
    old = str(old).replace('\\', '/')
    for before, after in _moves():
        if before.endswith('/'):
            if old.startswith(before):
                return after + old[len(before):]
            if old == before[:-1]:  # the folder itself, named without a trailing slash
                return after[:-1]
        elif old == before:
            return after
    return old


def link_from(from_file, key, *parts):
    """POSIX relative path from from_file's folder to a paths.toml location, for Markdown links."""
    import os
    return Path(os.path.relpath(repo_path(key, *parts), Path(from_file).resolve().parent)).as_posix()


def rel_path(key, *parts):
    """Repo-relative Path for a paths.toml key. Modules that tests re-root by patching their
    module-level ROOT use `ROOT / rel_path(key)` so the patch still redirects them."""
    value = Path(PATHS[key]) if key in PATHS else None
    if value is None:
        raise KeyError('{!r} is not defined in paths.toml'.format(key))
    if value.is_absolute():
        raise ValueError('{!r} is absolute in paths.toml; it has no repo-relative form'.format(key))
    return value.joinpath(*parts)


def unremap(new):
    """Inverse of remap(): today's repo-relative path -> its pre-2026-12-08 name."""
    new = str(new).replace('\\', '/')
    for before, after in sorted(_moves(), key=lambda m: -len(m[1])):
        if after.endswith('/'):
            if new.startswith(after):
                return before + new[len(after):]
            if new == after[:-1]:
                return before[:-1]
        elif new == after:
            return before
    return new
