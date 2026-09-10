# R19/R20 articulated person–winding mechanical join

`scripts/body_winding_join.py` connects the cable/drum/chassis coordinates to
the explicit segment tree through tension-only straps. The person root is
independent of the chassis; each strap has a chassis-local attachment, person
segment index, segment-local attachment, rest length, stiffness and damping.
All endpoints move with their bodies. Equal-and-opposite loads are mapped by
virtual work, including their moments. Joint damping and strap dissipation
have a common heat ledger.

Duplicate person/lower-body mass in the cable model is rejected, as are
inconsistent gravity fields. A 40 kg chassis and separately specified
40 + 80 kg two-segment person are a synthetic test fixture, not measured
anthropometry. Segment masses, inertias and attachment geometry are editable.

Five tests pass: total translating mass, explicit input rejection, finite-
difference strap-energy gradient, spatial reaction balance, slack/fast
unloading passivity, and a short paired-timestep trajectory with energy,
linear momentum and angular momentum checks. The dynamic horizon is only
0.1 ms: this is a force/integration join regression, not an operational run.

The model does not yet join the actual-current circuit or lifecycle, nor
does it include tissue contact, strap sliding, joint limits or measured
body parameters. R19/R20 remain open.

A separate 0.05-second force-transfer fixture now completes at 100 and 50 us
steps (`work/r20-articulated-transfer-v1` and `...-half-v1`). Both preserve
accounted energy within 4.0e-14 J and spatial momenta within 3.6e-15 in their
respective units. This deliberately soft, zero-gravity fixture demonstrates
motion and reciprocal load transfer, not realistic cable stiffness or a
loaded harness. It must not replace the operational campaign.
