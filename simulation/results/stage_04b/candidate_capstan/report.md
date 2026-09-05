# Stage 4B Constant-radius Traction Architecture

**Active drivetrain development screen:** PASS  
**Hardware-prediction gate:** OPEN  
**Human-suspension gate:** OPEN / NOT APPROVED

The high-tension variable-radius storage drum from Stage 4A is removed from the
load path. A constant-radius traction capstan carries line tension; a separate
spool handles only the low-tension tail. A disconnect permits launch payout
without back-driving the motor and gearbox.

## Screened operating point

The scenario includes a 120 kg person plus a deliberately larger 40 kg carried
system allowance. The worst declared active case is one loaded line at
`2593.6 N`.

| Quantity | Result |
| --- | ---: |
| Effective capstan radius | 30 mm |
| Gear ratio | 16:1 |
| Gearbox output torque | 77.8 N m |
| Motor current | 74.9 A |
| Motor speed | 1019 rpm |
| Loaded battery current | 38.0 A |
| Storage capacity per side | 38.5 m |
| Working line mass per side | 0.39 kg |
| Provisional capstan traction capacity | 3688 N |

The battery screen is `14S2P`, 9 Ah, with
`1.96 kg` of cells before BMS, conductors,
fusing, contactors, insulation, structure, and enclosure.

## Development checks

- [x] `includes_120_kg_person_and_system_mass_allowance`
- [x] `constant_radius_removes_storage_layer_torque_change`
- [x] `all_active_cases_respect_motor_and_esc_current`
- [x] `all_active_cases_respect_motor_and_gearbox_speed`
- [x] `all_active_cases_respect_gearbox_continuous_torque_screen`
- [x] `all_active_cases_fit_inverter_voltage_budget`
- [x] `all_active_cases_respect_battery_current`
- [x] `working_line_clears_declared_operating_design_factor`
- [x] `provisional_capstan_traction_exceeds_every_active_case`
- [x] `storage_spool_holds_required_line_at_low_tension`
- [x] `capstan_diameter_ratio_clears_provisional_screen`
- [x] `spring_applied_brake_holds_single_line_static_case`
- [x] `torque_limiter_is_above_worst_commanded_load`
- [x] `battery_voltage_range_is_inside_esc_range`
- [x] `battery_series_count_respects_motor_published_range`

## Safety boundary

The active drive pass is not a human-use pass. The low-stretch working line is
not treated as a fall-arrest system. A separate backup rope, fall arrester,
energy-management path, independently adequate anchor, compatible harness, and
rescue plan remain mandatory. The spring brake holds normal drivetrain load but
does not remove the need for that independent path.

The attachment baseline is restricted to a known engineered structural receiver
with a positive latch. The model does not claim that a hook can safely attach to
an arbitrary wall.

## Open safety-critical inputs

- `gearbox.exact_order_code_adapter_ratings_and_duty_map`
- `traction_capstan.measured_rope_specific_force_slip_wear_and_temperature_map`
- `working_line.personnel_lifting_suitability_cover_chafe_end_termination_and_inspection_regime`
- `spring_brake.exact_model_release_monitoring_emergency_stop_energy_and_mount`
- `clutch_and_torque_limiter.exact_models_fault_states_and_ratings`
- `storage_spool.level_wind_payout_drag_and_fouling_behavior`
- `battery.pack_bms_fusing_contactor_precharge_enclosure_thermal_and_regen_design`
- `anchor.engineered_target_receiver_hook_latch_proof_test_and_independent_capacity`
- `backup_system.independent_anchor_EN1891A_rope_EN353_2_fall_arrester_energy_absorber_and_rescue_plan`
- `harness.exact_EN361_EN813_model_fit_routing_and_attachment_coordinates`
- `launcher.projectile_mass_force_curve_recoil_accuracy_and_exclusion_zone`
- `whole_system.mass_properties_dimensions_guards_and_failure_analysis`
