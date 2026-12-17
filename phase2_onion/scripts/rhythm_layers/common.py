from __future__ import annotations

from phase1_recommendation.paths import ROOT, remap, repo_path
import csv
import json
import re
from pathlib import Path

OUT = repo_path('phase2_analysis', 'rhythm_layers')
PRIVATE = OUT / "private"
PARTS = ("bass", "drums", "other")
SAMPLES = ("6QIY4JAyzPH6UuFsyndaPs", "7FT7a5DV7Mk6Mc9ZRJnX70", "6rQCPgrLJMQavladOGpwZt")


def read_json(path, default=None):
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).is_file() else default


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def assert_no_lyrics(value):
    """Refuse any value that carries private lyric text (moved here from the deleted preview builder)."""
    forbidden = {"lyrics", "lines", "timed_words", "alignment_text", "raw_alignment", "asr_transcript", "text"}
    if isinstance(value, dict):
        if forbidden.intersection(value):
            raise ValueError("Private lyrics were found in the proposed public export")
        for item in value.values(): assert_no_lyrics(item)
    elif isinstance(value, list):
        for item in value: assert_no_lyrics(item)


def inventory():
    """Use ID-indexed exports and files; never open the live SQLite catalog."""
    manifest = read_json(repo_path('instrumental_layers', 'manifest.json'))
    originals = {}
    for key in ("corpus_audio", "k_indie", "liked_audio"):
        for path in repo_path(key).glob("*.mp3"):
            match = re.search(r"\[([A-Za-z0-9]{22})\]$", path.stem)
            if match:
                originals[match[1]] = path.relative_to(ROOT).as_posix()
    # The first 75 recordings predate ID-based filenames. The ingestion log
    # explicitly links each Spotify ID to its existing local recording.
    downloads = read_json(repo_path('download_records', 'download_manifest.json'), {})
    for tid, record in downloads.items():
        # duplicate_of was recorded under pre-2026-12-08 names (e.g. audio/<name>.mp3).
        reference = remap(record["duplicate_of"]) if record.get("duplicate_of") else None
        if tid not in originals and reference and (ROOT / reference).is_file():
            originals[tid] = Path(reference).as_posix()
    known_hashes = {record["sha256"]: originals[tid] for tid, record in downloads.items()
                    if record.get("sha256") and tid in originals}
    for tid, record in downloads.items():
        if tid not in originals and record.get("sha256") in known_hashes:
            originals[tid] = known_hashes[record["sha256"]]
    stem_dirs = {}
    for path in (repo_path('stems')).iterdir():
        match = re.search(r"\[([A-Za-z0-9]{22})\]$", path.name)
        if path.is_dir() and match:
            stem_dirs[match[1]] = path
    dedicated = {}
    with repo_path("instrumental_audio_host", "upload_manifest.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            part = Path(row["object_key"]).stem
            if part in PARTS:
                # local_path records the upload-time (pre-2026-12-08) name.
                dedicated.setdefault(row["track_id"], {})[part] = remap(row["local_path"])
    rows = []
    for track in manifest["tracks"]:
        tid = track["track_id"]
        source = stem_dirs.get(tid)
        if source is None and originals.get(tid):
            candidate = repo_path('stems') / Path(originals[tid]).stem
            source = candidate if candidate.is_dir() else None
        original_parts = {p: (source / f"{p}.wav").relative_to(ROOT).as_posix()
                          for p in (*PARTS, "vocals") if source and (source / f"{p}.wav").is_file()}
        parts = dedicated.get(tid, {})
        available = len(parts) == 3 and all((ROOT / p).is_file() for p in parts.values())
        rows.append({**track, "original_mp3": originals.get(tid),
                     "original_source_status": downloads.get(tid, {}).get("status"),
                     "original_source_reason": downloads.get(tid, {}).get("error"),
                     "original_parts": original_parts,
                     "parts": parts if available else {p: original_parts[p] for p in PARTS if p in original_parts},
                     "pattern_source": "dedicated_instrumental" if available else "separated_original",
                     "instrumental_recording": bool(re.search(r"\binstrumental\b", track["title"], re.I))})
    rows.sort(key=lambda x: (x["track_id"] not in SAMPLES, SAMPLES.index(x["track_id"]) if x["track_id"] in SAMPLES else 99, x["artist"], x["title"]))
    return rows
