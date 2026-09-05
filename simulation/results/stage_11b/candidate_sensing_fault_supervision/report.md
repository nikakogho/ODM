# Stage 11B sensing and fault supervision

Development acceptance: 23/23 gates.

Full supported-ascent replay; responses do not alter the recorded mechanics. Every physical stopping outcome remains unassessed.

| Case | Detector | Latency (ms) | Terminal | Test |
|---|---|---:|---|---|
| nominal_sensor_noise | NONE | — | RUN_COMPLETE_NO_FAULT | PASS |
| remote_timeout | REMOTE_TIMEOUT | 100.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| left_encoder_dropout | ENCODER_DROPOUT | 30.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| both_tension_dropout | TENSION_SENSOR_DROPOUT | 30.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| left_tension_bias | TENSION_REDUNDANCY_DISAGREEMENT | 40.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| tension_sensor_saturation | TENSION_SENSOR_SATURATION | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| common_power_loss | COMMON_POWER_LOSS | 0.0 | EXTERNAL_SUPPORT_REQUIRED_BRAKE_UNCONFIRMED | PASS |
| supply_brownout | SUPPLY_BROWNOUT | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| controller_watchdog_freeze | CONTROLLER_WATCHDOG_TIMEOUT | 100.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| left_axis_heartbeat_loss | AXIS_HEARTBEAT_TIMEOUT | 100.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| sensor_latency | SENSOR_TIMESTAMP_STALE | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| timestamp_jitter_excursion | SENSOR_TIMESTAMP_STALE | 20.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| command_counter_replay | COMMAND_COUNTER_INVALID | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| cable_snag_overload | LOAD_OVERLIMIT | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| left_cable_cut | CABLE_CUT_OR_COMPLETE_UNLOAD | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| slack_pickup_rate_spike | TENSION_RATE_SPIKE | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| motor_stuck_on | UNCOMMANDED_OVERSPEED | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| remote_timeout_with_brake_failure | REMOTE_TIMEOUT | 100.0 | EXTERNAL_SUPPORT_REQUIRED_BRAKE_UNCONFIRMED | PASS |
| keeper_retention_loss | RECEIVER_RETENTION_LOSS | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| limiter_failure_overload | LOAD_OVERLIMIT_WITH_LIMITER_FAILURE | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| capstan_slip | CAPSTAN_TRACTION_LOSS | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| storage_jam | STORAGE_JAM | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| regen_reject_full_pack | REGEN_REJECT | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| motor_overtemperature | MOTOR_OVERTEMPERATURE | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| battery_overtemperature | BATTERY_OVERTEMPERATURE | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| unexpected_ground_contact | UNEXPECTED_GROUND_CONTACT | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| obstacle_intrusion | OBSTACLE_INTRUSION | 0.0 | EXTERNAL_SUPPORT_REQUIRED_PHYSICAL_HAZARD | PASS |
| excessive_crosswind_displacement | LATERAL_ENVELOPE_EXCEEDED | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |
| marginal_attachment_quality | ATTACHMENT_QUALITY_LOW | 0.0 | SUPERVISORY_STOP_LATCHED_BRAKE_FEEDBACK_CONFIRMED | PASS |

## Model limits

- independent_load_observer_validation_common_mode_sensor_bias_and_unobservable_faults
- brake_feedback_fixture_is_assumed_and_does_not_measure_holding_torque
- low_pass_filter_benchmarked_only_not_inserted_before_raw_fault_monitors
- single_primary_detector_priority_can_delay_secondary_fault_isolation
- fault_response_feedback_inside_the_continuous_multibody_cable_contact_integrator
- independent_electrical_supply_for_brake_controller_and_sensors
- certified_sensor_diagnostic_coverage_or_failure_rates
- electromagnetic_interference_connector_fretting_water_ingress_or_wiring_harness_geometry
- measured_sensor_transfer_functions_bias_drift_cross_axis_sensitivity_or_temperature_coefficients
- hardware_in_the_loop_timing_scheduler_or_bus_arbitration
- human_command_error_cognitive_latency_or_emergency_procedure_validation
- physical_stop_distance_after_a_supervisory_brake_command
- hardware_certification_or_human_safety_prediction

## Acceptance

- [x] stage11a_stage10b_and_a6_dependencies_are_fresh_integrity_checked_and_passed
- [x] stage11b_is_a_non_authorizing_supervisory_replay_not_a_mechanical_stop_proof
- [x] deterministic_noise_mean_and_standard_deviation_match_reference_limits
- [x] exact_low_pass_update_matches_closed_form
- [x] delay_operator_matches_analytic_ramp
- [x] threshold_inclusion_and_exclusion_boundaries_are_explicit
- [x] all_named_fault_cases_match_detector_terminal_and_hazard_expectations
- [x] all_faults_are_detected_inside_declared_latency_limit
- [x] nominal_case_does_not_false_trip
- [x] all_nominal_noise_seeds_complete_without_false_trip
- [x] communications_controller_and_command_faults_latch_coordinated_stop
- [x] sensor_dropout_bias_saturation_and_timing_faults_are_distinguished
- [x] cable_actuator_traction_and_storage_faults_are_distinguished
- [x] power_and_thermal_faults_are_distinguished
- [x] environment_and_attachment_faults_are_distinguished
- [x] compound_brake_failure_is_reported_as_secondary_and_not_safe
- [x] common_power_loss_does_not_assume_electrically_confirmed_braking
- [x] physical_hazards_are_reported_honestly_even_when_detection_passes
- [x] no_case_commands_support_release
- [x] fault_campaign_has_declared_case_and_category_coverage
- [x] latency_sweep_changes_only_above_the_strict_staleness_threshold
- [x] halton_detector_campaign_is_complete_finite_and_multiclass
- [x] sensing_and_fault_results_remain_provisional_not_hardware_validation
