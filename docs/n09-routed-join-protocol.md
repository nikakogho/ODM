# N09 routed assembly join protocol

This is a continuation of N09, not a new roadmap or a declaration that the
guide component has passed spatial qualification. The next useful join is
the same inventoried guide, actual person/straps and a finite receiver on one
physical state. It must not inherit the fixed-person/fixed-hook supports of
the short wheel-spin probe.

## J1 — fresh supported routed equilibrium

Use the current provisional N04 package plus the explicitly inventoried guide
block/mount. Include gravity, the original strap rest lengths/stiffness and a
100,000 N/m, 100 N s/m finite receiver. Carrier/person transverse position and
attitude are externally guided; their vertical coordinates and all cable-node
coordinates are free. The drum is held by its real brake/clutch ports, with
capacity checked against actual reactions.

Solve for carrier/person vertical position and planar cable shape, then check
the full unlocked three-dimensional acceleration. Check total vertical receiver
reaction against the full installed weight, including stored/deployed rope.
Changing rest lengths, resetting a retained state, or adding a vertical brace
to force an equilibrium is forbidden. Failure requires diagnosis, not a hidden
support. The initialization prototype is
`work/n09_route_development/supported_initial.py`.

This is a **fresh initial-state test**, not a launch continuation. It earns no
capture, mission continuity, free-suspension or fitted-harness claim.

The first 16-local-element initial state is solved at total mass 166.2460 kg.
Its vertical receiver reaction is 1,630.87338 N, differing from total weight
by 5.73e-11 N. Free-coordinate force residual is 5.67e-9 N; the maximum initial
unlocked acceleration is 8.64e-5 in the coordinate's SI units (small-mass cable
coordinates amplify the residual). Actual holding-port selection succeeds.
Receipt: `work/n09-routed-supported-initial16-v1`. The later source-integrity
flag was added after this receipt; do not retrofit that flag into it.

A first 20 ms undisturbed hold completes with unchanged sources, body drifts
below 1.3e-14 m and body speeds below 1.2e-12 m/s. A SciPy BDF internal
subtraction warning was emitted; the returned accepted states and diagnostics
are finite. Retain the warning and check it in the next repeated/refined hold
instead of treating a nominal pass as its resolution. Receipt:
`work/n09-routed-supported-hold16-v1`. This is short initialization stability,
not the full hold duty, a mesh comparison, or retrieval.

The [static saved-state picture](../work/n09-routed-supported-figure-v2/routed-static.png)
shows the load path and local bend. The full views expand horizontal scales
for legibility. Grey equipment boxes are provisional occupied-envelope proxies,
not clearance-qualified solids; no motion animation is synthesized.

The warning was subsequently reproduced independently on the installed SciPy
1.18.0 BDF solver: its initial `D[2:]` scratch storage is uninitialized, and
the first unused high-order difference can subtract a signalling NaN. Poisoning
only that scratch storage reproduces the exact warning at line 421, while
every accepted state/time matches a zero-initialized control exactly.
`work/n09-bdf-scratch-v1` pins the installed implementation and probe hashes.
This diagnoses this warning mechanism; it does not excuse arbitrary numerical
warnings or replace checking actual accepted states.

The shared BDF adapter now initializes only its unused high-order difference
scratch slots deterministically. It does not suppress warnings, edit SciPy,
alter method coefficients or change the physical RHS. Two direct method/event
tests and two block/assembly checks pass. The repeated 20 ms hold at 16 cells,
its tighter-time version, and the 32-cell hold all complete with RuntimeWarnings
treated as errors and unchanged source hashes. Maximum body drift is below
4.8e-13 m and speed below 4.3e-11 m/s; energy discrepancy is at most 1.17e-10 J.
Receipt: `work/n09-routed-supported-hold-v2`; reproduce with
`python -m work.n09_supported_hold_v2` using a fresh output folder. These are
three undisturbed initialization checks, not a general dynamic spatial pass.

## Explicit geometry gaps before calling J2 a physical route

The saved-state conservative screen (`work/n09-routed-clearance-v2`, with
reconstructed-model equality and current geometry-source hashes) finds an
inflated-box intersection with `frame_guards`. That component is a coarse
occupied-envelope/mass proxy, not a specified solid plate; the result requires
an explicit aperture/open-frame layout and swept-clearance check, not an
automatic assertion of collision or an invisible collision exemption.

The configured outlet is 80 mm axially from the drum centre (drum half-width
60 mm) and 100 mm radially from it, versus a 48.798 mm continuous-annulus
radius at this state. It is therefore still a simplified fairlead boundary,
not the actual wound-rope tangent. The path from spool to that boundary,
fleet-angle/level-wind motion, relevant guide masses/reactions and changing
effective radius must be reconciled before claiming a complete physical route.
The current static solution establishes force balance for its declared model,
not manufactured geometry. Fix these joins in the selected layout or compare
a reoriented layout; do not simply lengthen the existing passing trace and
call it a fully realized machine. This is computer/design work, not a human-only
blocker and not a waiver of N09/N03 obligations.

## J2 — hold, disturbance and actual guided retrieval

First integrate an undisturbed hold to expose bad initialization or persistent
constraint drift. Then release/load-transfer the actual shaft ports using the
existing N05 controller mechanism, not imposed body movement. Retain current,
strap/receiver/guide force vectors, guide spin, material length, energy and heat.
Compare a complete useful movement and stop against its temporal/spatial
refinements. Guide-contact spatial/runtime issues remain explicit prerequisites
for claiming qualified motion; a held equilibrium cannot waive them.

## J3 — same-route launch and lifecycle joins

### J2 development event repair (29 September)

The first corrected-radius Radau retrieval reaches 50.38 mm person rise, but
stops at brake zero-slip (5.020001591878707 s) because the inherited explicit
post-event hop is unresolved for the local cable mesh. Energy and source checks
pass; stopping, isolation and holding do not yet complete. Receipt:
`work/n09-routed-retrieval-campaign-v2` (retained, not a pass).

The zero-slip join now uses a same-time, accounted projection of all existing
held ports plus the new zero-slip port, followed by capacity-admissible mode
selection. Two direct event tests and two observer tests pass. Insufficient
capacity is not forced to hold, and the explicit stability guard is unchanged.
The V3 full trajectory and comparisons must validate actual continuation.
This repair does not qualify capacity-release roots or the ideal spool inlet.

The V3 baseline subsequently completes 6.2 s in 552.18 s wall time, with
50.38598 mm person rise, peak motor-current magnitude 51.1947 A and maximum
accounted energy discrepancy 3.73e-9 J. Actual preload passes at 1 s, the brake
zero-slip root occurs at 5.020001591878707 s, and isolation occurs at 5.6 s.
Peak isolated person speed in the short hold is 7.55e-5 m/s. All 621 uniform
samples are present and sources stay unchanged. Its time/mesh comparisons
are still running; this baseline alone is not a numerical qualification seal.

The complete-state checkpoint preserves model/environment, supports, controller
memory, current, all heat and projection work. Twelve focused checkpoint,
comparison, event, observer and finite-geometry tests pass without skips at
unchanged sources (`work/n09-retrieval-support-checks-v1`). A 100 ms isolated
continuation agrees exactly in q/v/current/heat/time with a 40 ms prefix plus
60 ms fresh-process suffix (`work/n09-routed-hold-restart-v1`). This does not
test restart across every phase. A long ideal-inlet hold is deliberately not
run before settling the physical spool route; it earns no long-hold credit.

The [actual saved-state plot](../work/n09-routed-retrieval-figure-v2/motion.png)
shows rise, motor current and resultant loads. It labels the ideal inlet,
external supports and pending numerical comparisons. No synthetic motion is
added. The first figure's footer overlap is retained in V1; V2 is inspected.

Make the finite launcher's loaded geometry agree with the routed cable and
actual material inventory. The current N06 straight uniform initialization is
not valid for a locally refined bent route. Adapt that initializer explicitly,
including the launcher axis and mass/inertia inventory, then check trigger,
payout, capture, keeper, take-up and drive engagement on the same state.
Do not rethread, teleport, or reuse an old passing straight-route receipt.

## J4 — complete distributed mission evidence

Run the whole sequence and numerical/restart/fault comparisons. Reconcile all
remaining N09 obligations, including routed reversal/capacity, guide retention
or escape, local self-contact/clearance, and practical runtime. Only then close
N09 and advance the completed main path to N10. The static and isolated-port
checks are supporting evidence, not substitutes for this sequence.
