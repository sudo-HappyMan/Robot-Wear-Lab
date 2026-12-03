"""Run the motion comparisons and save their scores."""
import csv, io, json, time, platform
from pathlib import Path
import numpy as np
from sklearn.metrics import roc_auc_score,average_precision_score,roc_curve
import sklearn
from .config import ROOT,TASKS,METHODS,ensure_dirs
from .acquire import atomic_json
from .data import load_operation,split_ranks
from .models import Models,calibrated_threshold,first_sustained,ewma

def wilson(k,n):
    if not n:return [None,None]
    z=1.95996398454;p=k/n;d=1+z*z/n
    center=(p+z*z/(2*n))/d;delta=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return [float(max(0,center-delta)),float(min(1,center+delta))]

def metrics(healthy,faulty,threshold):
    y=np.r_[np.zeros(len(healthy)),np.ones(len(faulty))];s=np.r_[healthy,faulty]
    fp=int(np.sum(healthy>threshold));tp=int(np.sum(faulty>threshold))
    fpr,tpr,_=roc_curve(y,s)
    return dict(auroc=float(roc_auc_score(y,s)),average_precision=float(average_precision_score(y,s)),
                false_alarms=fp,healthy_n=len(healthy),detected=tp,faulty_n=len(faulty),
                false_alarm_rate=fp/len(healthy),detection_rate=tp/len(faulty),
                false_alarm_interval=wilson(fp,len(healthy)),detection_interval=wilson(tp,len(faulty)),
                roc=dict(fpr=fpr.tolist(),tpr=tpr.tolist()))

# I align the scores by local cycle rank before taking the median across operations.
# The operations don't share a wall clock, however convenient that would be.
def group_scores(scored,operations,split,method):
    values=[];ranks=[]
    for op in operations:
        d=scored[op];n=d['total'];mask=split_ranks(n)[split]
        selected=[(r,s) for r,s in zip(d['ranks'],d['scores'][method]) if r in mask]
        if len(selected)!=len(mask):
            raise ValueError(f'{op}/{split}: a required cycle failed quality checks; review exclusions before changing the protocol')
        ranks.append([r for r,_ in selected]);values.append([s for _,s in selected])
    # The final 50 cycles line up from the end of each operation.
    return np.median(np.array(values),axis=0)

# I fit on source motion and keep the target calibration and evaluation ranks separate.
def run_study(alpha=.05,seed=17,progress=lambda message,percent:None):
    if alpha not in (.05,.1,.2):raise ValueError('Alarm budget must be 0.05, 0.10 or 0.20')
    ensure_dirs();start=time.monotonic();cache={};fitted={};task_results={};export=[]
    available={p.stem for p in (ROOT/'cache').glob('*.npz')}
    tasks={k:v for k,v in TASKS.items() if set(v['train']+v['test'])<=available}
    if not tasks:raise ValueError('No complete task available. Prepare raw data first.')
    def data(op):
        if op not in cache:cache[op]=load_operation(op)
        return cache[op]
    for task_id,task in tasks.items():
        progress(f'Task {task_id}: {task["name"]}',(int(task_id)-1)/7)
        source=tuple(task['train'])
        if source not in fitted:
            train_x=[];train_s=[]
            for op in source:
                d=data(op);mask=np.isin(d['ranks'],list(range(20)))
                if mask.sum()!=20:raise ValueError(f'{op}: incomplete training split')
                train_x.append(d['samples'][mask]);train_s.append(d['summary'][mask])
            fit_start=time.perf_counter();model=Models().fit(np.concatenate(train_x),np.concatenate(train_s),seed)
            fitted[source]=dict(model=model,scored={},fit_s=time.perf_counter()-fit_start)
        fitted_source=fitted[source];model=fitted_source['model'];scored=fitted_source['scored']
        for op in set(task['train']+task['test']):
            if op not in scored:
                d=data(op);t=time.perf_counter();parts={m:[] for m in METHODS};detail_parts={m:[] for m in ('residual','no_friction','motion_shift')}
                for lo in range(0,len(d['ranks']),256):
                    scores,details=model.score(d['samples'][lo:lo+256],d['summary'][lo:lo+256])
                    for m in parts:parts[m].extend(scores[m].tolist())
                    for m in detail_parts:detail_parts[m].extend(details[m].tolist())
                meta=json.loads((ROOT/'cache'/f'{op}.json').read_text())
                scored[op]=dict(total=meta['total'],ranks=d['ranks'].tolist(),scores=parts,details=detail_parts,
                                ms_per_cycle=1000*(time.perf_counter()-t)/len(d['ranks']))
        methods={}
        for method in METHODS:
            calibration=group_scores(scored,task['train'],'calibration',method)
            threshold=calibrated_threshold(calibration,alpha)
            target_calibration=group_scores(scored,task['test'],'calibration',method)
            target_threshold=calibrated_threshold(target_calibration,alpha)
            healthy=group_scores(scored,task['test'],'healthy',method)
            faulty=group_scores(scored,task['test'],'faulty',method)
            adapted=metrics(healthy,faulty,target_threshold)
            adapted.pop('roc');adapted.pop('auroc');adapted.pop('average_precision')
            methods[method]=dict(name=METHODS[method],threshold=threshold,calibration_n=len(calibration),
                                 calibration_false_alarms=int(np.sum(calibration>threshold)),
                                 target_calibrated=dict(threshold=target_threshold,calibration_n=len(target_calibration),
                                     calibration_false_alarms=int(np.sum(target_calibration>target_threshold)),**adapted),
                                 **metrics(healthy,faulty,threshold))
            for strategy,cal_values,limit in [('source',calibration,threshold),('target',target_calibration,target_threshold)]:
                for split,values in [('calibration',cal_values),('healthy',healthy),('faulty',faulty)]:
                    for i,s in enumerate(values):export.append(dict(task=task_id,method=method,calibration=strategy,
                        split=split,group_index=i,score=float(s),threshold=limit,alarm=bool(s>limit)))
        # The trend plot looks at one operation at a time, so its threshold differs
        # from the benchmark threshold for a median of several operations.
        trends={}
        for method in METHODS:
            pooled=[]
            for op in task['train']:
                d=scored[op];pooled.extend(s for r,s in zip(d['ranks'],d['scores'][method]) if 20<=r<40)
            trend_threshold=calibrated_threshold(pooled,alpha)
            target_pooled=[]
            for op in task['test']:
                d=scored[op];target_pooled.extend(s for r,s in zip(d['ranks'],d['scores'][method]) if 20<=r<40)
            target_trend_threshold=calibrated_threshold(target_pooled,alpha)
            op_trends={}
            for op in task['test']:
                d=scored[op];r=np.array(d['ranks']);s=np.array(d['scores'][method]);alarm=first_sustained(r,s,trend_threshold)
                keep=np.unique(np.r_[np.arange(min(70,len(r))),np.linspace(0,len(r)-1,320).astype(int),np.arange(max(0,len(r)-50),len(r))])
                op_trends[op]=dict(ranks=r[keep].tolist(),score=s[keep].tolist(),smooth=ewma(s)[keep].tolist(),
                    total=d['total'],late_faulty_start=d['total']-50,first_sustained=alarm,
                    target_first_sustained=first_sustained(r,s,target_trend_threshold),
                    shift=scored[op]['details']['motion_shift'][::max(1,len(r)//50)],
                    joint_rms=np.mean(np.asarray(d['details']['residual'])[-50:],axis=0).tolist())
            trends[method]=dict(threshold=trend_threshold,target_threshold=target_trend_threshold,operations=op_trends)
        # Time scoring here; file loading is separate.
        timing={};ex=data(task['test'][0]);x=ex['samples'][:20];summary=ex['summary'][:20]
        from .models import mechanics_features
        for m in METHODS:
            runs=[]
            for _ in range(3):
                t=time.perf_counter()
                if m=='torque':np.max(np.abs((summary[:,24:30]-model.med)/model.spread),axis=1)
                elif m=='isolation':model.iforest.score_samples(summary)
                else:
                    flat=x.reshape(-1,24)
                    diff=(flat[:,18:24]-model.regressors[m].predict(mechanics_features(flat,m=='residual'))).reshape(len(x),-1,6)
                    np.max(np.sqrt(np.mean(diff**2,axis=1))/model.scales[m],axis=1)
                runs.append(1000*(time.perf_counter()-t)/len(x))
            timing[m]=float(np.median(runs))
            methods[m]['inference_ms_per_cycle']=timing[m]
        task_results[task_id]=dict(**task,methods=methods,trends=trends,fit_seconds=fitted_source['fit_s'])
    result=dict(schema=2,created=time.time(),dataset='ME-AD v1 · real robot measurements',
        source='https://doi.org/10.5281/zenodo.20817531',license='CC-BY-SA-4.0',alpha=alpha,seed=seed,
        complete=len(tasks)==7,tasks=task_results,elapsed_seconds=time.monotonic()-start,
        protocol=dict(train='Source operations: ranks 0–19',calibration='Source operations: ranks 20–39',
            healthy='Target operations: ranks 40–69',faulty='Target operations: last 50 ranks',
            unit='Median score over operations at corresponding per-operation rank; 30 healthy and 50 faulty groups/task',
            aggregation='Median of per-operation cycle anomaly scores, not publisher concatenation; not a direct reproduction of their benchmark',
            threshold='Finite-sample empirical order statistic from healthy source calibration; no guarantee under temporal dependence or motion shift',
            target_calibration='Counterfactual threshold uses target-operation ranks 20–39, known healthy and before held-out ranks 40–69; the fitted model stays fixed',
            labels='Intermediate cycles are unlabeled. A first alarm is a descriptive crossing, not proven warning before physical failure.',
            confidence='Wilson intervals are descriptive binomial intervals; correlated cycles may make them optimistic.',
            timing='CPU anomaly scoring for a 128-sample cycle representation, including mechanics feature expansion and residual aggregation where applicable; excludes acquisition, filtering and summary extraction; no embedded-device claim'),
        environment=dict(python=platform.python_version(),numpy=np.__version__,sklearn=sklearn.__version__,platform=platform.platform()),
        limitations=['One robot, one progressive fault in joint 3; no evidence of generalization across machines or fault types.',
            'Per-operation file order follows the publisher preprocessing. A synchronized global timeline is not provided.',
            'Torque surrogate uses selected mechanics-inspired terms; robot inertial parameters and exact inverse dynamics are not identified.',
            'Only 20 calibration groups and 30 healthy test groups per task. Thresholds and false-alarm estimates have substantial uncertainty.',
            'Target-motion calibration assumes access to 20 reliably healthy early cycles in each target operation; this may be unavailable in practice.',
            'Results are an independent analysis, not the published Gaussian-process baseline.'])
    filename=f'study_alpha_{int(alpha*100):02d}'
    atomic_json(ROOT/'results'/f'{filename}.json',result);atomic_json(ROOT/'results/latest.json',result)
    for name in (f'{filename}.csv','scores.csv'):
        with (ROOT/'results'/name).open('w',newline='',encoding='utf-8') as f:
            writer=csv.DictWriter(f,fieldnames=list(export[0]));writer.writeheader();writer.writerows(export)
    # Save every score, even though the plot samples only some of them.
    with (ROOT/'results/trends.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(['source_operations','operation','rank','source_total','method','score','motion_shift_fraction'])
        for source,fit in fitted.items():
            for op,d in fit['scored'].items():
                for i,rank in enumerate(d['ranks']):
                    for m in METHODS:writer.writerow(['+'.join(source),op,rank,d['total'],m,d['scores'][m][i],d['details']['motion_shift'][i]])
    progress('Study complete; results saved in the selected data folder',1)
    return result
