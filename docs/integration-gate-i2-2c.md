# Integration Gate I2-2C — short wall-supported ascent

## Decision

**Development gate passed: 20/20 checks.** The canonical simulation imports
the exact sealed I2-2B runtime and completes a force-driven 0.50 m vertical
rise while retaining compliant wall contact, both captured receivers and both
locked drive clutches. The inherited ground-force boundary is explicitly
disabled and returns exactly zero reaction throughout I2-2C.

This is a simulation-development result, not hardware validation. It does not
authorize construction, wearing, launch, lifting or support release.

Canonical artifacts:

- scenario: `simulation/scenarios/integration_i2_supported_ascent_3d.json`;
- model: `simulation/src/odm_sim/integration_i2_supported_ascent_3d.py`;
- runner: `simulation/scripts/run_integration_i2_supported_ascent.py`;
- tests: `simulation/tests/test_integration_i2_supported_ascent_3d.py`;
- result: `simulation/results/integration_i2_supported_ascent/candidate_short_supported_ascent_3d/`.

## What this gate actually does

The starting state is not rebuilt from summary values. Body, projectile,
cable, drive-axis, brake, clutch, limiter, battery, electrical, thermal,
supervisor and absolute-clock fields are copied from I2-2B and recursively
compared with the serialized checkpoint. Both recomputed line tensions must
also match the checkpoint diagnostics before the first right-hand-side call.

The 26 body states are advanced by classical RK4. Height is never assigned to
the command. Cable direction/stretch produces body forces; capstan transport,
axis dynamics, gravity, joint forces and the finite wall-pad reaction determine
the resulting motion. The captured projectile at each receiver remains a rigid
keeper constraint whose reaction is recomputed at every force evaluation.

The supervisor proceeds through:

| Event | Elapsed I2-2C time |
|---|---:|
| exact I2-2B import and interlock verification | 0.000 s |
| brake release, clutches retained | 0.500 s |
| force-driven supported ascent begins | 0.850 s |
| commanded-height band first entered | 5.220 s |
| settled target; spring-brake application begins | 8.865 s |
| brake-held observation complete | 10.210 s |

## Nominal result

| Quantity | Result | Development boundary |
|---|---:|---:|
| Requested / final rise | 0.5000 / 0.4971 m | final error <= 0.010 m |
| Transient height overshoot | 0.05986 m | <= 0.075 m |
| Final COM speed | 3.03e-6 m/s | <= 0.015 m/s |
| Final body angular speed | 4.36e-5 rad/s | <= 0.030 rad/s |
| Final line tension, left/right | 807.60 / 807.60 N | tracked independently |
| Peak / minimum-moving line tension | 814.88 / 797.06 N | <= 1400 / >= 600 N |
| Peak phase current | 24.65 A | <= modeled 100 A limit |
| Peak body speed | 0.1505 m/s | <= 0.35 m/s |
| Minimum / peak wall normal | 163.31 / 195.89 N | minimum >= 20 N; peak <= 1000 N |
| Maximum wall penetration | 6.53 mm | <= 25 mm |
| Maximum ground reaction | exactly 0 N | ground evaluator disabled |

The approximately 60 mm transient height overshoot is not hidden by the small
final error. It is the deceleration excursion of this provisional controller
and is now an explicit gate. It remains a control-design quantity to improve,
not evidence that this trajectory is suitable for a person.

## Fault campaign

Every injected fault has a deterministic detector and ends in
`I2_2C_FAULT_BRAKE_HELD`. Wall support remains above 20 N, ground reaction stays
zero, both receivers and clutches remain retained, and the mechanical limiter
does not trip.

| Fault | Detector | Peak tension | Peak body speed | Post-trigger descent |
|---|---|---:|---:|---:|
| wall-contact feedback loss | sensor/physical disagreement | 819.5 N | 0.053 m/s | 0 m |
| right independent encoder stuck | encoder disagreement | 831.9 N | 0.098 m/s | 0 m |
| right keeper feedback loss | keeper feedback | 804.2 N | 0.003 m/s | 0 m |
| remote heartbeat loss | 0.25 s timeout | 836.6 N | 0.112 m/s | 0 m |
| excessive ascent command | range rejection | 801.1 N | 0 m/s | 0 m |
| right tension reading biased low | line mismatch | 1225.5 N | 0.232 m/s | 0 m |
| dual drive power loss | power loss | 972.4 N | 0.125 m/s | 0.0107 m |

Powered faults use a provisional 0.75 s controlled stop followed by a 0.75 s
spring-brake application. Dual power loss skips powered deceleration and ramps
the passive brake directly. These are Grade-D design inputs, not measured brake
timings.

The external capstan encoder is modeled as an independent safety monitor. The
VESC inner commutation/speed estimate is separate. An audit run that incorrectly
fed the stuck external encoder into the motor loop produced a 5.05 kN tension,
1.49 m/s body speed and limiter trip. That result was rejected. Separating the
monitor from the inner loop removes this avoidable single-sensor runaway in the
current architecture, but the exact purchased motor sensing and VESC setup must
later be confirmed and measured.

## Perturbation and numerical checks

The 0.25 m and 0.75 m rise variants both complete and settle. Wall-pad stiffness
at -25% and +25% also completes after changing nominal compression so the exact
imported state starts at the same physical wall force; changing stiffness alone
would have changed the initial equilibrium and was rejected as a confounded
test.

| Check | Result | Gate |
|---|---:|---:|
| Half-step final-position difference | 4.08e-5 m | <= 0.002 m |
| Half-step peak-tension difference | 0.101 N | <= 5 N |
| Half-step ascent-duration difference | 0.005 s | <= 0.025 s |
| Cable/endpoint residual | 4.37e-12 | <= 1e-8 |
| Linear momentum residual | 8.53e-14 N s | <= 0.8 N s |
| Angular momentum residual | 1.28e-10 N m s | <= 1.0 N m s |
| Mechanical-energy residual | 0.141 J | <= 8 J |
| Electrical power residual | 1.96e-12 W | <= 1e-6 W |
| Thermal-energy residual | 1.09e-10 J | <= 0.05 J |

The I2-2B and I2-2C focused suites pass 22/22 tests. The independent
full-repository suite passes **291/291 tests in 1226.599 s** with exit code 0.

## Problems found and addressed during the gate

1. **Stale parent diagnostic fields.** I2-2B's summary had the correct final
   801 N tensions, but its runtime retained older diagnostic values. The solver
   had not consumed those fields, so prior dynamics were unchanged; I2-2B was
   repaired, resealed and regression-tested before I2-2C imported it.
2. **Hidden ground balance force.** The inherited transition evaluator could
   synthesize the vertical force needed to maintain its earlier ground
   boundary. I2-2C now explicitly disables it rather than merely checking that
   its nominal value happens to be small.
3. **Confounded wall-stiffness sweep.** Changing stiffness at fixed penetration
   changed the initial force. Perturbations now preserve initial wall force by
   recomputing equilibrium pad compression.
4. **Unsafe encoder feedback coupling.** A stuck independent encoder was first
   allowed to corrupt the inner motor loop and created a severe simulated
   runaway. The model now enforces the intended separated-feedback architecture
   and has a fault-envelope acceptance gate.
5. **Ungated height overshoot.** Peak height was recorded but not accepted or
   rejected. It is now explicitly limited in nominal and perturbation cases.

## What this still does not contain

- actual harness make/size, adjustment, webbing paths, strap mechanics, sliding,
  clothing/body contact, local pressure or anatomy;
- distributed cable mass, sag, wave propagation, bending, whip, guide contact,
  termination mechanics or winding-layer contact;
- measured motor, gearbox, capstan, brake, clutch and limiter inertia/maps;
- receiver, wall substrate, chassis, shaft, fastener or harness structural FEA;
- hands, feet, gait, active balance, environmental loads, wear, fatigue,
  tolerances or common-cause failure analysis;
- physical validation or any human-injury/safety criterion.

## Next gate

I2-2C is sufficient to proceed to Stage 9A: the adaptable 3D human/harness
geometry and validated input contract. The next gate should initially add no
new motion. It must make body dimensions, harness position, routing, connectors
and coordinate frames explicit and inspectable before strap/contact dynamics
are added in Stage 9B. The full remaining path is in
`docs/remaining-work-roadmap.md`.
