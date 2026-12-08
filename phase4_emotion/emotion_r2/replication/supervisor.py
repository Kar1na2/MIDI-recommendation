"""Detached Task K state machine. No statistics until a committed full freeze."""
from phase1_recommendation.paths import repo_path
import argparse
from collections import Counter
import os
import subprocess
import sys
import time
from .audit import ROOT,R2,DEST,read,save,now,integrity
from .controls import pre_scoring,commit

def rel(path):
    """Repo-relative POSIX path for git (the folder moved on 2026-12-08)."""
    return path.relative_to(ROOT).as_posix()

def maybe(p):return read(p) if p.is_file() else {}

def update(phase,**extra):
    state={'utc':now(),'phase':phase,'no_interim_statistics':True,**extra}
    save(DEST/'progress.json',state)
    print(str(state),flush=True)

def append_progress(phase):
    backend=maybe(repo_path('library', 'progress.json'));states=backend.get('songs',{})
    counts=dict(Counter(v.get('status','unknown') for v in states.values()))
    failures=dict(Counter(v.get('failure_category') for v in states.values() if v.get('status')=='failed'))
    stages={}
    for role in ('T1','T3','L1','M1','M2','M3','voice_gate','V1','V3'):
        stages[role]=len(list((DEST/'scores'/role).glob('*.json')))
    ratio=backend.get('measured_seconds_per_audio_second')
    remaining=sum(float(s.get('duration_s',0)) for s in states.values() if s.get('status') not in ('done','failed','skipped'))
    eta=remaining*ratio/3600 if ratio is not None else 'not yet measured'
    from shutil import disk_usage
    with (R2/'REPLICATION_PROGRESS.md').open('a',encoding='utf8') as f:
        f.write(f'\n- {now()} — {phase}; backend {counts}; failures {failures}; emotion checkpoints {stages}; backend ETA hours {eta}; free disk bytes {disk_usage(ROOT).free}. No interim H1/chorus–verse statistics.\n')

def alive(pid_path):
    try:
        pid=int(pid_path.read_text())
        state=__import__('pathlib').Path('/proc')/str(pid)/'stat'
        if not state.is_file() or state.read_text().split()[2]=='Z':return False
        cmd=state.with_name('cmdline').read_bytes()
        return b'pipeline.batch' in cmd or b'pipeline.library' in cmd
    except (ValueError,OSError):return False

def library_pass():
    state=maybe(repo_path('library', 'progress.json'))
    if state.get('status')=='complete':return
    if str(state.get('status','')).startswith('stopped'):
        raise RuntimeError('Existing library stopped: '+str(state.get('stop_reason'))+'; explicit resume required')
    if not alive(repo_path('library', 'batch.pid')):
        # Existing Task B launcher and progress are retained, never reconstructed.
        subprocess.run([sys.executable,'-B','-m', 'phase3_pipeline.pipeline.batch','resume','--set','library'],cwd=ROOT,check=True)
    update('backend_pass1',checkpoint=repo_path('library','progress.json').relative_to(ROOT).as_posix())
    last=-10800;restarts=0
    while True:
        state=maybe(repo_path('library', 'progress.json'))
        if state.get('status')=='complete':break
        if time.monotonic()-last>=10800:append_progress('Pass 1');last=time.monotonic()
        if str(state.get('status','')).startswith('stopped'):
            raise RuntimeError('Library stop condition: '+str(state.get('stop_reason')))
        if (repo_path('library', 'stop.requested')).exists():raise RuntimeError('Stop requested; not overridden')
        if not alive(repo_path('library', 'batch.pid')):
            if restarts>=3:raise RuntimeError('Library worker exited after three crash restarts; inspect library/daemon.log')
            restarts+=1
            append_progress('Unexpected backend exit; checkpoint resume '+str(restarts)+'/3')
            # Never override intentional stop/failure conditions. The file is
            # only a stale process reference, not completed output or a cache.
            (repo_path('library', 'batch.pid')).unlink(missing_ok=True)
            time.sleep(30)
            subprocess.run([sys.executable,'-B','-m', 'phase3_pipeline.pipeline.batch','resume','--set','library'],cwd=ROOT,check=True)
        time.sleep(30)

def worker(module,*args):
    dest=DEST/'logs';dest.mkdir(parents=True,exist_ok=True)
    name='_'.join(args) or module.rsplit('.',1)[-1]
    started=time.monotonic();started_utc=now()
    update('worker',module=module,arguments=list(args),started_utc=started_utc)
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'2','MKL_NUM_THREADS':'2'}
    for attempt in range(2):
        with (dest/(name+'.log')).open('ab',buffering=0) as f:
            process=subprocess.Popen([sys.executable,'-B','-m',module,*args],cwd=ROOT,env=env,stdout=f,stderr=subprocess.STDOUT)
            save(DEST/'active_worker.json',{'pid':process.pid,'module':module,'arguments':list(args),'started_utc':now()})
            last=-10800
            while process.poll() is None:
                if time.monotonic()-last>=10800:append_progress(name);last=time.monotonic()
                time.sleep(30)
        if process.returncode==0:break
        if process.returncode<0 and attempt==0:
            append_progress('Native worker crash '+name+'; one checkpoint retry, signal '+str(-process.returncode))
            time.sleep(30);continue
        raise RuntimeError('Worker failed: '+module+' '+name+'; see '+str(dest/(name+'.log')))
    with (DEST/'stage_times.jsonl').open('a',encoding='utf8') as f:
        f.write(__import__('json').dumps({'module':module,'arguments':list(args),'started_utc':started_utc,'finished_utc':now(),'wall_seconds':time.monotonic()-started})+'\n')

def run():
    pre_scoring()
    library_pass()
    worker('phase4_emotion.emotion_r2.replication.inputs')
    commit([rel(DEST/'replication_sample.json')],'Record registered pre-scoring replication draw')
    for role in ('separate','T1','T3','L1','M1','M2','M3','gate','V1','V3'):
        worker('phase4_emotion.emotion_r2.replication.worker',role)
    worker('phase4_emotion.emotion_r2.replication.display','T1')
    worker('phase4_emotion.emotion_r2.replication.display','T3')
    worker('phase4_emotion.emotion_r2.replication.display','combine')
    worker('phase4_emotion.emotion_r2.replication.display','L1')
    worker('phase4_emotion.emotion_r2.replication.finish','freeze')
    commit([rel(DEST/'frozen_manifest.json')],'Freeze scored replication library before registered statistics')
    worker('phase4_emotion.emotion_r2.replication.finish','analyze')
    integrity('end')
    worker('phase4_emotion.emotion_r2.replication.finish','report')
    append_progress('Complete; reports and final four-snapshot verification finished')
    commit([rel(R2/'REPLICATION_REPORT.md'),rel(R2/'REPLICATION_PROGRESS.md'),
            rel(DEST/'integrity_end.json')],'Report registered library replication and protected integrity')
    update('complete')
    (DEST/'keep_awake.stop').touch()

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['start','run','status']);a=p.parse_args()
    if a.action=='status':print(maybe(DEST/'progress.json'));return
    if a.action=='start':
        pid=DEST/'supervisor.pid'
        if pid.exists():
            try:
                previous=int(pid.read_text());os.kill(previous,0)
                proc=__import__('pathlib').Path('/proc')/str(previous)
                active=proc.exists() and (proc/'stat').read_text().split()[2]!='Z' and b'emotion_r2.replication.supervisor' in (proc/'cmdline').read_bytes()
            except (ProcessLookupError,ValueError):pass
            else:
                if active:raise RuntimeError('Task K supervisor already running')
        with (DEST/'supervisor.log').open('ab',buffering=0) as log:
            proc=subprocess.Popen([sys.executable,'-B','-m', 'phase4_emotion.emotion_r2.replication.supervisor','run'],cwd=ROOT,
                stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        pid.write_text(str(proc.pid));print('Started Task K supervisor PID '+str(proc.pid));return
    try:run()
    except Exception as error:
        update('stopped_error',error=type(error).__name__+': '+str(error))
        append_progress('STOPPED: '+str(error))
        raise
    finally:
        (DEST/'supervisor.pid').unlink(missing_ok=True)
        (DEST/'keep_awake.stop').touch()

if __name__=='__main__':main()
