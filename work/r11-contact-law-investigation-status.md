# Contact law investigation status

The original soft contact law (100,000 N/m^2, 10 Ns/m^2) allows centerline
crossings in the capture case. It is invalid for that trajectory, despite the
improved transport energy result. Time/mesh refinement of its energy cannot
override the geometry failure.

The first velocity-projection hard-contact primitive passes instantaneous
shared-mass heat/momentum tests, but its continuous join fails at the bounded
contact-resolution limit. Under sustained contact, projecting velocities alone
does not supply the necessary continuous constraint response. This branch is
not an enabled/qualified remedy. Do not turn its recursive step reduction into
another unbounded solver investigation.

The current bounded alternative is a stiffer compliant law with a per-step
domain cutoff: centerline separation must remain at least half a diameter.
That cutoff is only a permissive non-crossing/compression-domain screen, not a
validated prediction of allowable rope flattening. It was declared before the
new runs; neither energy nor prior acceptance thresholds were relaxed.

Compare (k,c)=(1e6,50) and (1e7,150) in SI per-reference-length units, with
eight-point support-split quadrature. These are provisional law candidates,
not measured properties or tuned physical validation. If they fail, retain
the failure rather than silently letting strands cross. Their physical
uncertainty and sensitivity still need the R30/R33/R34 treatment.

The present initial perturbation is planar (all z remain zero by symmetry).
Follow it with a separately declared out-of-plane perturbation and rigid-frame
rotation checks; do not call a planar trajectory evidence for all 3D cases.
Bending, torsion, body rotation/harness and full-stiffness duty remain open.
