# Robot Wear Lab

Can a robot change its motion without setting off a wear alarm? That is the question behind this project. It uses the public ME-AD recordings from a six-joint industrial robot whose third joint was run with reduced lubrication. The program compares a few ways of spotting unusual torque, then checks what happens when the robot performs a motion the detector did not train on.

The app lets you inspect individual recorded cycles, compare detection against false alarms, and follow anomaly scores through the experiment. It is a study of **recorded data**, not a live robot controller or a remaining-life predictor.

![Robot Wear Lab dashboard showing detection and false alarms](Robot-Wear-Data/results/dashboard.png)

## Run it

```powershell
python -m pip install -r requirements.txt
python launcher.py
```

Open `http://127.0.0.1:8771`. The saved results and download metadata are in `Robot-Wear-Data/`. The raw files are not in this repository. Set `ROBOT_WEAR_DATA` to use another drive, or launch the Windows EXE with `--choose-data-dir` (the release also has a **Choose Data Folder.cmd** shortcut). Your selection is remembered in `data_folder.txt` beside the EXE.

For Windows without Python, extract `Releases/Robot-Wear-Lab-Windows.zip` and run `Robot-Wear-Lab.exe`. This release includes the prepared cycles and saved results, so the charts and signal explorer open immediately. The raw recordings can be fetched with the app's Download button when needed. See [DATA_SOURCES.md](DATA_SOURCES.md) for the dataset and paper references.

To make that ZIP from this source folder, run `python tools/make_icon.py` and then `python tools/build_release.py --cache-dir <your prepared cache folder>`. Upload the ZIP as a GitHub Release asset; it is intentionally excluded from Git commits.

To rebuild the study from the downloaded data:

```powershell
python run_study.py all --alpha 0.05
python -m unittest discover -s tests -v
```

For a fresh data folder, run `python inspect_remote.py` and `python -m wearlab.acquire --workers 8` first. That downloader fetches the raw CSV parts of the public archive, about 2.66 GB compressed, and checks each imported file against its ZIP CRC. It does not verify the MD5 of the *whole* 10.8 GB archive because it skips processed copies. `python download_data.py` is there if the full archive is needed.

## What the code does

1. `wearlab/acquire.py` fetches the raw files and checks them. `wearlab/data.py` cleans the position, velocity, acceleration, and torque signals, then stores 128 samples per cycle. Bad acceleration spikes and neighboring samples are excluded. Original cycle ranks are kept when a file is rejected.
2. `wearlab/models.py` fits four monitors: torque magnitude, Isolation Forest, a Ridge model that predicts torque from motion, and the same Ridge model without its velocity and friction terms. The torque residual is measured torque minus predicted torque. It is a useful warning signal, but it is not a direct measurement of wear.
3. `wearlab/study.py` runs seven motion comparisons. Early source cycles fit the model; later known-healthy cycles set an alarm threshold; separate healthy and late-fault cycles test it. The middle cycles have no precise fault-onset label.
4. `wearlab/audit.py` asks a simple robustness question: does removing one recorded motion change the result? It uses the saved scores and first checks that the full group reproduces the main benchmark.
5. `app.py` serves the dashboard. The charts and report come from the recorded measurements. Results can be downloaded as CSV, JSON, Markdown, PNG, or SVG.

The main commands are `python run_study.py prepare`, `python run_study.py benchmark`, and `python run_study.py all`. A full benchmark also updates the operation audit. To rerun only that audit, use `python audit_operations.py`.

## Reading the results

The main score for a task is the median across its operations at the same local cycle rank. This is **this project's analysis setup**, not the dataset paper's concatenated benchmark, so the numbers should not be presented as a reproduction of that paper.

Two thresholds are compared. One is set using known-healthy source-motion cycles. The other uses early known-healthy cycles from the target motion while leaving the fitted model alone. That second option is a retrospective test: outside this dataset, you would first need a trustworthy healthy recording of each new motion. A detector that catches nearly every faulty group but also alarms on nearly every healthy group is not doing its job.

The Motion audit tab shows how much the result changes when one target operation is left out of the median. For example, Task 2's full group gives a strong result with early target calibration, but leaving out one motion lowers late-fault detection. The short audit note is at `Robot-Wear-Data/results/OPERATION_AUDIT.md`. Those omitted-operation rows are a sensitivity check, not extra robot experiments or a confidence interval.

There are real limits here. The dataset follows **one robot and one degrading joint**. Repeated cycles are not independent robots. The authors identify early healthy and late clearly faulty periods, but not the exact moment physical wear begins. An alarm in the middle cannot be converted into a verified warning time. The simple torque model is not a complete robot dynamics model, and CPU timing does not demonstrate embedded deployment.

## Data and credit

The recordings are **ME-AD v1** by Giulio Giacomuzzo, Alberto Dalla Libera, Daichi Arimizu, Yuto Hachiya, Shinya Tsuruta, Koji Wakimoto, Toshiyuki Kuriyama, Diego Romeres, and their collaborators. See the [dataset record](https://doi.org/10.5281/zenodo.20817531), [MERL page](https://www.merl.com/research/downloads/ME-AD), and CC-BY-SA-4.0 license before redistributing dataset-derived material.

[RESEARCH_NOTEBOOK.md](RESEARCH_NOTEBOOK.md) records the question, choices, results, and what still needs testing.

My original software is available under the [MIT License](LICENSE). The ME-AD recordings and dataset-derived material retain the dataset's CC BY-SA 4.0 terms; see [DATA_SOURCES.md](DATA_SOURCES.md).
