"""Phase 0(b) data inventory for Task V2 (voice MVP): what Phase 1 can use, per song of the
325-song MVP cohort.

Availability only: counts, presence flags and quantiles of alignment/match confidence. It never
reads model score *values* beyond null / non-null, never computes H1, chorus/verse or any
emotion-vs-delivery relation (Task K no-peeking), and never writes lyric text or words.

Run from the repo root:
    /home/usr/venvs/midi/bin/python -B -m phase5_voice.inventory.build_inventory

Inputs (all via paths.toml):
- cohort and canonical per-song folder: mvp_325/summary.csv (`cohort`); random -> outputs/<id>,
  pilot -> mvp_325/songs/<id> (the same rule as emotion_r2/genius_word_recovery.py)
- language: emotion_r2/songs.csv `language` (round-2 song language, method in language.csv)
- artist: emotion/songs.csv `artist` (round 1), cross-checked against report.json `artist`
- sections and labels: emotion_r2/songs/<id>/sections.json (`raw`, `available_models`)
- beats: <folder>/beats.json; lyrics: <folder>/lyrics.json, lrclib.json, whisperx.json
- MIDI: <folder>/transcription.mid (MuScriptor full mix; track `voice` = vocal-melody notes)
Outputs: phase5_voice/inventory/{per_song.csv, summary.json}
"""
import collections
import csv
import json
import statistics
from pathlib import Path

import yaml

from phase1_recommendation.paths import ROOT, repo_path

OUT = ROOT / "phase5_voice" / "inventory"
WORDS_VALENCE = ("T1_valence", "T3_valence", "L1_valence")       # models_amended.json channel_membership
BG_AROUSAL = ("M1_arousal", "M2_arousal", "M3_arousal")


def rel(p):
    return str(Path(p).relative_to(ROOT)) if p else ""


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig")) if Path(p).is_file() else None


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def quantiles(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    q = lambda p: xs[min(len(xs) - 1, max(0, round(p * (len(xs) - 1))))]  # nearest-rank
    return {"n": len(xs), "min": xs[0], "p05": q(.05), "p10": q(.10), "p25": q(.25),
            "p50": q(.5), "p75": q(.75), "p90": q(.90), "max": xs[-1]}


def voice_midi(path):
    """(has_midi, n_voice_notes) from a MuScriptor MIDI; the vocal line is the track named 'voice'."""
    if not Path(path).is_file():
        return False, None
    import pretty_midi
    m = pretty_midi.PrettyMIDI(str(path))
    return True, sum(len(i.notes) for i in m.instruments if i.name == "voice")


def meter_mode(beats):
    """Most common beats_per_bar over the stored grid's bars (time signature numerator)."""
    c = collections.Counter(b.get("beats_per_bar") for b in beats.get("bars") or [])
    return c.most_common(1)[0][0] if c else ""


def lrclib_words(lrc):
    """Timed word count from LRCLIB's word-synced `lyricsfile` (YAML: lines[].words[].start_ms).
    Only counts; the text is never kept."""
    if not lrc or not lrc.get("hasWordSync") or not lrc.get("lyricsfile"):
        return 0, False
    y = yaml.safe_load(lrc["lyricsfile"])
    n = 0
    has_end = False
    for line in y.get("lines") or []:
        for w in line.get("words") or []:
            if isinstance(w.get("start_ms"), (int, float)):
                n += 1
                has_end = has_end or isinstance(w.get("end_ms"), (int, float))
    return n, has_end


def main():
    summary = read_csv(repo_path("mvp_325", "summary.csv"))
    r2_songs = {r["track_id"]: r for r in read_csv(repo_path("emotion_r2", "songs.csv"))}
    r2_lang = {r["track_id"]: r for r in read_csv(repo_path("emotion_r2", "language.csv"))}
    r1_songs = {r["track_id"]: r for r in read_csv(repo_path("emotion", "songs.csv"))}
    assert len(summary) == 325 and set(r2_songs) == {r["track_id"] for r in summary} == set(r1_songs)

    rows, wx_line_conf, sec_match_conf = [], [], []
    words_by_lang = collections.Counter()
    for s in summary:
        tid = s["track_id"]
        folder = repo_path("outputs", tid) if s["cohort"] == "random" else repo_path("mvp_325", "songs", tid)
        r2 = r2_songs[tid]
        report = read_json(folder / "report.json") or {}
        lyrics = read_json(folder / "lyrics.json") or {}
        ldata = lyrics.get("data") or {}
        lrc = read_json(folder / "lrclib.json")
        beats = (read_json(folder / "beats.json") or {}).get("data") or {}
        sec_path = repo_path("emotion_r2", "songs", tid, "sections.json")
        secs = (read_json(sec_path) or {}).get("sections") or []

        # word-level timings: WhisperX keeps only line rows (runner averages word scores into a
        # line confidence), so per-word timings exist only in LRCLIB word-synced lyricsfiles.
        n_words, word_end = lrclib_words(lrc)
        wx_lines = 0
        for name in ("whisperx.json", "pilot_whisperx.json"):
            wx = read_json(folder / name)
            if wx:
                for line in wx.get("lines") or []:
                    wx_lines += 1
                    wx_line_conf.append(line.get("confidence"))
        for sec in ldata.get("sections") or []:
            if isinstance(sec.get("match_confidence"), (int, float)):
                sec_match_conf.append(sec["match_confidence"])

        full = full_primary = wv3 = ba3 = 0
        for sec in secs:
            raw = sec.get("raw") or {}
            wv = all(raw.get(k) is not None for k in WORDS_VALENCE)
            ba = all(raw.get(k) is not None for k in BG_AROUSAL)
            wv3 += wv
            ba3 += ba
            if wv and ba:
                full += 1
                full_primary += sec.get("set") == "primary"
        has_midi, n_voice = voice_midi(folder / "transcription.mid")
        lang = r2["language"]
        artist = r1_songs[tid]["artist"]
        rows.append({
            "track_id": tid, "title": s["title"], "artist": artist,
            "artist_report_json": report.get("artist", ""),
            "cohort": s["cohort"], "mvp_status": s["status"],
            "language": lang, "language_source": "emotion_r2/songs.csv:language",
            "language_method": r2_lang.get(tid, {}).get("method", ""),
            "language_mvp325": s["language"], "language_round1": r1_songs[tid]["language"],
            # mvp_325 ring-1 source 'instrumental' = the lyrics stage's instrumental evidence;
            # it equals has_registered_sections == False in emotion_r2/songs.csv.
            "vocal": s["ring1_source"] != "instrumental",
            "vocal_source": "mvp_325/summary.csv:ring1_source != instrumental",
            "ring1_source": s["ring1_source"], "lyrics_source": ldata.get("source", ""),
            "n_words_timed": n_words,
            "word_timing_source": "lrclib.json:lyricsfile(lines[].words[].start_ms)" if n_words else "",
            "word_end_times": word_end if n_words else "",
            # LRCLIB was the lyric source the pipeline accepted for this song (lyrics.json data.source)
            "word_timings_accepted": bool(n_words) and ldata.get("source") == "lrclib",
            "has_word_conf": False,
            "n_whisperx_lines_timed": wx_lines,
            "has_beats": bool(beats.get("beat_times")),
            "has_downbeats": bool(beats.get("downbeat_times")),
            "beats_per_bar_mode": meter_mode(beats),
            "stored_grid": beats.get("chosen_grid", ""),
            "auto_choice_grid": (beats.get("auto_choice") or {}).get("chosen_grid", ""),
            "n_sections": len(secs),
            "n_primary_sections": sum(1 for x in secs if x.get("set") == "primary"),
            "n_sections_words_valence_3": wv3, "n_sections_bg_arousal_3": ba3,
            "n_sections_full_labels": full, "n_primary_sections_full_labels": full_primary,
            "has_midi": has_midi, "n_voice_midi_notes": n_voice if has_midi else "",
            "path_folder": rel(folder),
            "path_beats": rel(folder / "beats.json") if beats else "",
            "path_lrclib": rel(folder / "lrclib.json") if lrc else "",
            "path_lyrics": rel(folder / "lyrics.json") if lyrics else "",
            "path_sections": rel(sec_path),
            "path_midi": rel(folder / "transcription.mid") if has_midi else "",
            "path_language": "phase4_emotion/emotion_r2/songs.csv",
            "path_artist": "phase4_emotion/emotion/songs.csv",
        })
        words_by_lang[lang] += n_words

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "per_song.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # ---- aggregates ----
    C = collections.Counter
    by_lang = collections.defaultdict(lambda: C())
    for r in rows:
        d = by_lang[r["language"]]
        d["songs"] += 1
        d["vocal_songs"] += r["vocal"]
        d["sections"] += r["n_sections"]
        d["primary_sections"] += r["n_primary_sections"]
        d["sections_full_labels"] += r["n_sections_full_labels"]
        d["songs_with_word_timings"] += r["n_words_timed"] > 0
        d["timed_words"] += r["n_words_timed"]
        d["whisperx_lines"] += r["n_whisperx_lines_timed"]

    def usable(r, need_words=True):
        return (r["vocal"] and (r["word_timings_accepted"] or not need_words) and r["has_beats"]
                and r["n_sections"] > 0 and r["n_sections_full_labels"] > 0)

    en = [r for r in rows if r["language"] == "en" and r["vocal"]]
    usable_en = [r for r in en if usable(r)]
    usable_all = [r for r in rows if usable(r)]
    artists = C(r["artist"] for r in rows)
    counts = sorted(artists.values())
    funnel_en = {
        "english_vocal": len(en),
        "+word_timings(any lrclib word sync)": sum(1 for r in en if r["n_words_timed"] > 0),
        "+word_timings_accepted(lyrics source = lrclib)": sum(1 for r in en if r["word_timings_accepted"]),
        "+beats": sum(1 for r in en if r["word_timings_accepted"] and r["has_beats"]),
        "+sections": sum(1 for r in en if r["word_timings_accepted"] and r["has_beats"] and r["n_sections"] > 0),
        "+both_labels(>=1 section)": len(usable_en),
        "+voice_midi_notes": sum(1 for r in usable_en if r["n_voice_midi_notes"]),
    }
    summary_out = {
        "songs": len(rows),
        "cohort": C(r["cohort"] for r in rows),
        "vocal_songs": sum(r["vocal"] for r in rows),
        "language_round2": C(r["language"] for r in rows),
        "by_language": {k: dict(v) for k, v in sorted(by_lang.items())},
        "sections_total": sum(r["n_sections"] for r in rows),
        "sections_primary": sum(r["n_primary_sections"] for r in rows),
        "sections_words_valence_3": sum(r["n_sections_words_valence_3"] for r in rows),
        "sections_bg_arousal_3": sum(r["n_sections_bg_arousal_3"] for r in rows),
        "sections_full_labels": sum(r["n_sections_full_labels"] for r in rows),
        "primary_sections_full_labels": sum(r["n_primary_sections_full_labels"] for r in rows),
        "songs_with_beats": sum(r["has_beats"] for r in rows),
        "songs_with_downbeats": sum(r["has_downbeats"] for r in rows),
        "beats_per_bar_mode": C(str(r["beats_per_bar_mode"]) for r in rows),
        "stored_grid": C(str(r["stored_grid"]) for r in rows),
        "auto_choice_grid": C(str(r["auto_choice_grid"]) for r in rows),
        "vocal_by_language": C(f'{r["language"]}:{r["vocal"]}' for r in rows),
        "songs_with_word_timings_accepted": sum(r["word_timings_accepted"] for r in rows),
        "english_vocal_usable_with_primary_full_label_section": sum(1 for r in usable_en if r["n_primary_sections_full_labels"]),
        "songs_with_midi": sum(r["has_midi"] for r in rows),
        "songs_with_voice_midi_notes": sum(1 for r in rows if r["n_voice_midi_notes"]),
        "songs_with_word_timings": sum(1 for r in rows if r["n_words_timed"] > 0),
        "timed_words_total": sum(r["n_words_timed"] for r in rows),
        "word_timed_songs_lyrics_source": C(r["lyrics_source"] for r in rows if r["n_words_timed"] > 0),
        "word_timings_have_end_times": C(str(r["word_end_times"]) for r in rows if r["n_words_timed"] > 0),
        "songs_with_whisperx_lines": sum(1 for r in rows if r["n_whisperx_lines_timed"] > 0),
        "whisperx_lines_total": sum(r["n_whisperx_lines_timed"] for r in rows),
        "word_confidence_quantiles": None,
        "whisperx_line_confidence_quantiles": quantiles(wx_line_conf),
        "lyric_section_match_confidence_quantiles": quantiles(sec_match_conf),
        "artist_mismatch_round1_vs_report": sum(1 for r in rows if r["artist_report_json"] and r["artist_report_json"] != r["artist"]),
        "artists": {"n_artists": len(artists), "max": counts[-1], "median": statistics.median(counts),
                    "artists_ge3": sum(1 for c in counts if c >= 3),
                    "songs_in_artists_ge3": sum(c for c in counts if c >= 3),
                    "top10": artists.most_common(10)},
        "english_vocal_funnel": funnel_en,
        "english_vocal_usable": len(usable_en),
        "english_vocal_usable_artists": len({r["artist"] for r in usable_en}),
        "all_language_usable": len(usable_all),
        "all_language_usable_by_language": C(r["language"] for r in usable_all),
        "english_vocal_usable_if_line_timings_allowed": sum(1 for r in en if usable(r, need_words=False)),
        "phase1_rule_threshold": 80,
    }
    (OUT / "summary.json").write_text(json.dumps(summary_out, indent=1, ensure_ascii=False, default=str) + "\n",
                                       encoding="utf-8")
    print(json.dumps({k: summary_out[k] for k in ("songs", "vocal_songs", "english_vocal_funnel",
                                                  "english_vocal_usable", "all_language_usable")}, indent=1))


if __name__ == "__main__":
    main()
