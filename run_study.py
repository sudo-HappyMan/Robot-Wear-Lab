"""Command-line entry point. Run `python run_study.py all` for the full study."""
import argparse,sys,time,traceback
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
from wearlab.config import ROOT,ensure_dirs
from wearlab.acquire import atomic_json

# I save progress as the prepare and benchmark steps run so the dashboard can report it.
# The progress bar gets evidence before it gets optimism.
def run(action='all',alpha=.05):
    ensure_dirs()
    def progress(message,fraction):
        atomic_json(ROOT/'results/job.json',dict(state='running',action=action,message=message,progress=fraction,updated=time.time()))
        print(f'{fraction:.0%} {message}',flush=True)
    try:
        progress('Starting '+action,0)
        if action in ('prepare','all'):
            from wearlab.data import prepare
            prepare(progress)
        if action in ('benchmark','all'):
            from wearlab.study import run_study
            result=run_study(alpha=alpha,progress=progress)
            from wearlab.report import write_report
            write_report(result)
            if result['complete']:
                from wearlab.audit import run_audit
                progress('Checking sensitivity to individual operations',.98)
                run_audit()
        atomic_json(ROOT/'results/job.json',dict(state='complete',action=action,message='Complete',progress=1,updated=time.time()))
    except Exception as exc:
        atomic_json(ROOT/'results/job.json',dict(state='error',action=action,message=str(exc),progress=0,updated=time.time()))
        raise

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','benchmark','all'],nargs='?',default='all');p.add_argument('--alpha',type=float,default=.05)
    a=p.parse_args();run(a.action,a.alpha)
