# N03 — explicit provisional package and ownership

**30 September audit correction:** the historical launch-work sums below
combine peaks from potentially different times and cannot generally be called
necessary bounds. Rejections based only on that interpretation are withdrawn;
launch feasibility remains unresolved. See [the exact counterexample and
current package audit](n10-launch-mass-rescreen-audit.md).

The direct-winding reference now has an editable 28-component package in
`work/n03-package-v3/package.json`, with an independent mass/COM/tensor audit
and a fresh N02 rescreen using the changed masses. This is a conditional
simulation package, not a fabrication-approved or ergonomically validated kit.

## Quantified changes

- Installed mass is **45.854 kg**, up from the N02 allocation of 43.137 kg.
  The 40 kg aspiration remains failed. No mass has been deleted to force a pass.
- Ownership: equipment 41.654 kg, two projectiles 1.600 kg, rope 0.600 kg,
  person-mounted harness 2.000 kg. These sum exactly to installed mass.
  The dry carrier must not also own those separate projectile/rope/harness masses.
- The aluminium drum's shell/flanges are geometry-derived instead of the old
  0.4 kg allowance. Solid steel brake discs keep their actual rotating inertia;
  caliper mass remains stationary. Hubs/shaft/disconnect mass is explicitly
  allocated, but spin inertia requires a separate bounded input before launch.
- The occupied box-proxy envelope is about **0.726 x 0.800 x 0.570 m**. This
  is bulky; it is not described as a compact wearable. Body/arm/terrain clearance
  and structural mounting remain N11 obligations, with redesign expected.
- V1 retained obvious drum/launcher and disc/projectile intersections and an
  off-axis limiter with no transmission. V3 uses a coaxial torque path and moves
  the launchers clear. Only declared drum/rope and loaded launcher/projectile
  proxy overlaps remain. Box clearance does not prove manufactured fit.

## Architecture and manufacturing boundary

Motor -> gearbox -> torque limiter -> synchronizing disconnect -> winding drum.
The holding brake acts at the drum, downstream of the disconnect. The same rope
and drum persist through launch, capture, synchronization, retrieval and hold.
There is no traction tail-force branch, flaked-store substitution or phase reset.

The two shell/flange drums can be represented as turned aluminium shells and
annular plates with separately supported shafts/hubs. This names plausible
processes, not approved stresses or fabrication instructions. Exact shaft size,
hub engagement, bearing fits, bolt/adapter patterns, level-wind mechanism,
brake mounts, fatigue and release-system details remain required parameters.
The old 8 mm/30 mm/44 mm/10 mm Gemini adapter packet is not accepted as measured.
Model the bought 8/10 mm variants explicitly until identity is supplied; never
export an approved manufacturing drawing from an unresolved variant.

## Launcher reality check

The prior 0.55 kg launcher and 0.45 kg projectile allowances had no demonstrated
connection to the assumed 500 J launch input. The replacement uses **comparison
mass/envelope classes**, 1.5 kg launcher and 0.8 kg projectile, from the indexed
[ResQmax manufacturer specification](https://www.resqmax.com/pdf/TechSpecs/TacticalResQmaxSpecs.pdf).
The direct PDF fetch timed out; these remain comparison bounds, not selection,
verified occupied dimensions, a remote-trigger design or a compatible launch
force history. Published free-line range does not establish performance against
this winding spool. Do not use the inconsistent height conversions in that
indexed table as production dimensions.

A checked [Festo cylinder sheet](https://ftp.festo.com/public/PNEUMATIC/SOFTWARE_SERVICE/DataSheet/EN_GB/1383588.pdf)
illustrates why simply substituting an industrial cylinder is not justified:
4.22 kg product mass, 1.43 kg moving mass and 1.3 J end-position impact limit.
Its theoretical force times stroke is not a usable projectile-energy rating.
It is **not selected as a launcher**.

At the updated mass and 30-degree one-line reference, 15 m/s needs at least
537 J in the current simplified bound and fails the assumed 500 J input.
A separately declared 13 m/s design case needs about 421 J and passes these
necessary bounds except mass. The old 15/20 m/s failures remain. This changes
a candidate command, not a pass threshold. Rope potential energy, air drag,
recoil, pressure/force history and capture timing can still invalidate it.
N06 must run the actual coupled trajectory, not infer capture from this screen.

## Input and verification contract

The package can be supplied via `python -m scripts.n03_package --config PATH
--output FRESH_PATH`. Mass, center, dimensions, orientation and ownership are
explicit per component. Edits recalculate aggregate COM/inertia and clearance
diagnostics. Geometry-derived drum internals are separate from the box proxy;
their full derivation/dependency checks belong in the N04 runtime adapter.

All 28 prices are unquoted. No complete cost, cheapness or supplier-capability
claim is made. The remaining vendor packet needs exact revisions, drawings,
fits, mass/inertia, speed/torque/energy/thermal duty, wear/delay curves, unit/setup
cost and exclusions. Public data collection may continue; no supplier contact
or purchase occurred. Later supplied data replaces assumptions through inputs.

N03 delivers the explicit **conditional simulation reference and comparator**.
It does not close the final BOM, human fit or launcher mechanism qualification.
N04 must reject incompatible ownership/derived inertia and retain these open
fields; it must not silently translate this package into the old 40 kg fixture.

## V4 correction and bounded interface dossier

The V3 launch result is superseded, not qualified: it still used the old
core-shell inertia approximation rather than the newly derived flange inertia.
V4 uses the actual shell/flange axial moment and also bounds the allocated
0.75 kg hub/bearing/disconnect package. Putting its entire mass at the farthest
corner of its 0.10 m square cross-section gives **0.00375 kg m2**; bearings need
not rotate, so this is an intentionally conservative upper bound, not a value
inferred from an unseen drawing. The motor, gearbox and limiter are upstream
of the open disconnect during launch and do not disappear during retrieval.
Their corresponding box-corner bounds are in `inertia-bounds.json`.

| Launch speed | Zero interface inertia, optimistic | Upper interface inertia |
|---|---:|---:|
| 13 m/s | 441.667 J | 617.099 J |
| 15 m/s | 564.699 J | 798.263 J |
| 20 m/s | 949.175 J | 1364.400 J |

All are necessary work screens, not launch trajectories. The 500 J hypothesis
does **not** survive the conservative bound. At 13 m/s its optimistic case
remains available for sensitivity only. N06 must either demonstrate an output
interface with sufficiently low inertia and compatible launch work, or revise
the unbought launch/store/disconnect design and repeat the affected gates.
Simply relabelling 750 J as an available launcher is not an acceptable fix.

The public motor family permits 8/10 mm shaft alternatives; both stay unresolved
until the bought variant is identified. The simulation uses ideal coaxial
connections with explicit compliance/inertia parameters. Vendor questions are:
shaft variant and projection, pilot and hole pattern, output shaft and bearing
load envelope, direction-dependent efficiency, rotating inertia at each port,
disconnect residual drag versus speed, synchronization torque/heat/delay, drum
and disc balance/speed limits, brake fade and release time. None of the old
Gemini dimensions is used as a fabrication datum.

The geometry importer now recomputes shell/flange/disc mass and spin inertia;
the audit rejects stale derived values. Impossible/nonfinite geometry is
rejected. Thirty-six focused contract, bounds and package tests pass at this
checkpoint. N03 has a **bounded conditional model**, not a feasible manufactured
assembly. Launch feasibility remains an explicit N06 decision gate; N04/N05
may test the supported retrieval slice without crediting a successful launch.
