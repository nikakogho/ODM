# R30.g4.a.2: separate vertical gravity-balanced flux candidate

This tests a numerical reconstruction derived from hydrostatic balance. It
does not subtract the measured residual from a trajectory, change gravity,
freeze cable cells or modify the production backend.

For upward taut vertical cable cells, reconstruct stress from each center to
its faces using half the cell's gravitational load. At an interior face the
two hydrostatic reconstructions coincide. Use the departure from that balance
in the dissipative strain flux. The central interior momentum flux remains
unchanged; endpoint tractions change consistently with the reconstructed face
values, and their equal-and-opposite body/hook reactions are included.

`vertical_gravity_flux_candidate.py` is explicit and opt-in. It refuses
nonvertical/slack fields, nonvertical velocities and cases where boundary
clamping would invalidate this reconstruction. It does not claim a general
3D, contact, capture or hybrid controller implementation. Its energy-defect
rate is adjusted from the analytically derived change in energy rates; that
bookkeeping never changes a force. Numerical defect is not physical heat.

## Tests and short motion

`work/r30-vertical-gravity-flux-tests-v2` passes 13 tests, including eight
earlier residual/diagnostic tests and five candidate tests:

- Hydrostatic cells and reconstructed endpoint tractions at five mesh sizes.
- Exact original-operator parity when gravity is zero.
- Unchanged total momentum and closure rates under the paired corrections.
- Energy-rate accounting checked against an independent centered derivative
  of the stored-energy expression, rather than the candidate's rate formula.
- Refusal of unsupported geometry, slack and clamped boundary cases.

V1's five candidate tests also pass; V2 corrects a misleading test-method name
which said complex-step while the implementation used centered real differences.
The real-difference test remains an independent numerical check, not an exact
analytic proof of all energy behavior.

`work/r30-vertical-gravity-flux-motion-v1` passes six cases: static and a
0.01 m/s sinusoidal cable-velocity perturbation at 8, 16 and 32 cells. Each
advances for **50 microseconds**, at two timestep/tolerance settings. Constant
external body/hook forces and drive force are explicitly calculated to support
the hydrostatic reference; these are test-fixture inputs, not person support
or an actual receiver. The static state is preserved within the declared
bound, and the perturbed state actually evolves. Endpoint temporal state and
tension differences, accepted-state energy/closure and nonzero-wave checks pass.
All sources remain unchanged. The entire six-case run takes 3.433 s on this host.

This is temporal verification at three meshes, **not** cross-mesh convergence
of the wave solution. It is also not the earlier 50 millisecond person trace.
No existing reference artifact or default solver is replaced by this result.

## Remaining gate

Test generalized reconstruction and coupled endpoint/housing energy/momentum
accounting before joining it to the receiver/person model. Then rerun the
stationary residual audit, implement the declared bounded free-variable solve,
and test motion/events. The proposed face rule alone does not initialize the
old receiver preload, current or motor/gear deflection for the changed load.
