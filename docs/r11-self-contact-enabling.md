# R11 finite-thickness self-contact enabling checkpoint

An experimental spatial contact component now prevents treating near-contact
as force-free transparent geometry. It integrates a closest-segment penalty
over reference-length quadrature and applies equal/opposite nodal forces.
Normal damping is passive; no tangential friction is claimed.

Tests cover all-coordinate potential gradients, net force/moment, dissipated
power, rotation/translation/velocity-boost invariance, pair exchange, exact
parallel-strand quadrature, mesh duplication, invalid/coincident geometry and
fixed-material dynamics. Coincident centerlines remain an explicit rejection,
not a fabricated separating impulse. Local-neighborhood exclusion and multiple
simultaneous strand contacts retain limitations in `work/r11-self-contact-notes.md`.

The fixed-material 0.05 s collision/relaxation benchmark passes its unchanged
energy/momentum gates and timestep halving. Maximum final position difference
is 2.05e-10 m; velocity difference is 5.51e-9 m/s. Source-bound evidence is in
`work/r11-fixed-contact-v1/summary.json`. This is a small dynamic component
test, not evidence for launch/capture or a qualified cable contact law.

The next join must include the reference-length dependence of contact energy
and ALE geometry transport, not merely paste the nodal forces into payout.
The continuous R14 energy/hold failure remains open. No parent R11/R14 seal
or physically validated simulation is claimed here.
