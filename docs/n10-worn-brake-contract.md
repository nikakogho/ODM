# N10D.2g frozen-wear brake integration contract

Question: does the published loss of nominal clamping force with pad wear
change the actual holding/slipping outcome in the common runtime?

Use the existing source-pinned PFS47 table in
`simulation/configs/pfs47-catalogue-screen.json`. Reuse its interpolation and
friction convention; do not extrapolate beyond its wear range. Convert nominal
tangential force to normal pad force using the table's reference friction.
Fit the pneumatic plant's **local** spring preload so its pressure-free,
zero-piston-gravity equilibrium reproduces that force, accounting for finite
pad and spring stiffness. Apply the caller's actual friction coefficient to
the mechanical torque, and retain normal thermal fade.

Each case represents a separately initialized, fixed wear condition. The local
piston coordinate is zero at pad contact for that wear condition. Chamber dead
volume, available release travel, stiffness and nozzle areas are explicit
inputs at that datum, not measured consequences of the wear table. They must
remain physically admissible. Do not translate a 9 mm wear value into the old
20 cm3 chamber without a geometry model: that can create negative gas volume.

This is a static-force-matched local dynamic surrogate, not a reconstructed
PFS47 spring/travel mechanism. It does not predict wear rate, adjust the spring
mid-trajectory, reset heat during duty, or establish the release travel of a
real worn caliper. Those require separate geometry and wear evidence. Retain
the inferred preload and all assumed local parameters in the case receipt.

Acceptance: every table node and intermediate point matches static force;
invalid/out-of-range wear is rejected; aggregate force scales once while the
reservoir remains shared; unused pads and near-exhausted pads produce distinct
hold/slip motion under the same demand. Test at two time tolerances with
1e-6 J energy and 1e-10 kg pneumatic mass gates. Include zero nominal force at
the final table node without creating a fictitious minimum brake capacity.
Keep hardware success separate from a correctly simulated failure.

## Checkpoint result

`work/n10-worn-brake-tests-v1`: 40 selected checks pass, no failures/errors/
skips, sources unchanged, 78.794 s. Every table node and midpoint is checked
for one, two and four calipers. Under the same 1000 N generalized material
load, new pads hold, the 8.5 mm local-wear case slips with positive brake heat,
and the final zero-force node moves farther with no brake heat. These 2 ms
common-runtime checks pass both time tolerances; they are not stopping-duty
or human-load qualification.

At the zero-force endpoint the local return spring is absent (zero preload
and stiffness), not replaced by a minimum holding torque. A development test
found an artificial contact activation from ambient-pressure round-off. Gas
initialization now uses pV/(gamma-1), and pressure is evaluated algebraically
relative to ambient; this preserves the equilibrium without a force deadband.
Existing pneumatic energy/mass, valve, capacity-recovery, catalogue and restart
checks are included. Historical pneumatic traces retain their older sources;
they are not relabelled as new-source full-motion passes.
