# Stage 11A — environment, reduced structure and external contacts

## Decision

**Development gate passed: 19/19 model checks, 35/35 focused tests and 521/521
tests in the complete repository regression.**

Stage 11A consumes hash-checked Stage 10B and A6 checkpoints and histories. It
adds vector aerodynamic drag, explicit provisional temperature-property
scaling, finite wall/mount/lateral structural modes, unilateral penalty contact,
friction limits and swept obstacle/ground/wall geometry.

This remains a reduced overlay rather than a single combined integrator. It is
simulation-only, does not authorize support release or physical motion, and is
not a structural or human-safety prediction.

The canonical result is
`simulation/results/stage_11a/candidate_environment_structure_contacts`.

## Independent equation checks

- Vector drag reconstructs `0.5 rho Cd A |v|^2`, is exactly zero at zero
  relative airspeed, scales with speed squared and rotates covariantly.
- A damped SDOF RK4 benchmark differs from its closed form by at most
  `2.45e-14 m`; the numerical mechanical energy never increases.
- A linear spring-dashpot impact benchmark gives restitution `0.52661452`
  versus analytic `0.52662060`, an error of `6.08e-6`. Contact-duration error
  is `4.61e-8 s`; energy and impulse residuals are bounded.
- Halving the benchmark timestep changes restitution by `4.77e-6`.
- The external penalty contact produces no attraction when separated and caps
  friction at `mu N`.

The first restitution run missed its gate because the event ended on the first
step after zero penetration. Sub-step separation interpolation reduced the
error from `7.67e-4` to `6.08e-6`; the gate was not relaxed.

## Environment and structure campaign

Seven cases cover still air, mirrored 12 m/s crosswinds, an 18 m/s gust,
crosswind at -20 and 50 degrees C, and a 12 m/s headwind. An additional 18-case
grid crosses wind speed, temperature and structural-stiffness scale.

Across the seven named cases:

- maximum wall-mode deflection is `2.288 mm` in headwind;
- maximum mount deflection is `3.308 mm` in the hot case;
- maximum lateral displacement is `4.345 mm` in the gust case;
- wall and mount load utilizations remain below their provisional screens;
- every reduced modal force equation closes to floating-point precision;
- positive/negative crosswinds are scalar mirrors.

Temperature affects several properties at once. The cold crosswind moves the
body farther laterally because the provisional density increase outweighs the
stiffness increase; under the same cable load, the hot mount deflects farther
because its provisional stiffness is lower. The test suite keeps these effects
separate instead of asserting an oversimplified temperature direction.

## Contact and scene checks

- minimum body-envelope-to-ground clearance: `210.9 mm`;
- maximum wall-envelope penetration: `8.327 mm`, consistent with an active
  wall-contact proxy;
- nominal obstacle clearance: `250.0 mm`;
- deliberately moved obstacle penetration: `149.9 mm`, correctly classified
  as collision.

These use bounding spheres/planes, not anatomical or mesh-resolved surfaces.

## Verification record

The focused suite passes 35/35 tests in `2.883 s`. On 2026-09-04, the complete
historical regression passed `521/521` tests in `1254.818 s`, with no skip or
failure. Canonical source/dependency hashes, checkpoint integrity, JSON
finiteness, invalid inputs, data-only parameter changes and failed-gate refusal
to seal are checked separately.

## Sources and limits

- NASA Glenn, *Modern Drag Equation*, for the vector-drag magnitude relation.
- MIT OpenCourseWare, *Introduction to Structural Dynamics*, for mass-spring-
  damper modal equations.
- NIST TN 1907, *Temperature-Dependent Material Modeling for Structural
  Steels*, for explicit temperature-dependent property functions and their
  uncertainty.
- NASA, *Contact Dynamics Predictions*, for parameterized penalty contact.

The precise links are stored in the scenario and generated summary. They
support equation forms, not the provisional areas, coefficients, stiffnesses,
thermal slopes, scene geometry or capacity screens.

## Explicit remaining boundary

The environment/structure/contact states do not feed back into the inherited
26-state moving integrator. There is no measured site wind/turbulence/rain/ice,
selected-material temperature map, mesh-resolved stress or fastener failure,
geometrically exact body surface, or continuous launch-contact-retrieval
timeline. Those omissions remain hard boundaries, not footnotes.

## Next checkpoint

Stage 11B adds sensor noise, bias, dropout, delay/jitter and saturation plus
coordinated controller/mechanical/electrical fault scenarios. Each injected
fault needs a trigger, detector, response, terminal state and unambiguous pass
reason before Stage 11 can close.
