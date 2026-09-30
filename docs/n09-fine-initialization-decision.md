# Fine swivel initialization: retained failure and finite-time alternative

This investigation is pinned to the isolated `ddb208b6` physical runtime.
It does not qualify the later main-branch bank, moving material or N09 overall.

## What failed

The 100-cell 20 ms disturbed-yaw trajectory has a passing temporal pair, but
52-to-100 spatial yaw-rate difference is 0.006306 rad/s against 0.005. It stays
failed. The original 196-cell circle initializer failed badly (about 152 N
force residual); its 506 s receipt remains in `n09-swivel-196-decision-v1`.

Material-coordinate interpolation from the 100-cell equilibrium preserves
the cable route, all non-cable coordinates and the physical model except mesh.
Two focused tests pass, covering identity and invalid moving/changed-model
inputs. The prolonged static solve (`n09-swivel-196-prolongated-v2`) reaches
3.637e-9 N force residual, about 8e-11 N weight error and -76.599 Nm brake
reaction, but maximum instantaneous acceleration is 2.509e-4 m/s2 against
the historical 1e-4 gate. That gate is **not passed**. The 648.575 s solve
and its twelve final residual-floor iterations are retained.

A proposed direct-constraint response did not remove the acceleration floor:
the diagnostic gives 0.000539027293 m/s2 using either response. Its two
aborted experiments remain labelled ABORTED. Repeating this hypothesis or
silently loosening the old acceleration gate is not justified.

## Separate admission question

Can the tiny static force residual materially contaminate the short engineering
outputs? This is a different question from the failed instantaneous gate.
Before running the new disturbed trajectory, the finite-time initialization
contract declares drift limits of 1e-7 m, 5e-5 m/s, 1e-7 rad, 1e-5 rad/s and
1e-6 J over the full 20 ms probe. Two complementary checks are required:

1. Actual nonlinear zero-disturbance runs at 1e-7 and 1e-8 requested tolerance,
   using the same constrained solver, all 196 cells and four 5 ms intervals.
2. An independent conservative linear residual-energy bound over all 591
   supported coordinates; no high-frequency modes are discarded. Two finite-
   difference steps must agree, with symmetric positive-definite stiffness.

The zero-disturbance results (`n09-swivel-196-settled-v2` and `...settled-tight-v1`)
pass in 209.122 and 213.621 s including cold preparation. Maximum position
drift is 1.78e-15 m, linear speed 1.10e-11 m/s, angle 5.25e-15 rad and angular
rate 8.28e-12 rad/s. The tight receipt records four actual 1e-8 requests;
its wrapper/source sidecar is included. An earlier sampling-endpoint failure
is retained as ABORTED, not counted as passing.

For the independent bound, let delta = K^-1 f and E = f^T delta / 2.
The conservative energy bounds each coordinate speed by
sqrt(2 E (M^-1)_ii) and displacement by
|delta_i| + sqrt(2 E (K^-1)_ii). Both stiffness steps pass in 83.395 s,
with residual energy 6.16e-24 J, position bound 1.21e-13 m, velocity bound
1.51e-9 m/s and yaw-rate bound 1.23e-10 rad/s. Minimum frequency is 1.572 Hz.
This is a local linear bound, not a proof for arbitrary nonlinear motion.

## Consequence and limits

These two independently framed checks justify a separately named short-output
investigation from this state. They do not rewrite the static acceleration
verdict. `n09_swivel_residual_qualified_mesh.py` binds all admission receipts,
the identical input state and source hashes. It requires three disturbed
tolerances (1e-6, 3e-7, 1e-7), two successive temporal comparisons, then the
unchanged 100-to-196 engineering spatial gates. No force, yaw, energy, temporal
or spatial output criterion is relaxed.

The reviewed budget is 3600 s including cold preparation, with 1800 s per
trajectory and 1200 s per interval. This is one bounded final-fine-mesh
decision, not permission to keep doubling meshes. If the output or runtime
gate fails, preserve the failure and review the contact representation,
conditioning and declared engineering question before another campaign.
Even a passing result cannot close transport/slack/long-duration/joint/keeper
or mission-runtime requirements. The disturbed output campaign is underway
at the earlier checkpoint. Its final verdict is now retained below.

## Completed output investigation and bounded follow-up

The three disturbed runs complete in 2679.205 s with unchanged sources and
accepted energy checks. Overall qualification **fails**: the 1e-6 to 3e-7
pair has 0.00532478 m/s internal-node rate discrepancy against 0.005. Every
other temporal check passes; the 3e-7 to 1e-7 pair passes all checks (node
rate error 0.000696883 m/s). The original gate is not relaxed.

A separately labelled saved-data diagnostic compares 100 to 196 cells.
All engineering output discrepancies are within their original limits:
yaw rate 0.00157699 rad/s, guide force 0.268458 N, receiver force 0.006293 N,
position 2.48e-6 m. Internal spatial node-rate discrepancy remains 0.042933
m/s. This diagnostic is **not qualified**, because the required successive
temporal ladder failed. It does establish a useful reason for one additional
time run, unlike blindly refining a spatially failing output.

Prospective follow-up: reuse the source-verified 3e-7 and 1e-7 histories;
run exactly one 3e-8 history with a 1800 s total review ceiling (including
preparation). Require both adjacent comparisons, original energy/force/output
limits, and original spatial limits. Retain the failed earlier ladder and
instantaneous initialization gate separately. If this fails, stop tolerance
campaigns for this fixture and review representation/runtime. Passing cannot
close the spatial internal-velocity, slack, transport, joint or keeper work.

The follow-up **fails its interval runtime budget**, not a measured accuracy
gate: 1200 s expires during integration at internal trial time 0.000886769 s
after 9824 mechanical calls. No 5 ms interval is accepted, no motion prefix
or heat-audited trajectory is credited, and the total campaign ends after
1398.723 s including preparation. Source hashes are unchanged. Receipt:
`work/n09-swivel-196-time-followup-v1`.

Decision: stop tolerance-only retries and mesh doubling for this held fixture.
The completed coarser histories and engineering diagnostic remain useful but
do not establish the failed ladder, nodal spatial accuracy or practical mission
runtime. Further N09 work must propose a bounded contact/representation or
computational-cost change, show physical-force/work equivalence or independently
quantify its approximation, and then qualify the affected outputs. Numerical
failure is not a physical-world-only blocker; independent N10 integration
continues while this specific expensive method is parked.
