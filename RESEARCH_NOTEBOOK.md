# Research notebook

## The question

If the robot changes its motion, can a torque-based detector still notice a degrading joint without shouting “fault” at every healthy cycle?

The approach here is to predict torque from position, velocity, and acceleration, then watch the prediction error. Velocity and friction-like terms might help explain ordinary motion changes. They also might not. A residual is only useful if it catches the late faulty recordings *and* keeps healthy false alarms down.

The first benchmark fixed these choices before comparing results: Ridge regularization 10, Isolation Forest with 160 trees, seed 17, 128 samples per cycle, a 5% calibration alarm budget, and five consecutive high scores for the descriptive alarm marker. The exact splits and task definitions are in the code.

## 2026-12-02: one motion at a time

Could a strong task result come mostly from one recorded motion? The audit removes each target operation from the group median in turn. Before using those rows, it recalculates the full group and checks that it matches the saved benchmark for every task and monitor.

Task 2 is the interesting one. With early target calibration, the full group catches 50/50 late-fault groups and gives 3/30 healthy alarms. Leave out one motion and detection can fall to 33/50. That does not erase the result, but “50/50” should not be presented as if it were stable across every motion choice.

Tasks 4–6 show the other side of the problem. A source-motion threshold alarms on all 30 healthy groups, even if any one target operation is removed. Early target calibration quiets the detector, but for Tasks 5 and 6 it then misses all 50 late-fault groups in the full group. Fewer alarms are not automatically a win.

All of this is still one physical robot and one fault progression. Removing an operation is a sensitivity check, not a fresh trial or a result for a second robot. There is also no exact fault-onset label in the long middle section, so an early score crossing is not a measured remaining-life prediction.

Next question: would training with several motion programs work better than changing only the alarm threshold when the motion changes?

## Notes for the next experiment

Date:

What I expected:

What I changed in the code or analysis:

What I checked before looking at the test results:

What the results actually showed:

What still bothers me:
