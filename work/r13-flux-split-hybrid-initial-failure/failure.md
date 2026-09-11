# Retained initial static-brake chatter failure

The first six focused force/event tests had one failure: braking at 1e-5 and
5e-6 s produced 147 and 295 mode records rather than matching event histories.
Final physical coordinates nevertheless passed their comparison. Tiny
roundoff velocities after constrained acceleration solves were being treated
as new slip at subsequent outer steps.

Accepted static steps now canonicalize the constrained rotor velocities with
the shared inertia metric, recording the resulting projection work separately.
This is not friction heat and not a changed Coulomb capacity. Event probes do
not apply this endpoint projection. The original event-count test is unchanged.
