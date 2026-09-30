# Loaded swivel equilibrium and first disturbance

## What passed

`work/n09-swivel-loaded-initial-v2/summary.json` is a fresh equilibrium of the
55.21448 kg provisional equipment plus 120 kg person. Its finite receiver,
all cable nodes, carrier/person vertical motion and yaw are solved together.
Carrier/person transverse positions and attitudes have explicit supports;
material is brake-held and the drive is isolated with its clutch open.

- Receiver vertical force: 1718.85401 N; weight mismatch 8.0e-11 N.
- Actual brake reaction: -76.59881 N m versus the provisional 145 N m limit.
- Maximum scaled force residual: 2.15e-9 N. Yaw torque uses a 30 mm conversion.
- Maximum unrestricted acceleration: 6.20e-5 versus the declared 1e-4 gate.
- Equilibrium yaw: effectively zero, **not constrained** to zero.
- Compilation: 120.33 s; equilibrium solve: under one second after compilation.

V1 had the same physical equilibrium but inconsistent hybrid metadata (both
held versus open clutch). It is retained, not imported. V2 has `(2,0)` and
`brake` consistently; source and exact model/config checks guard loading.

`work/n09-swivel-loaded-probe-v1/stability.json` includes a full numerical
conservative stiffness in all free translations plus yaw. It does not reuse
the constant-mass/yawless tangent. The lowest frequency is 1.57199 Hz; no
negative eigenvalue was found. Halving the derivative step changes the lowest
five eigenvalues by at most 9.80e-9 relative. Stiffness asymmetry is 6.34e-11;
three independently differenced energy curvatures pass their declared gates.
This is supported local stability, not finite-disturbance retention or
free-suspended whole-body stability.

`work/n09-swivel-loaded-tests-v1`: 9 focused checks pass, no errors/skips,
sources unchanged. They include explicit support/mode boundaries, translated
geometry, source-receipt rejection and the owned-package checks.

## Motion remains unqualified

The initial 1 rad/s yaw impulse probe requests 20 ms with the existing common
Radau adapter and full physical finite-difference Jacobian. The first 1e-7
case exhausts its unchanged 120 s budget at internal trial time 1.20712 ms
after 32,186 mechanics evaluations. No interval or independent heat ledger
was accepted; no tighter case is run. The initial energy and final clock
remain at the start, not at that internal trial time.

Next is a bounded solver-forensics comparison, not an automatic tolerance
sweep, added damping or removal of yaw. The missing keeper/joint design and
slack qualification remain separate obligations. N09 remains open.

## View

![Source-bound side and end views](../work/n09-swivel-package-figure-v1/assembly.png)

The figure uses the saved equilibrium and actual component transforms. The
purple areas are projected pivot/bearing envelopes (including hollow parts),
not a filled shaft blocking the rope. Red is the computed rope centreline;
green is the actual sheave profile envelope. Overlapping projections are not
necessarily overlapping solids. Joint completion and keeper are not shown as
finished hardware. The figure was rendered and visually inspected.
