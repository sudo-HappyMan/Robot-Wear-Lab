"""Local dashboard for the recordings and results."""
import json,subprocess,sys,threading,time,os
from pathlib import Path
from flask import Flask,jsonify,request,send_from_directory,send_file,abort
from wearlab.config import ROOT,PROJECT,TASKS,ensure_dirs
from wearlab.data import load_operation

app=Flask(__name__,static_folder=str(PROJECT/'static'));ensure_dirs()
app.json.sort_keys=False
lock=threading.Lock();processes={}

def read_json(path,default=None):
    try:return json.loads(Path(path).read_text(encoding='utf-8'))
    except (FileNotFoundError,json.JSONDecodeError):return default

@app.get('/')
def index():return send_from_directory(app.static_folder,'index.html')

@app.get('/api/status')
# I read progress from disk because the download and study run in separate workers.
# A spinning button is a poor witness for a multi-gigabyte download.
def status():
    download=read_json(ROOT/'downloads/raw_status.json',dict(state='not_started',downloaded=0,total=0))
    job=read_json(ROOT/'results/job.json',dict(state='idle'))
    manifest=read_json(ROOT/'cache/manifest.json',dict(operations=[]))
    return jsonify(download=download,job=job,manifest=manifest,data_root=str(ROOT),tasks=TASKS,
                   results_available=(ROOT/'results/latest.json').exists())

@app.get('/api/results')
def results():
    data=read_json(ROOT/'results/latest.json')
    return jsonify(data) if data else (jsonify(error='No results yet. Download and prepare the data, then run the study.'),404)

@app.get('/api/audit')
def audit():
    data=read_json(ROOT/'results/operation_audit.json')
    return jsonify(data) if data else (jsonify(error='Run python audit_operations.py after the study.'),404)

@app.post('/api/run')
def run():
    # Only let this local page start a job.
    if not request.is_json:return jsonify(error='JSON request required'),415
    origin=request.headers.get('Origin')
    if origin and origin.rstrip('/')!=request.host_url.rstrip('/'):return jsonify(error='Origin not allowed'),403
    payload=request.get_json(silent=True) or {};action=payload.get('action','all')
    if action not in ('all','prepare','benchmark','download'):return jsonify(error='Unknown action'),400
    try:alpha=float(payload.get('alpha',.05))
    except (ValueError,TypeError):return jsonify(error='Invalid alarm budget'),400
    if alpha not in (.05,.1,.2):return jsonify(error='Choose 5%, 10% or 20%'),400
    with lock:
        job=read_json(ROOT/'results/job.json',{})
        if action!='download' and job.get('state')=='running' and time.time()-job.get('updated',0)<300:
            return jsonify(error='An analysis is already running'),409
        if action=='download':
            ds=read_json(ROOT/'downloads/raw_status.json',{})
            if ds.get('state')=='downloading' and time.time()-ds.get('updated',0)<300:
                return jsonify(error='Dataset download is already running'),409
        existing=processes.get(action)
        if existing and existing.poll() is None:return jsonify(error='Already running'),409
        if getattr(sys,'frozen',False):
            command=[sys.executable,'--worker-download'] if action=='download' else [sys.executable,'--worker-study',action,'--alpha',str(alpha)]
        else:
            command=[sys.executable,'-u','-m','wearlab.acquire'] if action=='download' else [sys.executable,'-u','run_study.py',action,'--alpha',str(alpha)]
        logfile=ROOT/('downloads' if action=='download' else 'results')/(f'{action}.log')
        with logfile.open('a',encoding='utf-8') as log:
            proc=subprocess.Popen(command,cwd=PROJECT,stdout=log,stderr=subprocess.STDOUT,
                                  creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        processes[action]=proc
    return jsonify(started=True,pid=proc.pid)

@app.get('/api/cycle/<op>/<int:rank>')
def cycle(op,rank):
    if op not in {o for t in TASKS.values() for o in t['train']+t['test']}:abort(404)
    try:d=load_operation(op)
    except FileNotFoundError:return jsonify(error='Operation is not prepared yet'),404
    idx=next((i for i,r in enumerate(d['ranks']) if int(r)==rank),None)
    if idx is None:return jsonify(error='Cycle missing or excluded by quality checks'),404
    meta=read_json(ROOT/'cache'/f'{op}.json',{})
    record=next((r for r in meta.get('records',[]) if r['rank']==rank),{})
    return jsonify(operation=op,rank=rank,total=meta.get('total'),time=d['times'][idx].tolist(),
                   samples=d['samples'][idx].tolist(),quality=record)

EXPORTS={'json':'latest.json','csv':'scores.csv','trends':'trends.csv','report':'REPORT.md','png':'benchmark.png','svg':'benchmark.svg',
         'calibration-png':'calibration_comparison.png','calibration-svg':'calibration_comparison.svg',
         'audit-csv':'operation_audit.csv','audit-report':'OPERATION_AUDIT.md'}
@app.get('/api/export/<kind>')
def export(kind):
    if kind not in EXPORTS:abort(404)
    path=ROOT/'results'/EXPORTS[kind]
    if not path.exists():abort(404)
    return send_file(path,as_attachment=True,download_name='robot-wear-'+EXPORTS[kind])

if __name__=='__main__':app.run(host='127.0.0.1',port=int(os.environ.get('PORT','8771')),debug=False,threaded=True)
