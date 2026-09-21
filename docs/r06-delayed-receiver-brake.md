# R06: explicit brake delay and activation

This is a sensitivity branch from the actual 8-cell, 1.5 s finite-receiver
settling endpoint. It retains the 120 kg person, 40 kg equipment, controller,
full state, original energy reference and cable model. It does not install
the heavy catalogue brake into that mass budget.

The [catalogue audit](r31-brake-catalogue-audit.md) motivates a **40 ms response
delay plus 40 ms linear rise**, reaching the assumed 150 N m at 80 ms. The
linear waveform is assumed; the published times are means, not bounds. This
is not a power-failure test: the motor controller remains powered.

## Implementation and checks

- `run_receiver_moving_brake.py` accepts `--brake-delay`, `--brake-rise` and
  `--duration`. Its default remains the previous zero-delay, 50 ms application.
  It rejects incomplete runs and requires actuator corners on saved boundaries.
- The brake is genuinely free throughout the delay. At activation, its mode
  changes at zero capacity without an impulse, clock advance, heat reset or
  hidden velocity projection. The physical derivative before/after must agree
  exactly. The rising brake then uses the existing event-localized solver.
- This activation route requires resolved nonzero reel slip. Exact-rest or
  numerically unresolved-slip activation is explicitly refused, not silently
  treated as a proven static solution. General rest activation remains work.
- Ten targeted tests pass: old-profile parity, timing definitions, invalid
  schedules, both slip directions, state/ledger preservation, free-delay
  integrity, missing/corrupted activation and unsupported-rest refusal.
- The trace audit reads the declared schedule, checks the free prefix and
  activation event, and recomputes energy at every saved state of new traces.
  Legacy traces remain supported with their original explicit 50 ms scope.

## Reproduce the branch

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
.venv-r39-check/Scripts/python.exe scripts/run_receiver_moving_brake.py `
  --design work/r30-receiver-design-v1/design.json `
  --settling work/r24-receiver-settling-probe-v1/summary.json `
  --origin work/r24-person-receiver-stop-v1/8-1e-07.json `
  --brake-delay 0.04 --brake-rise 0.04 --duration 0.08 `
  --output work/r06-delayed-receiver-brake-8-v1
```

Outputs are immutable: choose a fresh output directory when replaying.
The new 80 ms branch has a different endpoint time from the old 50 ms branch;
comparing their final body speeds is not a same-time timing-effect estimate.
No successful result here establishes a measured brake, realistic switching
electronics, release behavior, long-term holding or human safety.

## Recorded 8-cell result

`work/r06-delayed-receiver-brake-8-v1` passes all seven probe checks at both
tolerances, with full-state temporal difference 2.02e-9 and unchanged sources.
The free delay lasts through 1.54 s; arming and subsequent reel-lock events
are retained. Full assumed capacity is reached at 1.58 s.

`work/r06-delayed-receiver-brake-8-audit-v1` passes seven checks and twelve
tests. Maximum recomputed original-energy error over all saved states is
1.05e-9 J. At the tighter endpoint:

- person speed: 0.994719 mm/s;
- equipment speed: 1.623577 mm/s, so the whole-body quietness check is false;
- clutch reaction: 109.572268 N m;
- brake reaction: 0.087698 N m.

Thus the reel is locked but the motor/clutch still carries almost all load.
This is not completed load transfer, even though the brake capacity is fully
available. Finer-mesh repetition and subsequent powered unloading are separate
next checks. The original failed 0.7 s stop criterion is not relabeled.
