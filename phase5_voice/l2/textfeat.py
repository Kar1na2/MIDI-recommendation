"""Text-only juncture and line features shared by songs and speech (prereg 5e).
No capitalisation features (lyric line starts are capitalised; speech text is not)."""
import re
_LEX = {}  # cmudict / pyphen loaded on first use (lets tok() run in venvs without them)


def _lex():
    if not _LEX:
        import cmudict, pyphen
        _LEX['cmu'] = cmudict.dict(); _LEX['py'] = pyphen.Pyphen(lang='en_US')
    return _LEX['cmu'], _LEX['py']
POS = ['ADJ', 'ADP', 'ADV', 'AUX', 'CCONJ', 'DET', 'INTJ', 'NOUN', 'NUM', 'PART', 'PRON', 'PROPN',
       'SCONJ', 'VERB', 'X']
CONTENT = {'NOUN', 'PROPN', 'VERB', 'ADJ', 'ADV', 'NUM', 'INTJ'}
CLAUSE = {'ROOT', 'ccomp', 'xcomp', 'advcl', 'relcl', 'acl', 'conj', 'parataxis', 'csubj'}
PUNCT_COMMA = {','}; PUNCT_OTHER = {';', ':', '-', '--', '—', '–'}; PUNCT_END = {'.', '!', '?'}


def tok(s):
    t = re.sub(r"[^a-z']", '', str(s).lower().replace('’', "'"))
    return t if any(c.isalpha() for c in t) else ''


def syl(t):
    t = t.strip("'")
    if not t:
        return [], 0
    CMU, PY = _lex()
    if t in CMU:
        st = [int(p[-1]) for p in CMU[t][0] if p[-1].isdigit()]
        return st, len(st)
    n = max(1, len(PY.inserted(t).split('-')))
    return [1] + [0] * (n - 1), n


def punct_class(raw):
    tail = re.findall(r'[^\w\s\']+$', raw.strip())
    s = tail[0] if tail else ''
    if any(c in s for c in PUNCT_END): return 3
    if any(c in s for c in PUNCT_OTHER) or s.endswith('-'): return 2
    if ',' in s: return 1
    return 0


def word_info(raw_words, nlp):
    """raw_words: list of surface words (one stream). Returns per-word dicts of text features."""
    text = ' '.join(raw_words)
    doc = nlp(text)
    starts, p = [], 0
    for w in raw_words:
        starts.append(p); p += len(w) + 1
    pos = [None] * len(raw_words); dep = [None] * len(raw_words)
    for t in doc:
        i = max(k for k, s in enumerate(starts) if s <= t.idx)
        if pos[i] is None and (t.is_alpha or t.text in ("n't", "'s", "'re", "'m", "'ll", "'ve", "'d")):
            pos[i] = t.pos_; dep[i] = t.dep_
    out = []
    for i, w in enumerate(raw_words):
        st, n = syl(tok(w))
        out.append({'pos': pos[i] or 'X', 'dep': dep[i] or '', 'n_syl': n,
                    'stress1': int(bool(st) and st[0] == 1), 'punct': punct_class(w),
                    'content': int((pos[i] or 'X') in CONTENT), 'len': len(tok(w))})
    return out


def juncture_vec(info, i, syl_since):
    """Features for the juncture after word i (between i and i+1)."""
    a, b = info[i], info[i + 1]
    v = [a['punct'] == k for k in range(4)]
    v += [a['pos'] == p for p in POS] + [b['pos'] == p for p in POS]
    v += [a['dep'] in CLAUSE, b['dep'] in CLAUSE, a['content'], b['content'], a['n_syl'], b['n_syl'],
          b['stress1'], a['len'], syl_since]
    return [float(x) for x in v]


def decode(info, predict, thr):
    """Left-to-right greedy decoding: syllables since the last predicted break feed the next juncture.
    predict(vec) -> probability. Returns list of (prob, break) per juncture."""
    out, since = [], 0
    for i in range(len(info) - 1):
        since += info[i]['n_syl']
        p = predict(juncture_vec(info, i, since))
        br = p >= thr
        out.append((p, br))
        if br:
            since = 0
    return out
