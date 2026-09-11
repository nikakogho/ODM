# Powered deceleration and settling

This is an R13/R24 enabling substep, not closure of either parent checkpoint.
The previous body-aware retrieval campaign ends at 0.3 s with the load still
travelling upward at approximately 0.1 m/s. It does not establish stopping.

## Declared experiment

Keep the same preloaded translating 160 kg fixture, compliant cable/receiver,
current circuit, gear, winding model and exact-state feedback. Accelerate over
0.2 s, cruise until 0.3 s, decelerate over 0.2 s, then hold under motor power
until 0.7 s. The brake stays disabled and clutch stays connected throughout.
The requested displacement is 0.1 m/s times 0.3 s = 30 mm.

The stopping reference subtracts a delayed copy of the existing acceleration
reference. Because the reduced reference plant is linear, the difference obeys
the same equations, including the spring/damper extension transient. The
nonlinear simulation is not replaced by this reference. Existing acceleration-
only calls retain their original horizon and behavior.

New tests check independently assembled plant equations, onset/end continuity,
the final displacement and zero reference velocities, feedforward consistency,
and invalid/incomplete stopping profiles. An initial continuity test sampled
force across a finite 0.2 ns interval where the analytic force derivative is
large; it exceeded the absolute continuity bound. Moving the limit probe to
2 ps passes the same bound. No physical acceptance threshold was relaxed.

## Prospective acceptance gates

`run_stopping_retrieval_campaign.py` declares all gates before running:

- Three complete runs to 0.7 s: controller steps 0.2 ms and 0.1 ms, and
  solver tolerances 1e-8 and 1e-10 at the coarser controller step.
- Throughout the final 0.6–0.7 s sampled window, actual body rise within
  1 mm of 30 mm and both body and reel speed below 0.005 m/s in magnitude.
  An endpoint alone is insufficient.
- Maximum sampled accounted-energy error below 1e-6 J; complete-state
  solver refinement below 1e-5; controller endpoint differences below
  0.1 mm position, 0.005 m/s speed and 0.5 A current.
- Actual current at most 121 A magnitude, bus 42–80 V, battery current
  -9–90 A and connected clutch/disabled brake throughout. These are provisional
  simulation envelopes, not verified component ratings.
- Unchanged source manifest; individual runs saved before aggregate assessment.

## Boundaries and next integration

The first complete baseline in `work/r24-stopping-retrieval-v1` reaches
29.920520 mm rise at 0.7 s, with -0.774754 mm/s vertical body speed. Over the
0.6–0.7 s window, peak absolute body/reel speeds are 0.884462 and 3.235596 mm/s,
respectively. Peak current is 112.490289 A and the largest sampled accounted-
energy error is 6.985e-9 J. Final motor current is -100.426758 A: stopping has
not unloaded the motor. These baseline numbers alone do not pass the three-run
numerical campaign; its summary is the acceptance record.

The complete three-run campaign now **passes every declared gate**, with
unchanged sources (`work/r24-stopping-retrieval-v1/summary.json`). Tightening
the solver changes the complete final state by at most 2.407e-11 in raw state
units. Halving the controller step changes final body height by 0.158
micrometres and final body speed by 0.00417 mm/s.

The independent whole-trajectory comparisons also pass
(`work/r24-stopping-trajectory-v1`). For the half-step comparison, maximum
sampled differences are 2.505 micrometres body position, 2.071 micrometres
material displacement, 0.02912 mm/s body speed, 0.05130 mm/s material speed,
and 0.06725 A current. These are sampled temporal comparisons, not spatial
convergence or continuous-time error bounds. The original limits are unchanged.

Four additional assessor tests inject interior motion, electrical faults,
excess energy error, truncated/sparse observation windows and controller
refinement errors into explicitly synthetic data. These check rejection
logic, not physics. The final source-frozen regression passes **423 tests**,
no failures/errors/skips (`work/r24-stopping-gates-regression-v1`).

The first source-frozen regression for this addition passes **411 tests** with
no failures/errors/skips (`work/r24-stopping-regression-v1`). This is software
regression evidence; the nonlinear stopping campaign is assessed separately.

A passing result means a short powered stop in this translating-load model.
It does not mean power-free holding, zero current, emergency stopping,
continuous inter-sample quietness, noisy-sensor performance, spatial mesh
qualification, long travel or full 3D harness validation.

The next joining task is to start brake handover from the **actual final
physical state and clock** of this motion, retaining its energy and command
history. Reconstructing the initial static fixture would not test that join.
Body-motion conditions must accompany the current/speed/gear-torque disconnect
guard; the old stationary transfer test alone cannot establish this sequence.

## Reproduction

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_stopping_retrieval_campaign.py --output work/new-stopping
.venv-r39-check/Scripts/python.exe -m unittest scripts.test_body_motion_controller scripts.test_body_retrieval_reference
```
