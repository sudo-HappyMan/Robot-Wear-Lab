from pathlib import Path
import json,subprocess,time,urllib.request,zipfile

root=Path(__file__).resolve().parents[1]/'Releases'
bundle=root/'Robot-Wear-Lab-Windows'
with zipfile.ZipFile(root/'Robot-Wear-Lab-Windows.zip') as z:
    assert z.testzip() is None
    assert any(n.endswith('Robot-Wear-Data/results/latest.json') for n in z.namelist())
    assert any(n.endswith('Robot-Wear-Data/cache/1050.npz') for n in z.namelist())
p=subprocess.Popen([str(bundle/'Robot-Wear-Lab.exe'),'--no-browser','--port','8871'],
                   cwd=bundle,creationflags=subprocess.CREATE_NO_WINDOW)
try:
    for _ in range(70):
        try:
            with urllib.request.urlopen('http://127.0.0.1:8871/',timeout=2) as r:
                assert r.status==200 and b'ROBOT WEAR' in r.read()
            break
        except Exception:time.sleep(.5)
    else:raise RuntimeError('Wear app did not start')
    with urllib.request.urlopen('http://127.0.0.1:8871/api/status',timeout=4) as r:
        status=json.load(r)
        assert status['results_available']
        assert Path(status['data_root'])==bundle/'Robot-Wear-Data'
    with urllib.request.urlopen('http://127.0.0.1:8871/api/results',timeout=10) as r:
        assert r.status==200 and json.load(r)
    with urllib.request.urlopen('http://127.0.0.1:8871/api/cycle/1050/0',timeout=10) as r:
        assert r.status==200 and json.load(r)['operation']=='1050'
    request=urllib.request.Request('http://127.0.0.1:8871/api/run',data=b'{"action":"prepare"}',
                                   headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=5) as r:
        assert json.load(r)['started']
    for _ in range(40):
        with urllib.request.urlopen('http://127.0.0.1:8871/api/status',timeout=5) as r:
            job=json.load(r)['job']
        if job.get('action')=='prepare' and job.get('state')=='complete':break
        if job.get('state')=='error':raise RuntimeError(job.get('message'))
        time.sleep(.5)
    else:raise RuntimeError('Prepare job did not finish')
    print('Wear release: page, results, cycle, and Prepare action passed; ZIP valid')
finally:
    subprocess.run(['taskkill','/T','/F','/PID',str(p.pid)],capture_output=True)
    p.wait(timeout=10)
