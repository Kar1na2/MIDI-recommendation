"""Rank sample songs by unlabeled primary sections without transmitting lyrics."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for file-mode runs
from phase1_recommendation.paths import ROOT, repo_path
import csv, json, sys
from pathlib import Path
from urllib.parse import quote
if sys.executable != '/home/usr/venvs/midi/bin/python': raise RuntimeError('Wrong interpreter')
HERE=Path(__file__).resolve().parent
def read(path): return json.loads(path.read_text(encoding='utf-8-sig')) if path.is_file() else {}
with (repo_path('mvp_325', 'summary.csv')).open(encoding='utf-8-sig',newline='') as f: songs=list(csv.DictReader(f))
rows=[]
for song in songs:
    tid=song['track_id']; labels=read(HERE/'labels'/f'{tid}.json').get('sections') or []
    count=sum(1 for row in labels if row.get('set')=='primary' and (not str(row.get('label') or '').strip() or str(row.get('label')).strip().casefold().startswith('unlabel')))
    if not count: continue
    folder=(repo_path('outputs') if song['cohort']=='random' else repo_path('mvp_325', 'songs'))/tid
    report=read(folder/'report.json'); artist=report.get('artist') or ''; title=report.get('title') or song.get('title') or ''
    rows.append({'track_id':tid,'cohort':song['cohort'],'title':title,'artist':artist,'unlabeled_sections':count,
                 'genius_search_url':'https://genius.com/search?q='+quote(' '.join((artist,title)).strip(),safe='')})
rows.sort(key=lambda x:(-x['unlabeled_sections'],x['track_id']))
with (HERE/'genius_manual_save.csv').open('w',encoding='utf-8',newline='') as f:
    fields=['track_id','cohort','title','artist','unlabeled_sections','genius_search_url']; w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
print(json.dumps({'songs':len(rows),'unlabeled_sections':sum(r['unlabeled_sections'] for r in rows)}))
