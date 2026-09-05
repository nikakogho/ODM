# Integration Gate I2-2C short wall-supported ascent report

- Development acceptance: **PASS (20/20)**
- Hardware predictive: **NO**
- Real-world motion or support release authorized: **NO**

I2-2C imports every runtime field from the sealed I2-2B state, then models a 0.50 m force-driven rise. Both receivers and drive clutches remain retained, the compliant wall pad remains loaded, and ground load is forbidden during ascent.

## Nominal sequence

| Event | Elapsed I2-2C time (s) |
|---|---:|
| `sealed_i2_2b_checkpoint_imported_field_exact` | 0.000 |
| `wall_contact_two_receivers_and_both_brakes_verified` | 0.000 |
| `state_brake_release_clutches_retained` | 0.500 |
| `state_force_driven_wall_supported_ascent` | 0.850 |
| `commanded_height_band_entered` | 5.220 |
| `target_settled_begin_spring_brake_application` | 8.865 |
| `short_ascent_brake_hold_observation_complete` | 10.210 |

## Nominal result

- Rise: `0.4971 m` requested `0.5000 m`; final error `2.95 mm`; maximum transient height overshoot `59.86 mm`.
- Final line tension: `807.60 / 807.60 N`; peak `814.88 N`.
- Wall normal: minimum during motion `163.31 N`, peak `195.89 N`; maximum penetration `6.53 mm`.
- Ground normal: peak `0.000000 N`.
- Final COM/angular speed: `3.033e-06 m/s`, `4.359e-05 rad/s`.
- Peak body speed/current: `0.151 m/s`, `24.65 A`.

## Numerical and conservation checks

- Checkpoint import/diagnostic mismatch: `0.000e+00`, `0.000e+00 N`.
- Cable/endpoint residual: `4.373e-12`.
- Linear/angular momentum residual: `8.527e-14 N s`, `1.285e-10 N m s`.
- Mechanical/electrical/thermal residual maxima: `1.414e-01 J`, `1.957e-12 W`, `1.088e-10 J`.
- Half-step final-position/peak-tension/ascent-duration differences: `4.076e-05 m`, `1.012e-01 N`, `5.000e-03 s`.

## Injected faults

| Case | Detected fault | Terminal | Maximum post-fault descent (m) |
|---|---|---|---:|
| `wall_contact_feedback_loss` | `WALL_CONTACT_SENSOR_DISAGREEMENT` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `right_encoder_stuck` | `RIGHT_ENCODER_DISAGREEMENT` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `right_keeper_feedback_loss` | `RIGHT_KEEPER_FEEDBACK_LOSS` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `remote_heartbeat_loss` | `REMOTE_TIMEOUT` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `excessive_ascent_command` | `COMMAND_RANGE_REJECTED` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `right_tension_bias_low` | `LINE_TENSION_MISMATCH` | `I2_2C_FAULT_BRAKE_HELD` | 0.0000 |
| `dual_drive_power_loss` | `DRIVE_POWER_LOSS` | `I2_2C_FAULT_BRAKE_HELD` | 0.0107 |

## Bounded stress sweep

| Variant | Completed | Rise (m) | Minimum wall normal (N) | Peak tension (N) |
|---|---:|---:|---:|---:|
| `short_0_25m_rise` | yes | 0.2473 | 163.3 | 812.2 |
| `long_0_75m_rise` | yes | 0.7471 | 163.3 | 820.0 |
| `wall_stiffness_minus_25pct_equilibrated` | yes | 0.4971 | 163.3 | 814.9 |
| `wall_stiffness_plus_25pct_equilibrated` | yes | 0.4971 | 163.3 | 814.9 |

## Acceptance checks

- [x] `sealed_i2_2b_state_import_is_field_exact_and_diagnostics_are_current`
- [x] `nominal_completes_declared_short_ascent_and_brake_hold`
- [x] `height_overshoot_is_explicitly_bounded`
- [x] `wall_support_is_retained_throughout_motion`
- [x] `ground_is_not_used_as_ascent_support`
- [x] `body_motion_is_force_driven_not_prescribed`
- [x] `clutches_remain_verified_locked`
- [x] `tension_control_stays_inside_dynamic_gates`
- [x] `wall_contact_stays_inside_declared_gates`
- [x] `receiver_retention_survives_ascent`
- [x] `cable_transport_and_multibody_constraints_close`
- [x] `drive_current_speed_and_limiter_stay_nominal`
- [x] `momentum_and_mechanical_energy_ledgers_are_bounded`
- [x] `electrical_and_thermal_ledgers_are_bounded`
- [x] `all_injected_faults_are_detected_and_brake_held`
- [x] `fault_dynamic_envelopes_and_retention_remain_bounded`
- [x] `fault_cases_retain_wall_support_avoid_ground_and_bound_descent`
- [x] `bounded_parameter_stress_sweep_completes_supported`
- [x] `time_step_refinement_is_converged`
- [x] `stage_scope_remains_short_supported_ascent_only`

## Boundary and remaining work

This gate demonstrates a numerically consistent short supported ascent only inside the declared lumped-parameter model. It does not validate a person-carrying device. Detailed harness routing, strap contact and anatomy; distributed cable mass, sag and guide contact; measured drivetrain inertias and maps; receiver/wall/chassis structure; environmental loads; tolerance, wear and common-cause analysis remain outside this gate and must be integrated before the final 3D digital twin.
