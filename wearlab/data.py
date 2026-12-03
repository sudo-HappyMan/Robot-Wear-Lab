"""Clean raw cycles and cache the ones we can use."""
import io, json, time
import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi
from scipy.ndimage import maximum_filter1d
from .acquire import RawArchive, atomic_json
from .config import ROOT, DT, ensure_dirs

VERSION = 1
SAMPLES = 128
SIGNS = np.array([-1.,-1.,1.,1.,-1.,-1.])
SUMMARY_NAMES = [f'{kind}_j{j}' for kind in ('position_mean','position_std','velocity_rms','acceleration_rms','torque_rms','torque_p95') for j in range(1,7)]

# I keep the original timestamps through cleaning so a rejected stretch stays visible.
# The robot can skip a beat. The time axis can't pretend it didn't.
def clean_cycle(raw):
    a=np.loadtxt(io.BytesIO(raw),delimiter=',',ndmin=2)
    if a.shape[1]<24: raise ValueError(f'Expected at least 24 columns, got {a.shape[1]}')
    a=a[:,:24].astype(np.float64); n=len(a)
    finite=np.isfinite(a).all(axis=1)
    corrupted=(np.abs(a[:,12:18])>200).any(axis=1)|~finite
    bad=maximum_filter1d(corrupted.astype(np.uint8),size=101,mode='constant')>0
    valid=~bad; valid[:25]=False; valid[-25:]=False
    if valid.sum()<64: raise ValueError(f'Too few valid samples ({valid.sum()}/{n})')
    # Keep the original times. Rejected stretches are still gaps.
    a[~finite]=0
    a[:,18:24]*=SIGNS # publisher's raw torque direction convention
    sos=butter(3,20,fs=1/DT,output='sos')
    zi=sosfilt_zi(sos)[:,:,None]*a[0][None,None,:]
    filtered,_=sosfilt(sos,a,axis=0,zi=zi)
    # The filter only looks backward in time.
    good=filtered[valid]; time_points=np.flatnonzero(valid)*DT
    summary=np.r_[good[:,:6].mean(0),good[:,:6].std(0),
                  np.sqrt(np.mean(good[:,6:12]**2,0)),np.sqrt(np.mean(good[:,12:18]**2,0)),
                  np.sqrt(np.mean(good[:,18:24]**2,0)),np.quantile(np.abs(good[:,18:24]),.95,axis=0)]
    idx=np.linspace(0,len(good)-1,SAMPLES).astype(int)
    return good[idx].astype(np.float32),time_points[idx].astype(np.float32),summary.astype(np.float32),dict(
        original_samples=n,retained_samples=int(valid.sum()),corrupt_fraction=float(bad.mean()),duration_s=n*DT)

def prepare(progress=lambda message,percent:None):
    ensure_dirs(); archive=RawArchive(); manifests=[]
    ops=sorted(archive.groups)
    for oi,op in enumerate(ops):
        target=ROOT/'cache'/f'{op}.npz'; meta_path=ROOT/'cache'/f'{op}.json'
        if target.exists() and meta_path.exists():
            meta=json.loads(meta_path.read_text());
            if meta.get('version')==VERSION:
                manifests.append(meta); continue
        if not archive.available(op):
            progress(f'Waiting for raw ranges for operation {op}',oi/len(ops)); continue
        samples=[]; times=[]; summaries=[]; ids=[]; records=[]; rejected=[]
        for i,e in enumerate(archive.groups[op]):
            try:
                raw=archive.read(e) # decompression + CRC for every source member
                x,t,summary,quality=clean_cycle(raw)
                samples.append(x);times.append(t);summaries.append(summary);ids.append(i)
                records.append(dict(rank=i,source=e['name'],**quality))
            except (ValueError,IOError) as exc:
                # A broken download is different from a noisy recording. Stop on CRC errors.
                if 'CRC mismatch' in str(exc) or 'Missing range' in str(exc): raise
                rejected.append(dict(rank=i,source=e['name'],reason=str(exc)))
            if i%100==0: progress(f'Validating and preparing {op}: {i+1}/{len(archive.groups[op])}',(oi+i/len(archive.groups[op]))/len(ops))
        if not samples: raise ValueError(f'No usable cycles for {op}')
        tmp=target.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,samples=np.stack(samples),times=np.stack(times),summary=np.stack(summaries),ranks=np.array(ids))
        tmp.replace(target)
        meta=dict(version=VERSION,operation=op,total=len(archive.groups[op]),accepted=len(ids),
                  rejected=rejected,records=records,columns=SUMMARY_NAMES,source_crc_verified=True,
                  preprocessing='Raw first 24 columns; publisher torque signs; causal 20 Hz low-pass; acceleration corruption mask ±50 samples; trim 25 samples at each end; 128 samples/cycle',
                  created=time.time())
        atomic_json(meta_path,meta);manifests.append(meta)
    if not manifests:
        raise FileNotFoundError('No prepared cycles or raw recordings found. Download the data first.')
    manifest=dict(version=VERSION,operations=[{k:m[k] for k in ('operation','total','accepted','source_crc_verified')} for m in manifests],
                  source='https://doi.org/10.5281/zenodo.20817531',license='CC-BY-SA-4.0',created=time.time())
    atomic_json(ROOT/'cache/manifest.json',manifest)
    progress(f'Prepared {len(manifests)}/{len(ops)} operations',1)
    return manifest

def load_operation(op):
    with np.load(ROOT/'cache'/f'{op}.npz',allow_pickle=False) as z: return {k:z[k] for k in z.files}

def split_ranks(count):
    if count<121: raise ValueError('Insufficient cycles for independent chronological splits')
    return dict(train=set(range(20)),calibration=set(range(20,40)),healthy=set(range(40,70)),faulty=set(range(count-50,count)))

