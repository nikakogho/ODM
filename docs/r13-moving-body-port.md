# Moving cable attachment on the existing articulated body

The fast cable branch previously had translating endpoint masses, whereas the
articulated-body branch already had segment rotation, mass/inertia and exact
joint geometry. `cable_body_port.py` connects those existing components at an
editable segment-local point; it does not invent a second body model.

The point Jacobian maps body rates to the cable endpoint velocity. Its transpose
maps cable traction back to generalized body force, so an offset attachment
produces both force and moment and the two sides exchange equal power. The
auxiliary cable endpoint's unit mass is explicitly removed from energy and
momentum when replaced by the actual articulated body: no double counting.

Four focused tests pass: zero-offset point-mass recovery, independently known
offset torque, a two-segment energy/momentum/closure derivative check, and invalid
model rejection. For example, a 2 N axial pull at a 0.2 m offset creates the
expected 0.4 Nm moment, not a second independent force.

The evolving 16/32/64-cell, timestep and second-solver campaign now passes
(`work/r13-cable-body-port-v1`). Energy error is below 3.8e-16 J, linear-momentum
error below 3.9e-16 kg m/s, and angular-momentum error below 1.7e-11 kg m2/s.
The 32/64-cell endpoint mixed-state difference is 4.21e-5; timestep/solver
complete-state difference is 3.64e-14. All cases actually rotate. Four tests
and unchanged-source checks pass. These small errors are specific to this
short, mildly rotating fixture, not a universal angular-conservation proof.
Its stated scope is fixed cable material, EA100 N, zero gravity, a freely
rotating 40 kg body and 50 ms duration. This is an interface qualification,
not a full-stiffness loaded-person or harness result.

## What must still be joined

Payout/retrieval changes which mass belongs to free cable and stored rope. A
rotating carrier also needs the correct material angular-momentum flux, storage
inertia, rotor/housing reactions and finite guide geometry. Merely applying
traction torque to this fixed-material adapter would not supply those terms.
The existing variational rotating/winding reference remains the independent
comparison for that next join. These omissions must not be hidden by drawing a
rotating person around the translation-only powered model.
