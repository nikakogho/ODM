# Integration Gate I2-1 run report

- Development acceptance: **PASS (16/16)**
- Hardware predictive: **NO**
- Motion or support release authorized: **NO**

I2-1 starts from the field-exact A5B checkpoint, retains the provisional braced fixture, locks both holding brakes, commands zero capstan motion, and advances the coupled 3D physics for two seconds.

| Case | Terminal | Fault | Simulated I2 time (s) | RHS evaluations |
|---|---|---|---:|---:|
| nominal_braced_zero_command_hold | I2_1_BRACED_HOLD_COMPLETE | NONE | 2.000 | 32000 |
| support_feedback_open_at_start | FAULT_BLOCKED_I2_1 | SUPPORT_INTERLOCK_OPEN | 0.000 | 0 |
| support_feedback_lost_mid_hold | FAULT_BLOCKED_I2_1 | SUPPORT_FEEDBACK_LOST | 0.750 | 12000 |
| right_brake_feedback_lost_mid_hold | FAULT_BLOCKED_I2_1 | RIGHT_HOLDING_BRAKE_FEEDBACK_LOST | 0.750 | 12000 |
| motion_command_attempt_mid_hold | FAULT_BLOCKED_I2_1 | MOTION_COMMAND_INTERLOCK_OPEN | 0.750 | 12000 |
| right_keeper_feedback_lost_mid_hold | FAULT_BLOCKED_I2_1 | RIGHT_RECEIVER_KEEPER_FEEDBACK_LOST | 0.750 | 12000 |

## What moved

- Body COM maximum excursion: `0.000123538 mm`
- Projectile maximum excursion: `0.000069047 mm`
- Maximum tension span: `0.003512997 N`
- Paid cable-length change: `0.000000000000 m`
- Capstan angular displacement: `0.000000000000 rad`

## Loads and margins

- Final left/right line tension: `303.398893 / 303.398893 N`
- Maximum braced-fixture horizontal utilization: `69.70%` (development gate 80%)
- Maximum braced-fixture moment utilization: `27.22%` (development gate 80%)
- Minimum static holding-brake capacity factor: `18.26`

## Conservation and numerical checks

- Maximum step force/moment residual: `2.091e-13 N / 1.205e-12 N m`
- Maximum sampled mechanical-energy residual: `1.594e-10 J`
- Maximum electrical-power residual: `1.892e-12 W`
- Half-step final tension difference: `3.296e-10 N`
- Half-step final temperature difference: `2.277e-08 deg C`

## Acceptance checks

- [x] `a5b_snapshot_import_is_field_exact`
- [x] `nominal_completes_full_braced_zero_command_hold`
- [x] `support_brakes_zero_commands_and_receivers_remain_interlocked`
- [x] `body_projectiles_tension_and_transport_remain_stationary`
- [x] `a5b_stationarity_and_receiver_load_gates_hold_for_full_continuation`
- [x] `body_constraint_and_receiver_geometry_remain_valid`
- [x] `braced_fixture_demand_stays_unsaturated_with_margin`
- [x] `rotor_housing_reactions_close_without_double_counting_static_line_torque`
- [x] `nonzero_drivetrain_geometry_and_torque_algebra_fixtures_pass`
- [x] `cable_topology_transport_constitutive_force_and_moment_invariants_close`
- [x] `force_moment_momentum_and_energy_ledgers_close`
- [x] `electrical_bus_balance_closes_during_idle_hold`
- [x] `support_brake_motion_and_receiver_faults_block_continuation`
- [x] `initial_support_interlock_blocks_before_rhs_or_clock_advance`
- [x] `half_step_solution_is_converged`
- [x] `candidate_keeps_motion_and_support_release_unauthorized`

## Boundary

This is a braced, zero-motion continuation—not a lift. It validates checkpoint continuity, coupled body/projectile/receiver/cable statics, locked drivetrain algebra, idle electrical and thermal evolution, support margin, conservation ledgers, interlocks, faults, and half-step convergence.

It does not validate real drivetrain angular momentum during motion, distributed cable mass/sag/waves, measured capstan packaging, harness pressure, receiver or wall structure, support release, traversal, or human use. The Stage 5 output-referred inertia remains a generalized controller-axis value and is not counted as a measured physical rotating inertia.
