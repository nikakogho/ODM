# Integration Gate I2-2A — static 3D motion-geometry decision

## Outcome

I2-2A passes its development gate and recommends **a low-tension,
ground-supported approach to the wall followed by designed wall contact** for
the next dynamic model. It does not authorize motion. The support remains
active and both drive axes remain at the sealed I2-1 boundary until I2-2B is
approved and implemented.

This result changes an important interpretation: the current 300 N-per-line
seat proof cannot be represented as an ordinary person standing on their feet.
The horizontal force is inside a provisional Coulomb-friction cone, but its
required center of pressure lies far outside the modeled foot support polygon.
The I2-1 support remains a braced test fixture.

## What is being calculated

The model imports the exact 160 kg I2-1 body pose, reduced harness fairleads,
captured projectile tether points and line tensions. For each new receiver or
body position it recomputes both cable directions. It then solves either for a
declared equal line tension or for the equal tension needed to provide a chosen
fraction of body weight vertically.

For each line `i`,

```text
u_i = (termination_i - fairlead_i) / |termination_i - fairlead_i|
F_i = T_i u_i
```

The support that is still required is the negative of cable force plus gravity,
and the required support moment is the negative of the cable moments about the
whole-body COM:

```text
F_support = -(F_left + F_right + [0, -m g, 0])
M_support = -sum((fairlead_i - COM) x F_i)
```

The model does not make this wrench disappear. It tests it against one of four
explicit boundaries:

- a finite ground friction cone and rectangular foot support polygon;
- a new structural brace with independent horizontal and moment ratings;
- a finite wall-normal contact and rectangular contact patch;
- no support at all, for which both force and moment residuals must be nearly
  zero.

## Exact starting geometry

Axes remain `x = lateral`, `y = up`, and `z = toward the receiver wall`.

| Quantity | Left | Right |
|---|---:|---:|
| Reduced fairlead `x` (m) | -0.1620 | +0.1620 |
| Reduced fairlead `y` (m) | 1.2156 | 1.2156 |
| Reduced fairlead `z` (m) | -0.0172 | -0.0172 |
| Receiver centre (m) | `[-0.75, 4.50, 8.00]` | `[+0.75, 4.50, 8.00]` |

Whole-body COM is approximately `[0, 1.2019, 0.0070] m`. The tether termination
is not silently placed at the receiver centre: each current projectile's exact
I2-1 termination offset is retained and translated with the receiver during
the sweep.

## Path A — current receivers with support retained

At 300 N per line, the two lines provide about `226.3 N` upward and `554.2 N`
toward the wall. The required ground friction utilization is only `68.8%`, but
the required sagittal center-of-pressure offset is `0.506 m`, versus the
provisional `0.18 m` ground-support half-length. Feet-only support therefore
fails the declared 80% gate.

At full vertical support of the 160 kg design mass:

- line tension is `2080.0 N` per side;
- forward cable force is `3842.5 N`;
- pitch moment about COM is `90.5 N m`;
- candidate line/drive utilization is `64.4%`;
- ground normal falls to zero, so shoe friction cannot provide any forward
  reaction.

A separately engineered `6 kN` horizontal structural brace and `1 kN m`
moment boundary passes this static screen. Applying the provisional `1.5x`
load factor requires at least `5.76 kN` horizontal and `136 N m` moment rating
for this one nominal geometry. Those are requirements, not ratings of existing
hardware. Path A is physically feasible in principle, but only after adding a
real external load path; it is not a wearable feet-only solution.

## Path B — revised receiver height and range

The model evaluates `63 x 61 = 3843` receiver locations from `0.25 m` to `8 m`
forward of the initial fairlead plane and from `4.5 m` to `12 m` high. The best
screened point is deliberately at the close/high boundary: `0.25 m` forward
and `12 m` high.

That extreme geometry reduces full-weight forward force to `19.8 N`, over 99%
below the current case, and needs only `785.7 N` per line. It still leaves
`19.8 N` of force and `38.2 N m` of pitch moment with no airborne support.
None of the 3843 front-wall candidates passes the `1 N / 1 N m` unsupported
equilibrium limits. The ground-supported vertical unloading fraction reaches
only `0.78` under the provisional foot-polygon gate.

The reason is fundamental, not a numerical artifact. A line to a receiver in
front has a forward component. In this imported harness pose the reduced
fairlead plane is also slightly behind the COM, so even a nearly vertical pair
retains a pitch moment. An exact unsupported limiting test passes only when the
lines are vertical and their resultant passes through the COM plane. That is
an overhead/harness-routing architecture, not merely “put the same wall hooks
higher.”

## Path C — supported approach and wall contact

The selected static sequence is:

1. retain ground/support contact;
2. reduce the 300 N seat-proof state to a provisional `75 N` per-line traverse
   target under closed-loop control;
3. approach the wall while retrieving slack and keeping the body ground
   supported;
4. acquire a defined wall-contact patch at a `0.45 m` COM standoff;
5. transfer vertical load while wall normal balances the remaining forward
   force;
6. retain wall contact during the first ascent.

At the initial pose, `75 N` per line produces `138.6 N` forward and `56.6 N`
upward. The required ground center of pressure is `0.112 m` forward and the
combined ground utilization is `62.4%`. All 33 static approach stations through
`7.543 m` of travel pass. This does **not** model walking, balance or a step; it
only shows that the stationary wrench fits within the provisional envelope.

At wall contact, full vertical support requires `801.8 N` per line and a
`174.8 N` wall-normal reaction. The required contact line lies `0.231 m` above
the COM, inside the provisional `0.60 m` half-height contact patch. After a
`2.0 m` rise, line tension is `897.1 N` per side and wall normal is `459.7 N`.
All 41 ascent stations pass the 80% capacity/contact gate.

This is the cheapest of the three paths that does not require a new 6 kN rear
brace. It does require an engineered body-to-wall contact interface and a
controlled approach; neither exists as bought hardware yet.

## Candidate line-force screen

The operational per-line limit is the minimum of the current candidate screens:

| Screen | High-side line capacity (N) |
|---|---:|
| 100 A motor/ESC torque | 3572.8 |
| 6.5 N m motor-shaft torque limiter | **3229.3** |
| 102 N m gearbox output | 3440.0 |
| 5:1 cable strength screen | 6864.7 |
| receiver structural requirement | 22200 |

The torque limiter is the active screen. These are still candidate and
partly Grade-D values; exact parts, efficiency maps and measured line/capstan
data must replace them.

## Verification

The I2-2A suite includes:

- sealed-checkpoint provenance and exact current-force replay;
- vector force/moment closure and an independent symmetric closed form;
- lateral mirror cancellation and the non-cancelling forward component;
- ground friction plus center-of-pressure/support-polygon checks;
- structural-brace capacity and deliberate weak-brace failure;
- a 3843-point receiver sweep and coarse-grid consistency check;
- a vertical-through-COM limiting case that gives exact airborne equilibrium;
- low-tension approach and tripled-tension rejection tests;
- normal-only wall-contact force/moment closure and malformed-load rejection;
- parameter-change tests proving geometry is recomputed rather than cached.

All 15 model acceptance checks and all 17 focused regression tests pass. The
full repository regression also passes all 269 tests in `1880.540 s`; the
commands and exact result are recorded in the canonical run's `validation.md`.

## I2-2B approval boundary

**Status update:** I2-2B has now been implemented and passes its development
gate. Its actual boundary, results and limitations are recorded in
`docs/integration-gate-i2-2b.md`. The text below is retained as the historical
approval specification against which that implementation was checked.

I2-2B should be a continuous dynamic transition beginning at the exact sealed
I2-1 state. Its first allowed motion is not a lift. It should model:

- brake/clutch release and tension reduction from the existing proof state;
- low-tension control with explicit jerk, speed and mismatch limits;
- continuously recomputed cable, body, ground and receiver forces;
- a declared body-approach driver or locomotion boundary (not an unexplained
  prescribed COM path);
- wall-contact detection, load transfer and abort logic;
- no support release;
- failures for tension, contact, encoder, brake, keeper and command faults;
- timestep/refinement, conservation and state-continuity checks.

The user approval gate remains closed until the visualization and this model
boundary are understood and accepted.

## Reproduce

```powershell
python simulation/scripts/run_integration_i2_geometry.py --run-id candidate_motion_geometry_3d
python -m unittest simulation.tests.test_integration_i2_motion_geometry_3d -v
```

Canonical results are written to
`simulation/results/integration_i2_geometry/candidate_motion_geometry_3d/`.
