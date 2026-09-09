# R13.03 — declared refinement campaign (not yet passed)

The earlier 64-to-128-elements-per-turn comparison misses the existing one
percent gate: final angle differs by approximately 1.3 percent and the maximum
tension history by approximately 1.2 percent. Other reported metrics pass that
pairwise comparison. Those failures remain evidence, not an accepted mesh window.

The next candidate window is 128 and 256 elements per capstan turn, with outer
leads refined too. These are not total node counts: six turns and both leads
produce substantially more nodes. Both use the same six-turn geometry family,
material constants, authored reference lengths per mesh, 40 N prepared tail
reaction, rotor inertia and forcing. The newly prepared family is used together
for comparisons; no unexplained fixture hash substitution is permitted.

## Acceptance declared before the fine campaign completes

- Complete 10 ms forward pulse and exact restart continuation for each case.
- Timesteps: 5 and 2.5 microseconds at each spatial resolution.
- Root tolerance: 1e-9 m/s, with an independent 1e-10 m/s run at the
  128-elements-per-turn, 2.5-microsecond case.
- Existing one-percent limits on final angle/spin, heat, shaft work, peak spin,
  peak tension and peak displacement, plus angle/spin/heat/tension histories.
- Supplement those observables with a one-percent comparison of saved final
  cable displacement and velocity fields. Compare both piecewise-linear fields
  on the union of normalized reference-material grids, not only coarse nodes;
  measure displacement from each prepared initial geometry. Normalize by the
  finer field's maximum vector magnitude, with a 1e-9 SI scale floor for zero
  fields. This does not claim full transient nodal-field-history validation.
- Existing energy, angular impulse and numerical-loss budgets stay unchanged;
  numerical loss is not counted as physical heat.
- All comparisons in the declared window must pass. If not, refine further or
  diagnose the discrepancy, retain this failed candidate, and do not relax limits.
- Publish runtime and failures as well as accuracy; this is a local numerical
  window for the fixed-carrier reference, not a supported-body validity envelope.

## Preparation issue and response

Directly loading the 256-resolution equilibrium to 40 N exhausted its static
Newton budget. Increasing that budget from 80 to 400 did not cure the residual
plateau. A 20 N intermediate static preparation followed by 40 N converges in
three or fewer correction iterations per load update, with the original 80
iteration budget restored. Material reference lengths are unchanged. This is
fixture preparation by endpoint displacement, not simulated pretensioning.
Both final meshes have loaded free-force residual below 5e-8 N, against the
unchanged 1e-6 N fixture acceptance threshold.

## Rejected candidates and ongoing diagnosis

The 128-resolution final-field temporal comparison at 5/2.5 microseconds gives
0.7204% displacement error but 3.928% velocity error. This candidate fails even
though its aggregate temporal observables pass. The next temporal candidate is
1.25/0.625 microseconds; the same one-percent limits apply. No accepted window
has yet been established.

The 256-resolution, 5-microsecond case fails at step 1318 on the Newton iteration
budget. Resuming its rejected algebraic iterate finds a certified root; this is
diagnostic evidence only, not a complete pulse. The 256-resolution,
1.25-microsecond case instead fails at step 4534 in the line search. Its saved
direction enters sliding from a point only 2.63e-11 relatively inside the
projection boundary. A change in finite-difference spacing does not resolve
the directional mismatch.

An experimental approximate-Jacobian band of sqrt(machine epsilon) recovers
that step but fails an existing derivative-consistency test and is rejected.
A narrower 1e-10 relative band passes the 21 focused tests and a permanent
reproduction test for the newly retained failure. Its exact root residual is
1.67e-10 m/s, below the unchanged 1e-9 gate. Full pulse/replay qualification is
still running on an isolated branch; no main-runtime promotion is claimed.

A separate midpoint-kinematics experiment is also isolated and unaccepted.
Its analytic-limit tests do not replace this mesh/time/field campaign. These
alternatives must not be combined into an audit under an unchanged-method label.

The unmodified 256-resolution run also fails at step 8675 at 0.625 microseconds.
The narrow active-set candidate recovers that saved step at 6.77e-12 m/s, but
full trajectory/replay qualification is still required. The original 128/256,
5/2.5-microsecond campaign is complete and rejected: the 256 cases exhaust the
iteration and 2400-second forward budgets respectively, with unchanged sources.

## Bounded acceleration experiment

The later quasi-Newton experiment approximates only the conservative part of
the correction matrix with a midpoint Hessian. It uses the original residual,
root tolerance, physical heat and numerical-loss ledger. It falls back to the
original matrix when the approximate line search fails and after 12 iterations.
The source/provenance audit distinguishes its numerical mode and requires its
extra implementation hash. This is not the separate midpoint time integrator.

At the retained 256-resolution failure, alternating warmed measurements give
median step costs of 3.251 s for the original matrix and 2.504 s for the candidate
(1.30x), with maximum state difference 1.05e-11. This is one difficult step under
concurrent host load, not a whole-pulse speed estimate. Focused derivative/root
and provenance checks pass. Full accelerated campaigns at 0.3125/0.15625
microseconds are in progress; they retain the same 1% acceptance limits.
