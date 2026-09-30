# Four-step checkpoint: actual outcomes, not a completed wearable design

30 September 2026. The approved request was to do the first four steps and
report. **The brake and package-review steps are complete at their stated
scope. The current-package mission has been exercised and exposes a real
model/design gate. Full physical integration in step 4 is not complete.**
This is not a human-only or legal blocker, and no hardware action occurred.

## 1. Finish and seal the brake checkpoint

The restricted-air service cycle completes with both its original ambient-body
assumption and its finite-caliper-body extension. The finite-body candidate
uses four independent 99.6 J/K stores (an assumed effective heat capacity, not
a measured part property), carries all gas/thermal states through the cycle,
and completes charge, release, 0.400615 m lowering, stop, brake takeover,
isolation and 0.7 s holding at 16.84 s.

Both tolerances pass. All 24 temporal comparisons pass across 1685 observations,
including every bank state and controller memory. Motion and hold saved-state
replays reproduce physical state exactly. This is sealed in `7167718f` in the
finite-body checkout, following implementation `8877c1c1` and replay tooling
`57f9f6f6`. The implementation and sealed artifacts are now promoted to main
as `61487efd` and `ee472e98`, after sealing the current reduced missions at
`4dfd13d8`. Historical producing paths and hashes are retained. The old
wrapper reporting failure remains preserved separately.

No more thermal refinement is justified for this checkpoint. Chamber gas
still reaches approximately -51.7 C while the modeled bulk bodies remain
approximately 25–26 C. That is not a seal-temperature rating, endurance result,
or complete brake assembly qualification. The detailed source/evidence record
is in `docs/n10-finite-caliper-body-join.md`, now also in the main checkout.

## 2. Reassess the actual whole package

The current listed equipment is **66.743 kg**, plus the **120 kg person**.
It is an incomplete and unpriced package, not a cheap/light final selection.
Its initial occupied envelope is roughly 0.700 x 1.235 x 0.836 m. The 40 kg
aspiration remains failed; that aspiration is not substituted for the actual
mass. Exact motor identity and manufactured interfaces remain provisional.

At the proposed 45.5 mm winding radius, vertical 0.5 m/s2 acceleration needs
about 87.60 Nm before losses and rotor acceleration. The ideal 120 Nm command
does not cover the corresponding one-line 45-degree coordinate; the 142 Nm
gearbox screen fails the 60-degree static coordinate. Two-line sharing is
not inferred from halving a number: it still needs actual coupled dynamics.

The initial battery box intersected the torso proxy. Both affected running
missions were stopped with explicit termination receipts. A 126-position
search moved only the battery from `[0, .22, -.20]` to `[0, .30, 0]` m,
preserving the body, straps and all masses. The selected location has 0.04 m
minimum static separating-axis projection clearance in that screen. It does
not establish mounts, wiring or clearance during rotation.

Checkpoints: `482e583a` (whole-package decision), `8f16f4c4` (geometry correction).
Primary artifacts: `work/n10-whole-package-decision-v1` and
`work/n10-battery-layout-v1`.

## 3. Run the coherent package through the reduced mission

The corrected package uses the same rope, rotors, actual saved launch state,
equipment/person masses and two tension-only point straps throughout. The
launcher remains an unselected 500 J force profile and the receiver is an
engineered finite receiver, not an arbitrary wall.

| Scenario | Observed result | What can be credited |
|---|---|---|
| Launch and capture | Retained at about 0.877 s; complete to 2 s | Reduced supported launch; two tolerances checked |
| Guided retrieval/lift/hold | 0.495549 m person rise; complete at 35.18 s after over 10 s isolated hold | Supported one-cell, sealed-air, ideal-actuator witness |
| Guides removed at lift start | Equipment intersects body proxy by 17.08 s, 0.10 s after actual release | Counterexample to treating the supported witness as free wearable motion |

The free-release intersection is reproduced at 1e-7/1e-8 tolerance with 2/1 ms
maximum steps from the same actual 16.98 s checkpoint. Position disagreement
is below 1.32e-11 m and angle-coordinate disagreement below 1.67e-11 rad.
Thus this is not repaired by another tighter-solver run.

The original free diagnostic continues to 32 s and rejects brake handover.
Its approximately 0.10 m final rise and large later rotations are **not**
trusted physical predictions after the first intersection: there is no body-
equipment contact law in that run. The report figure stops the free trace at
the first sampled intersection instead of showing penetration as valid motion.

At release, the supports had been providing approximately **438 N sideways**
and **608 Nm equipment-restraint torque**, plus about **106 Nm person-restraint
torque**. Both vertical cradle forces are zero at that exact instant; the
body later falls back onto its cradle. The two point straps and offset line
pickup do not replace those missing real reactions. The separately developed
eight-branch static harness is not present in this dynamic package.

Checkpoint `fb8d66fa` preserves the actual results and numerical counterexample.
See `docs/n07-continuous-mission.md`, `work/n10-release-load-path-v1` and
`work/n10-released-prefix-check-v1`.

## 4. Physical-detail integration: what is and is not finished

The supported/free comparison identifies a higher-priority physical gap than
another cable-node or brake-temperature refinement: **the actual suspension
load path, harness and body/equipment contact**. An ideal brake or more exact
gas law cannot supply a missing 608 Nm restraint torque. This does not prove
that every redesigned device is impossible; it rejects promoting this reduced
layout as a working free wearable machine.

The following joins remain genuinely open, not relabelled as completed:

1. **Suspension/contact:** put real, inventoried support members and routed
   harness/contact reactions in place of the guides. Reuse the existing
   eight-branch/structure tools but recompute for this package; do not reuse
   their older lighter mass or silently move the person to force balance.
   Check equilibrium, positive strap tensions, line-of-action, clearance and
   support removal before another long mission. A passive contact or rigid
   member must own its force, moment and energy, not be an invisible restraint.
2. **Positive clutch and independent limiter:** the MZ comparator's masses
   and axial rotor inertias are retained, but finite tooth alignment,
   engagement depth, actuator/coil energy, loaded release and failure states
   are not integrated. Zero relative speed alone does not prove tooth engagement.
3. **Moving air:** the completed fixed-housing finite-flow bank and the moving
   sealed-piston reference are different scopes. Variable spatial gas mass,
   intake/exhaust/relief momentum, transfer between separated stores and their
   energy bookkeeping are not yet one free-body operating mission. The small
   initial gas weight (0.699 N) is not a transient recoil bound.
4. **Actual winding/guide route:** the mission uses an equivalent one-cell
   cable and annulus radius, up to 9.03% above the selected single-layer radius.
   The existing detailed route must be compared on body pose, receiver/rope
   peaks, stopping and hold outputs. Its older failed spatial gates remain
   failed; no new full-mesh claim follows from this mission.

It would be counterproductive to describe another collection of component
tests as completion of these joins. The immediate next computer task is the
suspension/contact correction and a fresh release test; full N09/N10/N11 and
the later dual-line mission remain open. No physical-world action is needed
to begin that work. Purchased-part measurements, supplier drawings/ratings,
calibration and physical validation are later evidence boundaries.

## Verification and checkpoint discipline

The current selected mission regression passes **85 tests**, with original
failures retained. Its first attempt exposed nine tests loading an obsolete
source-bound trajectory. The fix constructs explicitly synthetic unit fixtures;
it does not rewrite historical trajectory source hashes. Actual launch and
mission replays are separate from those unit tests.

After promotion, a fresh run again passes all **85 selected mission tests**
in 93.663 s (`work/n10-post-promotion-mission-tests-v1`). A separate bank and
integration receipt passes **30 selected tests** in 26.612 s
(`work/n10-post-promotion-bank-tests-v1`), including all finite-body stores,
energy/mass ownership, optional layouts, strict restart, short-step refinement,
pressure-window reporting and deliberate failure mutations. Both receipts
record unchanged sources, with no failures, errors or skipped tests. This is
selected regression, not the full programme's final acceptance suite.

Other separately scoped receipts cover battery relocation, initial-body
preflight, support-mode removal, strap-force parity and the direct constrained-
reaction calculation. Counts from overlapping receipts are not added into a
fictional full-system total. Every claimed physical result retains its input,
source and restart provenance. The supported refinement/replay seal is a
separate artifact, not implied merely by completion of the first run.
The supported numerical pair shares the identical retained-launch prefix;
launch has a separate tolerance pair whose maximum step was not halved.
This is not two independently refined complete launch-to-hold trajectories.

The completed seal is `work/n10-current-package-seal-v1/summary.json`.
All nine seal checks pass. The supported tighter run completes at 35.18 s,
with 0.495549139683 m rise versus 0.495549139242 m in the normal run.
Full suffix refinement passes; both motion-to-hold and hold-only restarts
reproduce the final physical state and controller exactly. This seals the
reduced supported witness and the retained free-body rejection, not a working
free-body machine or the open joins in step 4.

The [recorded mission comparison](../work/n10-relocated-mission-figure-v4/mission-comparison.png)
shows actual saved body/equipment poses and truncates the free-motion curve
at its first sampled intersection. It is not a separate simulated trajectory.

No supplier contact, purchase, hardware test, real-person safety approval or
arbitrary-wall attachment claim is part of this checkpoint.
