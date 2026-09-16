# Articulated person on the rotating local-flux drive

## Implemented boundary

The new `carrier_person_join` reuses the existing articulated-body,
straight-strap, sphere-routed-strap, joint-limit and contact laws. It replaces
only their former nodal cable owner with the new rotating inventory/ALE/current
owner. A kinematic adapter maps attachment-point forces onto its nine carrier
coordinates; it does not call the old nodal cable dynamics.

The person is a separate body tree. The campaign has a **40 kg carrier plus
70 kg and 50 kg body segments**, not 160 kg plus another person. Rope and hook
mass are additional. Strap forces enter before clutch/brake reaction selection.
Every strap applies reciprocal forces to the carrier and person at their actual
attachment points; existing routed forces also include the wrapping segment.

Physical body/strap heat has its own ledger. Existing current/drive heat, cable
numerical dissipation, gravity, body/joint potential and strap potential keep
separate ownership. The new short free-port integrator independently checks
the ten physical heat channels using positive-weight quadrature. It excludes
world anchors and environmental contacts; gravitational impulse is subtracted
when reporting linear momentum error. Angular change is reported honestly,
not corrected away.

## Verification

`work/r13-carrier-person-v1` **passes all nine campaign gates and 13 tests**:

- Eight 5 ms trajectories: straight/routed straps, 4/8/16 cells and independent
  RK45 with half maximum step versus DOP853.
- 8/16-cell carrier/person endpoint difference below 6.01e-8 in the declared
  comparison; full-state solver difference below 4.98e-14.
- Energy error at most 3.50e-10 J; linear momentum error below 6.67e-16 kg m/s.
- Fine-grid angular change 6.32e-8 kg m²/s for straight straps and 8.87e-10
  for routed straps, decreasing with mesh resolution. No exact discrete
  angular-conservation claim is made.
- Independent potential-gradient, energy-directional-derivative, mass-ownership,
  gravity-impulse, invalid-input, route-load and asymmetric port-reaction tests.
- Unchanged recorded sources.

The first asymmetric-reaction test mistakenly used two symmetric straps with
canceling moments and expected a changed rotor reaction. An actually asymmetric
one-strap fixture produces the intended reaction change; the force law was not
altered to satisfy that test.

## What this does not establish

These are **EA = 100 N, zero-gravity free-port interface trajectories**. The
person/strap join has not yet passed a full-stiffness supported motion, joined
lock/slip events, body/harness contact fitting, anatomical joint limits across
the operating envelope, or human-load validation. Sphere routing is a bounded
frictionless geometric law, not soft-tissue pressure validation.

A shared exact-lock integration core has separately passed three tests,
including bitwise parity with the older carrier-only interval at RK45/Radau,
constant continuous-policy recovery and correct noncontiguous heat ownership
with appended person states. It is an unpromoted integration candidate until
the supported body and actual controlled-motion campaigns pass.

## Subsequent full-stiffness supported screen

`supported_carrier_person` constructs a fresh ideal-anchor reference with
40 kg carrier, 70+50 kg person segments, full EA = 2.5 MN and rope density
0.015 kg/m. Each of two adjustable-rest-length straps carries **588.6 N**.
Their default effective stiffness is an assumed 20,000 N/m each, damping
100 N s/m each; the 29.43 mm initial extension is a design assumption, not
a measured harness fit. Initial articulated-person acceleration is zero to
the test tolerance without hidden support forces.

`work/r13-supported-carrier-person-v1` **passes all ten gates and seven tests**:
8/16-cell 5 ms holds, plus a tighter 16-cell temporal reference, actual current,
fixed clutch capacity 150 Nm and distinct noncontiguous body/drive heat ledgers.
Maximum body displacement is 1.24e-12 m; energy error below 2.33e-10 J;
mesh comparison 2.67e-5 and temporal comparison 3.53e-9 in the declared
state norms. This is an initial supported hold, not motion or endurance.

The candidate backend combines the already tested inventory and articulated
compiled kernels. Six separate tests pass random full-join and locked-state
parity plus the existing compiled-body suite. The body kernel now returns its
already available variational power-balance diagnostic; this is not a new force.
No fast-math, artificial body restraint or mass reset is introduced.
