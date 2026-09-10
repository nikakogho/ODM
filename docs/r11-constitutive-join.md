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

That one-interval diagnostic succeeds with 98 calls, versus the existing cap
of 512. It uses depth 32 and a 1e-14 s minimum refinement interval; the 1e-8
absolute/relative error tolerances are unchanged. These subdivision-budget
settings are now the default, backed by an independent finite acceleration-
jump test against its exact integral. This is a numerical budget repair, not
a smoother replacement law. Full sensitivity cases are rerun from initial
states under the new source manifest; the earlier failures remain retained.

Both fresh one-second cases complete: viscosity 1 Ns captures at 0.419920 s
with maximum energy error 5.06e-8 J; viscosity 6 Ns captures at 0.414832 s with
maximum energy error 1.14e-7 J. Neither has quiet hold at one second. These
substantially different capture times from the undamped baseline demonstrate
physical-parameter sensitivity; they are not evidence for choosing either
unmeasured coefficient. The 6 Ns case proceeds to tighter-tolerance and
four-element checks before any spatially resolved claim.

## Conservative self-contact adapter

`scripts/cable_self_contact.py` maps the existing finite-thickness contact
potential into the rotating generalized coordinates, including `-U/L` on the
payout coordinate. Four tests pass for gradients, spatial reaction balance,
backend agreement, exact off identity and invalid contact geometry. It is not
yet enabled in the lifecycle. Contact damping/tangential friction are not
claimed, and the inherited nearest-feature, local-exclusion and exact-overlap
limitations remain. The old material-velocity transport correction must not
be copied into the new mesh-coordinate state and counted twice.

The conservative self-contact adapter is now also available in the environment
and receiver path, with short active-contact energy/momentum/refinement and
restart tests. Schema v3 records its enable flag, stiffness and quadrature.
The source-frozen regression passes 141 tests in 72.49 seconds
(`work/r11-contact-joined-regression-v1`). This does not remove the contact
model's stated limitations or establish a full spatially converged lifecycle.
