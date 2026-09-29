# N09 direct-route baseline and support boundary

## Complete supported baseline

`work/n09-direct-retrieval-campaign-v2/base16.json` completes 6.2 s of actual
current-driven preload, 50 mm lift, brake transfer, unloading, isolation and
short hold. Raw output is independently retained in `base16-raw.json` before
clearance processing. All seven development checks pass, including energy,
unchanged sources and clearance at every saved accepted frame. This does not
establish continuous swept collision clearance or numerical refinement.

This source snapshot includes the deposited helix, moving takeoff, phased
carriage, screw inertia and finite-guide contact. The installed equipment is
52.701 kg plus the required 120 kg person. The 40 kg screening target still
fails. The comparison campaign's finer time/space cases remain separate gates.

`work/n09-direct-motion-figure-v1/motion.png` plots actual saved output and
was visually inspected. Both body translations sideways and both attitudes
are externally constrained; vertical body motion, rope motion and wheel
rotation remain simulated. No launch or free-hanging pose is implied.

## External wrench exposes a real missing design requirement

`work/n09-direct-support-balance-v1/summary.json` computes total COM from the
gravity derivative of the owned potential, including distributed and stored
rope and moving carriage. With the actual finite-receiver force, the upright
pose has a 0.389655 m horizontal COM/load-point offset. Its external moment
about COM is approximately (-567.400, 0.016, -336.826) N m, magnitude
659.844 N m. The residual net force is only 0.055 N horizontally; vertical
weight balance remains tight. Force balance alone concealed this moment.

Two independent algebraic tests cover the weight-times-offset limit,
translation/rotation covariance and collinear zero-moment limit. This is a
necessary static-balance result, not a prediction of final swing angle or
uncontrolled instability. Internal motor, brake and strap forces cannot cancel
the net external moment of the entire assembly.

Consequences for N11/N13: solve an actual free equilibrium and transient;
assess the carrier/person relative pose and pickup locations; require a
declared wall/ground contact where used. A second line can change the external
wrench, but cannot simply be assumed to remove all pitch/roll demand. Moving
a pickup must retain physical routing, guide angular range, occupied body
clearance and the resulting mass/inertia. No invisible support is a design fix.

## Retained unsuccessful dynamic release

`work/n09-direct-support-release-v1/raw.json` preserves a 0.2 s prospective
free-support release attempt. The initial zero-velocity state and strap lengths
were unchanged; all ten artificial support coordinates were unlocked. Radau
hit its 120 s interval review budget during heat quadrature at a trial time
of 0.002894 s, before accepting the first 10 ms output interval. No completed
dynamic release or stability result is credited. This is a numerical failure,
not a human-only barrier or physical proof of failure.

The unchanged supported refinement campaign and moving restart campaign
continue. N09 is open; free-pose/contact/harness work remains an explicit
integration obligation rather than being hidden behind this baseline pass.
