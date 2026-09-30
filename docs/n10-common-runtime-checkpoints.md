# N10 common-runtime integration

N10 remains open. These checkpoints split the existing milestone; they do not
replace its acceptance criteria or close the unresolved N09 motion gates.

## N10A — Passive shaft and traverse losses

Implemented opt-in `drive_loss` inputs, shared mechanical force/reaction ports,
two separately owned heat integrals, restart and strict configuration parsing.
The gearbox law depends on transmitted mesh load and opposes output rotation.
The screw law uses its material phase derivative, including with an isolated
motor. Existing electrical, mesh-damping and output-viscous heat remain separate.
No static holding or self-locking credit is assigned by these smooth losses.
Traverse friction requires an inventoried phased rotor, not an unowned shaft.

The old no-loss configuration retains its interval layout and force law. Added
losses currently require the full finite numerical derivative in the stiff
adapter. Specialized old layouts are rejected. Independent heat quadrature
now covers every appended heat owner, rather than assuming the final three
entries are always clutch/brake/environment heat.

Tests include all torque/speed signs, virtual-power closure, isolated motion,
exact zero-law limit, force parity with mode selection, persistent heat,
malformed inputs, exact next-step restart, and 2 ms supported reduced-system
stiff solves at two tolerances. These small witnesses verify implementation;
they do not qualify the full distributed-cable package or thermal duty.

Checkpoint receipt: `work/n10-drive-loss-tests-v1`, 29 checks, zero failures,
errors or skips, sources unchanged, 136.184 s including compilation.

## N10B — Backlash and compliance

Optional `mesh_contact.backlash_rad` declares the total output-side gap. The
existing R07 non-adhesive flank law is now shared by electrical torque, common
mechanical forces, mode selection, load-dependent loss and stored-energy/heat
accounting. The old bilateral law remains unchanged when the option is absent.
The zero-gap **elastic** limit agrees; arbitrary bilateral separating damping
is deliberately not claimed equivalent to non-adhesive contact.

The tooth law clips separating damping at zero total contact torque. It retains
nonnegative dissipated power without permitting the tooth face to pull. Checks
cover both flanks, free play, engagement at two tolerances, force/heat parity,
restart and a reversal through both flanks. No selected gearbox backlash value
or tooth durability has been measured.

Checkpoint receipt: `work/n10-backlash-tests-v1`, 24 checks, zero failures,
errors or skips, sources unchanged, 65.880 s. This is a reduced integration
checkpoint, not a distributed mission or gearbox rating.

## N10C — Thermal ownership and cooling

Partition already-generated heat into thermal stores and exported cooling.
Do not count thermal storage again on top of cumulative heat. Check analytical
constant-power/cooling limits and repeated-duty restart. Provisional thermal
parameters and rated limits remain explicitly separate from measured values.

## N10D — Actuator and fault joins

Make release/engagement delay, supply loss, hot/weak capacity and failed
actuation change actual friction limits and motion. Retain real clutch/brake
slip work and unbroken electrical state across phase boundaries. Qualify power
loss separately from zero command; cover regeneration and dump/BMS faults.

## N10E — Integrated qualification

Run four-quadrant, repeated-duty and fault scenarios through the joined model.
Require source-bound traces, energy/refinement/restart checks and outcomes
separate from numerical success. Return to N09's open distributed-motion gates
before any N13/N16/N18 integrated acceptance. No physical-use claim follows
from passing software tests.
