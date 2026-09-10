# Investigation budget review — 2026-09-10

The initial continuous-capture diagnosis plus contact/transport work exceeded
the default 30-minute investigation block. This review does not raise any
numerical acceptance threshold or call a partial result complete.

Progress justifying a further bounded block:

- Actual continuous failure retained (2.30 J / no hold), and timestep versus
  spatial error separated rather than repeatedly shrinking dt.
- Missing self-contact implemented and independently checked, but its failure
  to fix the baseline energy error explicitly retained.
- Centered transport reduces the error but still fails (0.25–0.32 J).
- A discrete elastic dual-gradient identity now passes mixed 3D taut/slack
  power tests. Angular transport error is measured and mesh-refines; it is
  not claimed exactly conserved.
- Individual diagnostic cases remain below the 10-minute limit; an explicit
  runner limit now records a failed checkpoint if that budget is exceeded.

Next bounded decision: run the energy-consistent transport alternative through
the same capture transition, followed by genuine time/mesh refinement if its
energy/geometry behavior is acceptable. Do not tune damping to remove a
discretization error. Do not expand into an expensive capstan/contact solver
rewrite merely because the earlier method fails. Stable continuous loaded
hold, body rotation/harness, full stiffness and final duty remain separate work.
