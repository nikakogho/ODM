# Monolithic endpoint Coulomb prototype: small reference only

The new dense reference solves rope velocity, rotor speed and tangential
contact impulses together. Positions use backward-Euler kinematics; the
existing invariant discrete gradient supplies conservative forces. Contact
uses an endpoint tangent-disk projection equation, without a friction-speed
regularization. Model epsilon is unused by this prototype.

Seven focused tests pass: loaded static stick, analytic sliding and stopping,
no spurious stopping reversal, separate numerical-loss refinement, free limit,
exact step replay, input/budget rejection, moving-cable refinement against an
independent fine Radau sliding reference and axial-rotation covariance with
external forces. Tests cover a small number of nodes, not six-turn operation.

The ledger separates endpoint-quadrature friction heat from the positive
kinetic algorithmic loss. An intentionally coarse isolated stopping test puts
almost the entire 10 J kinetic-energy reduction in the numerical-loss column,
not the friction-heat column. It gets the stopped speed right but is not a
qualified thermal prediction. In resolved sliding tests the accumulated
algorithmic loss halves when the step halves, while the friction-work estimate
approaches the energy reduction. This is first-order numerical behavior,
not a physical rope damper.

No force/velocity projection is applied after the nonlinear solve. Its returned
state must meet the declared residual certificate. Energy and axial angular
defects are reported, not repaired. Dense finite-difference root solving is
not intended as a practical six-turn implementation. Sparse derivatives,
redundant-reaction handling, larger contact/event cases and physical/numerical
refinement are still required. R13 remains open.
