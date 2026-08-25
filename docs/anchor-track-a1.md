# Anchor Track A1 — One-dimensional launch and tether payout

## Decision

**Approved for development on 19 July 2026.**

The A1 development model passes all 12 checks. With the deliberately synthetic
baseline inputs, the projectile reaches an 8 m target plane while paying line
out through the open-clutch capstan. A weak-input case correctly stalls and is
not converted into contact or capture.

A1 does **not** specify how to construct a launcher, predict a real projectile,
or claim that anything attaches to a wall. Its output ends immediately before
the target plane. Contact begins at A3 after A2 supplies a 2D impact state.

## What is moving

```text
stationary during launch                 rotating / translating during launch

motor + limiter + brake + gearbox  ||  open clutch output half + capstan
             0 rpm                 ||          up to 4,923 rpm
                                            │
flaked rope bag ── 2 N guide drag ──────────┼──── tethered projectile
                                            │
                                     deployed rope mass
```

The `||` is the open positive clutch. The motor/gearbox side is held at 0 rpm;
the output clutch half and capstan are separate inertias and are free to rotate.
This is why simply saying “the clutch is open” does not make launch inertia or
speed disappear.

## Every baseline input

All values are editable in `simulation/scenarios/anchor_a1_launch.json`.

| Input | Baseline | Meaning |
|---|---:|---|
| Target plane | 8.0 m | Fixed world position measured from the initial exit |
| Projectile | 0.450 kg | Synthetic point projectile/attachment mass |
| Recoil body | 159.175 kg | Person and carried system excluding projectile and tether |
| Stored tether | 25 m at 0.015 kg/m | 0.375 kg; total translating mass is exactly 160 kg |
| Launch axis | horizontal | Gravity projection is zero in the primary hand-check case |
| Force curve | 350 N decreasing linearly to zero over 0.450 m | Prescribed toy curve; total input work is 78.75 J |
| Trigger sequence | request 0.000 s, authorize 0.050 s, force enabled 0.100 s | Command receipt is separate from authorization and actuation |
| Launch-only guide drag | 2.0 N | Swept separately over 0.5, 2 and 5 N; never replaced by the 40 N retraction tail |
| Capstan/output-half inertia | 0.00018 kg·m² | Explicit rotating inertia with clutch open |
| Capstan radius | 30 mm | Converts payout speed to output-half rpm |
| Candidate output speed screen | 6,500 rpm | Includes a 1.25 overspeed screen; still requires real proof data |
| Motor/gearbox-side inertia | 0.003 kg·m² | Recorded separately but held at zero speed |
| Optional storage spool | 0.00012 kg·m², 20 mm core | Comparison only; flaked bag is baseline |
| Recoil support | free horizontally | A 15° case separately adds provisional support stiffness/damping |
| Physics step | 0.05 ms | Output saved every 1 ms |

The force function is intentionally abstract:

```text
F(q) = Fpeak × (1 − q / stroke),  0 ≤ q < stroke
F(q) = 0,                        q ≥ stroke

launcher work = ½ × Fpeak × stroke
              = ½ × 350 N × 0.450 m
              = 78.75 J
```

Changing the force curve, mass, stroke, distance, line density, capstan radius,
inertia, drag, spool or recoil support changes the simulation without code
edits. The exact-input template now reserves all of those measurements.

## Tether and recoil physics

The deployed rope is a reduced continuous line. Its speed varies linearly from
the launcher exit speed to projectile speed. Consequently its kinetic energy is
not silently assigned either zero speed or full projectile speed. A length `q`
with density `μ` contributes a payout-direction effective inertia of `μq/3`.

The generalized coordinates are:

- `b`: recoil-body displacement;
- `q`: rope payout/projectile separation from the moving exit;
- projectile world position: `b + q`.

The capstan and optional spool add reflected translational inertia:

```text
equivalent mass = rotational inertia / radius²
```

For the capstan/output half, `0.00018 / 0.030² = 0.200 kg`. The optional spool
adds `0.00012 / 0.020² = 0.300 kg`. Those values explain why the powered storage
spool materially slows the launch even though its bearings might feel “free.”

The model tracks projectile, recoil body and all stored/deployed tether mass.
For the horizontal free-recoil case, total axial momentum remains zero: forward
projectile/tether momentum equals rearward body momentum. The 15° case adds a
reduced spring/damper support and projected gravity with their energy terms.

## State sequence

| Time/condition | State | What is allowed |
|---|---|---|
| 0–0.050 s | `TRIGGER_REQUESTED` | record command; no force |
| 0.050–0.100 s | `ARMED_FOR_LAUNCH` | clutch-open and brake-applied states verified |
| from 0.100 s to 0.450 m travel | `LAUNCHING` | prescribed force acts; rope and output hardware accelerate |
| after launcher stroke | `FREE_FLIGHT_PAYOUT` | no launcher force; inertia, rope mass, guide drag and projected gravity remain |
| world position reaches 8 m | `ARRIVED_AT_TARGET_PLANE` | stop A1 and save state; **not contact or capture** |
| speed reaches zero first | `STALLED_BEFORE_TARGET` | failure remains failure |
| 25 m store empties first | `OUT_OF_TETHER_BEFORE_TARGET` | failure remains failure |

## Results

| Case | Result | Arrival speed | Peak output speed | Important consequence |
|---|---|---:|---:|---|
| Nominal flaked rope, 2 N drag | arrives at 0.6693 s | 13.45 m/s | 4,923 rpm | Requires at least 6,153 rpm after 1.25 speed factor |
| Minimum drag, 0.5 N | arrives at 0.6462 s | 14.69 m/s | 4,944 rpm | Fastest case, therefore largest factored speed requirement |
| Maximum drag, 5 N | arrives at 0.7322 s | 10.56 m/s | 4,880 rpm | Loses 40.12 J in the guide over 8.024 m payout |
| Only 10.125 J launcher work | stalls at 5.063 m | 0 | 1,697 rpm | Does not reach or “attach” |
| 15° upward with support | arrives at 0.6914 s | 12.31 m/s | 4,905 rpm | Gains 10.35 J gravitational potential |
| Optional 20 mm storage spool | arrives at 0.7853 s | 11.23 m/s | spool 6,110 rpm | Needs 7,637 rpm after factor; fails 5,000 rpm screen |
| Commercial 1,000 rpm clutch reference | trajectory arrives | 13.45 m/s | 4,923 rpm | Component screen fails even though trajectory succeeds |

The nominal 6,500 rpm custom output-rotor screen passes the calculated 6,153
rpm requirement, but this is only a design target. It means the output hub,
capstan, dog teeth, bearings, fasteners and guard must be balanced and qualified
as a 6,500 rpm assembly. The previously referenced 1,000 rpm industrial clutch
cannot be used in this payout path.

## Nominal energy ledger

At the target plane:

| Destination | Energy |
|---|---:|
| Projectile translation | 40.720 J |
| Rotating output half and capstan | 18.214 J |
| Launch guide friction | 16.049 J |
| Moving tether | 3.619 J |
| Recoil body | 0.147 J |
| Numerical residual | 0.000009 J |
| **Input work** | **78.750 J** |

The inexpensive flaked bag is retained because the optional powered/freewheel
spool consumes more launch energy and introduces a 7,637 rpm factored speed
requirement. A manual bag is not automatically reliable—fouling and repeatable
flaking remain physical-test inputs—but it is the simpler A1 architecture.

## The most important new warning

Peak simulated projectile acceleration is **534.9 m/s²**, about **54.5 g**,
even though peak tether tension is only 109.3 N. Any attachment head containing
an inertial trigger could react to launch acceleration before it reaches the
wall. This reproduces the failure mode seen in the inspiration video without
copying its attachment design. Later attachment candidates must have a declared
launch-acceleration state and cannot treat “impact trigger” as automatically
safe during firing.

## Verification

- Zero tether, zero drag and zero rotating inertia give an analytic relative
  launcher-exit speed of 18.734713 m/s; simulation differs by 0.0000006 m/s.
- Horizontal free-recoil momentum residual is below `5×10⁻¹⁴ kg·m/s`.
- Maximum energy residual across all cases is below 0.000012 J.
- Halving the time step changes nominal arrival time by 0.025 ms, arrival speed
  by 0.00010 m/s and peak capstan speed by 0.0084 rpm.
- All 80 repository tests pass.

Reproduce with:

```powershell
python simulation/scripts/run_anchor_a1.py --run-id candidate_flaked_rope
python -m unittest discover -s simulation/tests -v
```

Results, event logs and complete time histories are under
`simulation/results/anchor_a1/candidate_flaked_rope/`.

## Limits and approval gate

A1 excludes aerodynamics, 2D aiming, projectile attitude, flexible-rope waves,
slack/whip, bag fouling probability, real launcher thermodynamics, target
contact, capture and wall capacity. The 13.45 m/s arrival is therefore not a
real-world range prediction.

The approved interpretation keeps launcher force, rotating inertia, rope mass,
payout drag, recoil, target arrival and attachment as separate states.

The next step is Retraction Stage 6: two independent lines acting on a 2D point
mass. Track A then advances to A2, where gravity, aerodynamic drag and target
intersection produce a planar trajectory.
