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
