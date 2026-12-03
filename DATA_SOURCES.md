# Setting up Robot Wear Lab and getting the data

I use the public [ME-AD v1 recordings on Zenodo](https://zenodo.org/records/20817531). To browse my results, start with the Windows ZIP. To reproduce the study from raw recordings, use the smaller range download below.

## Windows app

1. Download the [Windows release ZIP](https://github.com/sudo-HappyMan/Robot-Wear-Lab/releases/latest), extract it, and run `Robot-Wear-Lab.exe`. The app opens at [127.0.0.1:8771](http://127.0.0.1:8771/).
2. The bundled results and prepared cycles let you browse without a raw download. To download the recordings used in the study, click **Download / resume data**. It fetches about **2.66 GB** of compressed byte ranges into `Robot-Wear-Data/downloads/raw_ranges/`. If interrupted, use the same button and data folder to resume.
3. To rebuild the prepared cycles from scratch, use a fresh data folder before downloading. Once the download finishes, click **Prepare data**, choose the 5% alarm budget, and click **Run study**. If you keep the bundled cache, **Run study** reuses the prepared cycles.

If you need more space, run **Choose Data Folder.cmd** before downloading and select the folder on your data drive. A fresh folder starts without the bundled results and cache. You can copy the included `cache/` and `results/` into it to browse immediately. The app remembers the selection in `data_folder.txt` beside the EXE. Remove that file to return to the bundled data if you have no folder override set.

## Run or reproduce from source

From the project folder in PowerShell:

```powershell
python -m pip install -r requirements.txt
python launcher.py
```

The checkout includes saved results and download metadata. For the versions I recorded, install from `environment-lock.txt` in place of `requirements.txt`. For a command-line rebuild with the default data folder:

```powershell
python -m wearlab.acquire --workers 8
python run_study.py all --alpha 0.05
python -m unittest discover -s tests -v
```

If you set `$env:ROBOT_WEAR_DATA` to a different folder, launch the app with `python launcher.py` once to seed the download metadata there. Keep the same environment variable for the CLI commands. If the metadata has to be rebuilt, run `python inspect_remote.py` before the range download.

`all` prepares the data and runs the benchmark and motion audit. Preparation reuses a matching cache, so start in a fresh data folder to check every raw CSV again. You can also run `python run_study.py prepare`, `python run_study.py benchmark --alpha 0.05`, or `python audit_operations.py` on its own after a benchmark. During preparation the reader checks each imported CSV against its ZIP CRC.

## If you need the full archive

The [Zenodo record](https://zenodo.org/records/20817531) has the **10.8 GB** `ME-AD.zip`, including processed files and the authors' benchmark splits. You can download it there or run `python download_data.py` to save it under `downloads/` and verify its published MD5. The study reads `downloads/raw_ranges/`, so use the range download above when setting up this project.

## Data credit

Giulio Giacomuzzo, Alberto Dalla Libera, Daichi Arimizu, Yuto Hachiya, Shinya Tsuruta, Koji Wakimoto, Toshiyuki Kuriyama, and Diego Romeres recorded ME-AD. I use their robot measurements for a separate analysis with my own grouping and calibration. The recordings, prepared cycles, and data-derived results retain the dataset's CC BY-SA 4.0 terms.

- [ME-AD v1 dataset and license](https://doi.org/10.5281/zenodo.20817531)
- [MERL dataset overview](https://www.merl.com/research/downloads/ME-AD)
- [Giacomuzzo et al., *Anomaly Detection in Industrial Robotics: A Novel Dataset and Benchmark Method*](https://doi.org/10.1016/j.rcim.2026.103453)
