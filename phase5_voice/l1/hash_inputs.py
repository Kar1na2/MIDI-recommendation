"""sha256 of every protected phase-3/phase-4 file L1 reads (prereg 5b), before and after.

    /home/usr/venvs/midi/bin/python -B -m phase5_voice.l1.hash_inputs before|after|compare
Manifests go to <voice_data>/l1/hashes_<tag>.json; `compare` writes phase5_voice/l1/hash_check.json.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402

INVENTORY = ROOT / 'phase5_voice' / 'inventory' / 'per_song.csv'
NAMES = ['lyrics.json', 'whisperx.json', 'lrclib.json', 'beats.json', 'transcription.mid',
         'stems/vocals.wav']


def files():
    with INVENTORY.open(encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r['language'] == 'en' and r['vocal'] == 'True']
    out = []
    for r in sorted(rows, key=lambda r: r['track_id']):
        folder = ROOT / r['path_folder']
        out += [folder / n for n in NAMES if (folder / n).exists()]
        out.append(ROOT / r['path_sections'])
    return out


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def main(tag):
    d = repo_path('voice_data', 'l1')
    d.mkdir(parents=True, exist_ok=True)
    if tag == 'compare':
        a = json.loads((d / 'hashes_before.json').read_text())
        b = json.loads((d / 'hashes_after.json').read_text())
        changed = sorted(k for k in a if b.get(k) != a[k])
        res = {'files_before': len(a), 'files_after': len(b), 'changed_or_missing': changed,
               'added': sorted(set(b) - set(a)), 'pass': not changed and set(a) == set(b),
               'manifest_sha256_before': hashlib.sha256((d / 'hashes_before.json').read_bytes()).hexdigest(),
               'manifest_sha256_after': hashlib.sha256((d / 'hashes_after.json').read_bytes()).hexdigest()}
        (ROOT / 'phase5_voice' / 'l1' / 'hash_check.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    from concurrent.futures import ThreadPoolExecutor
    fs = files()
    with ThreadPoolExecutor(8) as ex:
        m = {str(p.relative_to(ROOT)): h for p, h in zip(fs, ex.map(sha, fs), strict=True)}
    (d / f'hashes_{tag}.json').write_text(json.dumps(m, indent=0, sort_keys=True) + '\n')
    print(tag, len(m), 'files')


if __name__ == '__main__':
    main(sys.argv[1])
