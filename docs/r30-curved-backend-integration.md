# R30: opt-in curved reconstruction integration

## Implementation boundary

`curved_gravity_flux_candidate.py` inserts the local reconstruction into the
ALE cable's acoustic face fluxes. At each internal face it uses reconstructed
traction and elastic gradient from either side; velocities retain the existing
cell values. Acoustic dissipation uses sqrt(EA/rho). Material transport and
its cut-speed dissipation remain first-order in stored cell averages.

Boundary characteristic tensions use reconstructed traction directions, with
equal/opposite changes to the carrier and terminal force ports and the reel
generalized force. A boundary requiring the tension clamp is refused; this
candidate is not a qualified slack/taut transition model.

`curved_receiver_candidate.py` locally injects this cable operator into the
existing drive, equipment, person and compliant-receiver RHS. It requires the
explicit directional slot and identifies itself as
`curved-gravity-receiver-candidate-v1`. It changes no global modules, default
backend, production solver policy, physical input or saved reference.

## Energy limitation: important

The existing cell-average stored-energy function is unchanged. Its rate under
the changed flux is differentiated analytically, and the difference is included
in the **signed numerical energy defect**, never in physical heat or a force
correction. Independent centered differences check that accounting.

This is not a proof of nonnegative dissipation, resolved subcell elastic energy,
entropy stability, or physical accuracy of arbitrary transient curved states.
Those claims would require additional numerical analysis and refinement.
The hydrostatic reconstruction is an approximation away from equilibrium.

## Verification

- Static stiff-oblique and strongly curved reference fields at 8/16/32/64
  cells, including averages that the old local law misclassified as slack.
- Reciprocal momentum and closure-rate checks with nonzero 3D velocities
  and nonzero payout; independent stored-energy directional derivative.
- Rotation covariance, zero-gravity taut limit, boundary-clamp refusal.
- Full coupled transverse equipment/terminal/cable velocity and gradient
  probes; unchanged default operator; coupled momentum/energy derivatives.

`work/r30-curved-integration-tests-v1` retains two initial test problems:
the rotation fixture passed NumPy rather than native gravity scalars to a
strict constructor, and a 1 us energy finite difference lost precision when
subtracting approximately 709 kJ totals. The fixture type was corrected;
energy now uses a three-step-size plateau with a stricter 1e-5 W tolerance.
`work/r30-curved-integration-tests-v2` passes all eight integration tests.

## Remaining qualification

`work/r30-curved-receiver-continuation-v1` completed 50 us with both DOP853
and Radau at 1e-8 tolerance and 1 us maximum steps, starting from the prior
16-cell vertical operating-point coordinates. The new backend is evaluated
afresh; the old initializer's qualification is not transferred automatically.
No events occurred. Both reported zero accounted-energy error at stored
precision and maximum accepted closure error 2.22e-16 m. Their maximum
mixed-coordinate endpoint difference was 2.85e-13, a diagnostic only, not a
dimensioned acceptance test. The source manifest stayed unchanged.

DOP853 took 10.54 s (1,227 RHS calls including quadrature); Radau took 90.92 s
(5,371 calls, 14 Jacobian evaluations). This resolves the prior transverse
domain refusal but exposes a substantial runtime cost. It is not an efficient
long-duration backend yet. No numerical budget was raised to obtain the result.

The final combined receipt, `work/r30-curved-integration-tests-v3`, contains
37 passing focused tests, including energy accounting for a moving field
whose curved cell averages appear slack to the old constitutive evaluation.

Full-state time integration is probed separately. A short vertical-start
probe does not qualify curved moving trajectories, long mission behaviour,
slack transitions, event timing, controller handoff, real hardware, or person
safety. Before promotion: dimensioned trajectory comparisons, spatial and
temporal refinement, signed-defect/stability audits, curved initial states,
payout/retrieval, split restart and event cases. R30.g4 and R40 remain open.
