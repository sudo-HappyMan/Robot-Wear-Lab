"""Resumable, checksum-verified download. Large files stay on the data drive."""
from pathlib import Path
import argparse, hashlib, json, os, time
import requests
from wearlab.config import ROOT

URL = 'https://zenodo.org/api/records/20817531/files/ME-AD.zip/content'
SIZE = 10788420015
MD5 = 'c74dedb954931034d1870db8cd13e33b'

# I keep partial bytes for resumes and verify the full archive before renaming it.
# Ten gigabytes is a lot to download on a hunch.
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    folder = args.root / 'downloads'; folder.mkdir(parents=True, exist_ok=True)
    target = folder / 'ME-AD.zip'; part = folder / 'ME-AD.zip.part'
    status = folder / 'download_status.json'
    def report(state, size, **kw):
        payload = dict(state=state, downloaded=size, total=SIZE, updated=time.time(), **kw)
        tmp = status.with_suffix('.tmp'); tmp.write_text(json.dumps(payload), encoding='utf-8'); tmp.replace(status)
    if target.exists():
        report('verifying', target.stat().st_size)
        actual = hashlib.file_digest(target.open('rb'), 'md5').hexdigest()
        if actual != MD5: raise ValueError('Existing archive checksum mismatch; preserve it for inspection.')
        report('complete', SIZE, md5=actual); print('Archive already verified.', flush=True); return
    for attempt in range(12):
        start = part.stat().st_size if part.exists() else 0
        if start == SIZE: break
        try:
            headers = {'Range': f'bytes={start}-'} if start else {}
            with requests.get(URL, headers=headers, stream=True, timeout=(30, 90)) as r:
                r.raise_for_status()
                if start and (r.status_code != 206 or not r.headers.get('Content-Range', '').startswith(f'bytes {start}-')):
                    raise RuntimeError('Server did not honor resume range.')
                done = start; stamp = time.monotonic(); initial = stamp
                with part.open('ab' if start else 'wb') as f:
                    for chunk in r.iter_content(4 * 1024 * 1024):
                        f.write(chunk); done += len(chunk)
                        if time.monotonic() - stamp >= 5:
                            speed = (done-start) / max(time.monotonic()-initial, .01)
                            report('downloading', done, bytes_per_second=speed)
                            print(f'{done/SIZE:.1%} | {done/1e9:.2f} GB | {speed/1e6:.1f} MB/s', flush=True)
                            stamp = time.monotonic()
            if done != SIZE: raise RuntimeError(f'Incomplete download: {done}/{SIZE}')
            break
        except Exception as exc:
            report('retrying', part.stat().st_size if part.exists() else 0, error=str(exc))
            print(f'Retry {attempt+1}: {exc}', flush=True); time.sleep(min(5 * (attempt+1), 50))
    if not part.exists() or part.stat().st_size != SIZE: raise RuntimeError('Download incomplete; rerun to resume.')
    report('verifying', SIZE)
    with part.open('rb') as f: actual = hashlib.file_digest(f, 'md5').hexdigest()
    if actual != MD5:
        report('checksum_failed', SIZE, md5=actual); raise ValueError('MD5 mismatch; partial archive preserved.')
    part.replace(target); report('complete', SIZE, md5=actual)
    print(f'Verified {target}', flush=True)

if __name__ == '__main__': main()
