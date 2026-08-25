# Anchor Deployment Track A0 — Specification and Shared State

## Gate status

**Specification approved. Track A1 numeric model approved on 19 July 2026.**

## Event

A hand command requests launch from one side. A tethered
projectile/attachment device leaves a defined launcher pose, pays tether out
from a defined storage/spool/guide path, travels to a specified target surface,
and either misses, contacts without capture, captures, or fails after capture.

No simulation may convert `wall contact` directly into `secure anchor`.

## State sequence

```text
DISARMED
  -> ARMED
  -> TRIGGER_REQUESTED
  -> LAUNCHING
  -> FREE_FLIGHT_WITH_TETHER_PAYOUT
  -> MISSED | CONTACTED
  -> BOUNCED/RELEASED | CAPTURED_UNPROVEN
  -> LOAD_PROOF_IN_SIMULATION
  -> READY_FOR_SLACK_PICKUP | FAILED
  -> RETRACTION
```

Every transition has an explicit trigger, timestamp, preconditions, and saved
state. Remote packet receipt is distinct from trigger authorization and physical
launcher actuation.

## Shared deployment-to-retraction state

At Integration Gate I1, Track A must hand Track R all of the following without
resetting them:

- projectile/attachment position, orientation, velocity, and angular velocity;
- capture/contact state and target reaction state;
- deployed unstretched tether length and elastic strain;
- tether segment positions/velocities or reduced equivalent state;
- tension and slack distribution;
- drum angle, speed, winding layer, remaining stored cable, and guide state;
- motor/gearbox/ESC/battery/controller states;
- launcher/body recoil state;
- remote command, fault, and interlock state.

## Track A inputs

The exact-input template reserves fields for launcher geometry and pose,
projectile geometry/mass/inertia, energy-source force or pressure curve, tether
exit/routing/winding state, target geometry/material layers, contact/capture law,
post-capture capacity/failure model, remote timing, and environment.

The first numeric stage, A1, will use an explicitly synthetic 1D launcher force
and target distance so its momentum and energy equations can be checked by hand.
It will not choose or describe a real launcher construction.

## Corrections that A1 must include

- launch tail tension is a separate 0.5–5 N sweep; the 40 N traction-tail value
  does not apply during payout;
- the default prototype storage is a manually flaked rope bag with a releasable
  guide/tensioner, while a high-speed spool remains a comparison case;
- motor/gearbox-side inertia, free clutch-half inertia, capstan inertia and any
  storage-spool inertia are separate states while the clutch is open;
- clutch output-half, capstan, guide and optional spool speed limits are hard
  gates; the current 1,000 rpm commercial clutch reference is not presumed
  suitable for projectile payout;
- A1 reports tail work, peak component rpm, projectile energy, rope kinetic
  energy and recoil separately.
