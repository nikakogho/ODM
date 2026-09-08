# R13 reserve-stop trajectory substep — not a complete inventory seal

The powered shared-clock path now supports declared operating reserve limits
strictly inside geometric winding capacity. Lower-limit crossings are localized
including internal RK stages; the coupled body/material/guide impulse is applied
at that clock. Zero restitution adds a stored-length hold constraint to the
same acceleration/traction solve. Its force cannot pull in the wrong unilateral
direction; a release removes the constraint. A finite restitution can rebound
into the operating range.

Inventory mode, impulse events, unresolved loss and numerical boundary work are
source/configuration-bound restart state. Contact modes are reselected after
impact. Tiny boundary-position work is computed from mechanical energy alone
so unchanged large battery stores do not erase it through cancellation.
Impulse constraint-defect work is numerical, not a named physical heat source.
Simultaneous inventory/contact/electrical brackets remain explicitly guarded.

## Evidence

Twenty-six focused tests passed. The nine-run bounded campaign covers lower-
reserve hold, lower-reserve rebound, and release from an initially held upper
limit, at 2/1/0.5 microsecond timesteps over 10 microseconds. All seven bounded
gates pass, including exact restarts. Maximum packed-state refinement difference
is 2.13e-14; maximum energy error is 1.16e-10 J; numerical boundary work is below
7.1e-16 J. These are short soft-material references, not usable-duration stops.

Full regression passed **1,051 tests**, exact test IDs, unchanged inputs, no
failures/errors/skips, in 336.6 s (`full-verification/regression.json`).

## Explicit unresolved case

An abrupt upper-limit impact at +0.1 m/s is rejected: the current retained-guide
ideal impulse has no passive admissible solution. That rejected case is saved,
not counted as a successful full-retrieval stop. The report deliberately sets
`full_inventory_integration_complete: false` and `R13_complete: false`.

This does not prove that a real full-retrieval stop is impossible. It means this
instantaneous retained-contact idealization is inadequate for that case. A
finite-duration controlled/braked or physically compliant stop, with appropriate
reserve, contact behavior and stiffness resolution, remains required. Do not
increase contact adhesion or relabel geometric failure as a completed stop.

![Saved samples and event times](../simulation/results/r13d-finite-inventory/campaign/reserve-events-sampled.png)
