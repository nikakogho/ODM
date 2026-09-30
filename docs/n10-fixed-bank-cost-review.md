# Fixed-housing bank derivative cost review

The common 1.2 s prefix took 444.436 s in its cycle driver plus 223.278 s
initialization. Extending that unchanged implementation blindly to the
13 s arming candidate is not justified. The testable optimization is only
the numerical Jacobian: skip mechanical mass solves for columns that cannot
affect acceleration in the supported bank, using the existing rates-only RHS.

Full mechanical columns remain for coordinates, velocities, the first three
electrical states, finite thermal stores and active pad positions/velocities.
Other columns still evaluate the same complete heat/electrical/pneumatic RHS.
The fixed-housing/no-moving-piston guard is mandatory. The adapter's known
capacity-friction law, rather than arbitrary state-dependent external forces,
defines this scope. No state is removed from the common integrator and no
force, flow, tolerance, heat gate or event law is changed. This is opt-in,
not the default derivative or an already qualified performance improvement.

Acceptance: compare the whole Jacobian to the full finite-difference oracle,
then complete matched intervals at held, releasing and moving service states.
Compare all states/events/energy and measured total interval cost. Reject a
speedup that loses the physical or numerical gates. Allow 10 minutes per
matched-state investigation; do not launch another long mission beforehand.

Initial focused test receipt `work/n10-fixed-bank-jacobian-tests-v1` fails
because the new test supplies NumPy scalar thermal energies to a contract
requiring native finite numbers. It also unintentionally discovers eight
imported fixture test methods (11 total). Preserve that failed receipt; fix
the test data and module import before claiming the new three checks pass.
