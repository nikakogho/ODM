# Finite clutch plus air inventory: actual package consequences

The first explicit combined inventory is **66.74300 kg**, before unresolved
valves/relief/fittings, new shafts/adapters, detailed support structures and
any complete price estimate. This is 120 kg person plus 66.743 kg provisional
equipment, not the earlier 160 kg total illustration. The two bare MZ16D
comparators add 7.98323 kg to the 58.75978 kg air-package snapshot. Old 0.75 kg
support/interface allowances are retained as separate unresolved support parts;
they are not a measured or complete mounting solution. Nothing is added twice.

The proposal preserves each drum and both downstream brake paths, retains
separate torque limiters, and moves both upstream motor/gear/limiter stacks
69 mm axially to accommodate the 87 mm clutch plus support/clearance. A
conservative 136 mm radial envelope includes all torque-arm orientations.
The two clutch inertias remain separately recorded: 0.00213 kg m2 input and
0.00153 kg m2 output. They are **not yet joined** to a finite tooth-clutch
runtime and must not replace the existing friction capacity by assertion.

The v1 equipment AABB screen finds two clutch/belt-guard pairs, one per side.
It is not a clearance pass. An axial relocation past the guard, renewed
oriented-box checks and explicit connecting shaft/support scope are next.
The old global equipment envelope stays unchanged because other components
already set its large extrema; this does not mean the relocation is free.

Reproduce: `python -m work.n10_disconnect_package_candidate --output FRESH`.
Artifacts: `work/n10-disconnect-package-v1`. Three source-bound tests pass
in 1.445 s (`work/n10-disconnect-package-tests-v1`): exact mass addition,
unchanged parent/air state, both rotor records, ordered coaxial geometry,
unchanged upstream relative spacing and invalid/duplicate-input rejection.

The 40 kg equipment target is provisional, not a user-fixed requirement,
but this candidate misses it by a large margin. It is not currently defensible
to describe the catalogue-based package as cheap, compact or wearable-ready.

## Belt-clear v2 proposal

The oriented-box check confirms both v1 conflicts. Moving the clutch beyond
the unchanged belt-guard envelope removes those pairs at the price of a
113 mm total upstream relocation and a new 44 mm bridge span per side.
No new dry-component AABB or oriented-box pair is introduced in this sampled
static pose. The bridge's shaft, bearings, retention and connection mass are
unresolved, not assumed zero in a complete BOM; the 66.743 kg figure remains
an incomplete inventory. The runtime remains unchanged by this proposal.

Reproduce with `--past-belt`; artifacts are `work/n10-disconnect-package-v2`.
Eight selected geometry/inventory checks pass in 2.029 s, with unchanged
sources (`work/n10-disconnect-package-tests-v2`). Both rejected v1 and conditional
v2 are retained. The dimensioned projection uses the actual candidate boxes;
it is not an illustrative compact wearable or a fitted-person clearance pass.
