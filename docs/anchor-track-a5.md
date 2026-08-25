# Anchor Track A5 - reduced dual-projectile 3D flight

## Decision awaiting approval

A5 now passes its corrected reduced-flight development gate. It is the first
model where both launches, body-mounted guides, projectile translation and
attitude, paid line, body recoil, wind, oriented receiver planes and independent
3D receiver-entry gates exist on one event-resolved 3D timeline.

It is **not ready for I2**. The former `READY_FOR_I2_HANDOFF` label was removed
after red-team review showed that contact, proof and post-capture states were
being supplied by a detached legacy A3 calculation. A nominal success is now
only `CANDIDATE_CAPTURE_CLASSIFIED`.

This is a simulation-development result, not validation of a launcher, rope,
receiver, wall, carried device or human use.

## What is continuous in A5

```text
A1 muzzle-exit boundary for each side
  -> body-mounted guide pose and velocity
  -> projectile 3D pose, velocity, attitude and spin
  -> paid length, payout speed, chord and reduced tension-only line force
  -> equal flight-line force and moment at the reduced body guide
  -> event-resolved oriented receiver-plane intersection
  -> separate width, height, incidence and projectile-alignment gates
  -> candidate capture classification only
```

The left and right flight states share one reduced rigid recoil body. A shot can
therefore change the other guide's velocity and the body orientation before the
second shot.

At first receiver contact A5 records the actual contact position, velocity,
projectile quaternion and angular velocity, guide position and velocity, paid
length, payout speed, line tension and reduced effective projectile/line mass.
Those are contact snapshots, not yet complete I2 handoffs.

## Corrections made after fresh review

The review found that the first A5 implementation passed tests that were too
weak. The following corrections are now in the executable model and tests:

1. `READY_FOR_I2_HANDOFF` was replaced by
   `CANDIDATE_CAPTURE_CLASSIFIED`; `i2_handoff_ready` is explicitly false.
2. Receiver half-width, half-height, maximum incidence and maximum projectile
   alignment are enforced independently. Automated perturbations prove that
   each input changes an outcome.
3. A1 payout speed is mapped relative to the moving guide, including body
   translation and `omega cross arm`. The omitted launch-stroke displacement is
   no longer applied as an instantaneous body-position jump in the dual model.
   This removed the artificial approximately 130 N opposite-line spike.
4. Simultaneous receiver crossings are root-processed together and the unused
   remainder of the integration step is integrated afterward. The simultaneous
   mirror case now has equal contact times to numerical precision.
5. The tautological launch/contact residual checks were removed rather than
   presented as conservation evidence.
6. The detached A3 prescribed proof was disabled. Proof must later be generated
   through the common drivetrain before lifting is authorized.
7. A finite-line event is labeled
   `TETHER_LIMIT_DETECTED_NO_STOP_LOAD_MODEL`, making clear that A5 detects the
   limit but does not predict its hard-stop, breakaway or recoil load.

## Baseline results

The canonical result is
`simulation/results/anchor_a5/candidate_dual_projectile_3d/summary.json`.

### Planar reduction

The single-right constrained case still reproduces A2 flight:

| Comparison | Difference |
|---|---:|
| Contact time | `9.51e-10 s` |
| Contact position | `3.15e-8 m` |
| Impact speed | `5.74e-9 m/s` |

The same impact is classified as a candidate capture by the reduced A3
response law. This checks coordinate reduction, not continuous A3 coupling.

### Sequential two-side case

The provisional case fires left at `0.000 s` and right at `0.300 s`.

| Quantity | Left | Right |
|---|---:|---:|
| Receiver contact time | `0.6468 s` | `0.9467 s` |
| Paid length at first contact | `8.6316 m` | `8.6285 m` |
| Payout speed at first contact | `10.226 m/s` | `10.238 m/s` |
| Peak reduced flight tension | `2.772 N` | `1.792 N` |
| Detached post-contact slack estimate | `0.2169 m` | `0.2164 m` |

Both sides become `CANDIDATE_CAPTURE_CLASSIFIED`. Peak reduced-body rotation is
about `0.678 deg`. The approximately 0.217 m slack figures come from the still
detached A3 response estimate and cannot initialize I2.

### Simultaneous comparison

The simultaneous mirror case produces equal contact times, equal line loads and
numerically zero body rotation. This is a symmetry and event-ordering check,
not a recommendation to fire both sides simultaneously.

## What A5 can and cannot answer

A5 can answer:

- where each projectile goes in the reduced 3D flight model;
- how wind, body recoil and guide placement change receiver intersection;
- whether each intersection satisfies the declared rectangular throat,
  incidence and alignment limits;
- whether mirror, coordinate-rotation and time-step checks pass.

A5 cannot yet answer:

- whether the receiver and projectile remain coupled through impact in the
  shared 3D dynamics;
- the true post-capture paid length, slack, rotor state or body reaction;
- whether the same 5 mm Stage 4C line can perform deployment and retraction;
- whether proof is successfully generated by the winch;
- whether an arbitrary wall can be attached to; the current target is a
  preinstalled engineered receiver;
- hard-stop/break loads, real launch dispersion, sensor error, wall failure,
  detailed harness motion or physical safety.

The nominal throat is only `100 x 100 mm` at an 8 m target distance, roughly
`+/-0.36 deg` of geometric half-angle. A one-degree aim error misses. This is
not yet evidence for a cheap or easy-to-use device; A5B/A6 must compare a larger
self-centering funnel and uncertainty distributions before hardware selection.

## Verification

- 15 corrected A5 acceptance checks pass;
- 15 dedicated A5 tests pass;
- all four receiver geometry inputs are outcome-active;
- the simultaneous contact-time symmetry test passes;
- coordinate-rotation and left/right mirror checks pass;
- body and projectile quaternions remain normalized;
- halving the step changes right contact position by `3.85e-8 m` and peak
  flight tension by `2.57e-6 N`.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a5.py --run-id candidate_dual_projectile_3d
python -m unittest simulation/tests/test_anchor_a5_dual_projectile_3d.py -v
```

## A5 approval gate and mandatory A5B follow-up

Approve A5 only as the reduced 3D flight and entry-classification layer above.
Approval does not authorize I2 and does not restore a qualified attachment
state.

Before I2, A5B must close all of these blockers on one continuous state:

1. couple receiver contact/keeper reactions to the actual A5 endpoint, body and
   event clock rather than running A3 offline;
2. use one canonical cable component across A1/A2/A5 and Stage 4C/8B, storing
   axial rigidity `EA` and calculating length-dependent stiffness;
3. export a machine-readable handoff containing body, projectile, guide, cable,
   output rotor, brake, clutch, motor, battery, controller and harness states,
   then automatically compare every field before and after I2 initialization;
4. generate the low-speed attachment proof through the common drivetrain before
   any lifting transition.

Further A5B work must also replace the reduced supported body with the actual
Stage 8B multibody/harness state, explicitly model or bound the finite-line stop,
and add dispersion, wind, body-pose and receiver-tolerance sweeps.
