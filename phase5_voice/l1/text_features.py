"""L1 text features (prereg 5b) per lyric line, and line/section aggregates with the line-level layer
and section labels. spaCy en_core_web_sm 3.8.0 over each section's lines joined with newlines.
Writes <voice_data>/l1/sections/<id>.json and phase5_voice/l1/text_features_summary.json (no text)."""
import csv, json, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from phase1_recommendation.paths import repo_path  # noqa: E402
import cmudict, spacy  # noqa: E402

HERE = Path(__file__).resolve().parent
CMU = cmudict.dict()
CONTENT = {'NOUN', 'PROPN', 'VERB', 'ADJ', 'ADV', 'NUM', 'INTJ'}
NEG = {'not', "n't", 'no', 'never', 'nothing', 'nobody', 'none', 'neither', 'nor', 'nowhere', 'without'}
CONTRAST = {'but', 'yet', 'though', 'although', 'however', 'instead', 'still', 'except', 'whereas', 'unless'}
CLAUSE = {'ROOT', 'ccomp', 'xcomp', 'advcl', 'relcl', 'acl', 'conj', 'parataxis', 'csubj'}


def rhyme_key(word):
    w = word.lower().strip("'")
    if w not in CMU:
        return None
    ph = CMU[w][0]
    idx = [i for i, p in enumerate(ph) if p[-1] in '12']
    return tuple(ph[idx[-1]:]) if idx else None


def mean(x):
    x = [v for v in x if v is not None]
    return statistics.mean(x) if x else None


def main():
    nlp = spacy.load('en_core_web_sm')
    assert nlp.meta['version'].startswith('3.8.0'), nlp.meta['version']
    inv = {r['track_id']: r for r in csv.DictReader(open(HERE.parent / 'inventory' / 'per_song.csv'))}
    root = Path(repo_path('voice_data')).parents[1]
    out_dir = repo_path('voice_data', 'l1/sections'); out_dir.mkdir(parents=True, exist_ok=True)
    tot = Counter(); n_sec = n_lab = 0
    for f in sorted(repo_path('voice_data', 'l1/align').glob('*.json')):
        al = json.loads(f.read_text()); tid = al['track_id']
        lines_f = {(l['section_id'], l['line']): l for l in
                   json.loads(repo_path('voice_data', 'l1/lines', f.name).read_text())['lines']}
        r2 = {s['section_id']: s for s in json.loads((root / inv[tid]['path_sections']).read_text())['sections']}
        bysec = defaultdict(lambda: defaultdict(list))
        for w in al['words']:
            bysec[w['section_id']][w['line']].append(w)
        secs_out = []
        for sid, lines in bysec.items():
            order = sorted(lines)
            texts = [' '.join(w['raw'] for w in sorted(lines[ln], key=lambda w: w['word'])) for ln in order]
            doc = nlp('\n'.join(texts))
            # map tokens to lines by character offsets
            starts, pos = [], 0
            for t in texts:
                starts.append(pos); pos += len(t) + 1
            per = [Counter() for _ in order]
            for tok in doc:
                li = max(i for i, s in enumerate(starts) if s <= tok.idx)
                c = per[li]
                if tok.is_alpha or tok.text == "n't":
                    c['tokens'] += 1
                    c['content'] += tok.pos_ in CONTENT
                    c['negation'] += tok.lower_ in NEG
                    c['contrast'] += tok.lower_ in CONTRAST
                    c['clause_heads'] += tok.dep_ in CLAUSE and tok.pos_ in {'VERB', 'AUX'}
            finals = [(rhyme_key(t.split()[-1]) if t.split() else None) for t in texts]
            rows = []
            for k, ln in enumerate(order):
                c = per[k]
                rh = finals[k] is not None and any(finals[j] == finals[k] for j in range(max(0, k - 4), min(len(order), k + 5)) if j != k)
                lf = lines_f.get((sid, ln), {})
                rows.append({'line': ln, 'tokens': c['tokens'],
                             'content_share': c['content'] / c['tokens'] if c['tokens'] else None,
                             'negation': c['negation'], 'contrast': c['contrast'], 'clauses': c['clause_heads'],
                             'rhyme': bool(rh),
                             **{k2: lf.get(k2) for k2 in ('edge_source', 'pause_before_b', 'pause_after_b',
                                                          'syll_per_beat', 'final_lengthening', 'n_syll')}})
                tot['lines'] += 1; tot['negation_lines'] += c['negation'] > 0; tot['contrast_lines'] += c['contrast'] > 0
                tot['rhyme_lines'] += bool(rh)
            lab = (r2.get(sid) or {}).get('consensus') or {}
            sec = {'section_id': sid, 'n_lines': len(rows), 'lines': rows,
                   'labels': {'words_valence': lab.get('words_valence'), 'background_arousal': lab.get('background_arousal')},
                   'agg': {'mean_syll_per_beat': mean([r['syll_per_beat'] for r in rows]),
                           'mean_final_lengthening': mean([r['final_lengthening'] for r in rows]),
                           'mean_pause_after_b': mean([r['pause_after_b'] for r in rows]),
                           'negation_per_line': mean([r['negation'] for r in rows]),
                           'contrast_per_line': mean([r['contrast'] for r in rows]),
                           'rhyme_share': mean([float(r['rhyme']) for r in rows]),
                           'content_share': mean([r['content_share'] for r in rows])}}
            n_sec += 1; n_lab += all(v is not None for v in sec['labels'].values())
            secs_out.append(sec)
        (out_dir / f.name).write_text(json.dumps({'track_id': tid, 'sections': secs_out}) + '\n')
    summ = {'prereg': 'phase5_voice/prereg.md 5b text features; aggregates on the 5c line layer',
            'spacy_model': 'en_core_web_sm ' + nlp.meta['version'], 'sections': n_sec,
            'sections_with_both_labels': n_lab, **dict(tot)}
    (HERE / 'text_features_summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main()
