# Stage 8B - coupled independent dual-winch 3D system

## Development result

**Development gate approved by the user on 13 August 2026.** Hardware
prediction and Integration Gate I2 remain open.

Stage 8B passes all 15 declared development checks. The Stage 8A articulated
3D body is now driven by two independent Stage 5 actuator channels with the I1
clutch/brake sequence, sampled controllers, current loops, gearbox and capstan
dynamics, traction limits, torque limiters, shared battery state and separate
motor/ESC thermal states.

The key coupling invariant is explicit:

```text
rest_length_left  = initial_static_rest_left  - actual_rope_transport_left
rest_length_right = initial_static_rest_right - actual_rope_transport_right
```

Those rest lengths enter the same 3D endpoint constitutive law that calculates
geometric length, endpoint velocity and tension. An operational fault therefore
changes body motion through the actuator state itself; no ideal line command can
continue moving a faulted axis.

This is still a provisional development model, not a hardware prediction or a
human-use safety result.

## What is physically coupled now

Each side has its own capstan angular speed, actual rope transport, sampled
speed controller, phase current, motor torque, gearbox loss, reflected output
inertia, clutch, spring-applied brake, limiter, traction/slip state, sensors,
faults, and motor/ESC thermal states.

The axes share one selectable 14S2P screening battery model. Their requested DC
power is added before calculating battery current, voltage sag, SOC and pack
temperature. The body side retains Stage 8A's two rigid bodies, quaternion
orientations, stabilized ball joint, reduced-harness force/moment split and
unilateral 3D cable law.

## Governing coupling and sign convention

Positive capstan speed retrieves rope. At each 3D cable endpoint:

```text
geometric_rate = -unit_to_anchor dot endpoint_velocity
extension      = geometric_length - rest_length
extension_rate = geometric_rate + actual_rope_speed
trial_tension  = max(0, k * extension + c * extension_rate)
```

If trial tension is below capstan capacity, rope speed equals capstan surface
speed. If it exceeds capacity, tension is capped and the constitutive law is
solved for actual rope speed; their difference is recorded as slip. Tension
produces both the 3D body force and capstan load torque `tension * radius`.

The 200 Hz controller requests a speed toward each axis's target rope
retrieval. Current is limited by motor/ESC thermal derating and the available
bus-voltage/back-EMF envelope. One detected axis fault causes a coordinated
zero-current command and spring-brake application on both axes.

## Baseline results

The canonical run is
`simulation/results/stage_08b/candidate_coupled_dual_winch/summary.json`.

| Case | Result |
|---|---|
| Centered coupled lift | Reaches `y = 0.4923 m` and enters `HOLD`; target error `7.73 mm`; peak lines `968 / 968 N`; peak phase currents `34.39 / 34.39 A`. |
| Same system yawed 30 degrees | Final rotated-COM error is numerical roundoff; peak tensions unchanged. |
| Right pickup 0.12 m forward | Independent axes reach `998 / 1022 N`; body ends at `(-0.051, 0.448, -0.109) m`; peak relative 3D rotation `20.13 deg`. |
| Backward mirror | Reverses the final `z` sign exactly and preserves scalar loads and rotation. |
| Right remote timeout | Detected as `REMOTE_TIMEOUT`; both axes enter `FAULT_STOP`; post-fault retrieval progress is `5.56 mm`. |
| Right encoder stuck | Detected as `ENCODER_DISAGREEMENT`; both axes enter `FAULT_STOP`. |
| Right motor preheated to 88 C | Right current envelope derates to about `60 A`; left remains at `100 A`. This load needs only about `34.4 A`, so the trajectory is unchanged. |
| Right capstan friction reduced to 0.08 | Right capacity is `816 N`, below the `864 N` initial static requirement, so motion is rejected during preflight. |

The non-centred target error is inherited from Stage 8A: line-length targets
translate the body but do not solve arbitrary 3D rotational equilibrium. Stage
8B does not hide that under additional actuator authority.

## Verification

| Check | Result | Gate |
|---|---:|---:|
| Development checks | `15 / 15` pass | all pass |
| Nominal target error | `0.00773 m` | `< 0.025 m` |
| Coordinate-yaw final-COM error | numerical roundoff | `< 0.0002 m` |
| Out-of-plane mirror final-z sum | numerical roundoff | `< 0.005 m` |
| Maximum joint position gap | about `1.2e-12 m` | `< 0.0003 m` |
| Maximum quaternion norm error | `2.22e-16` | `< 1e-8` |
| Maximum harness moment closure error | about `1.21e-13 N m` | `< 1e-6 N m` |
| Maximum mechanical energy residual | `0.0116 J` | `< 2 J` |
| Maximum electrical bus-power residual | numerical roundoff | `< 1 W` |
| Half-step final-COM difference | `5.65e-7 m` | `< 0.003 m` |
| Half-step peak-tension difference | `1.10 N` | `< 12 N` |

The complete repository suite passes 188 tests after adding the 13 dedicated
Stage 8B tests.

## Important I1 geometry finding

I1 correctly preserves the A3 handoff at `8.8358 m` paid-out length with
`0.2137 m` inherited slack, but it is a mirrored point-mass chord. The current
Stage 8A reduced-harness endpoints are about `4.4 m` from their provisional
anchors. Copying the I1 absolute length into this geometry would create several
metres of fictional slack or require a silent reset.

Stage 8B therefore reuses the verified I1 sequencing and actuator-state
contract but does **not** claim exact A3-to-3D path continuity. Track A5 now
provides reduced 3D flight and an actual first-contact snapshot, but its contact
response remains detached. A5B must couple that response, one canonical cable,
proof and the Stage 8B body/harness state before Integration Gate I2 can map the
path without resetting paid-out rope.

## Deliberately absent

- exact hardware maps for the owned motor/ESC and selected drivetrain parts;
- exact 3D deployment-to-harness rope path and inherited A3 slack;
- A5 projectile, launcher, recoil, target contact and capture;
- Stage 9 detailed harness straps, routing, fit, sliding and body contact;
- cable mass, sag, guide contact, storage-spool dynamics and wear;
- chassis, anchor, wall, obstacle and structural compliance/failure;
- independent fall arrest and rescue state.

## Approval record and next gate

Stage 8B received development approval on 13 August 2026. The approval accepts
the actuator/body coupling as the current verified layer while keeping hardware
prediction and exact I2 path continuity open. A5 now establishes reduced 3D
flight and receiver-entry classification; A5B must establish continuous contact
and full shared state. Only then may Integration Gate I2 join it to Stage 8B
before the detailed Stage 9 harness is added.

Reproduce with:

```powershell
python simulation/scripts/run_stage_08b.py --run-id candidate_coupled_dual_winch
python -m unittest simulation/tests/test_stage08b_coupled_dual_winch_3d.py -v
```
