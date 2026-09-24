"""Source-frozen regression for the experimental rotating branch and contracts."""
import argparse,hashlib,json,platform,time,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def sources():
    paths=list(Path('experiments').glob('*.py'))+list(Path('simulation/src/odm_sim').rglob('*.py'))+[Path('work/material_runtime/controller.py'),Path('work/r11_self_contact.py')]
    for pattern in ('*rotating*.py','*variational*.py','*adaptive*.py','*reduced_coulomb*.py','*twin*.py','*two_drive*.py','*articulated_body*.py','*rotation_charts*.py','*body_winding_join*.py','*body_join_fixture*.py','*body_drive_join*.py','*body_hybrid*.py','*cable_mesh_compare*.py','*cable_bending*.py','*constitutive_environment*.py','*cable_self_contact*.py','*body_surface_contact*.py','*spherical_strap_route*.py','*routed_body_strap*.py','*arrow_mass*.py','*cable_spectrum*.py','*arrow_join*.py','*sparse_winding_mass*.py'):
        paths+=list(Path('scripts').glob(pattern))
    paths+=list(Path('scripts').glob('*body_environment_join*.py'))+list(Path('scripts').glob('*body_capture*.py'))+list(Path('scripts').glob('*articulated_compiled*.py'))+list(Path('scripts').glob('*articulated*campaign*.py'))+list(Path('scripts').glob('*articulated_model_inputs*.py'))
    paths+=list(Path('scripts').glob('*implicit*trial*.py'))+list(Path('scripts').glob('*viscous_cable_spectrum*.py'))+list(Path('scripts').glob('*implicit*candidate*.py'))+list(Path('scripts').glob('*compare_implicit_lifecycle*.py'))
    paths+=list(Path('scripts').glob('*articulated_scenario_inputs*.py'))+[Path('scripts/simulate_articulated_scenario.py')]
    paths+=list(Path('scripts').glob('*passive_heat_quadrature*.py'))+list(Path('scripts').glob('*articulated_gravity_equivalence*.py'))+[Path('scripts/diagnose_implicit_heat.py')]
    paths+=list(Path('scripts').glob('*cable_observation*.py'))+[Path('scripts/diagnose_tension_observer.py')]
    paths+=list(Path('scripts').glob('*body_joint_cone*.py'))
    paths+=list(Path('scripts').glob('*supported_weight*.py'))
    paths+=list(Path('scripts').glob('*supported_release*.py'))
    paths+=list(Path('scripts').glob('*dual_receiver*.py'))
    paths+=list(Path('scripts').glob('*dual_launch*.py'))
    paths+=list(Path('scripts').glob('*rigid_lifecycle*.py'))+list(Path('scripts').glob('*alignment_lifecycle*.py'))+list(Path('scripts').glob('*load_path_diagnostics*.py'))+list(Path('scripts').glob('*configured_parity*.py'))
    paths+=list(Path('scripts').glob('*assess_body_hold*.py'))
    paths+=list(Path('scripts').glob('*inspect_saved_shape*.py'))+list(Path('scripts').glob('*transverse_tangent_diagnostic*.py'))
    paths+=list(Path('scripts').glob('*material_transport_oracle*.py'))+list(Path('scripts').glob('*compare_configured_refinement*.py'))+list(Path('scripts').glob('*articulated_dual_campaign*.py'))
    paths+=list(Path('scripts').glob('*spatial_material_flux*.py'))+list(Path('scripts').glob('*supported_articulated_dual*.py'))
    paths+=list(Path('scripts').glob('*supported_dual_release*.py'))+list(Path('scripts').glob('*assess_observation_ablation*.py'))+list(Path('scripts').glob('*compare_dual_scenario*.py'))+[Path('scripts/run_spatial_flux_waves.py')]
    paths+=list(Path('scripts').glob('*material_boundary_port*.py'))+list(Path('scripts').glob('*body_hold_guard*.py'))+list(Path('scripts').glob('*assess_body_guard_parity*.py'))+[Path('scripts/benchmark_implicit_flux.py')]
    paths+=list(Path('scripts').glob('*flux_endpoint*.py'))+list(Path('scripts').glob('*ale_flux_reel*.py'))+list(Path('scripts').glob('*ale_reel*.py'))+[Path('scripts/run_ale_drive_campaign.py'),Path('scripts/compare_nodal_endpoint_reference.py')]
    paths+=list(Path('scripts').glob('*flux_drive_checkpoint*.py'))+list(Path('scripts').glob('*flux_split*.py'))+[Path('scripts/verify_flux_continuation.py')]
    paths+=list(Path('scripts').glob('*flux_storage*.py'))+list(Path('scripts').glob('*flux_wound*.py'))
    paths+=list(Path('scripts').glob('*flux_hybrid_checkpoint*.py'))+list(Path('scripts').glob('*flux_gravity*.py'))
    paths+=list(Path('scripts').glob('*flux_anchor*.py'))+list(Path('scripts').glob('*flux_receiver*.py'))
    paths+=list(Path('scripts').glob('*supported_flux_reference*.py'))
    paths+=list(Path('scripts').glob('*implicit_supported*.py'))+list(Path('scripts').glob('*flux_increment*.py'))
    paths+=list(Path('scripts').glob('*passive_rate_quadrature*.py'))
    paths+=list(Path('scripts').glob('*supported_linear_oracle*.py'))
    paths+=list(Path('scripts').glob('*flux_interval*.py'))
    paths+=list(Path('scripts').glob('*flux_event*.py'))+list(Path('scripts').glob('*flux_arrest*.py'))
    paths+=list(Path('scripts').glob('*flux_connected*.py'))
    paths+=list(Path('scripts').glob('*flux_clutch*.py'))
    paths+=list(Path('scripts').glob('*flux_continuation_contract*.py'))+list(Path('scripts').glob('*motor_hold*.py'))
    paths+=list(Path('scripts').glob('*drive_port_observations*.py'))+list(Path('scripts').glob('*unpowered_bridge*.py'))
    paths+=list(Path('scripts').glob('*artifact_json*.py'))
    paths+=list(Path('scripts').glob('*unload_controller*.py'))+list(Path('scripts').glob('*load_transfer*.py'))+list(Path('scripts').glob('*controlled_transfer*.py'))
    paths+=list(Path('scripts').glob('*assess_implicit_supported*.py'))
    paths+=list(Path('scripts').glob('*transfer_observation*.py'))+list(Path('scripts').glob('*uncertain_transfer*.py'))
    paths+=list(Path('scripts').glob('*wound_inventory*.py'))
    paths+=list(Path('scripts').glob('*retrieval*.py'))+list(Path('scripts').glob('*body_motion_controller*.py'))
    paths+=list(Path('scripts').glob('*body_motion_restart*.py'))
    paths+=list(Path('scripts').glob('*startup_preload*.py'))
    paths+=list(Path('scripts').glob('*startup_session*.py'))
    paths+=list(Path('scripts').glob('*handover_session*.py'))
    paths+=list(Path('scripts').glob('*motion_lifecycle*.py'))
    paths+=list(Path('scripts').glob('*impedance*.py'))
    for pattern in ('*compiled_reel*.py','*compiled_interval*.py','*compiled_continuation*.py','*compiled_event*.py','*compiled_motion*.py','*cable_pickup*.py','*drivetrain_feasibility*.py','*sparse_interval*.py','*sparse_continuation*.py','*sparse_event*.py','*sparse_powered*.py','*sparse_motion*.py','*supported_scenario_inputs*.py','*supported_input_screen*.py'):
        paths+=list(Path('scripts').glob(pattern))
    paths+=list(Path('scripts').glob('*cached_interval*.py'))+[Path('scripts/run_tracking_parameter_checks.py')]
    paths+=list(Path('scripts').glob('*directional_drive*.py'))+list(Path('scripts').glob('*directional_transverse*.py'))+list(Path('scripts').glob('*directional_controlled_motion*.py'))
    for pattern in ('*carrier*.py','*cable_body_port*.py','*cable_angular_audit*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*ale_port*.py','*ale_event_sync*.py','*inventory_kernel*.py','*physical_increment_jacobian*.py','*diagnose_increment_jacobian*.py','*ideal_supported_inventory*.py','*ideal_anchor*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*stable_material*.py','*locked_solver_statistics*.py','*lifecycle_command_preflight*.py','*offset_supported_inventory*.py','*loaded_error_metrics*.py','*loaded_refinement*.py'):
        paths+=list(Path('scripts').glob(pattern))
    paths+=[Path('scripts/diagnose_cached_jacobian.py'),Path('work/r12-cached-jacobian-witness-v1/failure.json')]
    paths+=list(Path('scripts').glob('*stop_trajectory*.py'))+list(Path('scripts').glob('*motion_brake_handover*.py'))+[Path('scripts/plot_stopping_motion.py')]
    paths+=[Path('scripts/test_stopping_campaign_gates.py'),Path('scripts/check_motion_trace_pair.py')]
    for pattern in ('*person_tracking*.py','*person_trace*.py','*person_drive_inputs*.py','*person_event_continuation*.py','*cached_person_command*.py','*cached_tracking_reference*.py','*cable_geometry_monitor*.py','*explicit_friction_phase*.py','*phase_transition_interval*.py','*phase_policy*.py','*brake_capacity_profile*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*rotor_unload*.py','*compliant_receiver*.py','*person_disconnect*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*receiver_design_inputs*.py','*receiver_tracking*.py','*receiver_start_quality*.py','*person_lifecycle*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*gear_load_loss*.py','*receiver_local_dynamics*.py','*four_point_support*.py','*settling_trace_audit*.py','*compare_receiver_settling*.py','*support_layout_audit*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*receiver_lock_route*.py','*receiver_brake_trace*.py'):
        paths+=list(Path('scripts').glob(pattern))
    for pattern in ('*motor_convention*.py','*unloading_trace*.py','*finite_handover*.py','*handover_prefix*.py','*finite_transfer*.py','*finite_support_handover*.py'):
        paths+=list(Path('scripts').glob(pattern))
    paths+=[Path('scripts/'+name+'.py') for name in ('audit_unloading_states','run_receiver_unload','run_receiver_moving_brake','check_handover_comparisons')]
    paths+=list(Path('scripts').glob('*receiver_replay*.py'))+[Path('simulation/viewer/receiver-replay-template.html')]
    paths+=list(Path('scripts').glob('*zero_capacity_brake_activation*.py'))
    paths+=list(Path('scripts').glob('*receiver_timing_chain*.py'))+[Path('scripts/run_selected_regression.py')]
    paths+=list(Path('scripts').glob('*mass_properties*.py'))+[Path('scripts/audit_equipment_envelope.py')]
    paths+=list(Path('scripts').glob('*component_layout_inputs*.py'))
    paths+=[Path('scripts/audit_component_layout.py'),Path('simulation/configs/component-layout-example.json')]
    paths+=list(Path('scripts').glob('*receiver_initial_state*.py'))
    paths+=[Path('scripts/export_receiver_initial_reference.py')]
    paths+=[Path('scripts/run_initial_parameter_checks.py')]
    paths+=list(Path('scripts').glob('*explicit_receiver_interval*.py'))
    paths+=list(Path('scripts').glob('*explicit_receiver_checkpoint*.py'))
    paths+=[Path('scripts/run_explicit_receiver_restart.py')]
    paths+=list(Path('scripts').glob('*receiver_affine_mesh*.py'))
    paths+=list(Path('scripts').glob('*compare_explicit_receiver_mesh*.py'))
    paths+=list(Path('scripts').glob('*explicit_receiver_trace*.py'))
    paths+=[Path('scripts/plot_explicit_receiver_trace.py'),Path('scripts/test_explicit_trace_plot.py')]
    paths+=list(Path('scripts').glob('*disc_caliper_screen*.py'))+list(Path('scripts').glob('*combined_caliper_capacity*.py'))
    paths+=list(Path('scripts').glob('*explicit_interval_observer*.py'))+[Path('scripts/run_explicit_policy_benchmark.py')]
    paths+=list(Path('scripts').glob('*explicit_policy_trace*.py'))
    paths+=list(Path('scripts').glob('*stationary_receiver*.py'))+list(Path('scripts').glob('*hydrostatic_boundary_probe*.py'))
    paths+=list(Path('scripts').glob('*vertical_gravity_flux_candidate*.py'))
    paths+=list(Path('scripts').glob('*vertical_receiver_candidate*.py'))+list(Path('scripts').glob('*vertical_hold_initializer*.py'))+[Path('simulation/configs/vertical-hold-bounds.json')]
    paths+=[Path('scripts/run_vertical_receiver_continuation_probe.py')]
    paths+=list(Path('scripts').glob('*curved_cable_equilibrium_oracle*.py'))
    paths+=list(Path('scripts').glob('*curved_cell_reconstruction*.py'))
    paths+=list(Path('scripts').glob('*curved_gravity_flux_candidate*.py'))+list(Path('scripts').glob('*curved_receiver*.py'))
    paths+=list(Path('scripts').glob('*curved_motion_campaign*.py'))
    paths+=[Path('scripts/run_curved_motion_stress.py'),Path('work/r30-curved-motion-campaign-v1/motion-8-0.2.json')]
    paths+=[Path('scripts/audit_curved_motion_energy.py')]
    paths+=list(Path('scripts').glob('*resolved_cable*.py'))
    paths+=[Path('simulation/configs/pfs47-catalogue-screen.json')]
    paths += [Path('work/r30-initial-parameter-checks-v4')/name for name in ('tilted_equipment_compact-design.json','tilted_equipment_compact-initial.json')]
    paths+=[Path('work/r30-receiver-design-v1/design.json'),Path('work/r24-person-receiver-stop-v1/16-1e-08.json')]
    paths+=[Path('work')/name/'16-1e-08.json' for name in ('r24-person-controlled-stop-v1','r06-person-stopped-brake-ramp-v1','r06-person-braked-unload-v1','r06-person-isolated-hold-v1')]
    paths+=list(Path('scripts').glob('*event_policy_handoff*.py'))+[Path('scripts/diagnose_event_scalar.py'),Path('work/r12-event-scalar-witness-v1/event-policy-before.py'),Path('work/r24-stopping-retrieval-v1/0.0002-1e-08.json')]
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}


p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():p.error('Refusing overwrite')
a.output.mkdir(parents=True);manifest=sources();started=time.perf_counter()
names=['experiments.'+path.stem for path in sorted(Path('experiments').glob('test_variational_*.py'))]
names+=['scripts.test_variational_restart','scripts.test_variational_dissipation','scripts.test_rotating_resume','scripts.test_adaptive_trial','scripts.test_rotating_extremes','scripts.test_reduced_coulomb']
names+=['scripts.test_twin_winding']
names+=['scripts.test_two_drive_circuit','scripts.test_twin_static_ports','scripts.test_articulated_body']
names+=['scripts.test_rotation_charts']
names+=['scripts.test_body_winding_join']
names+=['scripts.test_body_drive_join']
names+=['scripts.test_body_hybrid_join','scripts.test_body_hybrid_restart','scripts.test_cable_mesh_compare']
names+=['scripts.test_cable_bending','scripts.test_constitutive_environment']
names+=['scripts.test_cable_self_contact']
names+=['scripts.test_body_surface_contact']
names+=['scripts.test_spherical_strap_route','scripts.test_routed_body_strap']
names+=['scripts.test_arrow_mass_solve','scripts.test_cable_spectrum']
names+=['scripts.test_sparse_winding_mass']
names+=['scripts.test_body_environment_join']
names+=['scripts.test_body_capture_join']
names+=['scripts.test_body_capture_restart']
names+=['scripts.test_articulated_compiled','scripts.test_articulated_campaign_assessment']
names+=['scripts.test_articulated_model_inputs']
names+=['scripts.test_viscous_cable_spectrum','scripts.test_implicit_material_trial','scripts.test_implicit_drive_trial']
names+=['scripts.test_implicit_hybrid_candidate']
names+=['scripts.test_implicit_capture_candidate']
names+=['scripts.test_compare_implicit_lifecycle']
names+=['scripts.test_articulated_scenario_inputs']
names+=['scripts.test_passive_heat_quadrature','scripts.test_articulated_gravity_equivalence']
names+=['scripts.test_cable_observation','scripts.test_twin_environment']
names+=['scripts.test_body_joint_cone']
names+=['scripts.test_supported_weight_fixture','scripts.test_twin_hybrid']
names+=['scripts.test_twin_hybrid_restart']
names+=['scripts.test_assess_supported_release']
names+=['scripts.test_dual_receiver']
names+=['scripts.test_dual_receiver_restart']
names+=['scripts.test_assess_dual_launch']
names+=['scripts.test_twin_articulated','scripts.test_twin_articulated_drive']
names+=['scripts.test_rigid_lifecycle_inputs','scripts.test_load_path_diagnostics','scripts.test_assess_configured_parity']
names+=['scripts.test_twin_articulated_hybrid']
names+=['scripts.test_assess_body_hold']
names+=['scripts.test_twin_articulated_restart','scripts.test_twin_articulated_receiver','scripts.test_twin_articulated_receiver_restart','scripts.test_inspect_saved_shape','scripts.test_transverse_tangent_diagnostic']
names+=['scripts.test_material_transport_oracle','scripts.test_twin_articulated_inputs','scripts.test_compare_configured_refinement']
names+=['scripts.test_spatial_material_flux','scripts.test_supported_articulated_dual','scripts.test_assess_articulated_dual_campaign']
names+=['scripts.test_twin_unequal_lines']
names+=['scripts.test_compare_dual_scenario','scripts.test_assess_observation_ablation','scripts.test_assess_supported_dual_release','scripts.test_implicit_flux_trial']
names+=['scripts.test_material_boundary_port','scripts.test_body_hold_guard','scripts.test_assess_body_guard_parity']
names+=['scripts.test_flux_endpoint_masses','scripts.test_ale_flux_reel','scripts.test_ale_reel_drive']
names+=['scripts.test_flux_drive_checkpoint','scripts.test_flux_split_drive','scripts.test_flux_split_hybrid']
names+=['scripts.test_flux_storage_geometry','scripts.test_flux_wound_join']
names+=['scripts.test_flux_hybrid_checkpoint','scripts.test_flux_gravity']
names+=['scripts.test_flux_anchor_environment','scripts.test_flux_receiver_join']
names+=['scripts.test_supported_flux_reference']
names+=['scripts.test_flux_increment_law']
names+=['scripts.test_passive_rate_quadrature','scripts.test_implicit_supported']
names+=['scripts.test_supported_linear_oracle']
names+=['scripts.test_flux_interval_candidate','scripts.test_flux_interval_checkpoint']
names+=['scripts.test_flux_event_candidate']
names+=['scripts.test_flux_connected_interval']
names+=['scripts.test_flux_continuation_contract','scripts.test_motor_hold_reference']
names+=['scripts.test_drive_port_observations','scripts.test_unpowered_bridge_port','scripts.test_unpowered_bridge_circuit']
names+=['scripts.test_artifact_json']
names+=['scripts.test_unload_controller_reference','scripts.test_assess_implicit_supported']
names+=['scripts.test_transfer_observation_guard','scripts.test_wound_inventory_kinematics']
names+=['scripts.test_retrieval_reference','scripts.test_body_motion_controller','scripts.test_body_retrieval_reference']
names+=['scripts.test_flux_interval_cached_candidate']
names+=['scripts.test_stop_trajectory_checks','scripts.test_motion_brake_handover']
names+=['scripts.test_stopping_campaign_gates']
names+=['scripts.test_event_policy_handoff']
names+=['scripts.test_body_motion_restart']
names+=['scripts.test_startup_preload']
names+=['scripts.test_startup_session']
names+=['scripts.test_startup_session_parity']
names+=['scripts.test_handover_session']
names+=['scripts.test_motion_lifecycle']
names+=['scripts.test_impedance_flux_candidate','scripts.test_impedance_endpoint_candidate','scripts.test_impedance_ale_candidate']
names+=['scripts.test_cable_pickup_oracle','scripts.test_drivetrain_feasibility_screen','scripts.test_compiled_reel_kernel','scripts.test_compiled_interval_backend','scripts.test_compiled_continuation']
names+=['scripts.test_supported_scenario_inputs','scripts.test_sparse_interval_backend','scripts.test_sparse_continuation']
names+=['scripts.test_directional_drive_candidate']
names+=['scripts.test_cable_body_port','scripts.test_carrier_material_port','scripts.test_carrier_cable_join','scripts.test_carrier_current_join','scripts.test_carrier_static_ports','scripts.test_carrier_locked_interval','scripts.test_cable_angular_audit']
names+=['scripts.test_inventory_kernel','scripts.test_physical_increment_jacobian','scripts.test_ideal_anchor','scripts.test_ideal_supported_inventory','scripts.test_ale_port_phase','scripts.test_ale_event_sync','scripts.test_ale_port_event_interval','scripts.test_ale_port_hybrid','scripts.test_ale_port_checkpoint']
names+=['scripts.test_stable_material_operator','scripts.test_locked_solver_statistics','scripts.test_rotating_world_covariance','scripts.test_lifecycle_command_preflight','scripts.test_offset_supported_inventory','scripts.test_loaded_error_metrics','scripts.test_rotating_motion_policy','scripts.test_carrier_person_join','scripts.test_carrier_person_free_interval','scripts.test_rotating_locked_core','scripts.test_carrier_person_backend','scripts.test_supported_carrier_person','scripts.test_rotating_controlled_gates']
names+=['scripts.test_person_tracking_policy','scripts.test_person_trace_quality','scripts.test_person_drive_inputs','scripts.test_cached_person_command','scripts.test_cached_tracking_reference','scripts.test_cable_geometry_monitor','scripts.test_explicit_friction_phase','scripts.test_phase_transition_interval','scripts.test_phase_policy','scripts.test_brake_capacity_profile','scripts.test_person_event_continuation']
names+=['scripts.test_rotor_unload_adapter','scripts.test_compliant_receiver_person']
names+=['scripts.test_receiver_design_inputs','scripts.test_receiver_tracking_policy','scripts.test_receiver_start_quality','scripts.test_person_lifecycle_chain']
names+=['scripts.test_gear_load_loss','scripts.test_receiver_local_dynamics','scripts.test_four_point_support','scripts.test_settling_trace_audit','scripts.test_compare_receiver_settling','scripts.test_support_layout_audit']
names+=['scripts.test_receiver_lock_route','scripts.test_receiver_brake_trace']
names+=['scripts.test_motor_convention_audit','scripts.test_unloading_trace_audit','scripts.test_finite_handover_trace','scripts.test_handover_prefix_check','scripts.test_finite_transfer_metrics']
names+=['scripts.test_receiver_replay_geometry']
names+=['scripts.test_zero_capacity_brake_activation']
names+=['scripts.test_receiver_timing_chain']
names+=['scripts.test_mass_properties']
names+=['scripts.test_component_layout_inputs']
names+=['scripts.test_receiver_initial_state']
names+=['scripts.test_explicit_receiver_interval']
names+=['scripts.test_explicit_receiver_checkpoint']
names+=['scripts.test_receiver_affine_mesh']
names+=['scripts.test_compare_explicit_receiver_mesh']
names+=['scripts.test_explicit_receiver_trace']
names+=['scripts.test_explicit_trace_plot']
names+=['scripts.test_disc_caliper_screen','scripts.test_combined_caliper_capacity']
names+=['scripts.test_explicit_interval_observer']
names+=['scripts.test_explicit_policy_trace']
names+=['scripts.test_stationary_receiver_residuals','scripts.test_hydrostatic_boundary_probe']
names+=['scripts.test_vertical_gravity_flux_candidate']
names+=['scripts.test_vertical_receiver_candidate','scripts.test_vertical_hold_initializer']
names+=['scripts.test_curved_cable_equilibrium_oracle']
names+=['scripts.test_curved_cell_reconstruction']
names+=['scripts.test_curved_gravity_flux_candidate','scripts.test_curved_receiver_candidate']
names+=['scripts.test_curved_motion_campaign']
names+=['scripts.test_resolved_cable_reference','scripts.test_resolved_cable_comparison','scripts.test_resolved_cable_modes']
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
with (a.output/'tests.log').open('w') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
report=dict(tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),expected_failures=len(result.expectedFailures),unexpected_successes=len(result.unexpectedSuccesses),sources_unchanged=manifest==sources(),elapsed=time.perf_counter()-started,python=platform.python_version(),source_manifest=manifest)
report['passed']=result.wasSuccessful() and report['sources_unchanged'] and not result.skipped and not result.expectedFailures
(a.output/'summary.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k!='source_manifest'})
raise SystemExit(0 if report['passed'] else 1)
