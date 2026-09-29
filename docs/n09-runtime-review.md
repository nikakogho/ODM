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

## V7 result: useful coarse agreement, not the fine-mesh solution

The error vector is now an explicit `held-guide-v1` opt-in; the default remains
`uniform`. Fourteen regression checks pass. At 16 local elements the uniform
and scaled complete 5 ms traces agree: force-vector difference 0.006422 N,
surface-speed difference 2.413e-7 m/s, peak-force difference 0.0006490 N.
They take 162.92 and 117.86 s in the same process, with differing host load.
Both 32-element settings still exhaust 120 s in the first interval, at trial
times 0.152785 and 0.125426 ms, with no accepted audited interval. V7 is not
a spatial or temporal fine-mesh pass (`work/n09-rolling-error-scale-v7`).

Next bounded derivative question: full contact coordinate probes repeat the
whole guide quadrature for each coordinate. A local point derivative can be
assembled through the exact affine point/velocity maps in the held-attitude,
held-material scope. It must retain guide torque lever-arm derivatives and
compare with the full-port derivative, including a translating carrier.
The candidate is `n09_rolling_tangent`; its first independent full-port parity
and passive velocity-Jacobian check passes. It is not yet an active solver
choice or a trajectory result.
