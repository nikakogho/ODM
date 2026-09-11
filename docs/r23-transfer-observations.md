# Disconnect observations: what is and is not verified

`transfer_observation_guard.py` is a permission check, not a brake-release
command. It requires fresh, advancing timestamps, confirmed brake application,
bounded current/speed/torque and a full elapsed quiet dwell. Repeated, reordered,
missing or stale observations reset eligibility. A gap larger than the declared
maximum restarts the dwell. It never credits the interval preceding the first
quiet sample.

Every observation supplies explicit absolute error bounds. The criterion is
`abs(reading) + error_bound < limit`, not just `abs(reading) < limit`.
Supplying zero error is an assumption of exact measurements, not calibration.

## Retained failures

- The first offline replay caught an off-by-one-sample error in the original
  coupled policy. The exact trace could not establish its purported 10 ms dwell.
- After correcting that counter, the exact replay agrees with the physical
  command. The bounded-noise replay still cannot qualify from that trace:
  observations stop densely at the exact case's earlier command, then jump
  forward 10 ms. Filling this gap by interpolation would invent evidence.
- Deliberately false zero readings with false zero error bounds permit a
  disconnect while actual current/torque remain large. This common-mode
  counterexample is retained; agreement among untrustworthy signals does not
  become independent evidence.

Reports: `work/r23-transfer-observation-v1` and `-v2`. Their overall failure
results are retained, not relabeled passed by loosening the observation rules.

## Physical decision integration

`run_uncertain_transfer_campaign.py` instead supplies bounded deterministic
observation disturbances during the actual coupled simulation. The error
amplitudes are 0.1 A, 0.05 rad/s and 0.1 N m. The simulation continues gathering
real model samples while the uncertain guard waits, and only then changes the
clutch command. Two controller timesteps check the release timing.

The inner motor current/speed control still reads exact model state. This is a
noisy **disconnect-supervisor** experiment, not a fully noisy motor controller.
The sinusoidal disturbance is an explicit test signal, not claimed measured
sensor noise. Actual sensor error distributions, common-mode failures, brake
confirmation hardware and ESC firmware behavior remain unqualified.

The retained `work/r23-uncertain-transfer-v1` campaign passes all declared
behavior, energy, refinement and unchanged-source checks. The baseline and
half-step supervisor open the clutch at 57.681680 ms and 57.625111 ms. Actual
current, speed and torque are quiet at permission, and cable payout remains
zero in both cases. Compared with the exact-observation baseline, the noisy
baseline waits one additional control tick. This resolves the missing-telemetry
replay issue by advancing the physical simulation, not weakening the guard.

Reproduce using a fresh output directory:

```powershell
.venv-r39-check/Scripts/python.exe scripts/run_uncertain_transfer_campaign.py --output work/new-uncertain-transfer
.venv-r39-check/Scripts/python.exe -m unittest scripts.test_transfer_observation_guard
```

This work does not close R23: the other sensor channels, shared failure modes,
rotating-body observations, estimator dynamics and the complete physical fault
campaign remain integration work. No real-world action is required to perform
those software tests under explicit provisional assumptions.
