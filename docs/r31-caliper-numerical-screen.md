# Tested nominal disc-caliper wear screen

This implements the arithmetic behind the lighter-brake catalogue review.
It is not a selected brake, minimum rating or human-use qualification.

The explicit SI input `simulation/configs/pfs47-catalogue-screen.json` retains
the manufacturer drawing's total-pad-wear / tangential-force nodes and the
brochure's rounded caliper mass, with source URLs and SHA256 hashes. The
runner refuses missing or changed original PDFs before creating output.
It does not claim hashes establish authenticity or application suitability.

Torque is tangential force times effective braking radius, not outer disc
radius. The published tangential force already includes nominal friction;
the implementation neither applies that coefficient twice nor adds another
factor of two for the two pads. Friction sensitivity scales relative to the
published 0.45 coefficient. Linear interpolation between wear nodes is an
explicit unvalidated assumption; wear extrapolation is refused.

`work/r31-caliper-screen-tests-v1` passes **12 tests**, zero failures/errors/
skips, with frozen sources in 0.414 s. Tests include independent imperial/SI
torque oracles at every drawing node; reference versus reduced friction;
zero friction and fully worn limits; a 101-point monotonic wear sweep;
nonphysical/boolean/nonfinite/overflow refusals; document strictness; actual
catalogue-unit conversions; immutable existing output; and source-hash refusal.

`work/r31-light-caliper-torque-wear-v1` completes a 12-case screen over 8/10-inch
discs, total wear 0/0.06/0.12 inches, and friction 0.45/0.30 against an
**assumed 150 N m nominal demand**. Only three combinations meet that demand:
8-inch fresh at 0.45, and 10-inch at 0 or 0.06-inch wear at 0.45. Nine
countercases fail. The report deliberately separates `audit_completed` from
`nominal_demand_met` and keeps `hardware_qualified` false in every case.

The 0.30 friction case is a sensitivity assumption, not a guaranteed wet or
contaminated coefficient. No safety factor, minimum torque tolerance, cyclic
life, brake energy, air release/vent dynamics, disc/mount stress or package
fit is established. Caliper count scales nominal torque and caliper-only
mass, not a complete assembly inventory or redundancy qualification.

These files and tests were developed in the existing isolated checkout while
the main 50 ms-input full regression had frozen sources. The main regression
does not include this later standalone screen; its focused receipt is separate.

Next: carry an explicitly selected wear/friction/capacity envelope into the
actual brake-load-transfer fault campaign, without copying the other brake's
catalogue timing or treating nominal torque as a guaranteed lower bound.
