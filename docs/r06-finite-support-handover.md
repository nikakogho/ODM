# Finite-receiver disconnect guard

The independently audited powered-unload state at 1.7 s is the starting
point. The full receiver, cable, rotating equipment and two-segment person
remain active. The guard uses exact simulated observations at 1 ms spacing;
it is not a sensor model. Current, motor speed and mesh torque must be bounded
quiet for 10 ms, with a maximum 2 ms observation gap. The existing additional
translation-speed condition applies to the equipment and person root.

This condition does **not** qualify angular motion, human comfort or injury
risk. The combined historical `brake_confirmed` guard input is accompanied
by separate mechanical-lock and translation-quiet flags in every saved row,
so its refusal must not be mistaken for a failed mechanical brake.

## First 12 ms observation window: correct refusal

`work/r06-finite-support-handover-v1` passes eight probe checks and nine guard
tests at both integration tolerances. Maximum full-state temporal difference
is 5.88e-9. At 1.712 s, person speed has fallen to 0.989127 mm/s, but the
guard reports **insufficient dwell**. Both ports stay locked and power stays
connected. No switch or isolated-hold segment is fabricated.

This is a passing **refusal test**, not a successful disconnection or an
unbuildability result. A longer observation window with the same thresholds
is legitimate next work. It must preserve this first result and explicitly
retain the original physical starting state and command history.

## Longer 30 ms window: short isolated hold

`work/r06-finite-support-handover-30ms-v1` uses the same initial physical state,
unchanged thresholds, 1 ms samples and the same unload controller. Both
integration tolerances pass all eight checks and nine guard tests. The
original thirteen physical samples, clock values and numerical ledgers match
the shorter refusal run bit for bit; its refusal has not been erased.

The longer observation history permits an **ideal** clutch opening and
electrical isolation at 1.73 s. The state then continues to 1.75 s under
brake-only support. Endpoint person speed is 0.871419 mm/s and equipment speed
0.087051 mm/s. Full-state temporal difference is 6.80e-9.

This is only a 20 ms isolated continuation on one spatial mesh. It does not
demonstrate indefinite holding, actual brake heating, realistic contactor or
clutch motion, real sensing, structural strength, capture retention or safe
human use. Independent decision/energy replay, missing-observation comparison
and finer-mesh continuation remain separate checks.

The independent replay in `work/r06-finite-support-handover-audit-v1` passes
four checks and three structural-audit tests. It reconstructs every guard
decision from physical current, motor rate, mesh torque and translation,
validates retained event modes, checks the exact switch boundary, and
recomputes original-reference energy at every saved state. Maximum energy
error is 1.52e-9 J. The qualifying quiet history begins at 1.705 s; the longer
window therefore supplies real additional observations rather than crediting
unobserved dwell. This remains the same physical model, not independent
physical validation.

## Missing observations: paired refusal

`work/r06-finite-support-missing-observations-v1` passes eight checks and nine
guard tests. It preserves power and both locks through 1.73 s, reporting
`missing_observation`. Independent saved-state replay passes four checks and
three structural tests, including exact mode/event retention and original
energy accounting.

`work/r06-finite-handover-prefix-comparison-v1` passes two tests and exact
comparisons at both tolerances. The missing-observation and nominal runs share
all 31 pre-switch physical states/clock/ledgers bit for bit. The short/long
observation-window cases share the first thirteen. Thus this narrow test
isolates observation availability/dwell as the reason for different decisions;
it does not pretend to simulate an actual failed sensor or prove fault coverage.
