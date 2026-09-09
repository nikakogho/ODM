# R13 evolving rotor/contact reference

Experimental fixed-carrier, fixed-axis, axisymmetric cylinder only. None of
these scripts is enabled in the supported-body runtime. The rotor inertia is
owned once, and rope contact changes rotor speed rather than reading a prescribed
surface speed. The virtual centerline radius approximation remains explicit.

## Independent explicit reference

`r13_rotating_contact_reference.py` splits a passive coupled friction impulse
around conservative velocity-Verlet. Contact updates both adjacent rope-node
velocities and rotor angular velocity. The final shared state gets a fresh
projected-gradient convergence certificate. Heat is the total rope-plus-rotor
kinetic loss, not rope loss alone.

Nine one-contact cases recover the analytical coupled-inertia impulse, including
zero load and reversal. Three evolving two-node cases restart exactly and
conserve axial angular momentum to about 4e-18 SI. Their energy error decreases
by about four on each timestep halving, from 2.0e-10 to 1.3e-11 J.
Evidence: `r13-rotating-contact-reference`. The trajectory lasts only 0.2 us;
this is a local reference, not useful-duration qualification.

## Bordered implicit candidate

`r13_rotating_implicit_forces.py` evaluates relative surface slip, the opposing
rotor torque, friction loss and all rope/rotor derivatives. Sixteen randomized
finite-difference cases pass; the largest relative derivative errors are of
order 1e-8. The discrete friction-work identity closes below 1e-12 J.
Evidence: `r13-rotating-implicit-derivatives`.

`r13_rotating_implicit_step.py` solves the rope's banded matrix plus one rotor
border by a Schur complement. It uses the checked midpoint work convention and
retains conservative quadrature error separately. Six two-node cases compare
against the independent explicit reference, with zero/nonzero friction and
applied torque. Position differences are below 2.3e-14 m, spin differences
below 1.3e-14 rad/s, exact restarts pass, and the uncoupled rotor recovers its
analytical torque response. Evidence: `r13-rotating-implicit-step`.

## Still required

- Six-turn, fully refined free-span, evolving-rotor campaigns and useful runtime.
- A moving carrier and arbitrary axis with the already checked shared inertia
  and reaction ports; these scripts fix the carrier in world space.
- Actual storage, drive/clutch/brake/electrical and supported-body joins.
- Normal-contact, friction regularization, material and spatial uncertainty,
  finite contact surface and bending/self-contact model boundaries.

Passing these local identities must not be substituted for those integration
gates, physical parameter validation or human-use authorization.
