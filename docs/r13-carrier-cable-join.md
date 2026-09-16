# Rotating inventory coupled to the spatial ALE cable

Status: the signed-flow dynamic campaign passes its eleven prospective gates,
including seven focused tests. This is a bounded interface checkpoint, not the
R13 integration seal or a physically validated design.

The new assembly combines the verified nine-coordinate rotating inventory
with the existing scalar or directional spatial cable flux. Its one state owns
carrier pose/rates, deployed length/rate, relative motor/gear angles/rates,
hook position/velocity and every cable cell's gradient/material velocity.
The free cable and hook are not included in the carrier mass matrix and are
therefore not counted twice. Carrier acceleration requires only a 9-by-9 solve;
the cable cells retain their local flux stencil.

The outlet moves with the carrier's position and orientation. Material crossing
velocity includes both outlet motion and signed payout. Traction and material
momentum feed back into carrier translation, rotation and spool acceleration.
The carrier includes changing annular rope mass/inertia and relative rotor
angular momentum; it is no longer a translating point with a drawn orientation.

## Independent checks against accounting errors

Numerical defect is evaluated from **cable-face work and transport only**, not
from the observed total-system energy change. Thus a missing carrier force or
moment cannot be concealed by changing that ledger. Gravity's geometric
discretization term is reported separately. No ledger changes any force.

The tests:

- constrain carrier rotation/relative rotors and recover the previous translating
  annular-reel equations, energy and numerical defect for both flow signs;
- independently differentiate combined energy and momentum with nonzero gravity,
  offset storage/outlet, rotating states and explicit relative-drive torques;
- check the derivative of cable endpoint closure and reject malformed inputs.

The dynamic campaign uses 16/32/64 cells, timestep refinement and DOP853/RK45,
both initial payout and retrieval, and global angular momentum. Its preliminary
material is EA100 N with density 0.2 kg/m, no gravity and 50 ms duration. These
are deliberate interface-test parameters, not the proposed real rope.

Receipt: `work/r13-carrier-cable-join-v1/summary.json`. All ten trajectories
completed with unchanged sources. Maximum energy error was 9.6e-16 J and
linear-momentum error 3.7e-16 kg m/s; endpoint closure stayed below 6.5e-15 m.
The 32/64-cell endpoint-state difference was 1.541e-4 (mixed position/rate
components), and timestep/cross-solver difference 6.45e-14. These are not all
position errors. Both signs changed stored inventory in the expected direction
and produced actual carrier rotation.

Angular momentum is **not exactly conserved by this discretization**: the
64-cell discrepancy was 9.58e-8 kg m2/s in retrieval and 7.93e-8 in payout.
Those pass the declared 1e-5 bound and decrease with mesh refinement, but are
unchanged by timestep refinement. This identifies a spatial/operator issue,
not an ODE tolerance issue. Longer travel and strong rotation need their own
angular-momentum refinement gates; this result does not excuse that work.

An independent instantaneous angular audit now derives carrier angular rate
from its open material port, then adds the cable-cell and hook angular rates.
It matches a separate finite-difference derivative of total angular momentum
with nonzero gravity, arbitrary orientation and external forces/torques. The
uniform axial limit has zero spurious angular source. This diagnoses the
spatial source; it does **not** add a compensating force or relabel numerically
lost angular momentum as conserved physical momentum. Its two focused tests
are included in the expanded rotating regression campaign.

Still absent: actual current, geared clutch/brake events, articulated person,
harness, finite guide/contact, attachment and environment. Existing components
must be joined and tested rather than assumed compatible because each passed
its separate tests. The annulus and internal guide remain idealized, with no
claim of winding-pack stability, bending safety or physical calibration.
