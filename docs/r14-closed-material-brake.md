# R14 closed-material output brake substep

The experimental translating-carrier/material/actual-current join now has an
independent output brake. This is a numerical component checkpoint, not closure
of R14, a full articulated-body model, or a hardware rating.

The brake uses the coupled inverse mass matrix: a reel impulse changes both
reel speed and carrier translation. Grounding an output disconnected from the
gear does not stop the gear. When the clutch can transmit the required share,
the locked combined inertia is braked together. Dissipated energy becomes
brake heat; housing angular impulse is recorded, not yet fed into body rotation.

Static brake reactions are solved inside the common RK stages. A split stop
operator alone would allow loaded creep between its applications. Capacity
checks distinguish a held output from a brake too weak to hold it. No state
reset reconstructs the loaded equilibrium.

Validation covers linear momentum and stop heat, disconnected drive,
connected/disconnected loaded static hold, weak-brake motion, stopping followed
by loaded hold, reference/compiled agreement, and invalid inputs. The initial
implementation had a missing `load_torque` argument to the scalar rotor helper;
that call-site error was repaired before this checkpoint's passing run.

Evidence: `work/r14-brake-tests-v1/summary.json` and `tests.log` retain the
source-frozen focused suite. These experimental tests are separate from the
historical 1,407-test production regression. Rotational body feedback, receiver
capture, environment accounting, full lifecycle, and public runtime promotion
remain open.
