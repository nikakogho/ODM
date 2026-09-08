# R13 drive join: explicit implementation contract

Status: design contract, not an integrated powered result.

## Owned states and ports

The material state owns traction and storage angles and relative angular speeds.
The articulated state owns each other rotor exactly once. The intended chain is
motor → compliant gearbox → clutch → intermediate shaft → disconnecting limiter
→ traction rotor. A friction contact is not itself a disconnecting limiter:
the latter also needs its mechanical trip condition, latched state and event.

The common mechanical mass matrix includes carrier/rotor cross terms. All
contact pressures and clutch/brake forces must use that same acceleration solve.
A static-contact calculation on an isolated rotor, followed by a different
body/cable calculation, is not acceptable evidence for the joined system.

Direct clutch contacts require aligned rotor axes. Their relative velocity is
`omega_first - omega_second`; the equal/opposite relative-coordinate torques
have power `torque * relative_velocity`. Slip heat is its negative. Stick-force
roundoff work and velocity-projection work remain separate numerical ledgers.

## Continuous powered equations

Within a fixed electrical topology, use one common stage state:

- `L dI/dt = duty * Vbus - R * I - kt * omega_motor`;
- `Cbus dVbus/dt = Ibattery - duty * I - Idump`;
- `Cchemical dVocv/dt = -Ibattery`;
- motor relative torque `kt * I - viscous * omega_motor`;
- gearbox relative deflection `theta_motor / ratio - theta_output`;
- gearbox torques `-Tmesh / ratio` and `+Tmesh`.

Resistance and branch terms depend on the explicit topology. Snubber, passive
diodes, battery contactor, BMS opening and dump engagement cannot be replaced by
setting PWM duty to zero. Command loss and power loss are different cases.

Electrical and gear energy stores plus all physical heat must balance true
external work and separately tracked numerical work. In particular, the
mechanical-only external-work ledger includes motor/gear port work if they are
provided as inputs: subtracting that ledger in a combined electric/mechanical
balance would double-count an internal transfer. The joined implementation must
partition these terms explicitly.

## Required verification before the powered join passes

1. Recover the existing unpowered articulated/material trajectory with the new
   branches disabled, including contact events and restart state.
2. Check instantaneous combined power for both motor directions, generating and
   motoring current, both gearbox flanks, slip, stick and open contacts.
3. Evolve nonzero current and backlash traversal on the same RK/implicit stages
   as the material and body; halve time and event tolerances independently.
4. Localize topology changes and mechanical disconnection; restart immediately
   before/after them and during partial stick/slip.
5. Exercise command loss, power loss, battery opening, regeneration, brake
   engagement and mechanically triggered limiter opening without converting a
   failed physical voltage/contact condition into numerical damping.
6. Run the supported forward-wall scenario with declared provisional material
   stiffness and mass, followed by realistic-stiffness refinement/runtime gates.

Finite inventory impacts remain a separate open issue: impulsive guide pressure
can imply impulsive friction. The existing isolated inventory impulse primitive
does not establish a valid combined impact law. An explicit compliant end law
or a coupled impulse contact solve is required before that claim can pass.
