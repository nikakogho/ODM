# Pre-attached receiver in the flux/current model

Regression checkpoint: 334 tests passed, zero failures/errors/skips, unchanged
source hashes, 137.629 s. `work/r13-flux-receiver-regression-v1/summary.json`.

The optional receiver is now evaluated from the evolving hook position and
velocity at every rigid-current and split-current RK stage. Its linear spring
potential and nonnegative viscous heat are separate from the signed cable
numerical defect. The environmental power is removed from the internal
electrical/shaft power residual, since it is an external mechanical port.

This is a pre-attached point receiver, not a capture algorithm, wall model,
retention rating or proof that a thrown hook will attach. Housing orientation
is still fixed and the carrier is translational. The 160 kg supported reference
is a lumped 120 kg person plus 40 kg equipment, not an articulated person.

## State and restart contract

The rigid-current state appends receiver heat after housing impulse; the
independent-rotor state does likewise. All earlier physical coordinates retain
their indices. Both complete checkpoints restore the optional environment
parameters and retain the extra physical heat. Older source-bound snapshots
intentionally remain tied to their original sources; they are not silently
migrated. Receiver stiffness and damping contribute to explicit timestep guards.

Focused tests cover random complete energy derivatives, receiver force/heat,
rigid-coupling recovery under gravity, exact enabled-receiver continuation and
rejection of unresolved receiver stiffness. Existing no-environment tests remain
in the regression. These checks do not prove temporal or spatial convergence of
a long run.

## Supported-load experiment

`scripts/run_supported_flux_reference.py` starts from a continuum static tension
field sampled at cell centres with EA 2.5 MN and line density 0.015 kg/m. Those
are provisional inputs, not measured properties. It uses a 1 m free line and
24 m stored on an equivalent annulus. A pre-attached spring supplies the total
system weight. The flux discretization is not claimed to be well-balanced:
gravity-related geometry defects and initial numerical drift must be reported,
not interpreted as physical damping.

The first harness invocation rejected a NumPy scalar timestep; the harness was
corrected to pass a native float without weakening the validator. The next
campaign deliberately retains a 100 N m brake reference. Preliminary results
show slip: the filled drum radius requires more torque than this capacity.
The completed reference (`work/r13-supported-flux-reference-v2`) fails the hold
criterion, while energy and timestep refinement pass: approximately 0.09755 mm
of line pays out in 1 ms at 16 cells, generating 0.14016 J of brake heat.
The actual effective radius is 69.597 mm; static reaction is 109.5204 N m.

The separate 150 N m campaign (`work/r13-supported-flux-hold-v1`) passes all
declared gates on 4/8/16 cells and both timesteps. Payout and brake heat remain
zero. Maximum energy residual is 1.17e-10 J, temporal state difference 8.79e-12.
Carrier drift decreases from 7.25e-12 m to 1.83e-12 m under spatial refinement;
this is numerical drift, not proof of exact static preservation.
These capacities are simulation inputs, not purchased hardware ratings.

Two support-specific tests verify total weight receipt and the radius-dependent
capacity threshold. A first exact-zero acceleration assertion encountered
6.67e-13 m/s2 cancellation error; its replacement bounds the equation residual
at 1e-10 rather than requiring bitwise cancellation. All 336 experimental tests
pass with unchanged sources in 135.180 s; report:
`work/r13-supported-flux-regression-v1/summary.json`.
