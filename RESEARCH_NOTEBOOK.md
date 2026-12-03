# How I tested the wear detector

I wanted to see whether a detector would still spot a degrading joint when the robot changed its motion. I compare torque magnitude, Isolation Forest, a Ridge model that predicts torque from motion, and the same Ridge model with velocity and friction terms removed. My residual is measured torque minus predicted torque.

## What I held fixed

I clean the position, velocity, acceleration, and torque signals and store 128 samples per cycle. I exclude acceleration spikes and nearby samples, and keep the original cycle ranks when I reject a file. I fixed Ridge regularization at 10, used 160 Isolation Forest trees and seed 17, and set a 5% calibration alarm budget. My sustained alarm marker requires five consecutive high scores.

I fit on source ranks 0–19 and calibrate on known-healthy ranks 20–39. I test on target ranks 40–69 (healthy) and the final 50 (late fault). I take the median across operations at each matching local rank. This grouping is different from the published benchmark's concatenation.

I compare thresholds set from source motion and early healthy target motion. The model stays fixed in both cases. The target threshold is retrospective because I already know that part of the target recording is healthy.

## What I checked next

I left out one target operation at a time, then checked that using every operation reproduced the saved benchmark for every task and monitor. The [motion audit](Robot-Wear-Data/results/OPERATION_AUDIT.md) shows which results were sensitive to that choice. Every comparison still comes from the same robot and fault progression.

I leave the middle cycles without an exact onset label. A sustained alarm there is a reason to inspect the signal. The residual measures prediction error, and the inference timing is from desktop CPU runs. To test this on hardware, I'd need independent robots and recordings with better fault timing.

My next question is whether training on several motion programs would help more than recalibrating the alarm when the motion changes.
