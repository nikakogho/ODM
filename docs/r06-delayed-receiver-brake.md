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

## Delayed-branch powered unloading

`work/r06-delayed-receiver-unload-8-v1` passes all nine checks and two adapter
tests at both tolerances. It starts from the exact 1.58 s brake endpoint and
continues to 1.73 s. Full-state temporal difference is 5.54e-9. Tight endpoint:
brake reaction -109.592594 N m, clutch reaction -0.000358 N m, current
-9.91e-6 A, person speed 0.943828 mm/s and equipment speed 0.130076 mm/s.
Electronics are still powered; guard/isolation and independent unloading
recomputation were subsequent checks, now recorded below.

The unloading runner now validates the declared application timing rather
than requiring exactly 50 ms. Explicit-profile traces require a passing
independent brake audit bound to the actual files, design and original state.
Unsupported torque ratings are refused instead of silently treated as 150 N m.
`work/r13-receiver-timing-selected-v1` passes 21 focused tests, no failures,
errors or skips, with unchanged sources in 21.866 s. This selected regression
does not replace the earlier interrupted 687-test full receipt.

## Complete delayed 8-cell chain

`work/r06-delayed-receiver-chain-8-v1` passes with unchanged sources in
651.169 s. It independently re-audits the existing brake (7 checks, 14 tests),
repeats unloading (9 checks, 2 tests), audits unloading (6 checks, 2 tests),
continues the guard/hold (8 checks, 9 tests), and audits that continuation
(4 checks, 3 tests). These are component counts, not unique full-suite tests.

Both complete unloading case files are byte-identical to the fresh-process
reference, including clocks, states, events and ledgers. This verifies the
shared-interpreter runner for this case, not universal process equivalence
or a controlled performance speedup.

The observation window runs from 1.73 to 1.76 s, then ideal electrical
isolation is followed by 20 ms of holding to 1.78 s. Both tolerances agree
on isolation. The tighter endpoint has person speed 0.670703 mm/s and
equipment speed 0.250260 mm/s. Maximum independently recomputed original
energy error during guard/hold is 1.514e-9 J; the full-state temporal
difference is 7.871e-9. Missing observations still refuse isolation.

This is a powered, catalogue-inspired timing sensitivity followed by ideal
isolation, not a power-loss scenario or a measured brake. A 16-cell repeat
and spatial comparison remain before this branch's refinement gate closes.
The original stop/settling failure, geometry/inertia uncertainty, finite
switching hardware, long-duration support and full R06 gate remain open.

## Delayed 8/16-cell refinement passes

`work/r06-delayed-receiver-chain-16-v1` completes all six application/audit/
unloading/audit/guard-hold/audit components in 891.974 s with unchanged sources.
Both tolerances isolate at 1.76 s and finish at 1.78 s. The tighter endpoint
person/equipment speeds are 0.671160/0.251032 mm/s; maximum guard/hold
original-energy error is 1.514e-9 J.

`work/r06-delayed-transfer-refinement-v1` passes all 14 checks and five tests
over 98 paired saved samples. Maximum differences include:

| Quantity | Maximum 8/16-cell difference |
|---|---:|
| Body/terminal/payout position component | 3.275e-7 m |
| Body/terminal/payout translation-rate component | 1.112e-5 m/s |
| Cable position at common material labels | 1.023e-7 m |
| Cable cell-average material velocity | 1.599e-4 m/s |
| Cable tension | 0.02513 N |
| Motor current | 1.559e-5 A |

This closes the two-mesh check for this timing-sensitivity branch, not
asymptotic convergence or every cable wave mode. Neither a real actuator
waveform nor a successful power-failure response has been established.
