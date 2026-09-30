# Explicit air package: initial inventory, not a qualified pneumatic assembly

The old 1 kg supply allowance has been replaced in a new candidate by named
tank, buffer, regulator and initial gas owners. Source drawings and current
part data are retained in `work/n10-air-package-sources-v2`. The older family
PDF is dated 2017/05 despite being hosted in a 2020 directory; it must not be
described as a 2020 or 2026 drawing. Current 5 L part mass is cross-checked.

The conservative occupied proxies are 333 x 198 x 164 mm for the 5 L tank
(3.581 kg dry), 242 x 88 x 56 mm for the 0.4 L buffer (0.543 kg dry), and
100 x 120 x 80 mm for the regulator (0.350 kg). The regulator envelope is an
unverified allocation. All use uniform mass/tensor proxies, not measured COM.
The tank's condensate-drain-down mounting restriction remains a real issue
for a rotating wearable; the upright proxy placement does not resolve it.

Twelve placements were screened against the existing equipment bounding
boxes. The selected tank center is [0, 0.1, 0.4] m in the assembly frame.
It adds no new dry-part AABB overlap with non-gas equipment. This does not
qualify hoses, moving clearance, body fit, fittings or mounts. The gas boxes
inside vessels are intentionally excluded from solid interference counts.

With the conservative 4 L tank state at 14 bar gauge and 0.4 L initially
ambient buffer, gas initially totals 0.0713004 kg. The new installed inventory
is 58.75978 kg, an increase of 3.54530 kg. The existing global equipment box
remains about 0.700 x 1.235 x 0.836 m: this is plainly not evidence of a compact
wearable. Valves, relief, fittings, mounts and finite clutch replacement remain
additional; no total-price or complete-BOM claim is made.

## Regeneration and tests

`python -m work.n10_air_package_screen --output FRESH_DIRECTORY` regenerates
the candidate and its explicit initial gas state. Pressure, temperature and
caliper orientation affect that state. Gravity projects through each actual
caliper rotation. A different vessel volume is rejected rather than silently
retaining the old vessel mass. Source-bound v2 results are in
`work/n10-air-package-screen-v2`; v1 is retained as the earlier snapshot.

Nine focused tests pass in 40.622 s with unchanged sources
(`work/n10-air-package-tests-v1`). They check exact-once replacement, unchanged
parent, independent ideal-gas mass changes, pose/gravity regeneration, duplicate
owners, stale geometry, invalid inputs and existing bank input/restart behavior.

N04 explicitly rejects this gas snapshot until variable-mass ownership is joined.
Otherwise its rigid inventory would silently retain vented gas mass. This guard
is deliberate, not a claim that the inventory is already a flowing model.

The 0.4 L package also differs from the 0.2 L common-runtime fault candidate.
Those older trajectories cannot qualify this package. The known hot charging
transient and finite relief/fitting dynamics remain open. Next: determine a
physically explicit charging/heat-transfer envelope, and resolve gas mechanics
before accepting a new free-body mission.
