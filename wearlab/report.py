"""Make the report and figures from a finished run."""
from pathlib import Path
import time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from .config import ROOT,METHODS

# I plot fault detection next to healthy false alarms so both matter in the comparison.
# A detector that rings all day is excellent at ringing all day.
def write_report(result):
    folder=ROOT/'results';tasks=result['tasks'];plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    colors=['#8793a5','#8b65be','#157d83','#c48132']
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    x=np.arange(len(tasks));width=.19
    for mi,m in enumerate(METHODS):
        for ax,metric,title in zip(axes,['detection_rate','false_alarm_rate'],['Detection on final faulty cycles','False alarms on healthy test cycles']):
            ax.bar(x+(mi-1.5)*width,[tasks[t]['methods'][m][metric]*100 for t in tasks],width,color=colors[mi],label=METHODS[m])
            ax.set_title(title+' · source calibration');ax.set_xticks(x,[f'Task {t}' for t in tasks]);ax.set_ylim(0,105);ax.set_ylabel('Percent of cycle groups');ax.grid(axis='y',alpha=.15)
    axes[1].axhline(result['alpha']*100,color='#222',ls='--',lw=1,label='Source calibration budget')
    handles,labels=axes[1].get_legend_handles_labels();fig.legend(handles,labels,loc='outside lower center',ncol=3,frameon=False,fontsize=8)
    fig.savefig(folder/'benchmark.png',dpi=180);fig.savefig(folder/'benchmark.svg');plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(12,4.8),layout='constrained')
    labels=[f'Task {t}' for t in tasks]
    for ax,key,title in zip(axes,['detection_rate','false_alarm_rate'],['Late-fault detection','Healthy false alarms']):
        source=[tasks[t]['methods']['residual'][key]*100 for t in tasks]
        target=[tasks[t]['methods']['residual']['target_calibrated'][key]*100 for t in tasks]
        ax.bar(x-.18,source,.36,label='Source motion',color='#8c9aa8')
        ax.bar(x+.18,target,.36,label='Early target motion',color='#137f82')
        ax.set_xticks(x,labels);ax.set_ylim(0,105);ax.set_title(title+' · mechanics-informed residual')
        ax.set_ylabel('Percent of cycle groups');ax.grid(axis='y',alpha=.15)
    axes[1].axhline(result['alpha']*100,color='#c58b3f',ls='--',lw=1,label='Alarm budget')
    handles,labels=axes[1].get_legend_handles_labels()
    fig.legend(handles,labels,loc='outside lower center',ncol=3,frameon=False)
    fig.savefig(folder/'calibration_comparison.png',dpi=180)
    fig.savefig(folder/'calibration_comparison.svg');plt.close(fig)
    text=['# Robot Wear Lab: what the recordings showed','',f"Run saved {time.strftime('%Y-%m-%d %H:%M:%S',time.localtime(result['created']))}.",'',
          'Source: ME-AD v1, Mitsubishi Electric Research Laboratories and collaborators. https://doi.org/10.5281/zenodo.20817531. Dataset license: CC-BY-SA-4.0.','',
          'I used my own motion grouping and alarm calibration to analyze the recordings.','',
          '## The question','Can a torque residual catch wear without mistaking a new robot motion for a fault?','',
          '## How the test works','']
    text += ['- I fit on source-motion cycle ranks 0–19.',
             '- I set a threshold using known-healthy ranks 20–39 from the source motion or early target motion.',
             '- I test on target ranks 40–69 (healthy) and the final 50 (clearly faulty). I leave the middle unlabeled.',
             '- For tasks with several operations, I take the median score at each matching local rank.',
             '- An alarm in the unlabeled middle tells me which signal to inspect.']
    text += ['',f"Target calibration alarm budget: {result['alpha']:.0%}. Random seed: {result['seed']}.",'',
             '| Task | Method | Calibration | AUROC | Detection | Healthy false alarms | Inference ms/cycle |','|---|---|---|---:|---:|---:|---:|']
    for t,task in tasks.items():
        for m,v in task['methods'].items():
            timing='<0.001' if v['inference_ms_per_cycle']<.001 else f"{v['inference_ms_per_cycle']:.3f}"
            for label,values in [('Source motion',v),('Early target motion',v['target_calibrated'])]:
                text.append(f"| {t} | {v['name']} | {label} | {v['auroc']:.3f} | {values['detected']}/{values['faulty_n']} | {values['false_alarms']}/{values['healthy_n']} | {timing} |")
    text += ['','## What happened','']
    for t,task in tasks.items():
        r=task['methods']['residual'];a=r['target_calibrated']
        text.append(f"- Task {t}: residual AUROC {r['auroc']:.3f}. With a source threshold: {r['detected']}/{r['faulty_n']} late-fault groups detected and {r['false_alarms']}/{r['healthy_n']} healthy alarms. With an early target threshold: {a['detected']}/{a['faulty_n']} detected and {a['false_alarms']}/{a['healthy_n']} healthy alarms.")
    text += ['','## What that means','Only the threshold changes in the early target comparison. It uses target ranks 20–39, which the dataset authors label healthy, then tests ranks 40–69 and the final 50. The fitted model stays the same. Outside this dataset, those early target cycles would first have to be verified as healthy.','',
             'Detection and false alarms have to be read together. A new motion can create a large residual even when nothing is broken. The no-friction version is a useful comparison, but it cannot tell us that the difference is caused by friction alone.','',
             'A sustained crossing means five consecutive per-operation scores exceeded the threshold. There is no exact fault-onset label in the middle of a recording, so I cannot turn that crossing into a proven warning time.','',
             '## What this cannot establish','']+[f'- {s}' for s in result['limitations']]
    text += ['','## Rerun it','Use `python run_study.py all --alpha 0.05`. The CSV, JSON, plots, and motion audit are saved in this results folder.']
    (folder/'REPORT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')

