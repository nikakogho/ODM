# Directional flux with the translating material/reel boundary

The new adapter changes only internal cable-face fluxes in the existing ALE
reel equations. Outlet forces, changing stored mass, annular winding geometry,
carrier acceleration and reel acceleration remain the existing equations.
The difference is conservative: internal face corrections telescope exactly
in total gradient and linear momentum. The corresponding elastic/kinetic and
gravity energy-rate changes are reported as numerical defect; no feedback
force is computed from a ledger residual.

`work/r13-impedance-ale-v1/summary.json` passes twelve 50 ms cases: initial
payout/retrieval, 16/32/64 cells and two maximum timesteps. Mass is unchanged,
momentum/closure/energy discrepancies are near roundoff, and trial numerical
defect remains nonnegative within the original bound. Complete-state temporal
difference is 3.74e-11; the 32/64-cell endpoint-state differences are below
6.63e-5 in the reported coordinates. Numerical defect decreases with mesh
refinement. This is not a whole-distributed-state spatial qualification.

Three focused tests pass: axial recovery of the unchanged old equations,
100 seeded internal-face conservation/passivity checks, and an independent
finite-difference energy derivative including gravity. Those gravity checks
do not qualify long-duration sag or hydrostatic equilibrium.

The material is still the soft EA100 N reference. No powered-drive adoption,
resolved finite guide, rotating carrier/harness or empirical claim is made.
The finite-amplitude periodic slack campaign separately retains a failed
pointwise-monotonicity gate even after passing its finest absolute spatial
limits and independent-solver agreement. These two results must not be merged
into a claim that all slack/coupled physics is now qualified.
