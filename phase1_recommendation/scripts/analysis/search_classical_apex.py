"""Download public score MIDI and screen adjacent arpeggios by their apex contour."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import html
import json
from pathlib import Path
import re
import statistics
import struct
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))  # repo root, for direct runs
from phase1_recommendation.paths import repo_path

OUT = repo_path('legacy_output', 'analysis/arpeggio_experiment/classical_apex')
BASE = 'https://www.mutopiaproject.org'


# Moved here from scripts/webexport/build_arpeggio_experiment_page_data.py (removed 2026-12-09).
def variable_length(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    while True:
        byte = data[offset]
        offset += 1
        value = (value << 7) | (byte & 0x7F)
        if byte < 0x80:
            return value, offset


def read_midi(path: Path) -> list[tuple[float, float, int, int]]:
    """Read note events from a standard PPQN MIDI file without third-party packages."""
    data = path.read_bytes()
    if data[:4] != b"MThd":
        raise ValueError(f"Not a standard MIDI file: {path}")
    header_length = struct.unpack_from(">I", data, 4)[0]
    _, track_count, division = struct.unpack_from(">HHH", data, 8)
    if division & 0x8000:
        raise ValueError(f"SMPTE time division is not supported: {path}")
    offset = 8 + header_length
    tracks: list[list[tuple[int, int, int, int]]] = []
    # seconds_at supplies the default only before an explicit tempo event.
    # Including a synthetic tick-zero event here could override faster scores.
    tempos: list[tuple[int, int]] = []
    for _ in range(track_count):
        if data[offset:offset + 4] != b"MTrk":
            raise ValueError(f"Malformed track chunk: {path}")
        size = struct.unpack_from(">I", data, offset + 4)[0]
        track = data[offset + 8:offset + 8 + size]
        offset += 8 + size
        cursor = tick = running = 0
        events = []
        while cursor < len(track):
            delta, cursor = variable_length(track, cursor)
            tick += delta
            status = track[cursor]
            if status < 0x80:
                status = running
            else:
                cursor += 1
                if status < 0xF0:
                    running = status
            if status == 0xFF:
                meta = track[cursor]
                length, cursor = variable_length(track, cursor + 1)
                payload = track[cursor:cursor + length]
                cursor += length
                if meta == 0x51 and length == 3:
                    tempos.append((tick, int.from_bytes(payload, "big")))
                if meta == 0x2F:
                    break
            elif status in (0xF0, 0xF7):
                length, cursor = variable_length(track, cursor)
                cursor += length
                running = 0
            else:
                kind = status & 0xF0
                channel = status & 0x0F
                first = track[cursor]
                cursor += 1
                second = 0
                if kind not in (0xC0, 0xD0):
                    second = track[cursor]
                    cursor += 1
                if kind in (0x80, 0x90):
                    events.append((tick, kind, first, second, channel))
        tracks.append(events)

    tempo_points = sorted(set(tempos))
    def seconds_at(target_tick: int) -> float:
        seconds = 0.0
        previous_tick = 0
        tempo = 500_000
        for tick, next_tempo in tempo_points:
            if tick > target_tick:
                break
            seconds += (tick - previous_tick) * tempo / (division * 1_000_000)
            previous_tick, tempo = tick, next_tempo
        return seconds + (target_tick - previous_tick) * tempo / (division * 1_000_000)

    result = []
    for events in tracks:
        active: dict[tuple[int, int], list[tuple[int, int]]] = {}
        for tick, kind, pitch, velocity, channel in events:
            key = (channel, pitch)
            if kind == 0x90 and velocity > 0:
                active.setdefault(key, []).append((tick, velocity))
            elif key in active:
                start_tick, start_velocity = active[key].pop(0)
                result.append((seconds_at(start_tick), seconds_at(tick), pitch, start_velocity))
    return result


def rising_runs(path: Path, min_note: int, max_note: int, max_gap: float) -> list:
    events = sorted((start, pitch) for start, end, pitch, velocity in read_midi(path)
                    if min_note <= pitch <= max_note)
    groups = []
    for start, pitch in events:
        if not groups or start - groups[-1][0] > .055:
            groups.append([start, pitch])
        else:
            groups[-1][1] = max(groups[-1][1], pitch)
    runs, current = [], []
    for event in groups:
        if current and not (0 < event[0] - current[-1][0] <= max_gap and 0 < event[1] - current[-1][1] <= 12):
            runs.append(current)
            current = []
        current.append(event)
    if current:
        runs.append(current)
    return runs


def triples(runs: list, max_gap: float) -> list[dict]:
    results = []
    for index in range(len(runs) - 2):
        selected = runs[index:index + 3]
        if any(len(run) < 3 or run[-1][1] - run[0][1] < 5 for run in selected):
            continue
        gaps = [selected[i+1][0][0] - selected[i][-1][0] for i in range(2)]
        if max(gaps) > max_gap:
            continue
        rates = [statistics.median(b[0] - a[0] for a,b in zip(run, run[1:])) for run in selected]
        results.append({'start': selected[0][0][0], 'end': selected[-1][-1][0],
                        'counts': [len(run) for run in selected], 'total_notes': sum(map(len, selected)),
                        'run_starts': [run[0][0] for run in selected], 'run_ends': [run[-1][0] for run in selected],
                        'pitch_runs': [[pitch for start,pitch in run] for run in selected],
                        'ioi_medians': rates, 'ioi_cv': statistics.pstdev(rates) / max(statistics.mean(rates), 1e-6), 'gaps': gaps})
    return results


def fetch(url: str, path: Path) -> bytes:
    if path.exists():
        return path.read_bytes()
    data = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'ArpeggioResearch/1.0'}), timeout=45).read()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def text(fragment: str) -> str:
    return html.unescape(re.sub('<[^>]+>', '', fragment)).strip()


def catalogue(limit: int, selected_instrument: str) -> list[dict]:
    pieces = []
    for start in range(0, limit * 10, 10):
        cached = f'index-{start}.html' if selected_instrument == 'Piano' else f'index-{selected_instrument}-{start}.html'
        page = fetch(f'{BASE}/cgibin/make-table.cgi?Instrument={selected_instrument}&startat={start}', OUT / cached).decode('utf-8')
        blocks = re.findall(r'<table class="table-bordered result-table">(.*?)</table>', page, re.S)
        for block in blocks:
            cells = re.findall(r'<td[^>]*>(.*?)</td>', block, re.S)
            if len(cells) < 12:
                continue
            instrument = text(cells[4])
            if selected_instrument not in instrument or re.search(r'Voice|Soprano|Tenor|Choir|Chorus|Baritone', instrument):
                continue
            midi = re.search(r'href="([^"]+\.mid)"', block)
            info = re.search(r'piece-info\.cgi\?id=(\d+)', block)
            if not midi or not info:
                continue
            pieces.append({'id': info[1], 'title': text(cells[0]), 'composer': text(cells[1]).removeprefix('by '),
                           'style': text(cells[6]), 'instrument': instrument, 'license': text(cells[9]),
                           'source_url': f'{BASE}/cgibin/piece-info.cgi?id={info[1]}',
                           'midi_url': html.unescape(midi[1]), 'path': str(OUT / f'{info[1]}.mid')})
        print(f'index {start}: {len(pieces)} instrumental scores with piano', flush=True)
        if 'Next 10' not in page:
            break
    return pieces


def download(piece: dict) -> dict:
    try:
        fetch(piece['midi_url'], Path(piece['path']))
        return piece
    except Exception as exc:
        return {**piece, 'error': str(exc)}


def arpeggio(pitches: list[int]) -> bool:
    steps = [b-a for a,b in zip(pitches, pitches[1:])]
    return 2 <= len({p % 12 for p in pitches}) <= 5 and sum(step >= 3 for step in steps) >= 2


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--download', action='store_true')
    ap.add_argument('--page-limit', type=int, default=100)
    ap.add_argument('--min-note', type=int, default=21)
    ap.add_argument('--max-note', type=int, default=108)
    ap.add_argument('--instrument', choices=['Piano', 'Guitar'], default='Piano')
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    metadata = OUT / 'catalogue.json'
    if args.download:
        pieces = catalogue(args.page_limit, args.instrument)
        with ThreadPoolExecutor(max_workers=4) as pool:
            pieces = list(pool.map(download, pieces))
        if metadata.exists():
            previous = json.loads(metadata.read_text(encoding='utf-8'))
            pieces = list({p['id']: p for p in previous + pieces}.values())
        metadata.write_text(json.dumps(pieces, ensure_ascii=False, indent=2), encoding='utf-8')
    else:
        pieces = json.loads(metadata.read_text(encoding='utf-8'))
    matches = []
    for piece in pieces:
        if 'error' in piece:
            continue
        try:
            runs = rising_runs(Path(piece['path']), args.min_note, args.max_note, .42)
            onsets = {run[0][0]: [t for t,p in run] for run in runs}
            for match in triples(runs, .60):
                apex = [r[-1] for r in match['pitch_runs']]
                if apex[0] < apex[2] < apex[1]:
                    matches.append({**piece, **match, 'apex': apex,
                                    'onset_runs': [onsets[start] for start in match['run_starts']],
                                    'equal_counts': len(set(match['counts'])) == 1})
        except Exception as exc:
            print(f'Cannot scan {piece["id"]}: {exc}', flush=True)
    matches.sort(key=lambda r: (not r['equal_counts'], r['ioi_cv'], sum(r['gaps']), -min(r['counts']), r['title']))
    best = []
    seen = set()
    for item in matches:
        key = (item['composer'], item['title'])
        if key not in seen:
            seen.add(key)
            best.append(item)
    (OUT / 'matches.json').write_text(json.dumps(matches, ensure_ascii=False, indent=2), encoding='utf-8')
    (OUT / 'best.json').write_text(json.dumps(best, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'scanned': len(pieces), 'triples': len(matches), 'pieces': len(best), 'top': best[:20]}, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
