# N02 — common physical-architecture screen

**30 September audit correction:** the launch-energy sum below is not a
general necessary bound for an initial speed followed by a later height.
Its historical values remain, but must not independently reject a candidate.
See [the phase-specific counterexample and current mass audit](n10-launch-mass-rescreen-audit.md).
This does not qualify launch or invalidate unrelated load screens.

The executable is now corrected, not merely annotated. The fresh
`work/n02-phase-energy-correction-v1` retains all 864 design coordinates:
**zero meet every target; 47 meet the conditional screens except mass**.
The earlier 38 count remains historical. The new phase screen is
`max(requested-state kinetic energy, endpoint projectile potential + declared
path dissipation)`, never the sum of initial kinetic and later potential peaks.
The five equal-speed inventory states remain hypothetical design coordinates,
not a flight trajectory or a universal necessary envelope. Missing trajectory
physics is still unresolved; this does not qualify the later 66.743 kg package.

The misleading `launch_lower_bound_J` output is removed from new receipts.
New fields report `launch_phase_screen_J`, `launch_state_kinetic_J`, endpoint
potential and path dissipation separately. The paid-rope kinetic envelope
contains kinetic terms only. Thirty-five selected N02/N03/audit checks pass
in 0.372 s with unchanged sources (`work/n02-phase-energy-correction-tests-v1`),
including the exact slack-ballistic counterexample. No old receipt is rewritten.

Decision: continue to N03 with direct winding as the **conditional reference**,
and retain traction plus rotating storage as a comparator. This is a simulation
choice, not a purchased BOM or a finding that the device is cheap or safe.
The 40 kg target remains missed, not silently changed: the reference's current
named allocations sum to 43.137 kg. The user fixed the 120 kg person requirement,
not a 40 kg equipment ceiling. N15 must revisit the mass/cost tradeoff.

## What was actually checked

`scripts/n02_feasibility.py` reuses the existing layered-drum geometry,
physical-rotor launch bound and manufacturer nominal caliper wear law. Both
architectures now use the same physical storage inventory across launch and
retrieval. Rotating discs add inertia; stationary calipers add mass but not
rotating inertia. Traction storage inertia is reflected through its changing
radius and cannot vanish just because launch tail preload is zero.

The screen feeds named component masses into supported weight, checks line angle,
current, speed, low-SOC voltage with pack sag, gearbox duty and limiter tolerance,
holding torque at assumed worn friction, storage capacity, vacuum ballistic
speed and launch-work bounds. Paid-line kinetic energy is reported separately
as an all-line-at-tip-speed envelope, not added twice to wound inventory.
The resulting launch bounds omit aerodynamic/recoil/rope gravitational work and
do not predict a capture. Sixteen metres of deployment states are an inventory
envelope, not a fictitious 8 m flight trajectory.

## Results and retained failures

- V1: 432 sampled combinations; none passed every initial screen.
- V2: 648 combinations after adding a 25 mm traction radius; none passed.
- V3: 864 combinations including 24 mm; nine provisional passes. **Superseded:
  the traction calculation omitted rotating-storage acceleration work.**
- V4: storage inertia and named tail/traction roller mass corrected; three
  provisional passes, all with very narrow margins.
- V5: battery sag included; zero combinations meet every target. **38 pass the
  stated algebraic bounds except the unchanged provisional 40 kg mass target.**
- `work/n02-envelope-v1`: 648 declared mass/angle/sharing/acceleration/friction/
  wear cases. Light traction passes all targets in 54/324; direct winding passes
  bounds except mass in 154/324. These fractions are grid coverage, not physical
  success probabilities. The 120 kg nominal light-traction result is not robust.

Reference for N03: 40 mm winding core, 120 mm width, 75 mm flange radius,
25:1 reduction, two nominal PFS47 calipers per 8-inch disc, two installed drives.
Under the provisional one-line 120 kg-person, 30-degree, 0.5 m/s2 case this
passes the algebraic bounds except equipment mass. Launch input of 500 J and
15 m/s is a screening assumption, not a chosen launcher or guaranteed result.
Direct winding avoids the traction candidate's additional tail-force changeover
and traction-friction dependency. Level winding, clutch synchronization and
released-brake drag remain real mechanisms to resolve, not invisible functions.

No all-green full design is declared. The necessary bounds justify continuing
the cheaper architecture/layout investigation, not a long high-fidelity campaign.

## Source boundaries

Public manufacturer data rechecked 29 September 2026:

- [Flipsky 63100 family](https://flipsky.net/products/flipsky-sensored-outrunner-brushless-dc-motor-battle-hardened-63100-140kv-170kv-190kv-5500w):
  140 KV family supports the stated voltage range; 100 A is a maximum, and
  the 10 N m torque entry is explicitly short-time. Neither is a continuous
  thermal map or verification of the bought shaft/controller revision.
- [Mito PLF table](https://www.nbmito.com/product/straight-tooth-series/plf-series-planetary-gearbox.html):
  the 25:1 two-stage 142 N m / 4.5 kg class remains a catalogue anchor; exact
  mounting, input speed, thermal duty, inertia and price remain unconfirmed.
- [PFS47 manufacturer page](https://www.wcbranham.com/brakes-caliper-disc/pneumatic-spring-applied-brakes/pfs47-series/4004-0222):
  the spring-applied/pneumatically released product family exists. The existing
  hashed manufacturer nominal wear curve is reused, not treated as a guaranteed
  hot/wet/cyclic torque rating. Release supply and mass are explicitly present.

All non-catalogue mass entries are provisional allocations. Battery, launcher,
structure, interfaces and harness still need concrete geometry and ratings.
There is no complete quoted price: missing prices are unresolved, not zero.
Copper heat and ideal duty energy are outputs; thermal rating, dynamic stopping,
regeneration acceptance and physical reliability remain N10/N14/N15 obligations.

## Verification

`work/n02-tests-v2`: 37 focused tests pass with unchanged sources. New checks
include mass feedback, line-angle/load-sharing limits, vertical ballistic
limit, motor power identity, bus sag balance, tail work, storage inertia,
stationary-versus-rotating brake mass, capacity and invalid-input rejection.
The explicit mass-goal failure cannot be relabelled as an all-target pass.

The existing 576-case caliper grid and 135 launch / 27 holding routing screens
were reproduced under `work/n02-existing-caliper-replay` and
`work/n02-existing-routing-replay`. Their narrower historical scopes remain.
N01's C04 reproduction command was corrected to supply its required `--spec`;
the initial contract receipt is preserved and the corrected command was run.

N02 is complete as a conditional feasibility/architecture decision. R31/R32
and physical assembly feasibility remain open. N03 must replace allocations
with a coherent provisional package before integration.
