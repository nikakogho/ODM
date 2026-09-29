# N06 — same-store launch, payout and capture (sealed reduced checkpoint)

## Question and bounded investigation

Can the selected direct-winding store launch a projectile to the declared
8 m engineered receiver, retain it, and stop payout without changing cable
inventory, removing output inertia, teleporting the projectile or resetting
energy? Use the existing N04/N05 state and equations. Ten-minute exploratory
case and thirty-minute numerical-investigation review budgets apply.

This checkpoint is not a proof of arbitrary-wall attachment or a selected
commercial launcher. The first scenario has an explicit bench holding the
carrier/person and a free 3D point projectile. A separate zero-external-force
test checks recoil and total linear momentum when that bench is removed.

## Provisional physical inputs

- Same N03 mass inventory, drum/disc/inertia and 20 m moving-material store.
  The other line and projectile remain stowed. Total mass is 165.854 kg.
- The loaded active projectile is at its package coordinate. The provisional
  final fairlead is moved behind it; this changed cable route is explicit in
  the scenario input, not silently copied from the N05 vertical fixture.
  Internal routing/clearance and finite fairlead detail are not yet qualified.
- A 500 J, 0.40 m-stroke equivalent conservative compression spring provides
  a finite force history (2,500 N initial force). Its force and moment act
  equally and oppositely on projectile/carrier. It disengages at first exit.
  This is a **conditional actuator demand**, not evidence that the allocated
  1.5 kg launcher contains such a spring or delivers this work. N15 must revisit
  actual mechanism, mass and achievable force/work together.
- Air drag and smooth passive payout drag are explicit; a finite end buffer
  stores and dissipates work before the rope inventory boundary. No claim of
  a manufactured end termination or rated impact absorber is made.
- The receiver has a finite aperture, compliant one-sided entry bumper,
  keeper delay, finite retention force and depth. Before keeper engagement it
  cannot pull the projectile back into the receiver. Retention begins at the
  actual current position with zero new spring preload and unchanged velocity.
  This is a point/bumper/keeper reduction, not resolved hook geometry/contact.
- After retention, a declared delayed brake ramp stops the drum. The clutch
  remains open; motor/gear inertia is not spuriously accelerated during payout.

The one-cell cable can carry axial stretch but cannot represent a slack loop's
shape. Paid length greater than straight separation is retained as slack,
not rendered or claimed as a resolved sag shape. N08/N09 must qualify its
engineering consequences and the required distributed 3D material dynamics.

## Retained counterexamples and fixes

1. Probe V1 ran 0.3 s correctly but had not reached the receiver; its requested
   hit outcome is false. A short probe is not a complete mission.
2. Hit V1 reached the receiver at 0.670847 s, then encountered a zero-length
   quadrature interval. A root at the initial state has zero integrated heat;
   the adapter now handles that exactly. The rebound root also distinguishes
   forward entry from actual outward motion when positions round to the plane.
3. Hit V2 retained the projectile, then rejected a brake interval because its
   independently integrated heat disagreed with the solver ledger. The same
   threshold is retained; V3 retries a smaller interval from unchanged state.
   Rejected attempts are recorded. No failed state is accepted.
4. During diagnosis, an apparent recursion-budget bug was checked and rejected:
   the passive quadrature helper counts upward from zero and its existing tests
   pass. That helper was not changed to bypass these failures.

## Retained intermediate results

Hit V3 completes 2 s: entry at 0.670847 s, keeper at 0.678847 s, drum stop at
0.749025 s. The final paid length is 10.782863 m, while the retained projectile
height is about 8.12537 m. Thus significant slack remains. N07 must recover it
through actual winding and load transfer, not replace the state with N05's
preattached equilibrium. Maximum accounted-energy error is 6.37e-6 J versus
the 0.005001 J declared gate. Wall time is about 49 s including compilation.

Miss V1 and delayed-keeper V1 complete 2 s with the expected missed/rebounded
outcomes. Both retain their finite-capacity stop/recoil dynamics and recorded
numerical rejections. Early command loss leaves the charged launcher latched.
These outcomes are not fault-safe hardware claims.

## Final qualification

`work/n06-qualification-v2` runs 61 focused tests, seven scenario cases and a
finer nominal run. All pass within their stated numerical/outcome scope, with
unchanged physics sources, in 206.16 s including first compilation. Four further
geometry/export tests pass; they are not counted as physics tests.

The final brake command has its own 5 ms sample clock. Numerical retries do
not change that physical command schedule. This supersedes V3's solver-grid-
dependent ramp: final nominal paid length is now **10.689014 m**, separation
**8.485369 m**, leaving **2.203645 m excess material**. Drum stop is at 0.742164 s.
Accepted-step/midpoint peak cable tension is 3819.864 N and peak combined
receiver force 934.056 N. These are not qualified manufactured ratings.

| Case | Recorded outcome |
|---|---|
| Hit | Finite capture and drum stop; retained at 2 s; substantial slack remains |
| Miss | 0.20 m radial miss; no attachment or load transfer |
| Late keeper | Rebounds before keeper; no attachment |
| Weak receiver | Fails immediately at keeper engagement; no false retention |
| Lost pre-trigger command | Projectile stays latched; no launch |
| Interrupted payout | Brake physically absorbs work; projectile fails to reach receiver |
| Two-metre line | Finite end buffer engages and rebounds; inventory is never extended to fake a hit |

The final edge audit found that an overload can already exist at engagement,
so a crossing-only root is insufficient. Both immediate and subsequent combined
receiver-force overloads are now checked. Failure consumes the massless
attachment's stored energy in an explicit fully dissipative failure ledger
(13.31 J in the weak case), preserving coordinates/velocities. That constitutive
reduction is not a measured fracture law or resolved rupture recoil model.

`work/n06-seal-v2` passes event-boundary state, peak-output and event-time
refinement. Peak tension differs by 0.810 N, maximum event-time difference is
7.82e-8 s. Two separate-process continuations from entry and keeper boundaries
reproduce the final mechanical/circuit state and phase memory exactly. The
runtime state is the same N04/N05 type, with its mass/material/rotor ownership
unchanged; it is not an alternate animation model.

`work/n06-replay-v3/replay.html` has all seven outcomes. Browser checks verified
the nominal final numbers, failed-retention phase, readable receiver close-up,
fixed support and explicit unresolved-slack warning. Unsupported receiver
orientations are rejected by this reduced viewer rather than misdrawn. General
editable 3D views remain N17. The whole run does not qualify arbitrary cable
curvature, waveform peaks, body/obstacle collision or actual launcher hardware.

N06 is complete within this conditional reduced scope. N07 must now perform
continuous synchronization, slack recovery, weight transfer, retrieve/stop/hold
from this actual state and clock. It must not replace it with N05 equilibrium.
