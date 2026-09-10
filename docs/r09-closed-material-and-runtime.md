# R09/R12 closed-material and runtime substep

The **fixed-outlet 0.6 s launch benchmark** now passes its frozen backend,
timestep and mesh checks. This is not completion of R09/R12/R13 or the final
3D machine. The new code remains explicitly experimental under `work/` until
brake/capture/body integration and the public input/restart contracts are sealed.

## What this adds

Free rope is represented by evolving material nodes rather than merely an
extra weight on the projectile. A shared outlet constraint couples payout
acceleration to the first rope element. Stored and free material mass share
one paid-length coordinate. The signed energy exported by the earlier reel
benchmark is now received by a declared conservative material interface.

A separate experiment allows the carrier to translate in three dimensions.
Its mass changes as rope leaves the drum, and its momentum equation contains
the corresponding material reaction. It passes velocity-boost, free-fall and
bidirectional momentum/energy checks. Another experiment joins actual motor
current, compliant gear and a finite clutch to that carrier. These are
component tests: carrier rotation, articulated body, harness, output brake,
capture lifecycle and whole-system faults are not yet joined here.

## Errors found and retained

- The first outlet acceleration formula only matched the payout upwind branch.
  A spatial retrieval perturbation exposed a 0.0024 m/s² error. The corrected
  formula differentiates the actual nodal motion and changing cell width.
- Merely halving a timestep **cap** did not refine the initial launch transient,
  which was controlled by the unchanged Courant bound. Subsequent runs halve
  both quantities. The original cap-only results remain exploratory.
- The first compiled version failed complete-state agreement despite matching
  instantaneous equations closely. A shared-clock, one-ULP perturbation probe
  demonstrated sensitivity in the readable undamped reference as well.
- The reference also reconstructed a short span as `total-(total-paid)` while
  the reel used `paid` directly. Using a local origin for the homogeneous
  instantaneous span evaluation removes that cancellation. It changes no
  force law, viscosity, material flux speed or acceptance threshold.
- Arithmetic order was matched where necessary. The new readable and compiled
  **complete final states agree exactly** at 16 and 32 cells, across 174,385
  and 254,520 steps respectively. The old failed backend runs remain retained.

## Frozen checks and observed results

| Check | Limit | Observed |
|---|---:|---:|
| Compiled/readable complete-state difference | 1e-6 | 0 at both checked meshes |
| Compiled/readable peak tension difference | 1e-5 N | 0 |
| 128-cell timestep: paid / hook position difference | 2 mm each | 0.0047 / 0.0056 mm |
| 128-cell timestep: payout / hook speed difference | 0.01 m/s each | 0.000210 / 0.000193 m/s |
| 64-to-128 mesh: paid / hook position difference | 2 mm each | 0.0346 / 0.0403 mm |
| 64-to-128 mesh: payout / hook speed difference | 0.01 m/s each | 0.00414 / 0.00673 m/s |
| 64-to-128 mesh: peak tension difference | 2 N | 0.00473 N |
| Fine 128-cell maximum numerical energy discrepancy | 0.01 J | 0.00481 J |

These are finite tested comparisons, not a proof of a limiting solution or
physical measurement accuracy. The zero-viscosity internal rope velocities
remain sensitive; that limitation belongs in uncertainty analysis.

The fine 128-cell case has 1,707,754 steps and takes about 477 s on this host,
within the declared 10-minute per-case budget. After compilation warm-up,
the 16/32-cell backend takes about 7.4/19.4 s versus the readable
235.6/383.8 s. A further allocation-only optimization reproduces its preceding
compiled complete states exactly.

![Numerical refinement of the launch endpoint](../work/r09-refinement-v1/convergence.png)

The figure is drawn from saved states and was visually inspected. Its narrow
axes emphasize numerical differences; the displayed digits are not claims
about real apparatus accuracy. Frame and result hashes are retained in
`work/r09-refinement-v1/summary.json` and the underlying campaign reports.

Seventeen focused experiment tests pass in `work/r09-compiled-tests-v2`,
including 72 seeded derivative/energy/momentum/mobility cases through 128
cells and exact owned-length checks. The first expanded test run is retained:
a misplaced test block caused a NameError; correcting its placement changed
no simulation or acceptance limit. These 17 tests are separate from the
earlier 1,407-test repository regression, not added to it as though one fresh
full regression had run.

## Physical boundaries

The conservative outlet transitions between an unstrained annular-storage
approximation and a strained free element. It is not a validated finite
stretching/contact zone, stored-preload model or actual guide-friction law.
Its effect must be bounded or resolved where it changes design decisions.
EA=6000 N, rope density, rotor inertia and other inputs remain provisional.
The matched massless comparator uses the same EA/L potential; comparing
directly with the old fixed-stiffness spring would conflate two changes.

The launch case has no receiver, gravity or person lift. A translating carrier
does not imply articulated-body or harness integration. No supplier rating,
physical safety margin or hardware-use authorization follows from these tests.

Next: add the independent output brake and actual receiver/support/launcher
force callbacks on the same clock, then make the carrier/body/harness reactions
fully shared. The remaining work is still computer-completable at this point.
