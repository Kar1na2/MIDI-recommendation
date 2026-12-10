import json, sys, bisect
import numpy as np, pretty_midi
ROOT="/mnt/d/code files/personal/MIDI-recommendation"
sys.path.insert(0, ROOT)
from phase3_pipeline.pipeline.beats import select_grid
S=json.load(open(f"{ROOT}/phase5_voice/l1/gate1_sample.json"))["sample"]
def bpos(bt, t):
    bt=np.asarray(bt)
    if t<=bt[0]: i=0
    elif t>=bt[-1]: i=len(bt)-2
    else: i=int(np.searchsorted(bt,t,side='right')-1)
    return i+(t-bt[i])/(bt[i+1]-bt[i])
cache={}
rows=[]
for w in S:
    key=w["track_id"]
    if key not in cache:
        j=json.load(open(f"{ROOT}/{w['beats']}"))
        d=j["data"]
        g=select_grid(d,'auto',d.get('beats_per_bar',4))
        bt=g["beat_times"]
        pm=pretty_midi.PrettyMIDI(f"{ROOT}/{w['midi']}")
        names=[i.name for i in pm.instruments]
        voice=[n.start for i in pm.instruments if i.name=='voice' for n in i.notes]
        vb=np.array(sorted(bpos(bt,t) for t in voice))
        cache[key]=(bt,vb,names,g.get("chosen_grid"))
    bt,vb,names,cg=cache[key]
    p=bpos(bt,w["onset_s"]); da=abs(p-w["beat_pos"])
    db=float(np.min(np.abs(vb-p))) if len(vb) else None
    ps=bpos(bt,w["onset_s"]+0.37); dsh=float(np.min(np.abs(vb-ps))) if len(vb) else None
    a=da<=0.01; b=db is not None and db<=0.25
    rows.append(dict(kind=w["kind"],track_id=key,word_index=w["word_index"],onset_s=w["onset_s"],stored_beat_pos=w["beat_pos"],
      recomputed_beat_pos=p,diff_a=da,pass_a=a,nearest_voice_dist_beats=db,pass_b=b,passed=a and b,
      shifted_dist=dsh,shifted_pass_b=dsh is not None and dsh<=0.25,midi_instruments=names,n_voice_notes=len(vb),chosen_grid=cg,
      reason=None if a and b else "; ".join(x for x in [None if a else f"beat_pos mismatch {da:.4f}", None if b else (f"no voice note within 0.25 (nearest {db:.3f})" if db is not None else "no voice notes")] if x)))
json.dump(rows,default=lambda o: o.item() if hasattr(o,"item") else str(o),fp=open("/tmp/claude-1000/gate1v/gate1_verify.json","w"),indent=1)
for k in ("kept","dropped"):
    r=[x for x in rows if x["kind"]==k]
    print(k, sum(x["passed"] for x in r),"/",len(r), "a:",sum(x["pass_a"] for x in r),"b:",sum(x["pass_b"] for x in r))
print("kept shifted b:", sum(x["shifted_pass_b"] for x in rows if x["kind"]=="kept"))
print("max diff_a", max(x["diff_a"] for x in rows))
print({k:v[2] for k,v in cache.items()})
for x in rows:
    if not x["passed"]: print(x["kind"],x["track_id"],x["word_index"],x["reason"])
