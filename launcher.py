"""Start the Windows app, or one of its background jobs."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import threading
import webbrowser


def choose_folder():
    import tkinter as tk
    from tkinter import filedialog
    window=tk.Tk();window.withdraw()
    name=filedialog.askdirectory(title='Choose the Robot Wear Lab data folder')
    window.destroy()
    return Path(name) if name else None


# I choose the data folder before importing the app so workers share the same paths.
# A missing cache and a cache on another drive look annoyingly similar.
def main():
    p=argparse.ArgumentParser(description='Robot Wear Lab')
    p.add_argument('--port',type=int,default=8771)
    p.add_argument('--no-browser',action='store_true')
    p.add_argument('--choose-data-dir',action='store_true')
    p.add_argument('--data-dir',type=Path)
    p.add_argument('--worker-download',action='store_true')
    p.add_argument('--worker-study',choices=['prepare','benchmark','all'])
    p.add_argument('--alpha',type=float,default=.05)
    args=p.parse_args()
    base=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
    setting=base/'data_folder.txt'
    selected=args.data_dir
    if args.choose_data_dir:
        selected=choose_folder()
        if selected is None: return
        setting.write_text(str(selected.resolve()),encoding='utf-8')
    if selected is None and os.environ.get('ROBOT_WEAR_DATA'):
        selected=Path(os.environ['ROBOT_WEAR_DATA'])
    if selected is None and setting.is_file():
        selected=Path(setting.read_text(encoding='utf-8').strip())
    if selected is None:
        selected=base/'Robot-Wear-Data'
    selected=selected.resolve()
    selected.mkdir(parents=True,exist_ok=True)
    starter=base/'Robot-Wear-Data'/'metadata'
    metadata=selected/'metadata';metadata.mkdir(exist_ok=True)
    for name in ('archive_index.json','range_plan.json'):
        if not (metadata/name).exists() and (starter/name).exists():
            shutil.copy2(starter/name,metadata/name)
    os.environ['ROBOT_WEAR_DATA']=str(selected)
    if args.worker_download:
        from wearlab.acquire import download
        download();return
    if args.worker_study:
        from run_study import run
        run(args.worker_study,args.alpha);return
    from app import app
    url=f'http://127.0.0.1:{args.port}/'
    print(f'Data folder: {selected}\nOpen {url}  |  Ctrl+C stops the app',flush=True)
    if not args.no_browser:
        threading.Timer(1.2,lambda:webbrowser.open(url)).start()
    app.run(host='127.0.0.1',port=args.port,debug=False,threaded=True,use_reloader=False)


if __name__=='__main__':main()
