from pathlib import Path
import argparse,shutil,subprocess,sys,zipfile

ROOT=Path(__file__).resolve().parents[1]
RELEASES=ROOT/'Releases'; BUNDLE=RELEASES/'Robot-Wear-Lab-Windows'
BUILD=ROOT/'.release-build'; ICON=ROOT/'assets'/'robot_wear.ico'

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--cache-dir',type=Path,help='Prepared cycle cache to include in the ZIP')
    args=parser.parse_args()
    cache=args.cache_dir or ROOT/'Robot-Wear-Data'/'cache'
    if not cache.is_dir() or not (cache/'manifest.json').is_file():
        raise SystemExit('Prepared cache missing. Pass --cache-dir with the folder containing the operation NPZ files.')
    if not ICON.is_file():raise SystemExit('Run python tools/make_icon.py first')
    if not BUNDLE.resolve().is_relative_to(RELEASES.resolve()):raise SystemExit('Bad release path')
    if BUNDLE.exists() and any(BUNDLE.iterdir()):shutil.rmtree(BUNDLE)
    BUNDLE.mkdir(parents=True,exist_ok=True);BUILD.mkdir(exist_ok=True)
    command=[sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--console',
             '--name','Robot-Wear-Lab','--icon',str(ICON),'--distpath',str(BUNDLE),
             '--workpath',str(BUILD/'work'),'--specpath',str(BUILD),
             '--collect-submodules','wearlab','--hidden-import','tkinter',
             '--hidden-import','matplotlib.backends.backend_svg',
             '--hidden-import','matplotlib.backends.backend_agg',
             '--hidden-import','run_study',str(ROOT/'launcher.py')]
    subprocess.run(command,cwd=ROOT,check=True)
    shutil.copytree(ROOT/'static',BUNDLE/'static')
    data=BUNDLE/'Robot-Wear-Data'
    shutil.copytree(ROOT/'Robot-Wear-Data',data,ignore=shutil.ignore_patterns('job.json','*.log','*.tmp'))
    shutil.copytree(cache,data/'cache',dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.tmp','*.log'))
    (BUNDLE/'README.txt').write_text(
        'Robot Wear Lab\n\nRun Robot-Wear-Lab.exe. The dashboard opens at http://127.0.0.1:8771/. '
        'Saved results and prepared cycles are included. The original raw dataset is not. '
        'To use another data drive, run the EXE with --choose-data-dir and select its Robot-Wear-Lab folder. '
        'The selection is saved in data_folder.txt; remove that file to use the included data again. '
        'The Download button fetches the public ME-AD raw CSV data into the selected folder. '
        'See DATA_SOURCES.md for the dataset credit and link.\n',encoding='utf-8')
    shutil.copy2(ROOT/'DATA_SOURCES.md',BUNDLE/'DATA_SOURCES.md')
    shutil.copy2(ROOT/'Choose Data Folder.cmd',BUNDLE/'Choose Data Folder.cmd')
    archive=RELEASES/'Robot-Wear-Lab-Windows.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for path in BUNDLE.rglob('*'):
            if path.is_file():z.write(path,path.relative_to(RELEASES))
    print('Ready:',archive)

if __name__=='__main__':main()
