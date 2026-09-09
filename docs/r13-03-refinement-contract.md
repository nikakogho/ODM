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
