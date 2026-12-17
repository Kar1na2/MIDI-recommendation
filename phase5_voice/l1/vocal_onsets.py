"""Prereg 5g: Basic Pitch (defaults) note onsets on each L1 song's vocal stem, CPU only.
  .venv/bin/python -B phase5_voice/l1/vocal_onsets.py <shard> <n_shards>
Writes <voice_data>/l1/vocal_onsets/<id>.json (times only). Resumable; any failure raises."""
import csv, json, os, sys
from pathlib import Path
os.environ['CUDA_VISIBLE_DEVICES'] = ''
os.environ.setdefault('TF_NUM_INTRAOP_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from phase1_recommendation.paths import repo_path  # noqa: E402


def main(shard, n):
    from importlib.metadata import version
    from basic_pitch import ICASSP_2022_MODEL_PATH
    from basic_pitch.inference import Model, predict
    if version('basic-pitch') != '0.4.0':
        raise RuntimeError('prereg 5g names Basic Pitch 0.4.0, found ' + version('basic-pitch'))
    model = Model(ICASSP_2022_MODEL_PATH)
    inv = {r['track_id']: r for r in csv.DictReader(open(ROOT / 'phase5_voice/inventory/per_song.csv'))}
    out = repo_path('voice_data', 'l1/vocal_onsets'); out.mkdir(parents=True, exist_ok=True)
    ids = sorted(f.stem for f in repo_path('voice_data', 'l1/align').glob('*.json'))
    for t in ids[shard::n]:
        dst = out / f'{t}.json'
        if dst.exists():
            continue
        _, _, ev = predict(str(ROOT / inv[t]['path_folder'] / 'stems' / 'vocals.wav'), model)
        tmp = dst.with_suffix('.tmp')
        tmp.write_text(json.dumps({'track_id': t, 'onsets_s': sorted(float(e[0]) for e in ev)}))
        tmp.rename(dst)
        print(t, len(ev), flush=True)


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]))
