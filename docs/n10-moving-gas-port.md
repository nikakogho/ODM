# Moving gas: conservation reference before common integration

The common free-body bank is still sealed. A translating, coincident gas-
store/nozzle reference now checks the missing external mass/momentum/energy
bookkeeping before adding a spatial through-flow model. It is not another
whole-device solver and cannot be used as a drop-in rotating nozzle model.

For outgoing mass rate `mu`, body velocity `v`, effective relative exhaust
velocity `u` and stagnation-enthalpy export `H`, the port has:

- Body mass rate `-mu`, reaction `-mu*u`.
- Exported inertial momentum rate `mu*(v+u)`.
- Exported inertial energy rate `H + mu*(|v|^2/2 + v dot u)`.

The relative exhaust kinetic energy must fit inside H; it is not added again
as a second energy source. This reference assumes fully expanded effective
exhaust, with no independent exit pressure thrust or measured muffler law.
For incoming ambient gas, use its actual inertial velocity and add mixing
heat `mu_in*|v_in-v|^2/2` to the receiving gas. Merely subtracting a recoil
force while preserving fixed-housing enthalpy export breaks energy accounting.

Four focused tests cover 100 random velocity/flux combinations under two
inertial frames, opposite jets, intake mixing, zero flow and impossible jet
energy. `work/n10-gas-flux-reference-v2` additionally integrates one-second
constant-flow rocket, pressure-driven blowdown and opposed-blowdown cases,
with both tolerance and maximum-step refinement. The analytic rocket limit
agrees within 3.75e-13 m/s; energy error stays below 1.02e-10 J and momentum
below 2e-13 N s. Deliberately omitting the inertial export terms creates
13.5293, 2.47941 and 0.0116682 J energy errors respectively. Opposed jets
cancel reaction, **not** discharged mass or energy. All six physical runs
pass; no hardware or common-bank flowing trajectory is qualified by them.
V1 is retained as tolerance-only evidence; V2 also halves maximum step.

## Required next join, not assumed away

1. Reconcile where tank/manifold/chamber gas mass lives in the actual component
   inventory; variable mass must change the common mass and momentum equations.
2. Declare each exhaust point/direction and its bounded speed/pressure-thrust
   model. Include relief and intake, not only normal caliper exhaust.
3. Account for moving/rotating outlets and transfer between separated gas
   stores. Either own pipe transport/inertance or prospectively bound the
   omitted momentum/COM/inertia effects for required engineering outputs.
4. Join these ports once to common mechanics and energy; retain sealed and
   fixed-housing limits, frame-change checks, total mass/momentum balances,
   and a fault cycle before lifting the moving-flow guard.

No arbitrary-wall, full-person, operating brake, supplier rating or wearable
package claim follows from this local conservation identity.
