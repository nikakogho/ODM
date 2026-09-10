# R09/R11/R17 editable cable constitutive ports

The rigid-person rotating environment now carries optional strain viscosity,
air drag and bending rigidity. Defaults reproduce the zero-law baseline
exactly. Receiver attachment preserves the constitutive settings; restart
schema v2 records them explicitly and rejects their omission. Source manifests
include both supporting law modules.

Bending uses `EI/h * sum(1 - tangent_i dot tangent_(i+1))`, with an explicit
payout-coordinate force from its length dependence. Tests cover the full
potential gradient, spatial momentum, zero-off parity, circular-arc continuum
convergence and rejection of unresolved hairpins. End tangents are not clamped;
neither this law nor its coefficients are empirical rope validation.

The joined environment passes energy/refinement, exact zero-off, receiver
preservation and nonzero-parameter restart tests. The source-frozen combined
regression passes 135 tests (`work/r11-constitutive-regression-v1`, 71.29 s).

## Sensitivity failures retained

Predeclared strain-viscosity trials 1 and 6 Ns, with air and bending still off,
both exhaust the adaptive refinement domain before receiver capture. These
are failed runs, not evidence of a settled or spatially resolved cable.
`work/r25-viscosity6-diagnostic-v1/interval.json` replays the failing interval:
the second element crosses strain zero with a strain rate about 1.715 /s.
The abrupt tension-only dashpot activation remains unresolved at the original
maximum depth 16. This identifies a local constitutive discontinuity; it does
not justify weakening the error tolerance or declaring a damping value real.

A bounded diagnostic tests a smaller refinement floor and greater depth while
retaining the identical physical law, absolute/relative error limits and
maximum call budget. Its outcome must be reported separately before promotion.

## Conservative self-contact adapter

`scripts/cable_self_contact.py` maps the existing finite-thickness contact
potential into the rotating generalized coordinates, including `-U/L` on the
payout coordinate. Four tests pass for gradients, spatial reaction balance,
backend agreement, exact off identity and invalid contact geometry. It is not
yet enabled in the lifecycle. Contact damping/tangential friction are not
claimed, and the inherited nearest-feature, local-exclusion and exact-overlap
limitations remain. The old material-velocity transport correction must not
be copied into the new mesh-coordinate state and counted twice.
