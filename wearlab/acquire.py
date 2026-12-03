"""Fetch the raw CSV parts of the ZIP and check each file's CRC."""
import concurrent.futures, hashlib, json, os, struct, threading, time, zlib
from pathlib import Path
import requests
from .config import ROOT, ensure_dirs

URL = 'https://zenodo.org/api/records/20817531/files/ME-AD.zip/content'
CHUNK = 8 * 1024 * 1024

def atomic_json(path, value):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8'); tmp.replace(path)

def catalog():
    entries = json.loads((ROOT/'metadata/archive_index.json').read_text(encoding='utf-8'))
    groups = {}
    for e in entries:
        if '/CSV/' not in e['name'] or not e['name'].endswith('.csv'): continue
        op = e['name'].split('/')[2].split('_')[0]
        groups.setdefault(op, []).append(e)
    for op, rows in groups.items():
        rows.sort(key=lambda r:r['name']) # matches publisher Import_data.py
        for rank, row in enumerate(rows): row.update(operation=op, rank=rank, count=len(rows))
    return groups

def plans():
    groups = catalog(); out=[]
    for op, rows in groups.items():
        lo=min(r['offset'] for r in rows)
        # Allow for ZIP headers around the compressed file.
        hi=max(r['offset']+r['compressed']+30+len(r['name'].encode())+128 for r in rows)
        for i,start in enumerate(range(lo,hi,CHUNK)):
            out.append(dict(operation=op, part=i, start=start, end=min(start+CHUNK,hi)-1,
                            file=f'{op}.{i:03d}.bin'))
    # Download the smaller motion sets first so they can be studied sooner.
    out.sort(key=lambda p:(0 if p['operation'].startswith(('2','3')) else 1,p['operation'],p['part']))
    return out

# I resume each byte range on disk and check the CSV member when I read it.
# The network can take a break without sending me back to byte zero.
def download(workers=8):
    ensure_dirs(); folder=ROOT/'downloads/raw_ranges'; folder.mkdir(exist_ok=True)
    plan=plans(); atomic_json(ROOT/'metadata/range_plan.json',plan)
    lock=threading.Lock(); errors=[]; completed=0; started=time.monotonic()
    total=sum(p['end']-p['start']+1 for p in plan)
    def size():
        return sum(min((folder/p['file']).stat().st_size,p['end']-p['start']+1) if (folder/p['file']).exists()
                   else (folder/(p['file']+'.part')).stat().st_size if (folder/(p['file']+'.part')).exists() else 0 for p in plan)
    def report(state):
        done=size()
        atomic_json(ROOT/'downloads/raw_status.json',dict(state=state,downloaded=done,total=total,
            completed_parts=completed,parts=len(plan),elapsed_seconds=time.monotonic()-started,errors=errors[-4:],updated=time.time()))
    def one(p):
        nonlocal completed
        target=folder/p['file']; partial=target.with_suffix('.bin.part'); expected=p['end']-p['start']+1
        if target.exists() and target.stat().st_size==expected:
            with lock: completed+=1
            return
        for attempt in range(8):
            offset=partial.stat().st_size if partial.exists() else 0
            if offset==expected: partial.replace(target); break
            try:
                start=p['start']+offset
                with requests.get(URL,headers={'Range':f'bytes={start}-{p["end"]}'},stream=True,timeout=(30,90)) as r:
                    r.raise_for_status()
                    if r.status_code!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {start}-{p["end"]}/'):
                        raise ValueError('Invalid range response')
                    with partial.open('ab' if offset else 'wb') as f:
                        for block in r.iter_content(512*1024): f.write(block)
                if partial.stat().st_size!=expected: raise ValueError('Truncated range')
                partial.replace(target); break
            except Exception as exc:
                if attempt==7: raise RuntimeError(f'{p["file"]}: {exc}') from exc
                time.sleep(min(5*(attempt+1),45))
        with lock:
            completed+=1; report('downloading')
            print(f'{completed}/{len(plan)} parts | {size()/total:.1%}',flush=True)
    report('downloading')
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures=[pool.submit(one,p) for p in plan]
        for f in concurrent.futures.as_completed(futures):
            try: f.result()
            except Exception as exc:
                with lock: errors.append(str(exc)); report('downloading')
    report('downloaded' if not errors else 'incomplete')
    if errors: raise RuntimeError('; '.join(errors))

class RawArchive:
    def __init__(self):
        self.groups=catalog(); self.parts={}
        for p in json.loads((ROOT/'metadata/range_plan.json').read_text()):
            self.parts.setdefault(p['operation'],[]).append(p)
        for v in self.parts.values(): v.sort(key=lambda p:p['start'])
        self._cache={}

    def available(self,op):
        return all((ROOT/'downloads/raw_ranges'/p['file']).exists() for p in self.parts[op])

    def read_at(self,op,start,n):
        end=start+n; blocks=[]
        for p in self.parts[op]:
            left=max(start,p['start']); right=min(end,p['end']+1)
            if left>=right: continue
            path=ROOT/'downloads/raw_ranges'/p['file']
            # Two chunks in memory avoid reopening them for every CSV.
            key=p['file']
            if key not in self._cache:
                if len(self._cache)>=2: self._cache.pop(next(iter(self._cache)))
                self._cache[key]=path.read_bytes()
            blocks.append(self._cache[key][left-p['start']:right-p['start']])
        data=b''.join(blocks)
        if len(data)!=n: raise IOError(f'Missing range for {op} at {start}')
        return data

    def read(self,e):
        h=struct.unpack('<4s5H3I2H',self.read_at(e['operation'],e['offset'],30))
        if h[0]!=b'PK\x03\x04' or h[3]!=8: raise ValueError('Unexpected ZIP member')
        start=e['offset']+30+h[-2]+h[-1]
        raw=zlib.decompress(self.read_at(e['operation'],start,e['compressed']),-15)
        if h[2]&8:
            d=self.read_at(e['operation'],start+e['compressed'],16)
            crc=struct.unpack('<I',d[4:8] if d[:4]==b'PK\x07\x08' else d[:4])[0]
        else: crc=h[6]
        if len(raw)!=e['size'] or zlib.crc32(raw)!=crc: raise ValueError(f'CRC mismatch: {e["name"]}')
        return raw

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(); p.add_argument('--workers',type=int,default=8)
    download(p.parse_args().workers)
