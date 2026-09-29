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

## V8 result: short fine-guide transient comparisons complete

`held-local` is now an explicit, guarded isolated/command-free held-guide
solver choice. The local point tangent retains the changing guide-torque arm
and matches the full-port derivative, including a translating carrier. Its
Newton matrix retains the physical state blocks and known electrical heat
derivatives but omits the one-way environment-heat row. This is explicitly an
**inexact Newton Jacobian**, not an ODE/heat-law change: all physical RHS
evaluations and independent heat quadrature remain, with the same acceptance
limits. Commanded, free-material or unsupported cases reject this choice.

Thirteen source-frozen checks pass, including full physical-RHS derivative
parity, one-way heat-state independence, real strap/receiver equilibrium,
local/full contact derivatives and heat-retry guards. A paired alternating
32-local-element operation benchmark reports median 0.63944 s full versus
0.01153 s local tangent, approximately 55.46x for that operation. Relative K/C
differences are 9.56e-14/2.11e-11. This is not a whole-mission speedup claim.

All four V8 5 ms cases complete. At 16 local elements the old and new methods
agree in force vector to 3.2781e-8 N. The 16/32 spatial comparison passes:
force-vector difference 11.1112 N (0.8265 of its allowed budget), surface-speed
difference 0.00064044 m/s and wheel-angle difference 1.7050e-5 rad. Peak-force
difference is 10.5893 N. The 32-element tighter-time comparison also passes:
force-vector 0.0015351 N, surface speed 1.5076e-7 m/s and peak force
0.0009427 N. The finer run's maximum energy error is 2.9104e-9 J against
4.1873e-4 J. Histories are compared as vectors under identical source/physics.

V8 wall times are 124.64/59.64 s for old/new 16-element runs and 140.54/204.95 s
for baseline/finer 32-element runs. Host conditions differ; only the explicitly
paired operation benchmark supports its stated ratio. Receipts:
`work/n09-rolling-local-block-v8` and `work/n09-local-tangent-benchmark-v1`.

This closes the short held-guide disturbance comparison, not flowing material,
guide retention/escape, spool routing or a practical full mission. Proceed to
those engineering joins rather than repeatedly tightening this passing probe.

## Driven preload join: retained long-run failure

The corrected-radius/open-frame actual-current probe reuses the N05 preload
controller and real shaft ports. Its inlet remains the explicitly idealized
fairlead; it is not a physical level-wind or launch-to-retrieve mission.
`work/n09-routed-retrieve-probe-v1` stops at 0.26 s before brake release, with
a stiff-interval runtime limit. It must not be called successful retrieval.

The exact electrical-rate port is now exposed separately from unrelated
environment force/heat evaluation. `held-driven-local` combines that identical
electrical/controller derivative with the existing local held-guide mechanical
blocks. It omits the one-way environment-heat derivative only from Newton's
matrix; all heat remains in the RHS and independent quadrature. Its use outside
the held, fixed-attitude domain rejects. Thirteen focused tests pass, including
exact electrical-rate equality against the full RHS under seeded perturbations,
physical Jacobian parity, mapping/restart checks and isolated-port guards.

The 0.1 s old/new preload comparison completes under unchanged sources. Its
maximum full-coordinate differences are 1.94e-8 in q and 3.83e-6 in v (mixed
SI coordinates, not separate force/position qualification), and the circuit
state difference is 2.02e-8. This is supporting method evidence, not a complete
trajectory gate. The longer run reaches only 0.34 s within the 600 s case-review
budget (616.4 s at its next outer boundary), still before brake release.
Receipt: `work/n09-driven-preload-v2`; reproduce with
`python -m work.n09_driven_preload_v2` at its recorded sources and fresh output.

A retained-state conditioning diagnostic finds Newton-matrix condition numbers
around 2.8e13–5.2e13 for representative coefficients 0.1–10 ms. Simple mass-
diagonal scaling alone does not resolve them. The local physical eigenvalues
include approximately -7.91e8 /s and oscillatory frequencies up to 1.15e5 /s;
the tiny positive real maximum (~2.6e-5 /s) is not evidence of fast physical
instability. Receipt: `work/n09-preload-conditioning-v1`. This is a local
diagnostic, not proof of the sole cause or of nonlinear stability.

Next bounded trial: exact diagonal coordinate scaling, transforming RHS,
Jacobian, events, dense observations and absolute tolerances consistently.
The production default and all physical/output gates remain unchanged. Do not
spend another campaign merely loosening cable stiffness or declaring a prefix
to be a full preload/retrieve pass.

### Outcome: choose the existing Radau method for driven preload

Diagonal coordinate balancing reduces a representative Newton condition number
from about 4.75e13 to 6.85e9, while transforming absolute tolerances, events and
dense output consistently. Three algebra/error-weight/linear-solution tests pass.
Nevertheless the BDF trajectory still reaches only 0.38 s before its review stop
(712.5 s at the next completed outer boundary). This trial is retained under
`work/n09-balanced-preload-v1`; it is not installed as a production default.

An independent instantaneous decoupling check does **not** support blaming
motor torque leaking through the constraints: sweeping -100 to +100 A changes
the non-drive acceleration by only 2.28e-13 in the projected calculation and
zero in the direct reduced calculation. The direct/projected instantaneous
difference is 1.74e-6 at most. `work/n09-held-decoupling-v1` retains that rejected
lead; no constrained-force rewrite was justified or installed.

The already available Radau method, using the same live physical/electrical
RHS and local held derivative, completes the full **1.05 s preload/release**
probe in 45.1 s after warm-up. At 1.0 s actual brake reaction is near zero and
the controller releases the brake. By 1.05 s the rope is retrieving at
0.000321 m/s, guide spin is -0.01144 rad/s, and the final energy discrepancy
is 9.32e-10 J. The tiny person displacement (1.29e-8 m) is explicitly not useful
travel. Source and wrapper hashes remain unchanged. Its separate 0.1 s BDF
comparison differs by 5.45e-8 in q, 3.65e-5 in v (mixed SI coordinates) and
2.01e-8 in circuit states. Receipt: `work/n09-radau-preload-v1`.

This demonstrates that changing physical stiffness/damping is not necessary
to complete this preload. It is evidence about this solver/scenario, not a
general proof of the exact source of every prior BDF failure. Stop polishing
that BDF branch here. Continue with Radau for the actual motion checks.

The next prospective campaign is three 6.2 s runs: 16 local cells, its tighter
time tolerance, and 32 local cells, each with a 1,200 s review budget. It requests
50 mm travel, service stop, load transfer and isolated hold, retaining all
load vectors at a common 10 ms observation clock and peaks at accepted steps
and their midpoints. The driver is `work/n09_routed_retrieval_campaign.py`.
The first driver attempt was intentionally aborted when an observer closure
bug was found before qualification; no result is credited. The extracted
observer and vector/clock comparator have two passing regression tests before
the fresh V2 campaign. Longer hold duty, event/peak comparisons, restarts,
physical spooling and complete launch lifecycle remain separate obligations.
