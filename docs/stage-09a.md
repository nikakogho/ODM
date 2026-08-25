# Stage 9A — parameterized 3D human/harness geometry

## Decision

**Development gate passed: 17/17 checks.** Stage 9A is a static geometry and
interface result. It does not validate harness fit, body pressure, injury risk,
component strength, human lifting, or real hardware.

The canonical run is
`simulation/results/stage_09a/candidate_parameterized_harness_3d`. The source
of truth is the model result; the interactive view is an explanation of its
saved geometry.

## Plain-language model

The prior dynamics had four load points: an upper and lower point on the left,
and the same on the right. Each cable acted at an invisible weighted point
between its upper and lower points. That was enough for the two-rigid-body
dynamics but not enough to inspect a harness.

Stage 9A places those points in two editable harness frames:

```text
left cable                    right cable
    |                             |
 connector                    connector       derived cable points
   /   \                       /   \
55%   45%                    55%   45%        force split
 |      |                     |      |
upper  lower                 upper  lower      four inherited load nodes
 |      |                     |      |
torso  pelvis                torso  pelvis     existing two rigid bodies
```

The connectors are weighted centroids using the same 55/45 fraction as the
force split. This makes the detailed nodes produce exactly the same total force
and moment as the sealed reduced model. The other visible chest, waist,
shoulder and leg paths are geometric routes only.

## Inputs and coordinate frames

- World axes are `+x` person-right, `+y` up and `+z` forward toward the wall.
- The sealed I2-2C upper/lower body poses are imported without changing any
  runtime field or the absolute clock.
- `torso_harness` and `pelvis_harness` have editable origins, orientations and
  fit half-dimensions relative to their parent bodies.
- Every harness node is a normalized coordinate in one of those frames, so
  frame dimensions and offsets update the complete geometry from JSON.
- The provisional mass allocation is explicitly 120 kg person plus 40 kg
  carried system. Its upper/lower regional allocation exactly preserves the
  inherited 82/78 kg dynamic bodies.
- 55 measurements have units and declared source records. All present body and
  harness measurements are Grade D development inputs until replaced.

The top-level height, breadth and depth fields identify the intended load case.
The actual geometry is controlled by the body-proxy, frame and node dimensions;
there is no hidden anthropometric scaling law. When exact measurements arrive,
those explicit geometry fields must be populated or a separately tested
anthropometric mapping must be introduced.

## Geometry represented now

- torso, head, both arms, pelvis and both legs as visible proxies;
- two harness fit frames and 24 explicit landmarks;
- chest and waist loops, two leg loops, two shoulder routes, a torso bridge and
  two load bridles;
- two derived cable connectors;
- saved world, parent-body and harness-frame coordinates;
- static cable load mapping from the sealed I2-2C state.

The visible head, arms and legs are **not** independently simulated yet. They
are attached to the existing upper or lower rigid assembly. This distinction is
shown in the visualization and must remain explicit until the articulated-body
upgrade.

## Verification result

| Check | Result |
|---|---:|
| I2-2C runtime import error | 0 |
| local/world/local round-trip error | `4.59e-16 m` |
| declared left/right mirror error | 0 m |
| connector-to-inherited-fairlead error | 0 m |
| distributed-force closure | 0 N |
| distributed-moment closure | `3.22e-13 N m` |
| shortest route segment | `0.1360 m` |
| acceptance | 17/17 pass |

An arbitrary 3D rotation and translation preserves every route length and
rotates force/moment vectors covariantly within the declared numerical gates.
The 90% and 110% fit variants change route geometry in the expected order, and
50 mm forward/right frame shifts move the cable connectors without code edits.
Each edit correctly invalidates the old fairlead geometry and is marked as
requiring a new dynamics run; the sealed nominal trajectory is never relabeled
as a result for changed geometry.

An additional 81-case sweep covers independent torso and pelvis scales from
75% to 125% and common `x/z` placement shifts from -100 to +100 mm. All
coordinates remain finite, worst transform round-trip error is `4.95e-16 m`,
worst force closure is `0 N`, worst moment closure is `7.41e-13 N m`, and the
shortest route segment remains `0.1129 m`.

## Tests and deliberate invalid cases

The Stage 9A focused suite checks:

- exact checkpoint lineage and no runtime advance;
- total and upper/lower mass preservation;
- units and source resolution for every parsed measurement;
- exact recovery of the four inherited local load coordinates;
- frame transform round trips and declared mirror pairs;
- connector, force and moment equivalence;
- route connectivity, categories and nonzero segments;
- rigid-transform invariance/covariance;
- JSON-only size and placement response;
- 81 extreme fit/placement combinations and stale-dynamics invalidation;
- rejection of an unknown source and a non-unit frame quaternion;
- refusal to seal a checkpoint when one acceptance flag fails;
- canonical model/scenario hashes and checkpoint integrity.

The complete repository regression also passes **305/305 tests** in
`1230.940 s`. That run includes the full earlier 1D, 2D, launch/attachment,
continuous shared-state, support-transition, Stage 8 and Stage 9A chains; it is
not merely a focused Stage 9A result.

## Known problems and next work

1. The geometry is plausible but provisional; no specific harness product or
   real body measurement has been entered.
2. Routes are straight centerline segments. Webbing elasticity, width,
   thickness, sliding, adjusters, connector surfaces and friction are absent.
3. There is no body/clothing surface contact, pressure field, fit criterion or
   validated biomechanical limit.
4. The human still has only two dynamic rigid bodies. The visible segment
   proxies cannot predict limb or head motion.
5. Cable connector hardware geometry, clearances, strength and certification
   remain open.
6. The imported cable is still a massless axial element; guides, sag, waves,
   bending and winding remain later gates.

Therefore the next main-track gate is **Stage 9B: strap mechanics, routing and
body contact**. In parallel, Track A6 must continue refining attachment/target
physics. They join before the final continuous 3D integration; Stage 9A itself
authorizes neither new motion nor support release.

## Reproduce

```powershell
python simulation/scripts/run_stage_09a.py
python -m unittest simulation.tests.test_stage09a_harness_geometry_3d -v
```
