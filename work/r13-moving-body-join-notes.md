# Next moving-body join: ownership requirements, not an implemented seal

The translating-carrier experiment is a useful conservation test, not a
replacement for the articulated body/harness. The next rotational join must
retain the following terms instead of applying a fixed-housing torque trace
to a separately advanced body.

1. Each body segment owns its dry mass/inertia and the current wound-rope mass
   and inertia at the declared drum offset. Wound mass leaves that segment
   exactly when it enters the free cable. Do not add a fixed rope mass to the
   body and also integrate the entire free rope.
2. The locked carrier inertia contains rotor hardware at rest relative to the
   carrier. Relative rotor spin adds both its own kinetic energy and the
   carrier/rotor cross term. Electrical back-EMF uses relative motor speed;
   rotor acceleration also responds to carrier angular acceleration. Reuse
   the independently tested R13 rotor/carrier mass response for this, not the
   fixed-housing motor acceleration verbatim.
3. The endpoint material velocity is the actual outlet-point velocity plus
   payout rate times the first free-element material gradient. Its half-cell
   mass therefore adds translational, rotational, payout and cross blocks to
   the shared matrix. The same matrix must determine clutch/brake impulses.
4. Carrier linear and angular momentum balances include the material flux at
   the real outlet position. The angular flux is not generally zero. The
   fixed-fixture housing-impulse trace is diagnostic evidence, not feedback
   onto the body until this balance is implemented.
5. Annular wound storage supplies a mass tensor and axial rotor inertia, not
   just a scalar mass at an arbitrary harness point. For a uniform axial
   distribution, each transverse inertia is half the axial inertia plus
   wound mass times width squared divided by twelve; parallel-axis and
   orientation transforms follow the actual mount geometry.
6. A finite drum-to-fairlead span may be a bounded reduced element, but its
   omission must be quantified. Its mass might be small while its force
   moment arm is not. Applying the net external wrench at the wrong point
   would invalidate harness-position comparisons even if energy closes.
7. Equal/opposite launcher forces, actual capture reactions, guide/brake
   reactions and joint constraint forces must share the same stage state.
   Reconstructing an equilibrium after capture is not a continuous join.
8. Required checks: total mass; zero-gravity linear/angular momentum; energy
   including electrical stores and all actual dissipation; frame rotation
   and velocity boosts; centered-rotor limits; equal/opposite launch; moving
   joint constraints; exact restart; and timestep/mesh refinement of body
   pose, cable loads, current, stop distance and harness reactions.

All these remain computer-completable with explicit provisional parameters.
None is an excuse to claim that only measurements remain before implementing
the full simulation. Empirical calibration still requires real data later.

## Coordinate-frame boundary

The existing articulated-body kernel uses Y as vertical in its built-in
gravity path. Some new standalone material tests use a Z-directed gravity
vector to check arbitrary spatial behavior. Do not connect these by naming
convention alone: the final world must declare one frame and rotate geometry,
velocities, inertia tensors, gravity and reported wrenches consistently, or
disable the built-in gravity and supply a consistent explicit force/potential.
Do not apply both gravity paths. Preserve coordinate-rotation tests across
the adapter and display the frame and units in saved scenarios/viewer output.
