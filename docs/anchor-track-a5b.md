# Anchor Track A5B - continuous capture and I2 state closure

## Result

A5B now passes its reduced continuous-coupling development gate. It keeps the
actual Stage 8 two-body state, reduced harness fairleads, both projectiles,
receiver contact, passive keepers, canonical cable, free output rotors, catch
brakes, clutches, Stage 5 drivetrain axes, battery and controller states on one
timeline from the A1 muzzle-exit boundary to a machine-readable I2 snapshot.

This is **not permission to lift or build**. The snapshot deliberately retains
an explicit provisional braced-test-fixture wrench and sets
`unsupported_lift_authorized = false`.
The model is not hardware-predictive and does not validate human use.

## What happens in the nominal simulation

```text
simultaneous A1 muzzle-exit handoff
  -> constrained impulse into Stage 8 articulated body
  -> 3D projectile flight + EA/L cables + body/harness reactions
  -> explicit forward capture point enters a flared engineered receiver
  -> receiver forces act at that point and create physical moments
  -> passive keepers close around a rounded shoulder and become load-bearing
  -> capped polyurethane-lined pivot settles toward the cable load direction
  -> independent catch brakes stop the free launch rotors
  -> common Stage 5/8B drivetrain clutches engage at zero relative speed
  -> motors retrieve actual inherited slack and ramp to a brake-capture target
  -> spring-applied holding brakes engage and motor current decays
  -> both lines pass a 1.0 s stationary 300 N operational connection check
  -> self-consistent READY_FOR_I2_SNAPSHOT
```

The current canonical nominal solve reaches the snapshot at `6.3352 s`.
First contact is at `0.5977 s`, the free outputs stop at `0.6352 s`, the
drivetrain clutches lock at `0.6552 s`, and holding brakes engage at `5.0520 s`.
Each line is `303.40 N` at the end and raw tension drift is `0.0124 N/s` in
magnitude. Peak receiver contact is `1.839 kN` per side. The captured head
settles at about `22.8 deg` from the wall normal, with more than `12 deg` of
travel remaining before its provisional `35 deg` pivot stop. The saved motor phase current has
decayed effectively to zero, so the spring-applied holding brakes—not an
energized motor—sustain the saved state.

The one-second gate uses current, unfiltered physics. In the nominal run, line
tension spans `0.079 N`, projectile position moves less than `0.0016 mm`,
and attitude moves less than `0.00006 deg` over the accepted window. Current
projectile speed, angular speed, relative capture-point speed, translational
and angular acceleration, raw tension rate, both body-segment speeds and
accelerations, seat offset, keeper bearing deflection, pivot travel and brake
margin must all pass on every step. First-contact eligibility and current
seating are stored as different facts.

The 300 N state is an **operational connection check**, not a structural proof.
The old `2.594 kN` per-line A3 input was prescribed rather than motor-generated
and would already move this body/anchor geometry. The `22.2 kN` receiver/wall
requirement also remains an offline fixture and structural qualification.

## The important geometry result

The current receiver centers are at approximately `(+/-0.75, 4.5, 8.0) m` and
the reduced harness fairleads begin near `(+/-0.162, 1.208, 0) m`. Each line is
therefore only about 38% upward and 92% forward.

For a 160 kg modeled body:

| State | Per-line tension | Net upward | Net forward |
|---|---:|---:|---:|
| merely balance weight vertically | about `2.07 kN` | about `1.57 kN` | about `3.81 kN` |
| A5B operational connection check | `300 N` | about `228 N` | about `554 N` |

The nominal vertical-lift assumption from old Stage 8B is therefore not the
same physical system. I2 must make one explicit motion choice:

1. continue a modeled ground/wall support that carries the forward reaction;
2. change receiver geometry, likely much higher and/or closer;
3. model forward/upward traversal toward the wall, including wall/foot/body
   contact.

A5B uses option 1 only through the connection check. This boundary is a
capacity-limited force-and-moment spring/damper representing a braced test
fixture. It is explicitly **not** a model of unrestrained human feet. The final
wrench is approximately `(-0, +1341, -555) N` plus `-270 N m` pitch torque.
Its state, parameters and `release_authorized = false` flag are serialized so
I2 cannot silently delete it.

## Corrections relative to A5 and A3

- Stage 4C and A5B load one 5 mm candidate cable component. Its provisional
  `EA = 2.5 MN`, so `k(L) = EA / max(L, Lmin)` rather than a fixed spring at
  every deployed length. The old A5 3 mm identity is rejected.
- Receiver contact is evaluated in 3D on the common clock. A3 is not replayed
  offline and projectile velocity is never deleted at capture. A forward
  capture point is distinct from the rear tether eye. Receiver forces act at
  that point, so `r x F` torque is physical rather than a canned alignment result.
- After keeper closure, a finite polyurethane-lined pivot is referenced to the
  closure pose rather than the wall normal. It may rotate under cable load and
  has damping, a small compliant static moment, a torque cap and finite travel.
  The free-flight aerodynamic alignment law is disabled after capture; keeping
  it active near zero speed was found to inject a false limit cycle.
- The simultaneous launch impulse is solved against moving body guides. Linear
  and angular momentum close at the A1 boundary while preserving the specified
  guide-relative projectile speed; an equivalent upper-body force/couple is
  projected through the Stage 8 ball-joint impulse constraint.
- The free launch rotor and stopped motor/gearbox rotor remain separate until a
  stopped-output clutch interlock passes.
- Proof tension comes from actual motor current, gearbox/capstan torque and
  cable retrieval. The saved proof is spring-brake-held with decayed current.
  Open-clutch and failed-brake cases cannot qualify.
- The complete handoff includes body, harness, projectile, receiver, cable,
  rotor, clutch/brake/limiter, axis controller, thermal and battery states.
- The I2 importer has explicit body, projectile, receiver, cable-transport,
  output, brake, controller/filter, battery and ledger state. It does not copy a
  hidden snapshot template. Zero-duration import/export is field-exact, and
  perturbation tests show exported values come from runtime state.
- A self-consistency digest plus executable-dependency hashes and recomputed
  support, receiver, geometry, `EA/L`, tension, total-length, battery, thermal,
  quaternion, clutch and brake invariants reject accidental or inconsistent
  edits. The digest is not authentication or proof that historical peak/ledger
  fields were not deliberately re-signed.
- A5B uses a massless axial cable in its dynamics. Cable density is retained as
  metadata, not silently allocated as changing projectile mass. Distributed
  cable mass is deferred explicitly to I2/the final model.

## Rigorous checks

The dedicated suite covers nominal sequencing, mirror symmetry, Stage 8 joint closure,
constrained launch impulse, canonical cable identity, `EA/L`, proof provenance,
quaternion normalization, JSON round-trip, a reconstructed runnable I2 state,
deliberate re-signed semantic mutations, and
keeper/catch-brake/clutch/support/end-of-line faults.

The canonical flight/contact/proof steps are `50 us / 5 us / 250 us`. The
refinement solve uses `25 us / 2.5 us / 125 us`. Acceptance compares first
contact time, peak impact, final tension, final seated angle and the full
stationary window. It deliberately does not demand an identical brake-capture
threshold timestamp: that discrete crossing moves by a few tenths of a second
while the physical end state converges tightly.

The current provisional aerodynamic alignment stiffness is `0.10 N m/rad`.
It gives at least two degrees of nominal margin inside the 20-degree receiver
gate in both accepted resolutions. It is an input requiring physical
measurement, not a claim about an existing projectile.

The whole-sequence momentum ledger is diagnostic, not an acceptance gate. Body
drag is included, but rotor angular momentum, mount/drivetrain reactions and
matched substep quadrature are not yet complete. A5B also does not claim a
closed total-energy ledger: retained-contact friction, distributed cable mass
and drivetrain-to-body reaction energy remain I2/final-model work.

Fault cases explicitly block the snapshot when a keeper is absent, a catch
brake is not verified, a clutch is open, standing support is absent, or a
5 m tether end is reached. The end-of-line case detects and stops the run; it
does not claim to predict the omitted hard-stop/breakaway peak load.

## I2 snapshot boundary

The canonical snapshot is:

`simulation/results/anchor_a5b/candidate_continuous_capture_proof_3d/i2_initial_snapshot.json`

I2 may import this as a zero-time software initial condition. It may not yet
release the braced support or command motion. Before doing so, I2 needs the
explicit motion/contact choice above and must preserve all state fields without
a reset.

## Still unresolved

- exact bought motor, VESC and battery maps;
- measured cable force-extension/damping and termination/capstan behavior;
- flexible cable waves, sag, whip, bending, torsion and guide contact;
- distributed cable mass/inertia and cable energy conservation;
- exact launcher, fins, projectile tether attachment and dispersion;
- receiver material, keeper tolerance/wear and wall/bolt/weld failure;
- detailed harness straps, body pressure, feet/center-of-pressure/tipping,
  wall contact and biomechanics;
- statistically meaningful aim, wind, body-pose and manufacturing-tolerance
  uncertainty sweeps;
- hard-stop/breakaway loads and independent fall arrest/rescue.

These remain mandatory before the final detailed real-data 3D model.

## Reproduce

```powershell
python simulation/scripts/run_anchor_a5b.py
python -m unittest simulation.tests.test_anchor_a5b_continuous_capture_3d -v
```
