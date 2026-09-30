# N09 return: modal participation diagnostic

The five prior 20 ms loaded-yaw integration attempts remain failed on runtime.
No new tolerance sweep is authorized by this diagnostic. Question: in the
conservative linearization of the saved supported equilibrium, how much of a
1 rad/s yaw impulse enters short-cell high-frequency modes, and what conservative
modal-sum bounds do they give for carrier/person/receiver displacement and rate?

Rebuild the current model from the saved parameter input, retain exactly its
mechanical/electrical parameter values, reconstruct the explicitly supported
environment and use the saved positions as a candidate equilibrium. Require a
fresh force residual <=0.001 N and acceleration <=1e-4. This is a new static
check, not acceptance of an obsolete source-bound dynamic restart. New optional
N10 plant features must remain disabled, not silently added to the N09 fixture.

Use the existing mass and conservative force, two centered derivative steps
(1e-7 and 5e-8 metre-equivalent), mass-normalized generalized eigenvectors,
independent modal-energy reconstruction and modal participation at fixed
100/1000/10000 Hz cutoffs. Preserve all eigenvalues; no modes are dropped from
the physical runtime. A 300 s review budget includes compilation. Check
symmetry, positive mass/stiffness and eigen/energy reconstruction. Report
derivative sensitivity rather than mistaking eigenvector sign changes for
physical disagreement.

This is a conservative local linear diagnostic, not a finite-yaw, damped,
contact-switching, slack, moving-material, keeper or free-body qualification.
Small high-frequency endpoint contributions, if found, would justify testing
a representation designed for the required outputs; they do not waive the
historical node-velocity gate or themselves authorize a reduced final cable.

## Result and next method question

`work/n09-swivel-mode-participation-v1` passes its diagnostic gates in 138.556 s,
sources unchanged. The saved pose remains a current equilibrium: force residual
2.145e-9 N and maximum acceleration 6.201e-5. The 87 conservative modes span
up to **440,159 Hz**, whereas the 1 rad/s yaw impulse has only 0.000407351 J.
Modes above 1 kHz contain 0.00772% of that energy; modes above 10 kHz contain
0.00000548%. Above 100 Hz, the modal-sum receiver transverse displacement bound
is 4.412e-8 m, giving 0.004412 N in the 100 kN/m linear receiver spring.
These are bounds within the *local conservative linear model*, not a bound on
finite-motion contact changes. Three analytical oscillator/coordinate-change/
rejection checks pass (`work/n09-mode-participation-tests-v1`).

This supports a different bounded method test: retain every coordinate but
propagate the stiff linearized part with a matrix exponential, correcting the
nonlinear remainder. Do not remove modes or lower material/contact stiffness.
Use the existing full physical RHS and retained 20 ms, 1 rad/s impulse, with
1/0.5/0.25 ms steps, no added damping, 300 s total review budget including
compilation. Check endpoint/history refinement, actual nonlinear energy and
sampled brake reaction. A successful diagnostic would still require independent
heat quadrature and full event handling before adoption in the main runtime.

The first exponential diagnostic fails its 1 mJ investigation guard after
149.240 s including compilation; it is not adopted. Its three analytical
operator/refinement tool checks pass, which does not repair the actual loaded
failure. The runner failed to retain the intermediate trajectory at that guard,
so the next action is to preserve failure-state diagnostics and all three
already-declared step sizes, not claim a speedup from an incomplete result.

The retained V2 run fails on the first step at all three declared sizes
(`work/n09-swivel-exponential-v2`, 146.506 s). Accounted-energy errors are
5.457, 2.716 and 1.355 mJ at 1/0.5/0.25 ms. The dominant term is an explicit
heat increment during unresolved initial sliding; mechanical energy also
increases, so overwriting the heat ledger would not repair the method.
The initial yaw energy is only 0.407 mJ. The rest-state linearization has a
decay rate as large as 1.349e9 /s, and the imposed impulse is outside its
small-slip regime. This frozen-linear/explicit-remainder method is parked.

One bounded alternative will test fully implicit two-stage Radau IIA
collocation, retaining the full nonlinear RHS and all heat states. This is
a restricted held-state diagnostic, not a second general-purpose simulator.
Use 1/0.5/0.25 ms steps over the same 20 ms and the same energy/output gates;
require nonlinear-stage convergence, analytical stiff-limit tests, and retain
every incomplete case. Budget: 300 s including preparation. The question is
whether implicit nonlinear stage treatment resolves the initial sliding layer
without accepting an explicit heat overshoot. No event or spatial qualification
is granted by this test, and no default runtime is changed.

The first implicit diagnostic fails Newton's line search on the initial step
at all sizes (`work/n09-swivel-implicit-v1`, 164.191 s). No physical interval
is accepted. Four analytical stiff/nonlinear/heat checks pass, which does not
resolve that loaded failure. One specific correction follows: initialize the
implicit stage solve with the rest-linear implicit solution rather than the
unrelaxed impulse at both stages. This is a Newton predictor only; the exact
nonlinear residual, heat equation and acceptance gates remain unchanged.

With that predictor, both 1 and 0.5 ms cases complete 20 ms, but fail the
1 microjoule diagnostic energy gate (3.369/2.337 microjoules). Their maximum
rate discrepancy is 0.01362, above 0.001; coordinate discrepancy is 5.266e-6.
The 0.25 ms case reaches 11.75 ms before the overall 300 s budget. V2 is
therefore **failed**, not adopted. It does demonstrate a completed nonlinear
trace with much smaller energy error than the explicit-remainder candidate.
The next decision needs error localization and runtime accounting before
another method/step change; no blind extension or tolerance sweep is justified.

The localization audit (`work/n09-implicit-error-audit-v2`) identifies cable
coordinate 64, not guide-spin units, as the largest rate discrepancy. Yaw-rate
error also exceeds its 0.001 rad/s gate. The fixed-step method is parked.
V1 of this analysis tool had a list/array conversion error; it is retained.

One prospective existing-solver check tests whether the earlier adaptive
solver over-resolved coordinates relative to the engineering output contract.
At rtol=1e-7 allocate q/angle atol=1e-8, cable/ordinary rate=1e-5, yaw rate=1e-6,
guide spin=1e-4, electrical/heat=1e-9; divide all by ten for refinement. These
are solver error units, not changed output gates. Keep the original loaded-
probe energy gate, dense independent heat audit, exact constrained response,
and 120 s per-interval budget. Preparation remains separately timed; total
review budget 420 s. Compare the same saved 1 ms output clocks and physical
position/rate/yaw/guide-speed limits. Neither the old fixed-step failure nor
the historical spatial/node gate is waived. A completed pair still needs
force/peak and spatial/event qualification before integration.

The first tool attempt rejects the old state schema before physics; V2
explicitly rebuilds the current initial state and verifies every old physical
field instead of bypassing restart checks. The 1e-7 case then accepts the full
20 ms interval with dense heat audit (117.712 s; interval energy error
-2.328e-9 J). The 1e-8 run completes mechanical integration but hits 120 s
during independent heat quadrature. Thus the pair remains incomplete.
The next run partitions the same 20 ms into four 5 ms accepted intervals,
preserving the full physical state, global energy origin and 1 ms observations.
Each interval retains the 120 s review limit; total stays 420 s. This targets
the audit-work budget, not a change in physical forces or output tolerances.

V3 accepts all four normal-tolerance intervals but its postprocessing incorrectly
feeds native tuples to a strict JSON restorer, so no complete case receipt is
credited. V4 normalizes that internal data before restoration and additionally
writes every accepted interval prefix before doing reporting calculations.
That prevents an analysis-tool failure from losing expensive accepted physical
work. The strict external restart schema itself is unchanged.

V4 completes both 20 ms cases and the declared temporal comparison in 406.696 s
including 116.499 s preparation. Maximum cable/spatial speed difference is
0.001570 m/s (<0.005), yaw-rate difference 4.134e-6 rad/s (<0.001), position
difference 2.047e-8 m (<1e-5). Both independent heat audits and the unchanged
loaded-probe energy gate pass. This is the first accepted loaded-yaw temporal
pair for this physical package, not a qualification of transport or slack.

The separate force audit also passes the existing N-output-v1 gates on the
same 21 clocks: guide vector difference 0.005724 N against 14.211 N, receiver
vector difference 1.842e-8 N against 10.594 N. Accepted-midpoint guide load
peaks agree. Evidence: `work/n09-output-units-force-audit-v1`.

Next, use those saved full states in a fresh process: reproduce 10--20 ms with
exact endpoint equality (including heat and electrical stores), then extend
both actual 20 ms endpoints to 0.2 s. Keep the same gates and 120 s interval
budgets; charge cold preparation and both histories to an explicit 1800 s
review budget. Save each accepted prefix. This tests restart integrity and
whether the initial transient can be followed into longer motion without
reapplying the impulse or changing the energy origin. Force comparison,
spatial convergence, bidirectional material transport and slack remain separate
required gates; a successful longer held-state trace cannot close N09.

The fresh-process restart is exactly equal in every saved physical field.
Both continuations to 0.2 s pass (491.976 s total including preparation and
restart). Maximum temporal spatial-speed discrepancy is 0.000588 m/s and
yaw-rate discrepancy 6.188e-5 rad/s. The separate 181-clock force audit passes:
guide-vector difference 0.007012 N, receiver difference 5.693e-6 N; accepted
guide-peak discrepancy 3.963e-7 N. Evidence:
`work/n09-output-units-continuation-v1`, `work/n09-output-units-long-force-v1`.

The next mesh screen uses 16/28/52 total cells: 8/16/32 contact-window and
4/8/16 free-span cells, retaining four straight-inlet cells. Fresh static
equilibria all pass their original force/acceleration/weight/brake gates in
132.132 s. Both adjacent comparisons pass N-output-v1's 2 mm position and
2 N + 0.5% load gates, plus 0.005 rad yaw. Final pair body displacement differs
39.69 micrometres and guide force 0.2304 N. Internal shape at common material
stations differs 40.34 micrometres; that diagnostic is not silently relabelled
as the historical nodal-velocity qualification. Three comparison-tool tests
pass. See `work/n09-swivel-spatial-static-v1`.

The moving spatial screen reuses the exact 28-cell pair, then independently
time-qualifies 16 and 52 cells before comparing 20 ms histories. Use the same
time/energy gates, existing engineering body/load limits, 0.005 rad/s spatial
yaw-rate limit and explicit internal shape/rate diagnostics; 1800 s total
review budget. This does not refine the shared straight-inlet cells or qualify
transport/slack. V1 fails before physics because a bare configuration template
omits the receiver spring; V2 reconstructs the exact supported fixture and
checks its inputs/model before strict restoration. The failed attempt remains.

V2 independently time-qualifies the 16-cell case but the 52-cell normal run
hits the unchanged 120 s interval limit at internal 0.604 ms, with no accepted
interval or heat audit. The full spatial screen therefore fails; static
agreement and the middle-mesh dynamic pass do not substitute for it.

The subsequent warmed cost audit measures mean RHS/Jacobian time at
0.00244/0.568 s for 28 cells and 0.00432/1.815 s for 52 cells. The Newton
matrix is the expensive operation. Before another run, the next candidate
reuses the same finite-probe stencil but evaluates only the two incident guide
elements for each cable-node column; global carrier/yaw/guide columns still
use the whole force. Physical evolution remains in the unchanged full RHS.
Three locality/element-assembly/hook-restoration tests pass, including both
yaw directions and end nodes. Require full matrix equivalence at three loaded
poses before the 52-cell pair, then reuse the already accepted 16/28 traces
for the spatial comparison. The 1800 s review budget and output/heat gates
stay unchanged. Sources: `work/n09-fine-mesh-cost-v1`,
`work/n09-local-contact-tests-v1`; no adoption claimed yet.
