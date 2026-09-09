# E03 — common-duty architecture comparison

Provisional envelope declared before runs: 120 kg person + 40 kg equipment,
16 m useful line per side, 0.5 m/s nominal line speed, 0.2–2 m/s speed screen,
800/1200/2200 N per-line load points. These loads are prescribed screening
points, not a claim that every body/anchor geometry produces them. Three dead
wraps are additional stored length. Requirements remain editable pending user
confirmation; these are not measured hardware ratings.

120 combinations of architecture, stored length, speed and load were checked.
Six tests cover geometry, capacity, inertia, mechanical power, radius variation,
friction sensitivity and conservative holding load. The screen solves a shared
two-motor battery sag balance; it does not simulate transients or temperature.

## Findings

- Winding drum: changing fill changes effective radius, torque, current and
  payout inertia. It removes the capstan's dependence on tail tension but needs
  a rated termination, orderly winding and a level-wind/guide arrangement.
- Traction capstan: fixed radius and lower high-load shaft torque, but requires
  maintained tail tension and credible friction. At six turns and 40 N tail,
  predicted static traction capacity changes from 816 N at mu=0.08 to 3688 N
  at mu=0.12. Treating friction as certain would conceal a major design risk.
- Rotating payout demands about 17–30 N for the drum and 24 N for the capstan
  at the provisional 10 m/s² acceleration. Both exceed the provisional 10 N
  comparison target. This does **not** prove launch infeasible: it identifies
  a launcher energy/force requirement that the old flaked-line result omits.
- Nominal loaded-motion points can be feasible in both reduced screens. Faster
  and higher-load points fail current, voltage, torque or holding constraints.
  A count of passing grid points is not a weighted architecture score.

## Conditional simulation decision, not a hardware winner

Continue E04 using the existing constant-radius capstan as the **conditional
loaded-motion reference**, preserving its friction/tail assumptions explicitly.
Do not claim this is the cheapest final architecture. Keep winding drum as the
alternative; no purchase decision is made. The available data do not support
credible component price or complete assembly-mass comparisons. Bare drum
dimensions/inertia are inputs, not a manufactured assembly estimate.

Explicit topology change: the E04 candidate places a spring brake on the
load side of the disconnecting clutch. The former upstream-only brake cannot
be credited with holding when that clutch opens. The E03 150 Nm load-side
rating is an unbought candidate requirement; use full line torque as a
conservative loss-of-tail holding screen, not merely high-minus-tail torque.

Stationary-spool over-end payout was reviewed as an alternative. Shimano's
[reel instructions](https://fishshop.shimano.com/pages/shimano-faq) and Daiwa's
[bail/rotor technology description](https://www.daiwa.com/scandinavia/brand/technology)
support the general mechanism, not a kN-rated scaled version. A custom pickup,
locking mechanism and retrieval force path would be new engineering work;
no fishing-reel load rating or cheap-build claim is transferred to this project.

E03 is a completed bounded **screen**, not closure of architecture selection.
Missing mass/cost and launch-transition evidence remains explicitly open.
E04 may test conditional loaded motion but may not seal the full launch-to-stop
system by assuming successful line routing or zero payout drag.
