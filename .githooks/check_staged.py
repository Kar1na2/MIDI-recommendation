"""Pre-commit guard (voice/mvp, 2026-12-10): refuse staged media, model weights, private lyric/audio
caches, files over 5 MB, symlinks (mode 120000) and lyric text. Same media rules as the tagged
tests/test_no_media.py, plus the symlink and lyric checks."""
import re
import subprocess
import sys
from pathlib import PurePosixPath

MAX_BYTES = 5_000_000
MEDIA = {'.mp3', '.wav', '.flac', '.m4a', '.ogg', '.opus', '.aac', '.aiff', '.mid', '.midi'}
WEIGHTS = {'.safetensors', '.pt', '.pth', '.ckpt', '.onnx', '.pb', '.bin', '.pkl', '.joblib'}
PRIVATE_DIRS = {'audio', 'liked-audio', 'stems', 'genius_html', 'genius_cache', 'lyric_cache',
                'lrclib_cache', 'whisperx_cache', 'lyrics', 'sections_input', 'private', 'model_cache'}
LYRIC_FILES = re.compile(r'(^|/)(lyrics|lrclib|whisperx|genius[^/]*)\.json$|(^|/)lyric[^/]*$', re.I)
LYRIC_TEXT = re.compile(rb'"(syncedLyrics|plainLyrics|lyrics)"\s*:|^\[\d{2}:\d{2}\.\d{2}\]', re.M)


def git(*a):
    return subprocess.run(['git', *a], check=True, stdout=subprocess.PIPE).stdout


def main():
    errors = []
    for line in git('diff', '--cached', '--raw', '-z', '--diff-filter=ACMRT').split(b'\0:'):
        if not line:
            continue
        meta, _, rest = line.lstrip(b':').partition(b'\0')
        path = rest.split(b'\0')[0].decode('utf-8', 'surrogateescape')
        mode = meta.split()[1].decode()
        low = PurePosixPath(path.lower())
        if mode == '120000':
            errors.append(f'{path}: symlink'); continue
        if PRIVATE_DIRS.intersection(low.parts[:-1]) or low.suffix in MEDIA | WEIGHTS:
            errors.append(f'{path}: media, private cache, or model weight')
        if LYRIC_FILES.search(path):
            errors.append(f'{path}: lyric-bearing file')
        blob = git('show', ':' + path)
        if len(blob) > MAX_BYTES:
            errors.append(f'{path}: larger than 5 MB')
        if LYRIC_TEXT.search(blob):
            errors.append(f'{path}: lyric text')
    if errors:
        print('pre-commit: commit refused\n' + '\n'.join(errors), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
