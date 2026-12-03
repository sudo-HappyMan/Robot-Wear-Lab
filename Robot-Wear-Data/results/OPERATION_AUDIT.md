# Does one motion operation change the result?

I leave out one target operation at a time, take the median of the remaining scores, and count alarms again. I keep the model and source threshold fixed and recalculate the target threshold from the remaining motions’ early healthy cycles.

I checked the full-operation rows against the main benchmark. Every row still uses the same 30 healthy and 50 late-fault rank positions from the same robot.

| Task | Calibration | Full: detected / 50 | After any one omission | Full: healthy alarms / 30 | After any one omission |
|---|---|---:|---:|---:|---:|
| 1 | source | 50 | 50–50 / 50 | 9 | 0–30 / 30 |
| 1 | early target | 50 | 50–50 / 50 | 9 | 2–21 / 30 |
| 2 | source | 50 | 50–50 / 50 | 30 | 30–30 / 30 |
| 2 | early target | 50 | 33–50 / 50 | 3 | 2–3 / 30 |
| 3 | source | 28 | 27–29 / 50 | 0 | 1–2 / 30 |
| 3 | early target | 28 | 14–33 / 50 | 0 | 1–1 / 30 |
| 4 | source | 50 | 50–50 / 50 | 30 | 30–30 / 30 |
| 4 | early target | 7 | 3–9 / 50 | 0 | 0–5 / 30 |
| 5 | source | 50 | 50–50 / 50 | 30 | 30–30 / 30 |
| 5 | early target | 0 | 0–1 / 50 | 0 | 0–0 / 30 |
| 6 | source | 50 | 50–50 / 50 | 30 | 30–30 / 30 |
| 6 | early target | 0 | 0–1 / 50 | 0 | 0–0 / 30 |
| 7 | source | 26 | 23–28 / 50 | 2 | 2–7 / 30 |
| 7 | early target | 26 | 17–30 / 50 | 2 | 2–5 / 30 |

## What stands out

- Task 2 with early target calibration detects all 50 late-fault groups and alarms on 3 of 30 healthy groups in the full group. Omitting one operation changes detection to as few as 33 of 50. I would report that range alongside the full-group result.
- For Tasks 4–6, the source-calibrated residual alarms on all 30 healthy groups even after any one target operation is removed. The motion-transfer failure is therefore not explained by a single operation.
- Early target calibration solves some false alarms, but on Tasks 5 and 6 it detects none of the late-fault groups in the full group. Fewer alarms alone cannot be called better wear detection.
- I use the omission range to describe sensitivity within this one robot and fault progression.

The complete numbers for all four monitors and all omitted operations are in `operation_audit.csv`.
