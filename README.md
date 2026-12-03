# Robot Wear Lab

Can a robot change its motion without setting off a wear alarm? I use public ME-AD recordings of a six-joint industrial robot to find out. I compare four ways to spot unusual torque and see what happens when a detector trained on one motion meets another.

![Detection and false alarms across the seven motion comparisons](Robot-Wear-Data/results/benchmark.png)

## Try it

- **Windows:** Download the [Windows release ZIP](https://github.com/sudo-HappyMan/Robot-Wear-Lab/releases/latest), extract the whole folder, and run `Robot-Wear-Lab.exe`. I included saved results and prepared cycles so you can explore the charts and signals right away.
- **From source:** Install the requirements and run `python launcher.py`. The dashboard opens at [127.0.0.1:8771](http://127.0.0.1:8771/).
- **Get the raw data or rerun the study:** Follow the [setup and download guide](DATA_SOURCES.md). The app can fetch the roughly 2.66 GB of compressed raw CSV ranges it needs from Zenodo.

## What I found

On Task 2 with early target calibration, my torque residual caught **50 of 50** late-fault groups and raised **3 alarms in 30** healthy groups. Leaving out one motion brought detection as low as **33 of 50**. On Tasks 5 and 6, early target calibration reduced healthy alarms but missed every late-fault group in the full group. I look at both numbers before calling a detector better.

The data covers one robot and one degrading joint. The middle cycles have no exact onset label, so an alarm there gives me a place to investigate rather than a measured warning time.

## Dashboard preview

![Robot Wear Lab dashboard showing the benchmark controls and Task 3 summary](assets/robot-wear-dashboard.png)

## Find your way around

| Start here | What you'll find |
| --- | --- |
| [Setup and data credit](DATA_SOURCES.md) | Windows and source setup, download choices, and ME-AD attribution |
| [Research notebook](RESEARCH_NOTEBOOK.md) | How I built the comparison, what I held out, and what I'd test next |
| [Saved benchmark](Robot-Wear-Data/results/REPORT.md) and [motion audit](Robot-Wear-Data/results/OPERATION_AUDIT.md) | Results and caveats, with CSV and JSON in the same folder |
| [Data preparation](wearlab/data.py), [detectors](wearlab/models.py), and [study](wearlab/study.py) | Signal cleaning, model fitting, and evaluation |
| [Dashboard](static/) and [tests](tests/) | Browser interface and checks |

Turns out "unusual torque" usually just means the robot decided to move differently today. :)

Project software uses the [MIT License](LICENSE). ME-AD and the dataset-derived files retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
