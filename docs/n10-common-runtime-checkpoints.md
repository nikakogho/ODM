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
errors or skips, sources unchanged, 66.849 s wall time (65.880 s test runner).
This is a reduced integration
checkpoint, not a distributed mission or gearbox rating.

## N10C — Thermal ownership and cooling

Optional `thermal` inputs now own nine lumped stores: motor, ESC, battery,
dump, snubber, gearbox, clutch, brake and traverse. The gearbox receives mesh,
output-viscous and extra load-dependent loss; every other drivetrain heat owner
maps exactly once. Combined environment/cable/guide heat remains outside these
nine stores; it is not relabelled as gearbox or brake heating.

The common RHS integrates excess thermal energy relative to ambient and signed
export to ambient. Temperature is ambient plus stored energy / heat capacity.
The global energy ledger still uses cumulative generated heat, so it must not
also add these stores/exports. An independent partition check verifies changes
in stored + exported energy equal changes in allocated generated heat. This
also preserves arbitrary initial hot/cold energy offsets. Signed heat import
from ambient is allowed; passive generated heat stays nonnegative.

All stores and exports survive source-bound restart. Independent dense-output
quadrature covers generated heat and cooling, not the temperature/store state
as if it were an extra passive loss. Analytical constant-power and cooling
limits, zero cooling, repeated duty, cold initial conditions and refined common
runtime cases are checked. Default capacities/conductances are explicitly
assumed examples. This checkpoint does not establish safe temperatures, rated
duty, or temperature-dependent current/brake response; that feedback is next.

Checkpoint receipt: `work/n10-thermal-tests-v1`, 32 checks, zero failures,
errors or skips, sources unchanged, 75.458 s wall time.

## N10D.1 — Temperature-to-force feedback

Motor/ESC/battery temperature scales requested current through the existing
inverter/circuit. It does not erase actual current or back-EMF and is not a
claim of physical overcurrent protection. Clutch/brake temperature scales
actual friction capacity before mode selection, during slip/heat evaluation,
at static reaction checks and at dense-output capacity events. Limits are
editable provisional linear sensitivity envelopes, not catalogue ratings.

Reduced witnesses compare cold holding with hot release/motion. A deliberately
synthetic external-heating case compares the detected holding-capacity loss
time with the analytical lumped-cooling solution at two solver tolerances.
The former constant-capacity specialized release helper is explicitly rejected
for thermal runs until separately qualified; it cannot silently bypass fade.

Checkpoint receipt: `work/n10-feedback-tests-v1`, 37 checks, zero failures,
errors or skips, sources unchanged. Includes an analytical heating-to-release
event and actual hot versus cold mechanical outcomes, not status-only flags.

## N10D.2 — Actuation, wear and electrical faults (open)

Make release/engagement delay, supply loss, hot/weak capacity and failed
actuation change actual friction limits and motion. Retain real clutch/brake
slip work and unbroken electrical state across phase boundaries. Qualify power
loss separately from zero command; cover regeneration and dump/BMS faults.

Current scoped joins: fixed-housing finite gas/piston/pad actuation (D.2a–c),
finite valve lag and actual pilot power (D.2d), battery boundaries (D.2e), dump
hysteresis/open/short faults (D.2f.1), passive inverter gate-loss rectification
(D.2f.2), dump thermal trip/recovery (D.2f.3), and catalogue-matched frozen-wear
force (D.2g). Receipts and validity boundaries are in the execution ledger.
These do not complete moving-housing pneumatic coupling, individual-caliper
asymmetry, all contactor/supply faults, dynamic wear or hardware calibration.

## N10E — Integrated qualification

Run four-quadrant, repeated-duty and fault scenarios through the joined model.
Require source-bound traces, energy/refinement/restart checks and outcomes
separate from numerical success. Return to N09's open distributed-motion gates
before any N13/N16/N18 integrated acceptance. No physical-use claim follows
from passing software tests.

The first ongoing useful-motion join is the supported 120 kg point-payload
service bench in `n10-service-bench-contract.md`. It must stop with the motor
before applying the holding calipers; residual routine brake slip is reported,
not automatically accepted as a service-brake capability. The first inherited
toy configuration failed the preload check and is retained as a counterexample.
