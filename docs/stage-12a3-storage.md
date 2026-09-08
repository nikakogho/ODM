# Stage 12A-3: finite material-storage checkpoint

## Completed scope

The cable inventory is now a finite set of immutable material parcels. Moving
two cuts partitions it into upstream storage, active span and downstream
storage. Fractional-cell cuts integrate the appropriate parcel fractions.
Every transfer returns all six inventory changes: mass, three momenta,
strain energy and kinetic inventory. The three partitions sum to the same
finite total through payout, retrieval, reversal and stops.

The default campaign uses a **toy** 4 m inventory and 0.8 kg total mass, not
selected hardware. Both total length and parcel properties are inputs. One
storage partition may be empty; two named storage partitions do not mandate
two physical reels. Their physical locations will belong to the coupled model.

Overpayout, reversed cuts, negative coordinates and nonfinite inputs are
rejected atomically. No clipping silently creates a successful motion. An
empty active inventory is allowed for bookkeeping, but is not a valid taut
load-bearing cable state; a future mechanical solver must handle that event.

## Why this is a separate implementation

The earlier transport operator accepts a supplied inlet state and returns its
boundary ledger. It cannot by itself know how much cable exists on the reel.
This module provides the finite material ownership layer needed to close
that accounting. It retains parcel identity instead of successively mixing
inventories merely because the bookkeeping cut crossed a cell boundary.

It is not yet wired to the transport operator or the force integrator. Moving
a cut here is **reclassification**, not physical acceleration or deformation.
The same parcel retains the same velocity and strain-energy inventory. Real
storage changes curvature, velocity and strain and has rotational energy;
those changes must be supplied by force/work evolution, not fabricated by
this inventory routine.

## Save/resume and tests

Snapshots include all parcels, reference cell size and active cuts, a strict
schema version and a canonical-payload SHA-256 checksum. Corruption and
unrecognized fields are rejected. The checksum is an integrity check, not
authentication or source-code compatibility proof. It does not replace the
eventual integrated timeline's source-bound restart contract.

Ten focused tests cover fractional cuts, empty/full spans, random conservation,
reversals, parcel identity, exact JSON restarts, invalid snapshots, overpayout,
no-motion equivalence and uniform-mesh refinement invariance.

An initial test wrongly required arithmetic-derived zero unresolved kinetic
inventory to be bit-exact. Floating-point cancellation in unchanged initial
parcels produced tiny residuals. The corrected test retains exact parcel
identity and bounds that arithmetic residual by 1e-14 J; no mechanics or
inventories were modified to hide the discrepancy.

The campaign uses 10,000 randomized cut changes, 200 JSON restarts, 200
deliberate overpayout attempts and an exact return to the original partition.
It freezes a 1e-10 per-component SI ledger bound and saves results under
`simulation/results/stage_12a3/storage/summary.json`.

All five campaign gates passed. The maximum accumulated per-component
inventory-ledger residual was 3.13e-15 in its corresponding SI units. Every
restart and return to the original material partition matched exactly.

Full repository regression passed **735 tests** in 320.4 seconds, with exact
test-ID coverage, zero failures/errors/skips and no source changes during
the run. Logs and source hashes are under
`simulation/results/stage_12a3/storage_verification/`. The prior transport
checkpoint separately passed its 725-test full regression before this module
was added.

A further 5,000 seeded instantaneous checks compare moving-cut mass,
momentum and total kinetic-plus-strain-energy flux against central differences
of the finite inventory integral. Maximum normalized mismatch was 4.65e-10,
below the frozen 1e-8 gate. These use cuts away from parcel discontinuities;
the separate boundary-crossing and randomized partition tests cover finite
crossings. This checks port/ledger compatibility, not force evolution.

### Bridge to the earlier reduced model

A separate 5,000-case seeded check recovers the Stage 12A-2 elastic
cable-plus-termination energy rate from the moving-cut ports. For rope stretch
`lambda = 1 + T/EA`, payout at a stationary lower cut gives material speed
`lambda * Ldot`, not just `Ldot`. The upper rope endpoint speed subtracts
the termination's extension rate from the body-endpoint speed. Adding the
termination energy derivative recovers the total reduced stored-energy rate.

This explicitly checks the **massless, undamped, taut limit**, removing
kinetic flux when taking that limit rather than silently dropping strain
flux. The maximum normalized rate discrepancy was 1.18e-13. An independent
central difference of rope and termination energy agreed to 1.99e-8, within
the frozen 1e-7 bound. Results are in `storage/reduced-limit.json`.

The transport formulation therefore contains the earlier moving-length
energy correction in this limit. It must not receive that old correction a
second time. This identity is not yet a dynamic equivalence test and says
nothing about slack, distributed inertia, viscosity or remap error.

## What remains next

The next substantive step is **geometry-compatible elastic payout**, not more
inventory counters. It must combine material transport with force evolution,
keep strain reconstructed from geometry consistent with elastic energy,
bound numerical mixing and splitting error, and recover the fixed-material
dynamic benchmark when payout is zero. It also needs mechanical handling of
storage exhaustion rather than merely an exception.

Then connect finite storage motion and guide/termination/drive work ports,
including changing spool inertia and housing reactions where modeled. The
steady guide balance is a required-load benchmark, not a dynamic friction
closure. Main-timeline integration, harness feedback and empirical validation
remain open. No new physics has been enabled in the person/drive timeline.

## Reproduction

```powershell
python -m unittest simulation.tests.test_stage12a3_storage -v
python simulation/scripts/run_stage12a3_storage.py
python simulation/scripts/check_stage12a3_reduced_limit.py
python simulation/scripts/check_stage12a3_storage_flux.py
python simulation/scripts/run_parallel_regression.py --output simulation/results/stage_12a3/storage_verification --workers 4
```
