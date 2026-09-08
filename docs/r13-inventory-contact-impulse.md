# R13 finite-inventory impulse: required contact coupling

The existing isolated inventory impulse uses the full inertia and bilateral
constraints, but does not include impulsive traction contact. It must not be
inserted into the powered runtime as if that omission were automatically safe.

For a declared ideal hard stop, positions and finite elastic stores do not jump.
The guide's integrated normal reaction is determined by its material inertia
and the velocity jump, not by multiplying steady tension by an invented impact
duration. The circular-route normal impulse per length is
`(rho/stretch) * radial dot B * delta_velocity`. Finite spring, motor and
dry-brake torque capacities alone supply no Dirac impulse; they resume as
forces after the event. A positive mechanical lock would be a different law.

The next bounded impulse solve should therefore:

1. Add the inventory restitution row to the existing bilateral constraints.
2. Solve guide friction and normal impulses against the same constrained
   inertia. Use post-impact slip admissibility, not the continuous-acceleration
   mode-selection rule for a nonzero pre-impact velocity.
3. Recompute all bilateral and inventory impulses with that friction field.
4. Check finite-guide normal impulse at the finer mechanical quadrature too.
   Negative required normal impulse is outside retained-contact validity,
   not permission to make the guide adhesive.
5. Report momentum/constraint impulse residuals and unresolved impact loss.
   Do not label the latter as a known brake, rope or termination heat source,
   or infer peak force from an instantaneous impulse law.

Localization, subsequent boundary holding/release, reserve geometry and exact
restart still have to be joined after this impulse kernel is verified. A
successful isolated impulse does not close those time-evolution requirements.

## Implemented impulse substep

The new `r13_inventory_contact` kernel solves post-impact Coulomb modes against
the common inertia plus the inventory restitution constraint. It rechecks
post-impact slip, static capacities, kinetic force law and finer normal impulse;
adhesive/energy-creating retained-contact solutions are rejected.

Sixteen focused dependency tests passed. A saved campaign contains 20 seeded
common-system impulses plus 4/8-contact-point refinement; all seven gates pass.
The initial campaign script rejected an invalid intermediate friction record
before running physics (static coefficient temporarily below kinetic); both
coefficients are now constructed together. No contact tolerance was weakened.

Full regression passed **1,044 tests**, exact test IDs and unchanged inputs,
in 329.6 s. The 4/8-point final velocity difference is 2.03e-14. The result
remains an impulse kernel, not the time-evolving end-stop join below.

## Next time-evolution join

Use explicit operating reserve limits strictly inside the geometric storage
domain, not a singular zero-span configuration. A reserve stop is not a claim
that the full geometric winding capacity is usable. Time-localize limit
crossings on the existing shared clock; detect internal-stage crossings as
well as end-of-step crossings. Apply the coupled impulse at the bracketed
boundary. A tiny root-position adjustment must have its own numerical work
record, with refinement, not be renamed as physical impact heat.

For zero restitution, sustained holding needs an additional stored-length
acceleration constraint in the same body/material/traction solve. Its reaction
must have the correct unilateral sign; release when an inward free motion is
admissible. Finite dry brake/clutch forces must not be promoted into infinite
impulsive locks. Recompute their modes after the impact.

Save inventory mode, impulse/loss records and event brackets in restarts.
Keep operating-limit probes separate from electrical-topology probes and reject
public acceptance of probe states. Test both directions, rebound, sustained
hold, immediate/later release, boundary restarts, position-work convergence
and combinations with the electrical/limiter event machinery. Existing
geometric span/contact-loss guards remain explicit limits of validity.
