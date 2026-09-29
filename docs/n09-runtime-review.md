# N09 routed-runtime investigation review

The 16-local-element held rolling guide completes 5 ms with 4,359 accepted
steps in the V5 baseline. A complete distributed mission needs seconds to
minutes. Extrapolating this transient's cost is not a runtime forecast, but
it establishes that a short energy pass is insufficient for N09 completion.

## Next falsifiable numerical question

The current scalar absolute tolerance is identical numerically for positions
in metres, wheel angular velocities in rad/s, current and energy. At tolerance
1e-6 it demands roughly 1e-8 rad/s absolute guide-speed accuracy near rest,
despite the separately checked surface-speed output allowance of 0.005 m/s.
That can force resolution of dynamically insignificant near-rest motion.
This is a hypothesis, not a demonstrated explanation of the runtime.

A bounded comparison will preserve position, electrical and heat absolute
tolerances, but give translational velocities 1e-6 m/s and guide speed
1e-3 rad/s absolute tolerances at the baseline setting. The latter is about
3e-5 m/s surface speed at a 30 mm rim. All tolerances tighten by ten together
for refinement. `n09_error_scales` defines the exact vector and rejects
unapproved coordinate layouts and unheld cases. It is initially only a
prospective helper, not an active runtime default.

Success requires the full same-physics disturbance, energy, force-vector,
peak-force, position, angle and surface-speed comparisons against the existing
complete scalar-tolerance trace, plus its own tighter-time comparison. No
engineering threshold changes. Runtime must be measured in paired conditions;
do not infer speedup by comparing unrelated host loads. If this does not help,
review the derivative/constraint implementation before extending case budgets.
Budget: 600 s per complete case, 1,800 s before the next investigation review.

The 90-degree route is provisional, not a bought constraint. Reorienting
unbought shafts/layout or using a larger bend is a legitimate architecture
alternative, but not a free substitution into old passing traces. It needs
its own mass/tensor, packaging, spool tangent, fleet-angle and launcher route
checks. A faster numerical result alone does not select physical hardware.
