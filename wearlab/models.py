"""The four detectors used in the comparison."""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# I use simple motion terms to explain normal torque before looking at the residual.
# An unusual move shouldn't automatically earn the robot a repair ticket.
def mechanics_features(x,friction=True):
    q=x[...,:6];v=x[...,6:12];a=x[...,12:18]
    parts=[np.sin(q),np.cos(q),a]
    # These terms help with changing poses. They are not a full dynamics model.
    parts += [a*np.cos(q),a*np.sin(q),v*np.abs(v)]
    if friction: parts += [v,np.tanh(v/.05)]
    return np.concatenate(parts,axis=-1)

class Models:
    def fit(self,samples,summary,seed=17):
        self.med=np.median(summary[:,24:30],axis=0)
        self.spread=np.maximum(1.4826*np.median(np.abs(summary[:,24:30]-self.med),axis=0),.05)
        self.iforest=make_pipeline(StandardScaler(),IsolationForest(n_estimators=160,max_samples='auto',random_state=seed,n_jobs=1))
        self.iforest.fit(summary)
        self.regressors={};self.scales={}
        flat=samples.reshape(-1,24)
        for key,friction in [('residual',True),('no_friction',False)]:
            reg=make_pipeline(StandardScaler(),Ridge(alpha=10.0))
            reg.fit(mechanics_features(flat,friction),flat[:,18:24])
            diff=flat[:,18:24]-reg.predict(mechanics_features(flat,friction))
            self.regressors[key]=reg
            self.scales[key]=np.maximum(np.sqrt(np.mean(diff**2,axis=0)),.05)
        # This just flags unfamiliar motion; it does not change test labels.
        features=mechanics_features(flat)
        self.feature_mean=features.mean(0);self.feature_std=np.maximum(features.std(0),.05)
        return self

    def score(self,samples,summary):
        n=len(samples);flat=samples.reshape(-1,24);scores={};details={}
        scores['torque']=np.max(np.abs((summary[:,24:30]-self.med)/self.spread),axis=1)
        scores['isolation']=-self.iforest.score_samples(summary)
        for key,friction in [('residual',True),('no_friction',False)]:
            diff=(flat[:,18:24]-self.regressors[key].predict(mechanics_features(flat,friction))).reshape(n,-1,6)
            rms=np.sqrt(np.mean(diff**2,axis=1))/self.scales[key]
            scores[key]=rms.max(axis=1);details[key]=rms
        features=mechanics_features(flat)
        coverage=np.abs((features-self.feature_mean)/self.feature_std).reshape(n,-1,features.shape[-1])
        details['motion_shift']=np.mean(coverage>4,axis=(1,2))
        return scores,details

def calibrated_threshold(scores,alpha=.05):
    """Finite-sample order statistic, calibrated on whole source-motion cycle groups.

    Time dependence and shifted test motions prevent a distribution-free guarantee.
    """
    a=np.sort(np.asarray(scores,dtype=float))
    if len(a)<20 or not np.isfinite(a).all(): raise ValueError('At least 20 finite calibration groups required')
    k=int(np.ceil((len(a)+1)*(1-alpha)))
    if k>len(a): raise ValueError('Calibration sample too small for this alarm budget')
    return float(a[k-1])

def ewma(values,weight=.2):
    a=np.asarray(values,dtype=float)
    out=np.empty(len(a)); level=float(a[0]) if len(a) else 0
    for i,x in enumerate(a): level=weight*x+(1-weight)*level;out[i]=level
    return out

def first_sustained(ranks,values,threshold,run=5,min_rank=70):
    count=0;start=None;previous=None
    for rank,value in zip(ranks,values):
        if rank<min_rank: count=0;previous=rank;continue
        if previous is not None and rank!=previous+1: count=0
        if value>threshold:
            if count==0:start=int(rank)
            count+=1
            if count>=run:return dict(start_rank=start,confirmed_rank=int(rank))
        else:count=0
        previous=rank
    return None
