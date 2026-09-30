# Current-package suspension correction

1 October 2026. Simulation-only, conditional candidate. **Not a final wearable
architecture, not a full mission pass, and not a purchase recommendation.**

## What changed and why

The preceding free-body mission failed because its two point straps and
offset cable pickup could not replace the guides' approximately 438 N lateral
force and 608 Nm carrier-restraint torque. The old eight-branch candidate
belonged to a lighter, repositioned layout. It is not silently reused here.

`work/n11_current_suspension.py` instead constructs a fresh input from the
actual 66.743 kg package. It preserves the 120 kg person's position and every
existing component, including the corrected battery location. Eight outward-
running tension-only straps support the actual 122 kg body-plus-harness owner.
Their rest lengths are explicitly designed once for a preloaded equilibrium;
they are not refitted during subsequent motion.

An overhead equivalent pickup lies over the combined suspended payload COM.
Its location is solved including the added frame material and a provisional
0.5 kg pickup allocation. The person is not moved to achieve balance. The
current proposed pickup is approximately `[-0.000153, 0.850, -0.162359]` m
in assembly coordinates. The previous equivalent pickup was approximately
`[-0.172252, 0.060964, 0.237168]` m.

This relocation is consequential: **the actual internal rope redirect from
the existing drum/guide to this new point is not implemented or qualified.**
The following test can establish whether the revised *suspension* is balanced,
not whether the device already owns the required physical routing hardware.

## Explicit mass and geometry

The candidate uses assumed 30 x 30 x 2 mm hollow square member material,
represented by four non-overlapping wall boxes per member, with density
2700 kg/m3. This retains the hollow-section mass and tensor. All these new
components enter the common N04 carrier inertia exactly once.

- Added material and pickup allocation: **9.86882 kg**.
- New equipment total: **76.61182 kg**, still incomplete and unpriced.
- Combined person plus equipment: **196.61182 kg**.
- The frame extends to y = 0.85 m, 0.45 m above the top of the body proxy.
- Side rails are at x = +/-0.34 m. A narrower +/-0.32 m candidate intersects
  the existing disc/frame envelopes and remains rejected.

The added frame is a deliberately explicit diagnostic cost, not an acceptable
lightweight-design result. The 40 kg aspiration is still failed by a wide
margin. Do not keep adding heavy parts and then call the wearable objective
met merely because a numerical test passes.

The initial nonincident capsule check caught side-diagonal/interface crossings.
These were replaced with actual shared junction nodes and connecting member
segments, rather than whitelisting the interference. `v4` passes body/old-
equipment projection screens, straight-strap screens and nonincident member/
strap capsule screens. Incident tube-end trims, joint hardware, finite strap
width at the body, guards and fitted-body clearance remain unresolved.

## Static balance in the actual mechanical equations

The input is evaluated in the existing variational runtime. Only the world
anchor coordinates are fixed; the ideal 145 Nm brake port holds rope length.
There are **no carrier or person position/attitude guides and no cradle**.

At the constructed equilibrium, the largest carrier/person generalized
acceleration is below 2.1e-11, the eight strap tensions are positive, and the
required brake reaction is approximately **95.57 Nm**. A direct KKT solve
agrees with the reduced constraint solve. Internal strap forces conserve total
force and moment. Moving the equivalent pickup back to its old offset
reintroduces a large carrier angular acceleration, as an intentional control.

This is a *new synthetic preloaded equilibrium*, not a continuation of the old
launch/capture/load-transfer trajectory. A new full launch-to-lift run will
still be required once the changed pickup has a physical route and structure.

## Member-only structural screen

`work/n11_current_frame_beam.py` reuses the existing beam solver. It applies
actual strap loads, member gravity and the old carrier's gravity/first moment.
The latter enters through two existing-frame interfaces with an explicit equal
force/moment split. That split is not a verified old-frame load-distribution
model. Assumed rigid joints, E = 69 GPa and Poisson ratio 0.33 remain inputs,
not measured part properties or a rated assembly.

Only the cable pickup node fixes the beam reference. The applied moment about
that node is below 2.6e-10 Nm: no hidden clamp couple balances the package.
The offset-pickup mutation test deliberately fails this condition.

| Proportional load | Peak calculated member stress | Maximum displacement |
|---|---:|---:|
| 1x nominal gravity/strap loads | 82.26 MPa | 4.36 mm |
| 3x the same load pattern | 246.77 MPa | 13.08 mm |

These are **demands, not allowable ratings or safety factors**. The 3x pattern
is not a complete operating/fault envelope. Tube buckling, weld/joint fatigue,
local holes/eyes, old-frame strength, deflected clearance and dynamic frame
compliance remain unqualified. Treating this frame as perfectly rigid in a
motion experiment therefore remains a declared reduction.

## Checks and retained failures

- `work/n11-current-suspension-tests-v2`: 18 selected tests pass. Covers
  ownership, unmoved geometry, force/moment balance, positive tensions, direct
  KKT parity, offset-pickup rejection, narrow-frame rejection, tube inertia,
  segment/box and segment/segment geometry. V1 retains the failed crossing gate.
- `work/n11-current-frame-tests-v1`: two selected tests pass, including exact
  threefold linear beam response and refusal to hide an offset pickup moment.
- Static candidates v1-v3 remain as earlier, less complete or rejected screens.
  Only v4 includes the corrected explicit junctions and all stated gates.
- Release attempt v1 failed before physical advancement because its wrapper
  used the outer observation interval in a stricter restart-step field. The
  corrected field uses the model's bounded transfer step; physical integration
  limits are unchanged.
- Attempt v2 lost its execution session after compilation and left no physical
  receipt. Its cause is unconfirmed and no result is credited.

## Completed local free-suspension tests

`work/n11-current-suspension-release-v3` passes all four paired cases in the
same N04 equations. Only the world anchor is fixed and the ideal brake holds
rope length. No carrier/body restraints or cradle are added. The disturbed
cases start by changing velocity, not by redesigning strap rest lengths.

| Case | Horizon | Initial disturbance | Peak carrier rotation | Peak strap force |
|---|---:|---|---:|---:|
| Equilibrium | 0.2 s | None | 0 degrees | 169.1 N |
| Pitch | 1.0 s | Carrier angular velocity 0.1 rad/s about world x | 0.188 degrees | 208.9 N |
| Roll | 1.0 s | Carrier angular velocity 0.1 rad/s about world z | 0.207 degrees | 219.6 N |
| Sideways | 1.0 s | Carrier velocity +0.05 m/s in world x | 3.134 degrees | 241.5 N |

All eight runs complete with no sampled body/equipment overlap. Each final
0.1 s strict saved-state replay is exactly equal to its original physical
state. Normal/tighter settings are 1e-7/1e-8 tolerance and 2/1 ms maximum
steps; observations are every 20 ms. The largest coordinate disagreement is
1.51e-11 (positions in m, angles in rad), and largest coordinate-rate
disagreement 2.32e-8. Maximum accounted-energy residual is 4.66e-10 J versus
the unchanged 1e-4 J check; peak brake demand is 100.82 Nm versus the assumed
145 Nm ideal capacity. Producing sources remain unchanged.

This removes the old immediate failure in a *different, synthetic preloaded
candidate*. It does not repair the old trajectory retroactively, establish a
working launch-to-hold transfer, qualify real brake actuation or prove global
stability/fault tolerance. The finite-flow bank is still not joined here.

The independent sampled margin review,
`work/n11-current-release-clearance-v1`, finds a minimum separating-axis
projection margin of **3.17797 mm** at 0.16 s in the pitch case, between the
body and `left_caliper_0.145`. The equilibrium margin there is only 3.8192 mm.
This is a box-proxy separating-axis margin, not an exact anatomical gap or
continuous collision-detection result. It is smaller than the separate
4.36 mm maximum static beam deflection. Those quantities concern different
locations/load-path reductions, so their comparison does **not** prove a
specific collision. It does mean that nominal rigid-body nonintersection
cannot credibly qualify deflected clearance. **Do not promote this candidate
to a final machine or an adequate wearable layout.**

## Local conservative modes

`work/n11-current-suspension-modes-v1` differentiates the actual generalized
forces with paid length braked and only the world anchor fixed. Both carrier
and person retain their degrees of freedom. Two finite-difference steps agree
to 1.33e-6 in squared modal frequency; reciprocal-tangent and nonnegative-mode
screens pass. The two near-zero values (about +/-1.9e-8 per s2) are numerical
neutral modes, not demonstrated damping or return to a unique pose. The lowest
positive squared frequencies are approximately 6.39 and 6.58 per s2, implying
roughly 2.5 s oscillation periods. A one-second disturbance test is therefore
only a local smoke test, not a long-period/endurance qualification.

The [orthographic geometry figure](../work/n11-current-suspension-figure-v2/suspension-geometry.png)
uses actual input positions. Red marks the old pickup, purple the new
equivalent pickup and its line above the COM. Blue shows new frame centre
lines and green the eight straps; projected overlaps do not by themselves
indicate a 3D intersection. Both projections use the same vertical scale.

## Remaining gates

1. Do not select this heavy frame merely because the local test passes.
   Compare a simpler load path, explicit changes to hardware/body relative
   placement and permitted suspended inclination. Upright suspension is a
   design choice, not permission to grow an unlimited overhead cage.
   Give the near-body caliper geometry an explicit clearance allowance and
   evaluate it under compliance; the present 3 mm-scale margin is unresolved.
2. Resolve the physical cable redirect, its forces, support and inventory
   for the candidate that survives that comparison. Reassess size and mass
   before promoting it to another complete mission. Long rigid-frame runs
   would not settle the unresolved structural/clearance question.
3. Qualify actual frame/joints and compliance/clearance, including the existing
   hardware interfaces and harness/body interaction.
4. Rerun launch, capture, load transfer, retrieval, stop and hold with the new
   coherent configuration; then complete finite clutch, moving air and cable
   fidelity joins. Previous supported or component passes are not inherited.

No human-only blocker has been reached. No hardware, supplier or purchasing
action occurred.
