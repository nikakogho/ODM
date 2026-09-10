# R09/R11/R14 transport and contact investigation checkpoint

This checkpoint verifies enabling components and preserves failed continuous
cases. It does **not** close any parent R gate or claim a complete 3D system.

## What changed

- The actual-current/material/brake world has shared-stage environment forces,
  heat, an ideal finite-aperture capture point and explicit miss outcomes.
- A discrete elastic dual-gradient transport option removes the large
  semidiscrete energy loss observed in slack/capture. The original and plain
  centered schemes remain available and their failures remain recorded.
- Contact has finite-thickness geometry, support-split quadrature, passive
  normal damping, a reference-length power term, and per-step compression-domain
  checks. The compiled contact backend has seeded reference comparisons.
- A hard-contact impulse primitive conserves shared linear momentum and
  accounts collision loss, but its continuous join failed. It is not qualified.

## Numerical result is not geometric acceptance

For the 0.5 s, 16-cell, 1 mm initial-curve capture diagnostic, energy error was
1.679 J with one-sided transport, 0.3182 J with plain centered transport, and
0.00922 J with the dual-gradient transport. The latter's half-step result was
0.01590 J; the 32-cell result was 0.01183 J. These are below the original 0.05 J
energy gate, but the soft-contact trajectories contain centerline crossings.
**Therefore these trajectories fail overall.** They are not accepted merely
because their energy plots improved.

The displayed state-based plot is retained at
`work/r14-energy-centered-contact-v1/transport-and-slack.png`. It shows the
numerical run sequence and actual saved cable geometry, not a complete person/
harness model. Some implementation safeguards changed between runs; it is a
diagnostic sequence, not a perfectly controlled single-factor experiment.
Independent same-state power tests support the transport diagnosis separately.

The hard-contact continuous pilot stopped at t=0.279184 s on the bounded
contact-resolution guard. The stiffer compliant candidates also exited the
half-diameter compression domain: k=1e6 at t=0.279935 s; k=1e7 at t=0.290012 s.
Their saved failure records must not be replaced with success flags.

## Verification

- 55 focused tests pass in `work/r11-contact-domain-tests-v1` with unchanged
  sources. This suite is separate from production regression.
- The existing production suite passes 1,408 tests with zero failures, errors,
  skips or changed sources in
  `simulation/results/r14-material-components-full-v1/regression.json`.
- Finite-thickness force/potential/heat invariants, dynamic fixed-material
  refinement, mixed taut/slack transport power, momentum and smooth angular
  error refinement are tested. Angular error is not claimed exactly zero.

## Next practical design iteration

The old nominal sequence delays braking until final hold, despite allowing a
large capture overrun. The next explicit sequence applies the finite independent
brake at capture, synchronizes the clutch/drive, then releases into retrieval.
Ten and fifty Nm are declared fixture candidates, not selected hardware ratings.
Old overrun cases remain faults/adversarial cases. No energy/hold threshold was
relaxed. See `work/r14-capture-arrest-sequence.md`.

Unresolved computer work includes continuous contact validity, full hold/duty,
actual 3D perturbations, bending relevance, rotating/articulated body/harness,
shared inputs/restarts, complete fault campaigns and final viewer/release.
Missing physical measurements are not the reason those software tasks remain
open. All material/contact values remain provisional pending later real data.
