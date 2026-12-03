# Robot Wear Lab: what the recordings showed

Run saved 2026-12-02 12:31:12.

Source: ME-AD v1, Mitsubishi Electric Research Laboratories and collaborators. https://doi.org/10.5281/zenodo.20817531. Dataset license: CC-BY-SA-4.0.

These numbers are my independent analysis of the dataset, not the published benchmark.

## The question
Can a torque residual catch wear without mistaking a new robot motion for a fault?

## How the test works

- Fit the models on source-motion cycle ranks 0–19.
- Set a threshold using known-healthy ranks 20–39, either from the source motion or the early target motion.
- Test that threshold on target ranks 40–69 (healthy) and the final 50 (clearly faulty). The middle cycles are left unlabeled.
- For a task with several operations, take the median score at each matching local rank. That is different from the dataset paper’s benchmark.
- A threshold crossing in the unlabeled middle is a signal to inspect, not a verified prediction of failure time.

Target calibration alarm budget: 5%. Random seed: 17.

| Task | Method | Calibration | AUROC | Detection | Healthy false alarms | Inference ms/cycle |
|---|---|---|---:|---:|---:|---:|
| 1 | Torque magnitude | Source motion | 1.000 | 50/50 | 7/30 | 0.001 |
| 1 | Torque magnitude | Early target motion | 1.000 | 50/50 | 7/30 | 0.001 |
| 1 | Isolation forest | Source motion | 1.000 | 50/50 | 7/30 | 0.245 |
| 1 | Isolation forest | Early target motion | 1.000 | 50/50 | 7/30 | 0.245 |
| 1 | Mechanics-informed residual | Source motion | 1.000 | 50/50 | 9/30 | 0.070 |
| 1 | Mechanics-informed residual | Early target motion | 1.000 | 50/50 | 9/30 | 0.070 |
| 1 | Residual without friction terms | Source motion | 1.000 | 50/50 | 9/30 | 0.056 |
| 1 | Residual without friction terms | Early target motion | 1.000 | 50/50 | 9/30 | 0.056 |
| 2 | Torque magnitude | Source motion | 0.034 | 50/50 | 30/30 | <0.001 |
| 2 | Torque magnitude | Early target motion | 0.034 | 0/50 | 7/30 | <0.001 |
| 2 | Isolation forest | Source motion | 0.368 | 50/50 | 30/30 | 0.218 |
| 2 | Isolation forest | Early target motion | 0.368 | 0/50 | 0/30 | 0.218 |
| 2 | Mechanics-informed residual | Source motion | 1.000 | 50/50 | 30/30 | 0.083 |
| 2 | Mechanics-informed residual | Early target motion | 1.000 | 50/50 | 3/30 | 0.083 |
| 2 | Residual without friction terms | Source motion | 1.000 | 50/50 | 30/30 | 0.055 |
| 2 | Residual without friction terms | Early target motion | 1.000 | 50/50 | 0/30 | 0.055 |
| 3 | Torque magnitude | Source motion | 0.726 | 7/50 | 0/30 | <0.001 |
| 3 | Torque magnitude | Early target motion | 0.726 | 7/50 | 0/30 | <0.001 |
| 3 | Isolation forest | Source motion | 0.714 | 1/50 | 0/30 | 0.229 |
| 3 | Isolation forest | Early target motion | 0.714 | 1/50 | 0/30 | 0.229 |
| 3 | Mechanics-informed residual | Source motion | 0.918 | 28/50 | 0/30 | 0.058 |
| 3 | Mechanics-informed residual | Early target motion | 0.918 | 28/50 | 0/30 | 0.058 |
| 3 | Residual without friction terms | Source motion | 0.881 | 26/50 | 0/30 | 0.046 |
| 3 | Residual without friction terms | Early target motion | 0.881 | 26/50 | 0/30 | 0.046 |
| 4 | Torque magnitude | Source motion | 0.328 | 50/50 | 30/30 | <0.001 |
| 4 | Torque magnitude | Early target motion | 0.328 | 0/50 | 2/30 | <0.001 |
| 4 | Isolation forest | Source motion | 0.226 | 50/50 | 30/30 | 0.260 |
| 4 | Isolation forest | Early target motion | 0.226 | 1/50 | 0/30 | 0.260 |
| 4 | Mechanics-informed residual | Source motion | 0.685 | 50/50 | 30/30 | 0.067 |
| 4 | Mechanics-informed residual | Early target motion | 0.685 | 7/50 | 0/30 | 0.067 |
| 4 | Residual without friction terms | Source motion | 0.937 | 50/50 | 30/30 | 0.079 |
| 4 | Residual without friction terms | Early target motion | 0.937 | 39/50 | 1/30 | 0.079 |
| 5 | Torque magnitude | Source motion | 0.267 | 50/50 | 30/30 | <0.001 |
| 5 | Torque magnitude | Early target motion | 0.267 | 0/50 | 2/30 | <0.001 |
| 5 | Isolation forest | Source motion | 0.483 | 50/50 | 30/30 | 0.222 |
| 5 | Isolation forest | Early target motion | 0.483 | 2/50 | 0/30 | 0.222 |
| 5 | Mechanics-informed residual | Source motion | 0.615 | 50/50 | 30/30 | 0.066 |
| 5 | Mechanics-informed residual | Early target motion | 0.615 | 0/50 | 0/30 | 0.066 |
| 5 | Residual without friction terms | Source motion | 0.577 | 50/50 | 30/30 | 0.062 |
| 5 | Residual without friction terms | Early target motion | 0.577 | 0/50 | 0/30 | 0.062 |
| 6 | Torque magnitude | Source motion | 0.367 | 50/50 | 30/30 | <0.001 |
| 6 | Torque magnitude | Early target motion | 0.367 | 0/50 | 0/30 | <0.001 |
| 6 | Isolation forest | Source motion | 0.375 | 50/50 | 30/30 | 0.212 |
| 6 | Isolation forest | Early target motion | 0.375 | 0/50 | 0/30 | 0.212 |
| 6 | Mechanics-informed residual | Source motion | 0.662 | 50/50 | 30/30 | 0.065 |
| 6 | Mechanics-informed residual | Early target motion | 0.662 | 0/50 | 0/30 | 0.065 |
| 6 | Residual without friction terms | Source motion | 0.621 | 50/50 | 30/30 | 0.046 |
| 6 | Residual without friction terms | Early target motion | 0.621 | 0/50 | 0/30 | 0.046 |
| 7 | Torque magnitude | Source motion | 0.783 | 29/50 | 2/30 | <0.001 |
| 7 | Torque magnitude | Early target motion | 0.783 | 29/50 | 2/30 | <0.001 |
| 7 | Isolation forest | Source motion | 0.829 | 5/50 | 1/30 | 0.204 |
| 7 | Isolation forest | Early target motion | 0.829 | 5/50 | 1/30 | 0.204 |
| 7 | Mechanics-informed residual | Source motion | 0.801 | 26/50 | 2/30 | 0.106 |
| 7 | Mechanics-informed residual | Early target motion | 0.801 | 26/50 | 2/30 | 0.106 |
| 7 | Residual without friction terms | Source motion | 0.789 | 31/50 | 5/30 | 0.067 |
| 7 | Residual without friction terms | Early target motion | 0.789 | 31/50 | 5/30 | 0.067 |

## What happened

- Task 1: residual AUROC 1.000. With a source threshold: 50/50 late-fault groups detected and 9/30 healthy alarms. With an early target threshold: 50/50 detected and 9/30 healthy alarms.
- Task 2: residual AUROC 1.000. With a source threshold: 50/50 late-fault groups detected and 30/30 healthy alarms. With an early target threshold: 50/50 detected and 3/30 healthy alarms.
- Task 3: residual AUROC 0.918. With a source threshold: 28/50 late-fault groups detected and 0/30 healthy alarms. With an early target threshold: 28/50 detected and 0/30 healthy alarms.
- Task 4: residual AUROC 0.685. With a source threshold: 50/50 late-fault groups detected and 30/30 healthy alarms. With an early target threshold: 7/50 detected and 0/30 healthy alarms.
- Task 5: residual AUROC 0.615. With a source threshold: 50/50 late-fault groups detected and 30/30 healthy alarms. With an early target threshold: 0/50 detected and 0/30 healthy alarms.
- Task 6: residual AUROC 0.662. With a source threshold: 50/50 late-fault groups detected and 30/30 healthy alarms. With an early target threshold: 0/50 detected and 0/30 healthy alarms.
- Task 7: residual AUROC 0.801. With a source threshold: 26/50 late-fault groups detected and 2/30 healthy alarms. With an early target threshold: 26/50 detected and 2/30 healthy alarms.

## What that means
Only the threshold changes in the early target comparison. It uses target ranks 20–39, which the dataset authors label healthy, then tests ranks 40–69 and the final 50. The fitted model stays the same. Outside this dataset, those early target cycles would first have to be verified as healthy.

Detection and false alarms have to be read together. A new motion can create a large residual even when nothing is broken. The no-friction version is a useful comparison, but it cannot tell us that the difference is caused by friction alone.

A sustained crossing means five consecutive per-operation scores exceeded the threshold. There is no exact fault-onset label in the middle of a recording, so I cannot turn that crossing into a proven warning time.

## What this cannot establish

- One robot, one progressive fault in joint 3; no evidence of generalization across machines or fault types.
- Per-operation file order follows the publisher preprocessing. A synchronized global timeline is not provided.
- Torque surrogate uses selected mechanics-inspired terms; robot inertial parameters and exact inverse dynamics are not identified.
- Only 20 calibration groups and 30 healthy test groups per task. Thresholds and false-alarm estimates have substantial uncertainty.
- Target-motion calibration assumes access to 20 reliably healthy early cycles in each target operation; this may be unavailable in practice.
- Results are an independent analysis, not the published Gaussian-process baseline.

## Rerun it
Use `python run_study.py all --alpha 0.05`. The CSV, JSON, plots, and motion audit are saved in this results folder.
