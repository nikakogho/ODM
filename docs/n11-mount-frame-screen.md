# N11 early dependency: explicit mounting members

This is not N11 completion, a manufactured-frame design, a dynamic harness
qualification or permission for human use. It replaces unconnected ideal
eyes with a concrete **screening topology** so mass/clearance/compliance costs
are visible before further free-body runs.

## Geometry and reused model

The conditional route uses eye half-spacing 0.22 m and drum half-spacing
0.36 m. Side rails/rungs, side diagonals and rear cross-members connect the
eight ideal strap eyes to two explicit interfaces on the existing upper
crossbar. The Stage 9B-2 three-dimensional beam model is reused. All joints
are ideal rigid joints; both interfaces are explicitly clamped. Consequently
this is a **subassembly** test, not whole-device equilibrium or a qualification
of the old crossbar. Cable/equipment forces are not newly applied to this
subassembly: it carries the person/harness strap loads plus its own weight.

Inputs are sharp-corner square tubes with 2 mm wall, assumed E=69 GPa,
Poisson ratio 0.33 and density 2700 kg/m³. These are sensitivity/design input
classes, not a purchased alloy, weld or supplier rating. Loads at 1x and 3x
are explicit comparison cases, not a safety-factor certification.

## Saved results

| Tube width | Member mass | 1x maximum displacement | 1x nominal stress | 3x maximum displacement | 3x nominal stress |
|---|---:|---:|---:|---:|---:|
| 20 mm | 3.245 kg | 2.000 mm | 57.55 MPa | 6.000 mm | 172.66 MPa |
| 25 mm | 4.146 kg | 0.975 mm | 35.31 MPa | 2.924 mm | 105.94 MPa |

`work/n11-mount-frame-screen-v2` retains full node/member/load/response data.
Neither candidate has an unintended member/body/equipment intersection in
the declared conservative capsule-versus-box proxy screen. Only the two
identified connection members on each side may enter the intended crossbar.
This does not establish member/member, tube-end trim, joint, strap/member,
articulation or moving-rope clearance.

V1 is retained as rejected. It has an unsplit top rung crossing the old
crossbar plus an overlapping connection member, and lacks rear triangulation.
V2 fixes that topology and adds the rear load path. Its improvement cannot be
attributed to bracing alone while ignoring the topology correction.

Five focused tests pass: member ownership and total applied weight, explicit
screen boundaries, 3x linear response, analytical cantilever agreement and
mass/stiffness response to changed section dimensions. These are verification
of the calculation, not independent measurements of hardware.

## What this still costs and does not solve

- The 3.245/4.146 kg is member-length material accounting, not a complete
  installed mount. Tube ends/junction volumes, strap eyes, joint hardware,
  brackets and guards need explicit geometry and mass. Do not silently add
  an unpriced miscellaneous bucket or call this a complete BOM.
- The current equipment package already exceeds the provisional 40 kg target.
  Additional members worsen that discrepancy; a lower-mass complete design
  remains an N15 feasibility question, not a successful lightweight prototype.
- Clamped interfaces must be replaced by the actual old/new crossbar,
  equipment mounts and joint compliance/load transfer for the structural join.
- The body remains a rigid box with ideal attached strap nodes. Fitted routed
  webbing, distributed body contact and articulated posture are not present.
- New mass changes carrier COM/inertia and line-load balance. Old trajectories
  and the previously balanced two-line statics do not qualify this heavier
  geometry. No dynamic candidate input has been silently updated.

The saved figure in `work/n11-mount-figure-v1` uses the actual input/node
coordinates in orthographic projections. Projected overlaps are not evidence
of 3D penetration. It is not a motion replay or a picture of finished hardware.

## Strap/member audit and offset-frame candidate

The subsequent finite-segment capsule check rejects the nominal V2 frame:
six nonincident strap/frame pairs overlap. The closest centreline distances
are 15.6–20.0 mm, below the combined circumscribed 20 mm tube radius and
declared 25 mm strap screening radius. This is a conservative geometry
screen, not a simulated ribbon or measured contact. No frame/frame
nonincident overlap is found in that original candidate. Four geometric
tests include an independent bounded-optimization comparison.

Simply moving rails outward to x=+/-0.27 m is also rejected: it creates
disc-envelope intersections and rear-junction conflicts. That receipt is
retained at `work/n11-member-clearance-offset-v1`.

The revised candidate keeps the body-relative strap pickups and rest lengths,
adds eight explicit eye standoffs, places the side rails at x=+/-0.27 m,
moves the rear frame plane 60 mm farther behind the body, and widens the
drum half-spacing from 0.36 to 0.40 m. In
`work/n11-member-clearance-offset-v3`, there are no nonincident capsule or
equipment/body proxy intersections. The source-bound input and statics are
saved with the result. Earlier offset V2 has the same calculation but a less
complete source manifest; V3 is the retained complete-manifest receipt.

The frame member material mass is now 3.70965 kg before joints/fittings;
nominal ideal-clamp deflection is 1.80435 mm. These are not complete installed
mass or load-rating results. Eighty-four incident pair combinations identify
unresolved actual joint/eye geometry, not 84 independently validated joints.
Full moving clearance, articulated fit, and the complete assembly load path
remain open. No old dynamic trajectory has been updated or credited to it.

The first 13-test offset regression retains one failed absolute-eye-location
assertion: the existing package builder recomputes a provisional fore/aft
body location when package width changes, shifting the body and all eyes
by 0.184675 mm. That is **not** identical assembly-frame geometry. The corrected
test checks the intended unchanged body-relative pickups and physical strap
rest lengths; it does not hide this layout change or claim identical balance.
Adding the new frame mass still requires fresh whole-assembly equilibrium.

The updated, visually checked figure is `work/n11-offset-mount-figure-v1/mount.png`.
The corrected focused regression at `work/n11-offset-frame-regression-v2`
passes all 13 selected checks with unchanged sources; the failed V1 receipt
is retained separately.
