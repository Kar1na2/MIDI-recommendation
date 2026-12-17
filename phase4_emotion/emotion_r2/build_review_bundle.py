"""Build a lyric-free, explicitly scoped Task F review bundle."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for file-mode runs
from phase1_recommendation.paths import ROOT
import csv
import hashlib
import json
import sys
import zipfile
from pathlib import Path

if sys.executable != '/home/usr/venvs/midi/bin/python':
    raise RuntimeError('Use /home/usr/venvs/midi/bin/python')
HERE = Path(__file__).resolve().parent
DEST = HERE/'TASK_F_PRELIMINARY_REVIEW.zip'
explicit = [
    'phase4_emotion/emotion_r2/REVIEW_README.md', 'phase4_emotion/emotion_r2/ANALYSIS_PLAN.md', 'phase4_emotion/emotion_r2/STATUS.md',
    'phase4_emotion/emotion_r2/INHERITED_RUN_AUDIT.md', 'phase4_emotion/emotion_r2/CONTINUATION_STATUS.md',
    'phase4_emotion/emotion_r2/l1_prompt.txt',
    'phase4_emotion/emotion_r2/models.json', 'phase4_emotion/emotion_r2/models_amended.json', 'phase4_emotion/emotion_r2/models_amended.sha256',
    'phase4_emotion/emotion_r2/integrity_continuation_start.json', 'phase4_emotion/emotion_r2/r1_snapshot.json',
    'phase3_pipeline/analysis_v2/v1_snapshot.json', 'phase3_pipeline/mvp_325/snapshot.json', 'phase3_pipeline/mvp_325/summary.csv',
    'phase4_emotion/emotion/sections.csv', 'phase4_emotion/emotion/validation/trust.json', 'phase4_emotion/emotion/stat_methods.py',
    'phase4_emotion/emotion/aggregate_scores.py', 'phase4_emotion/emotion/audio_frames.py', 'phase4_emotion/emotion/voice_model.py',
    'phase4_emotion/REPO_STATE.md', 'phase4_emotion/emotion_r2/round1_reuse_audit.json',
    'phase4_emotion/emotion_r2/voice_gate_validation.json', 'phase4_emotion/emotion_r2/v3_real_smoke.json',
    'phase4_emotion/emotion_r2/language_weighted_summary.json', 'phase4_emotion/emotion_r2/language_revision_audit.json',
    'phase4_emotion/emotion_r2/language.csv', 'phase4_emotion/emotion_r2/genius_word_recovery.json',
    'phase4_emotion/emotion_r2/genius_manual_save.csv', 'phase4_emotion/emotion_r2/label_provenance_audit.json',
    'phase4_emotion/emotion_r2/explanation_phase1.json', 'phase4_emotion/emotion_r2/compute_estimate.json',
    'phase4_emotion/emotion_r2/prepare_statistics_r2.py', 'phase4_emotion/emotion_r2/statistics_r2.py',
    'phase4_emotion/emotion_r2/hypotheses_r2.py', 'phase4_emotion/emotion_r2/explanations_r2.py',
    'phase4_emotion/emotion_r2/explanation_repair.py', 'phase4_emotion/emotion_r2/score_text_model.py',
    'phase4_emotion/emotion_r2/audio_scores_r2.py', 'phase4_emotion/emotion_r2/build_voice_gates.py',
    'phase4_emotion/emotion_r2/voicing.py', 'phase4_emotion/emotion_r2/registration.py',
    'phase4_emotion/emotion_r2/audit_round1_reuse.py', 'phase4_emotion/emotion_r2/language_weighted.py',
    'phase4_emotion/emotion_r2/label_provenance_audit.py', 'phase4_emotion/emotion_r2/genius_word_recovery.py',
    'phase4_emotion/emotion_r2/prepare_sections.py',
    'phase4_emotion/emotion_r2/verify_score_checkpoints.py', 'phase4_emotion/emotion_r2/build_review_bundle.py',
]
files = {ROOT/name for name in explicit}
for pattern in ('phase4_emotion/emotion_r2/validation/*.json', 'phase4_emotion/emotion_r2/sections_input/*.json',
                'phase4_emotion/emotion_r2/test_*.py'):
    files.update(ROOT.glob(pattern))
for role in ('T1', 'T3', 'L1', 'M3', 'V1', 'V3', 'voice_gate'):
    files.update((HERE/'scores'/role).glob('*.json'))
missing = [str(p) for p in files if not p.is_file()]
if missing:
    raise FileNotFoundError('Missing required bundle files: '+repr(missing))

forbidden = {'text', 'lyrics', 'lyric', 'plainlyrics', 'syncedlyrics', 'content'}
def check_keys(value, name):
    if isinstance(value, dict):
        for key, val in value.items():
            if key.casefold() in forbidden:
                raise ValueError('Potential lyric-bearing field in '+name+': '+key)
            check_keys(val, name)
    elif isinstance(value, list):
        for val in value:
            check_keys(val, name)

for path in sorted(files):
    relative = path.relative_to(ROOT).as_posix()
    if '/private/' in '/'+relative or 'model_cache' in relative:
        raise ValueError('Forbidden path: '+relative)
    if path.suffix == '.json' and (relative.startswith('phase4_emotion/emotion_r2/scores/') or
                                   relative.startswith('phase4_emotion/emotion_r2/sections_input/') or
                                   relative.startswith('phase4_emotion/emotion_r2/validation/') or
                                   relative == 'phase4_emotion/emotion_r2/genius_word_recovery.json'):
        check_keys(json.loads(path.read_text(encoding='utf-8-sig')), relative)
    if path.suffix == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as source:
            fields = next(csv.reader(source), [])
        if any(field.casefold() in forbidden for field in fields):
            raise ValueError('Potential lyric-bearing CSV column: '+relative)

manifest = []
with zipfile.ZipFile(DEST, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for path in sorted(files):
        name = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        archive.writestr(name, data)
        manifest.append({'path':name, 'bytes':len(data), 'sha256':hashlib.sha256(data).hexdigest()})
    archive.writestr('BUNDLE_MANIFEST.json', json.dumps({'files':manifest}, indent=2)+'\n')
with zipfile.ZipFile(DEST) as archive:
    bad = archive.testzip()
    if bad:
        raise RuntimeError('Archive verification failed: '+bad)
digest = hashlib.sha256(DEST.read_bytes()).hexdigest()
(HERE/'TASK_F_PRELIMINARY_REVIEW.sha256').write_text(digest+'  '+DEST.name+'\n',encoding='utf8')
print(json.dumps({'archive':str(DEST), 'files':len(manifest), 'bytes':DEST.stat().st_size,
                  'sha256':digest, 'zip_integrity':'passed'}))
