# Join powered stopping to brake handover

This follow-on experiment must consume a passing powered-stop campaign. It
does not reconstruct the preloaded fixture or reset the physical clock.

## Contract

`motion_brake_handover.py` unpacks the actual final physical state, original
accounted-energy reference, prior command history, solver settings and source
contract. The result records its exact initial state for equality checks.

Entry requires a dense 100 ms history of quiet vertical body/reel motion,
ending at the checkpoint time, with no sample gap over 0.2 ms. The actual
checkpoint must additionally have full translational body speed and material
speed below 0.005 m/s, clutch connected and brake disabled. This is still the
vertical translating fixture; the history has no rotating-body observations.

The simulation then engages the assumed 150 Nm brake, retains the last motor
command for 1 ms, and derives the existing smooth unloading reference from
the resulting actual gear deflection and current. It retains exact-state
current feedback. Disconnect requires the current/speed/torque guard's true
timestamp-based 10 ms sampled dwell, a confirmed static brake, and quiet full
body translation/reel motion. It observes another 20 ms after disconnect at
0.2 ms intervals.

Five entry tests check valid history, interior motion despite quiet endpoints,
missing/stale/nonfinite evidence, horizontal motion, and malformed actual
states. They do not substitute for the coupled campaign.

The source-frozen experimental regression passes **419 tests**, no failures,
errors or skips (`work/r24-handover-entry-regression-v2`). The earlier 417-test
run is also retained; the final two tests add full-vector motion and malformed
state rejection. No sources changed during either run.

## Prospective campaign

`run_motion_brake_handover.py` requires the complete three-run powered-stop
summary to pass before starting. Each handover continues its corresponding
saved stop state, including the refined solver/controller alternatives.
Gates include exact physical handoff, readiness to disconnect, body quietness,
brake-only final mode, unloaded final motor, energy error below 1e-6 J,
electrical envelopes, numerical comparisons and unchanged sources/inputs.

The solver comparison uses the complete endpoint state. The controller
comparison uses physical-unit position/speed/current bounds. Disconnect times
are reported separately: they are sample-triggered and need not be bitwise
equal. This is not proof of quietness between samples or a hardware procedure.
The checkpointed handoff is between completed phases. It does not qualify
restart halfway through the unloading supervisor: that would also require
persisting its observation dwell and policy phase state.

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_motion_brake_handover.py --stopping work/r24-stopping-retrieval-v1 --output work/new-motion-handover
```

## Coupled results

The first v1 attempt exposes an event-localization scalar-type defect before
the initial brake-engagement interval completes. The failure is retained and
the one-line internal conversion is repaired; see
[event-policy repair and state provenance](r12-event-time-scalar.md). The v2
campaign uses an explicitly recorded policy handoff with an unchanged inner
physical checkpoint, rather than rewriting historical source seals.

Its first complete baseline releases the clutch at 0.757681680 s and observes
brake-only hold until 0.777681680 s. Final rise is 29.919017 mm, motor current
-3.966e-7 A, reel speed exactly zero under the static constraint, and body
speed 0.737021 mm/s. Peak body speed during handover is 0.763547 mm/s and the
maximum sampled accounted-energy error is 3.609e-9 J. The three-run summary,
not this baseline alone, determines acceptance.

The complete v2 campaign now **passes all declared checks** with unchanged
sources and inputs (`work/r24-motion-handover-v2/summary.json`). Every initial
physical state equals its corresponding stopped checkpoint; each numerical-
policy transition preserves the entire canonical inner checkpoint.
The maximum sampled energy error over the handover cases is 1.910e-8 J.
Tightening solver tolerance changes the complete final state by at most
6.367e-11 in raw state units. Halving the controller step changes final body
height by 0.0633 micrometres and body speed by 0.002504 mm/s. All final reel
speeds are zero under the static brake constraint, with disconnected clutches
and unloaded motors.

The half-step case releases the clutch at 0.757568542 s, 113.137 microseconds
earlier than baseline. This is a reported sampled-controller timing difference,
not a claim of bitwise event-time equality. The handover also inherits the
corresponding refined stopping state. The final post-disconnect observations
span 20 ms; they are not an endurance test.

The combined saved-state plot is `work/r24-joined-stop-visual-v1/motion.png`.
It was rendered and visually inspected. It shows why near-zero body velocity
does not unload the motor: current remains near 100 A under the provisional
electrical model until the brake takes over. Brake-actuator consumption and
power-loss behavior are not inferred from the final modeled motor current.

## What this cannot establish

This passing result is a short pre-attached vertical retrieval–stop–
handover sequence. Startup from a brake, launch/capture, distributed spatial
refinement, rotating harness coupling, noisy inner-loop feedback, power-loss
faults, thermal endurance and physical hardware evidence remain separate.
The 150 Nm brake and current/voltage envelopes are assumptions, not market
ratings or safety qualification.
