# N10 continuous service and adaptive transfer

Status: implementation checks passed; full physical cycles and their refinement
remain in progress. This is the existing supported one-line plant, not the
moving wearable or a hardware-qualified clutch/controller.

## Decision and retained counterexample

The first 6.096 mm worn-pad mission retained motor support but failed transfer:
its single holding check at 3.0 s saw zero capacity. Capacity subsequently
recovered above 76 N m at about 3.15 s. The failure is retained in
`work/n10-conditioned-campaign-v1`; it is not repaired by changing that receipt.
The useful change is to authorize unloading from actual holding state, with a
bounded waiting interval, rather than from one scheduled check alone.

`continue_n10_service_cycle` now uses `n10_transfer_timing.Transfer`. It allows
one extra second beyond the original four-second cycle. Actual authorization
starts the full 0.3 s unloading ramp; actual isolation must leave the full 0.7 s
holding observation. A late check cannot shorten either phase. If holding
never becomes admissible, unloading remains inhibited and the mission fails.
No brake capacity, stop tolerance, or energy tolerance is relaxed.

## Continuous state

A continuation loads the actual final checkpoint of a completed passing parent,
verifies its physical source hashes and matching final state, and retains the
absolute clock, current, mechanical state, thermal stores, gas inventory and
global energy reference. Re-engagement requires current, mesh-load, holding,
power and relative-speed guards. Only the commanded isolation flag changes.
The existing mode handler owns any same-clock clutch mode change and its work;
no fictitious time increment or state reset is added.

A bounded same-clock mode transition is allowed only for clutch/brake zero slip
with an actual mode change. Repeated nonprogress is an error. Fresh explicit
wear/heat/controller variants are separate experiments, never substitutions
inside an existing trajectory. A faulted parent is not automatically recovered.

## Acceptance and reproduction

Normal/refined tolerances are 1e-7 / 1e-8, 10 ms observation grid, existing
output limits, 1e-5 J global energy, 100 A current, unchanged stop/position gates,
and a 30-minute review budget per cycle including initialization/compilation.
Compare actual transfer/event clocks (1e-4 s), modes, observations and final
endpoints. A continuation pair shares its unchanged parent; it does not rerun
the prefix independently. Initial hot energy remains a constant owned offset.

```powershell
.venv-r39-check/Scripts/python.exe -m scripts.continue_n10_service_cycle --initial-variant worn_6mm --travel 0.4 --output work/n10-worn-adaptive-v1
.venv-r39-check/Scripts/python.exe -m scripts.continue_n10_service_cycle work/n10-sink-healthy-v2/final.json --output work/n10-continuous-retrieve-v1
```

Repeat each with `--tolerance 1e-8` and a fresh output directory; compare using
`scripts.compare_n10_service_cycle`. Do not label an incomplete or failed
nominal cycle as successful because its numerical comparison agrees.

## Implementation checkpoint

- `work/n10-cycle-continuation-tests-v4`: nine tests pass, sources unchanged,
  125.648 s. Includes actual parent re-engagement and physical progress from
  4.0 to 4.002 s, guard/state-preservation checks and transfer timing checks.
- `work/n10-cycle-comparison-tests-v1`: eight tests pass, sources unchanged,
  0.268 s. Rejects wrong parent/controller, missing samples, inconsistent hold
  duration, failed runs, changed endpoints and divergent authorization times.

These are implementation checks, not yet complete adaptive-wear or repeated-duty
results. Earlier failed test receipts remain; N10 and N09 remain open.
