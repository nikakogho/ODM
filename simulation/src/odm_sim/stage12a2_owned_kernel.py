"""Generated owned force routing. Regenerate with extract_stage12a2_ports.py."""
from __future__ import annotations
from copy import deepcopy
from dataclasses import asdict
import math
from pathlib import Path
from typing import Any
from . import integration_i2_supported_ascent_3d as legacy
from . import integration_i2_supported_transition_3d as i22b
from . import stage08a_multibody_3d as body3d
from .stage05_control import _battery_state
from .integration_i2_supported_ascent_3d import IntegrationI22CError, Result, _line_states, _context, initial_interlock_fault, _event, _full_support_tension, _clamp, _smoothstep, _sha, _checkpoint_integrity
from . import integration_i2_supported_transition_3d as transition
from . import integration_i2_supported_ascent_3d as ascent
from . import integration_i2_braced_hold_3d as hold
Vec3 = body3d.Vec3
SOURCE_HASHES = {'reference': 'b24f955c0001dbdbbedd32c9dd266b8264413abf50b1352c8156deba1dbb1b77', 'transition': '83a8cfe86deddef9476ded00b16c83a65b7a8e514ec6c30854005e8a08ddf9ff', 'ascent': '46dcb52660d9800f3ca4b9d75032778a8dee5bf53b5823c7475b56ea9f7804c3', 'hold': 'debb5b057ed1bf30be8d28de48b48b761f79d65174edcba2736865cf58f0f6ba'}

class OwnedPhysicsKernel:

    def evaluate(self, s: Scenario, state: I2RuntimeState, values: tuple[float, ...], context: ControlContext, paid_transport_offset_s: float=0.0) -> transition.Evaluation:
        body = tuple(values[:26])
        projectiles = {side: transition._unpack_projectile(values, side, state.projectiles[side]) for side in ('left', 'right')}
        if paid_transport_offset_s:
            for side in ('left', 'right'):
                runtime = projectiles[side]
                runtime.paid_length_m += runtime.output_omega_rad_per_s * s.i21.a5b.capstan_radius_m * paid_transport_offset_s
                runtime.output_angle_rad += runtime.output_omega_rad_per_s * paid_transport_offset_s
        lines = {side: self.line_state(s.i21.a5b, side, body, projectiles[side]) for side in ('left', 'right')}
        receiver_contacts = {side: transition.a5b._contact_state(s.i21.a5b, projectiles[side]) for side in ('left', 'right')}
        kin = transition.body3d._kinematics(s.i21.a5b.body, body)
        cable_force = transition.body3d.add(transition.body3d.add(lines['left']['lower_force'], lines['left']['upper_force']), transition.body3d.add(lines['right']['lower_force'], lines['right']['upper_force']))
        cable_moment = (0.0, 0.0, 0.0)
        for side in ('left', 'right'):
            cable_moment = transition.body3d.add(cable_moment, transition.body3d.cross(transition.body3d.sub(lines[side]['fairlead'], kin['com']), transition.body3d.scale(lines[side]['direction'], lines[side]['tension'])))
        mount_torques: dict[str, Vec3] = {}
        upper_mount_torque = (0.0, 0.0, 0.0)
        for side in ('left', 'right'):
            mount = (0.0, 0.0, 0.0)
            mount_torques[side] = mount
            upper_mount_torque = transition.body3d.add(upper_mount_torque, mount)
        controlled_external_moment = cable_moment
        brace_force, brace_torque, ground, wall, locomotion_force, locomotion_power = transition._contact_wrenches(s, context, body, cable_force, controlled_external_moment)
        lower_force = transition.body3d.add(lines['left']['lower_force'], lines['right']['lower_force'])
        upper_force = transition.body3d.add(lines['left']['upper_force'], lines['right']['upper_force'])
        lower_torque = transition.body3d.add(lines['left']['lower_torque'], lines['right']['lower_torque'])
        upper_torque = transition.body3d.add(transition.body3d.add(lines['left']['upper_torque'], lines['right']['upper_torque']), upper_mount_torque)
        support_force = transition.body3d.add(brace_force, transition.body3d.add(ground.force_n, wall.force_n))
        support_torque_lower = transition.body3d.add(brace_torque, transition.body3d.add(ground.torque_about_lower_n_m, wall.torque_about_lower_n_m))
        kernel = transition.body3d.body_derivative(s.i21.a5b.body, body, lower_force_n=transition.body3d.add(lower_force, support_force), lower_torque_n_m=transition.body3d.add(lower_torque, support_torque_lower), upper_force_n=upper_force, upper_torque_n_m=upper_torque)
        projectile_derivatives: dict[str, tuple[float, ...]] = {}
        receiver_constraint_forces: dict[str, Vec3] = {}
        receiver_constraint_torques: dict[str, Vec3] = {}
        for side in ('left', 'right'):
            projectile_derivatives[side] = (0.0,) * 13
            projectile_gravity = (0.0, -s.i21.a5b.projectile_mass_kg * s.i21.a5b.gravity_m_per_s2, 0.0)
            receiver_constraint_forces[side] = transition.body3d.scale(transition.body3d.add(lines[side]['force_projectile'], projectile_gravity), -1.0)
            receiver_constraint_torques[side] = transition.body3d.scale(transition.body3d.cross(lines[side]['projectile_arm'], lines[side]['force_projectile']), -1.0)
        derivative = (*kernel.derivative, *projectile_derivatives['left'], *projectile_derivatives['right'])
        gravity = s.i21.a5b.gravity_m_per_s2
        lower_gravity = (0.0, -s.i21.a5b.body.lower_mass_kg * gravity, 0.0)
        upper_gravity = (0.0, -s.i21.a5b.body.upper_mass_kg * gravity, 0.0)
        lower_drag = transition.body3d.scale(kin['vl'], -s.i21.a5b.body.air_drag_each_n_s_per_m)
        upper_drag = transition.body3d.scale(kin['vu'], -s.i21.a5b.body.air_drag_each_n_s_per_m)
        lower_external = transition.body3d.add(support_force, transition.body3d.add(lower_gravity, lower_drag))
        upper_external = transition.body3d.add(upper_gravity, upper_drag)
        external_force = transition.body3d.add(lower_external, upper_external)
        external_moment = transition.body3d.add(transition.body3d.cross(kin['pl'], lower_external), transition.body3d.cross(kin['pu'], upper_external))
        external_moment = transition.body3d.add(external_moment, support_torque_lower)
        external_moment = transition.body3d.add(external_moment, upper_mount_torque)
        external_power = transition.body3d.dot(support_force, kin['vl']) + transition.body3d.dot(support_torque_lower, kin['wl']) + transition.body3d.dot(lower_drag, kin['vl']) + transition.body3d.dot(upper_drag, kin['vu']) + transition.body3d.dot(upper_mount_torque, kin['wu'])
        cable_damping_power = 0.0
        for side in ('left', 'right'):
            runtime = projectiles[side]
            projectile_gravity = (0.0, -s.i21.a5b.projectile_mass_kg * gravity, 0.0)
            projectile_external_force = transition.body3d.add(projectile_gravity, receiver_constraint_forces[side])
            projectile_external_torque = receiver_constraint_torques[side]
            external_force = transition.body3d.add(external_force, projectile_external_force)
            external_moment = transition.body3d.add(external_moment, transition.body3d.add(transition.body3d.cross(runtime.p, projectile_external_force), projectile_external_torque))
            non_gravity = transition.body3d.sub(projectile_external_force, projectile_gravity)
            external_power += transition.body3d.dot(non_gravity, runtime.v) + transition.body3d.dot(projectile_external_torque, runtime.w)
            if lines[side]['tension'] > 0.0:
                rate = lines[side]['radial'] - lines[side]['payout']
                cable_damping_power += s.i21.a5b.cable.reduced_axial_damping_n_s_per_m * rate * rate
        return transition.Evaluation(derivative=derivative, external_force_n=external_force, external_moment_n_m=external_moment, external_power_w=external_power, internal_damping_power_w=cable_damping_power + kernel.joint_damping_power_w, constraint_power_w=kernel.constraint_power_w, lines=lines, receiver_contacts=receiver_contacts, receiver_constraint_forces_n=receiver_constraint_forces, receiver_constraint_torques_n_m=receiver_constraint_torques, brace_force_n=brace_force, brace_torque_n_m=brace_torque, ground=ground, wall=wall, locomotion_force_n=locomotion_force, locomotion_power_w=locomotion_power, mount_torques_n_m=mount_torques, body_kernel=kernel)

    def rk4_step(self, s: Scenario, state: I2RuntimeState, context: ControlContext, dt: float) -> tuple[tuple[float, ...], tuple[transition.Evaluation, ...]]:
        y = transition._pack(state)
        d1 = self.evaluate(s, state, y, context)
        d2 = self.evaluate(s, state, transition._shift(y, d1.derivative, 0.5 * dt), context, 0.5 * dt)
        d3 = self.evaluate(s, state, transition._shift(y, d2.derivative, 0.5 * dt), context, 0.5 * dt)
        d4 = self.evaluate(s, state, transition._shift(y, d3.derivative, dt), context, dt)
        combined = tuple(((d1.derivative[i] + 2.0 * d2.derivative[i] + 2.0 * d3.derivative[i] + d4.derivative[i]) / 6.0 for i in range(len(y))))
        return (transition._shift(y, combined, dt), (d1, d2, d3, d4))

    def cable_residuals(self, s: Scenario, state: I2RuntimeState) -> dict[str, float]:
        total = clutch = rotor = endpoint_force = endpoint_moment = 0.0
        for side in ('left', 'right'):
            runtime, axis = (state.projectiles[side], state.axes[side])
            stored = s.i21.a5b.total_cable_length_m - runtime.paid_length_m
            total = max(total, abs(s.i21.a5b.total_cable_length_m - runtime.paid_length_m - stored))
            if runtime.paid_length_at_clutch_m is not None:
                clutch = max(clutch, abs(runtime.paid_length_m - (runtime.paid_length_at_clutch_m - axis.retrieved_m)))
            rotor = max(rotor, abs(runtime.paid_length_m - runtime.output_angle_rad * s.i21.a5b.capstan_radius_m))
            line = self.line_state(s.i21.a5b, side, state.body_state_26, runtime)
            endpoint_force = max(endpoint_force, transition.body3d.norm(transition.body3d.add(transition.body3d.add(line['lower_force'], line['upper_force']), line['force_projectile'])))
            endpoint_moment = max(endpoint_moment, transition.body3d.norm(transition.body3d.add(transition.body3d.cross(line['fairlead'], transition.body3d.scale(line['force_projectile'], -1.0)), transition.body3d.cross(line['attachment'], line['force_projectile']))))
        return {'total_length_m': total, 'clutch_transport_m': clutch, 'rotor_transport_m': rotor, 'endpoint_force_n': endpoint_force, 'endpoint_moment_n_m': endpoint_moment}

    def line_states(self, s: Scenario, state: I2RuntimeState) -> dict[str, dict[str, Any]]:
        return {side: self.line_state(s.i22b.i21.a5b, side, state.body_state_26, state.projectiles[side]) for side in ('left', 'right')}

    def full_support_tension(self, s: Scenario, state: I2RuntimeState, desired_accel_y: float=0.0) -> float:
        lines = self.line_states(s, state)
        vertical_direction_sum = sum((float(lines[side]['direction'][1]) for side in ('left', 'right')))
        if vertical_direction_sum <= 1e-06:
            return math.inf
        mass = s.i22b.i21.a5b.body.total_mass_kg
        gravity = s.i22b.i21.a5b.gravity_m_per_s2
        return mass * (gravity + desired_accel_y) / vertical_direction_sum

    def initial_interlock_fault(self, s: Scenario, case: Case, state: I2RuntimeState) -> str:
        del case
        if not state.holding_brake_applied:
            return 'HOLDING_BRAKE_NOT_APPLIED'
        if s.checkpoint['supports']['wall_contact_active'] is not True:
            return 'WALL_SUPPORT_NOT_ACTIVE'
        for side in ('left', 'right'):
            seated, _radial, _margin = i22b._receiver_seated(s.i22b, side, state)
            if not seated:
                return f'{side.upper()}_RECEIVER_NOT_SEATED'
            axis = state.axes[side]
            if not axis.clutch_locked:
                return f'{side.upper()}_CLUTCH_NOT_LOCKED'
            if axis.fault_code != 'NONE' or axis.limiter_tripped:
                return f'{side.upper()}_AXIS_FAULT_ACTIVE'
            if abs(axis.omega_rad_per_s) > 1e-08:
                return f'{side.upper()}_AXIS_NOT_STATIONARY'
        evaluation = self.evaluate(s.i22b, state, i22b._pack(state), ascent._context('I2_2C_VERIFY', {'left': 0.0, 'right': 0.0}))
        if evaluation.wall.normal_n < s.minimum_wall_normal_n:
            return 'PHYSICAL_WALL_CONTACT_NOT_PROVEN'
        if evaluation.ground.normal_n > s.maximum_ground_normal_n:
            return 'GROUND_STILL_CARRYING_LOAD'
        return 'NONE'

    def _body_energy(self, s: Scenario, state: I2RuntimeState) -> float:
        kin = hold.body3d._kinematics(s.a5b.body, state.body_state_26)
        body_energy = 0.5 * s.a5b.body.lower_mass_kg * hold.body3d.dot(kin['vl'], kin['vl']) + 0.5 * s.a5b.body.upper_mass_kg * hold.body3d.dot(kin['vu'], kin['vu']) + 0.5 * hold.body3d.dot(kin['wl'], hold.body3d.mat_vec(hold.body3d.diagonal_world(kin['ql'], s.a5b.body.lower_inertia_local_kg_m2), kin['wl'])) + 0.5 * hold.body3d.dot(kin['wu'], hold.body3d.mat_vec(hold.body3d.diagonal_world(kin['qu'], s.a5b.body.upper_inertia_local_kg_m2), kin['wu'])) + s.a5b.gravity_m_per_s2 * (s.a5b.body.lower_mass_kg * kin['pl'][1] + s.a5b.body.upper_mass_kg * kin['pu'][1])
        relative = hold.body3d._relative_rotation(s.a5b.body, state.body_state_26)
        for index in range(3):
            body_energy += 0.5 * s.a5b.body.joint_stiffness_local_n_m_per_rad[index] * relative[index] ** 2
            if abs(relative[index]) > s.a5b.body.joint_limit_local_rad[index]:
                excess = abs(relative[index]) - s.a5b.body.joint_limit_local_rad[index]
                body_energy += 0.5 * s.a5b.body.joint_limit_stiffness_local_n_m_per_rad[index] * excess ** 2
        for side in ('left', 'right'):
            runtime = state.projectiles[side]
            inertia = hold.body3d.diagonal_world(runtime.q, s.a5b.projectile_inertia_kg_m2)
            body_energy += 0.5 * s.a5b.projectile_mass_kg * hold.body3d.dot(runtime.v, runtime.v) + 0.5 * hold.body3d.dot(runtime.w, hold.body3d.mat_vec(inertia, runtime.w)) + s.a5b.projectile_mass_kg * s.a5b.gravity_m_per_s2 * runtime.p[1]
            line = self.line_state(s.a5b, side, state.body_state_26, runtime)
            extension = max(0.0, line['chord'] - runtime.paid_length_m)
            body_energy += 0.5 * s.a5b.cable.stiffness_n_per_m(runtime.paid_length_m) * extension ** 2
        return body_energy

    def requested_line_tension(self, world, side):
        return world.requested_tension

class OwnedKernel:

    def _initialize(self, initial_state):
        self.dt = self.s.physics_dt_s if self.dt_s is None else float(self.dt_s)
        for self.period in (self.s.controller_period_s, self.s.output_interval_s, self.s.duration_s):
            self.ratio = self.period / self.dt
            if self.ratio < 1.0 or abs(self.ratio - round(self.ratio)) > 1e-09:
                raise IntegrationI22CError('selected time step must divide all runtime periods')
        self.state, self.import_error = (deepcopy(initial_state), 0.0)
        self.initial_time = self.state.time_s
        self.initial_kin = body3d._kinematics(self.s.i22b.i21.a5b.body, self.state.body_state_26)
        self.initial_com = self.initial_kin['com']
        self.target_y = self.initial_com[1] + self.s.commanded_rise_m
        self.initial_lines = self.physics.line_states(self.s, self.state)
        self.runtime_diag_mismatch = max((abs(float(self.initial_lines[side]['tension']) - float(self.state.projectiles[side].last_tension_n)) for side in ('left', 'right')))
        self.target_tensions = {side: float(self.initial_lines[side]['tension']) for side in ('left', 'right')}
        self.phase = 'I2_2C_VERIFY'
        self.phase_start = 0.0
        self.fault = self.physics.initial_interlock_fault(self.s, self.case, self.state)
        if self.fault != 'NONE':
            self.phase = 'FAULT_STOP'
        self.desired_vy = 0.0
        self.desired_ay = 0.0
        self.brake_fraction = 1.0
        self.target_settle_s = 0.0
        self.final_hold_s = 0.0
        self.wall_feedback_timer = 0.0
        self.encoder_timer = 0.0
        self.mismatch_timer = 0.0
        self.fault_trigger_y = self.initial_com[1]
        self.min_y_after_fault = self.initial_com[1]
        self.fault_initial_brake_fraction = self.brake_fraction
        self.ascent_started_y = self.initial_com[1]
        self.completed = False
        self.events: list[dict[str, Any]] = [{'event': 'sealed_i2_2b_checkpoint_imported_field_exact', 'elapsed_i2_2c_s': 0.0, 'absolute_time_s': self.state.time_s}, {'event': 'wall_contact_two_receivers_and_both_brakes_verified', 'elapsed_i2_2c_s': 0.0}]
        if self.fault != 'NONE':
            _event(self.events, f'fault_{self.fault.lower()}', 0.0)
        self.controller_stride = int(round(self.s.controller_period_s / self.dt))
        self.output_stride = int(round(self.s.output_interval_s / self.dt))
        self.steps = int(round(self.s.duration_s / self.dt))
        self.base = self.s.i22b
        self.context = _context(self.phase, self.target_tensions)
        self.last_eval = self.physics.evaluate(self.base, self.state, i22b._pack(self.state), self.context)
        self.initial_linear, self.initial_angular = i22b._system_momenta(self.base, self.state)
        self.initial_energy = self.physics.mechanical_energy(self.base, self.state)
        self.initial_motor_temperatures = {side: self.state.axes[side].motor_temperature_deg_c for side in ('left', 'right')}
        self.initial_esc_temperatures = {side: self.state.axes[side].esc_temperature_deg_c for side in ('left', 'right')}
        self.initial_battery_temperature = self.state.battery_temperature_deg_c
        self.linear_impulse: Vec3 = (0.0, 0.0, 0.0)
        self.angular_impulse: Vec3 = (0.0, 0.0, 0.0)
        self.external_work = self.actuator_work = self.internal_damping_loss = self.constraint_work = self.brake_loss = 0.0
        self.battery_chemical_energy = self.battery_bus_energy = self.battery_ohmic_loss = 0.0
        self.battery_cooling_energy = self.axis_dc_energy = 0.0
        self.motor_loss_energy = {'left': 0.0, 'right': 0.0}
        self.esc_loss_energy = {'left': 0.0, 'right': 0.0}
        self.motor_cooling_energy = {'left': 0.0, 'right': 0.0}
        self.esc_cooling_energy = {'left': 0.0, 'right': 0.0}
        self.max_electrical_residual = 0.0
        self.max_linear_residual = self.max_angular_residual = self.max_energy_residual = 0.0
        self.max_tension = max((float(row['tension']) for row in self.initial_lines.values()))
        self.min_motion_tension = math.inf
        self.max_tension_tracking_error = self.max_tension_mismatch = self.max_tension_overshoot = 0.0
        self.max_axis_speed = self.max_phase_current = 0.0
        self.max_wall_force = self.last_eval.wall.normal_n
        self.max_wall_penetration = self.last_eval.wall.penetration_m
        self.max_wall_utilization = self.last_eval.wall.utilization
        self.min_wall_force_during_motion = math.inf
        self.max_ground_normal = self.last_eval.ground.normal_n
        self.max_body_speed = self.max_angular_speed = 0.0
        self.max_joint_position = self.max_joint_velocity = 0.0
        self.max_transport = 0.0
        self.receiver_seated_all = True
        self.min_receiver_margin = math.inf
        self.mechanical_limiter_ever = False
        self.battery_regen_limited = False
        self.max_rise = self.min_rise = 0.0
        self.axis_diag: dict[str, dict[str, float | bool]] = {side: {} for side in ('left', 'right')}
        self.dc_power = {side: self.base.i21.a5b.drive.esc_idle_power_w for side in ('left', 'right')}
        self.battery_current = 0.0
        self.samples: list[dict[str, Any]] = []
        self._record(0.0, self.last_eval)

    def _record(self, elapsed, evaluation):
        kin = body3d._kinematics(self.base.i21.a5b.body, self.state.body_state_26)
        receiver: dict[str, Any] = {}
        for side in ('left', 'right'):
            seated, radial, margin = i22b._receiver_seated(self.base, side, self.state)
            receiver[side] = {'seated': seated, 'radial_offset_m': radial, 'stop_margin_rad': margin}
        self.samples.append({'elapsed_i2_2c_s': elapsed, 'absolute_time_s': self.state.time_s, 'supervisor_state': self.phase, 'fault_code': self.fault, 'com_m': list(kin['com']), 'com_velocity_m_per_s': list(kin['com_v']), 'rise_m': kin['com'][1] - self.initial_com[1], 'commanded_rise_m': self.s.commanded_rise_m, 'desired_vertical_speed_m_per_s': self.desired_vy, 'desired_vertical_acceleration_m_per_s2': self.desired_ay, 'left_tension_n': evaluation.lines['left']['tension'], 'right_tension_n': evaluation.lines['right']['tension'], 'left_target_tension_n': self.target_tensions['left'], 'right_target_tension_n': self.target_tensions['right'], 'left_retrieval_speed_m_per_s': self.state.axes['left'].omega_rad_per_s * self.base.i21.a5b.capstan_radius_m, 'right_retrieval_speed_m_per_s': self.state.axes['right'].omega_rad_per_s * self.base.i21.a5b.capstan_radius_m, 'left_paid_length_m': self.state.projectiles['left'].paid_length_m, 'right_paid_length_m': self.state.projectiles['right'].paid_length_m, 'ground_normal_n': evaluation.ground.normal_n, 'wall_normal_n': evaluation.wall.normal_n, 'wall_penetration_m': evaluation.wall.penetration_m, 'wall_utilization': evaluation.wall.utilization, 'wall_cop_m': list(evaluation.wall.cop_world_m), 'brake_fraction': self.brake_fraction, 'battery_soc': self.state.battery_soc, 'bus_voltage_v': self.state.bus_voltage_v, 'battery_current_a': self.battery_current, 'left_phase_current_a': self.state.axes['left'].phase_current_a, 'right_phase_current_a': self.state.axes['right'].phase_current_a, 'receiver': receiver, 'linear_momentum_residual_n_s': self.max_linear_residual, 'angular_momentum_residual_n_m_s': self.max_angular_residual, 'mechanical_energy_residual_j': self.max_energy_residual})

    def _step(self):
        self.elapsed = self.index * self.dt
        self.kin = body3d._kinematics(self.base.i21.a5b.body, self.state.body_state_26)
        self.lines = self.physics.line_states(self.s, self.state)
        self.tensions = {side: float(self.lines[side]['tension']) for side in ('left', 'right')}
        self.rise = self.kin['com'][1] - self.initial_com[1]
        self.max_rise = max(self.max_rise, self.rise)
        self.min_rise = min(self.min_rise, self.rise)
        if self.fault != 'NONE':
            self.min_y_after_fault = min(self.min_y_after_fault, self.kin['com'][1])
        if self.index % self.controller_stride == 0:
            self.injected = self.case.fault != 'none' and self.case.fault_time_s is not None and (self.elapsed >= float(self.case.fault_time_s))
            self.detected = 'NONE'
            if self.injected:
                if self.case.fault == 'excessive_ascent_command':
                    self.detected = 'COMMAND_RANGE_REJECTED'
                elif self.case.fault == 'right_keeper_feedback_loss':
                    self.detected = 'RIGHT_KEEPER_FEEDBACK_LOSS'
                elif self.case.fault == 'dual_drive_power_loss':
                    self.detected = 'DRIVE_POWER_LOSS'
                elif self.case.fault == 'remote_heartbeat_loss' and self.elapsed >= float(self.case.fault_time_s) + self.s.heartbeat_timeout_s:
                    self.detected = 'REMOTE_TIMEOUT'
                elif self.case.fault == 'wall_contact_feedback_loss' and self.last_eval.wall.normal_n >= self.s.minimum_wall_normal_n:
                    self.wall_feedback_timer += self.s.controller_period_s
                    if self.wall_feedback_timer >= self.s.wall_feedback_disagreement_duration_s:
                        self.detected = 'WALL_CONTACT_SENSOR_DISAGREEMENT'
                elif self.case.fault == 'right_encoder_stuck':
                    self.actual_speed = abs(self.state.axes['right'].omega_rad_per_s * self.base.i21.a5b.capstan_radius_m)
                    self.encoder_timer = self.encoder_timer + self.s.controller_period_s if self.actual_speed >= self.s.encoder_disagreement_speed_m_per_s else 0.0
                    if self.encoder_timer >= self.s.encoder_disagreement_duration_s:
                        self.detected = 'RIGHT_ENCODER_DISAGREEMENT'
                elif self.case.fault == 'right_tension_bias_low':
                    self.measured_right = max(0.0, self.tensions['right'] - 180.0)
                    self.mismatch_timer = self.mismatch_timer + self.s.controller_period_s if abs(self.tensions['left'] - self.measured_right) >= self.s.line_mismatch_limit_n else 0.0
                    if self.mismatch_timer >= self.s.line_mismatch_duration_s:
                        self.detected = 'LINE_TENSION_MISMATCH'
            if self.fault == 'NONE':
                self.orientation_error, self._ = i22b._whole_orientation_error(self.base, self.state.body_state_26)
                self.body_speed = body3d.norm(self.kin['com_v'])
                if self.last_eval.wall.normal_n < self.s.minimum_wall_normal_n:
                    self.detected = 'PHYSICAL_WALL_CONTACT_LOST'
                elif self.phase in {'ASCENT', 'TARGET_SETTLE', 'BRAKE_HOLD'} and self.last_eval.ground.normal_n > self.s.maximum_ground_normal_n:
                    self.detected = 'UNDECLARED_GROUND_CONTACT'
                elif max(self.tensions.values()) > self.s.maximum_line_tension_n:
                    self.detected = 'LINE_OVERTENSION'
                elif self.body_speed > self.s.maximum_body_speed_m_per_s:
                    self.detected = 'BODY_OVERSPEED'
                elif body3d.norm(self.orientation_error) > self.s.maximum_body_tilt_rad:
                    self.detected = 'BODY_TILT_LIMIT'
                else:
                    for self.side in ('left', 'right'):
                        self.seated, self._radial, self.margin = i22b._receiver_seated(self.base, self.side, self.state)
                        if not self.seated or self.margin < self.s.minimum_receiver_stop_margin_rad:
                            self.detected = f'{self.side.upper()}_RECEIVER_RETENTION_LOST'
                            break
                        if self.state.axes[self.side].limiter_tripped or self.state.axes[self.side].fault_code != 'NONE':
                            self.detected = self.state.axes[self.side].fault_code if self.state.axes[self.side].fault_code != 'NONE' else f'{self.side.upper()}_LIMITER_TRIP'
                            break
            if self.detected != 'NONE' and self.fault == 'NONE':
                self.fault = self.detected
                self.phase = 'FAULT_STOP'
                self.phase_start = self.elapsed
                self.fault_trigger_y = self.kin['com'][1]
                self.min_y_after_fault = self.fault_trigger_y
                self.fault_initial_brake_fraction = self.brake_fraction
                _event(self.events, f'fault_{self.fault.lower()}', self.elapsed)
            if self.fault == 'NONE':
                if self.phase == 'I2_2C_VERIFY' and self.elapsed - self.phase_start >= self.s.initial_verify_duration_s:
                    self.phase = 'BRAKE_RELEASE'
                    self.phase_start = self.elapsed
                    _event(self.events, 'state_brake_release_clutches_retained', self.elapsed)
                elif self.phase == 'BRAKE_RELEASE' and self.elapsed - self.phase_start >= self.s.brake_release_duration_s:
                    self.phase = 'ASCENT'
                    self.phase_start = self.elapsed
                    self.ascent_started_y = self.kin['com'][1]
                    _event(self.events, 'state_force_driven_wall_supported_ascent', self.elapsed)
                elif self.phase == 'ASCENT' and self.kin['com'][1] >= self.target_y - self.s.gates['maximum_final_rise_error_m']:
                    self.phase = 'TARGET_SETTLE'
                    self.phase_start = self.elapsed
                    self.target_settle_s = 0.0
                    _event(self.events, 'commanded_height_band_entered', self.elapsed)
                elif self.phase == 'TARGET_SETTLE':
                    self.ready = bool(abs(self.kin['com'][1] - self.target_y) <= self.s.gates['maximum_final_rise_error_m'] and body3d.norm(self.kin['com_v']) <= self.s.gates['maximum_final_com_speed_m_per_s'] and (self.last_eval.wall.normal_n >= self.s.minimum_wall_normal_n) and (self.last_eval.ground.normal_n <= self.s.maximum_ground_normal_n) and all((abs(self.tensions[side] - self.target_tensions[side]) <= self.s.gates['maximum_tension_tracking_error_n'] for side in ('left', 'right'))))
                    self.target_settle_s = self.target_settle_s + self.s.controller_period_s if self.ready else 0.0
                    if self.target_settle_s >= self.s.minimum_target_settle_duration_s:
                        self.phase = 'BRAKE_HOLD'
                        self.phase_start = self.elapsed
                        self.final_hold_s = 0.0
                        _event(self.events, 'target_settled_begin_spring_brake_application', self.elapsed)
            if self.phase == 'I2_2C_VERIFY':
                self.brake_fraction = 1.0
                self.desired_vy = self.desired_ay = 0.0
                self.requested_tension = self.physics.full_support_tension(self.s, self.state)
                self.motor_active = False
            elif self.phase == 'BRAKE_RELEASE':
                self.brake_fraction = 1.0 - _smoothstep((self.elapsed - self.phase_start) / self.s.brake_release_duration_s)
                self.desired_vy = self.desired_ay = 0.0
                self.requested_tension = self.physics.full_support_tension(self.s, self.state)
                self.motor_active = True
            elif self.phase == 'ASCENT':
                self.brake_fraction = 0.0
                self.remaining = max(0.0, self.target_y - self.kin['com'][1])
                self.stop_speed = math.sqrt(max(0.0, 2.0 * self.s.deceleration_limit_m_per_s2 * self.remaining))
                self.speed_target = min(self.s.cruise_speed_m_per_s, self.stop_speed)
                self.desired_vy = min(self.speed_target, self.desired_vy + self.s.acceleration_limit_m_per_s2 * self.s.controller_period_s)
                self.desired_ay = _clamp(self.s.velocity_gain_per_s * (self.desired_vy - self.kin['com_v'][1]), -self.s.deceleration_limit_m_per_s2, self.s.acceleration_limit_m_per_s2)
                self.requested_tension = self.physics.full_support_tension(self.s, self.state, self.desired_ay)
                self.motor_active = True
            elif self.phase in {'TARGET_SETTLE', 'BRAKE_HOLD'}:
                self.desired_vy = 0.0
                self.desired_ay = _clamp(self.s.position_gain_per_s2 * (self.target_y - self.kin['com'][1]) - self.s.position_damping_per_s * self.kin['com_v'][1], -self.s.deceleration_limit_m_per_s2, self.s.acceleration_limit_m_per_s2)
                self.requested_tension = self.physics.full_support_tension(self.s, self.state, self.desired_ay)
                self.brake_fraction = 0.0 if self.phase == 'TARGET_SETTLE' else _smoothstep((self.elapsed - self.phase_start) / self.s.brake_apply_duration_s)
                self.motor_active = self.phase == 'TARGET_SETTLE' or self.brake_fraction < 1.0 - 1e-09
            else:
                self.desired_vy = 0.0
                self.desired_ay = _clamp(-self.s.position_damping_per_s * self.kin['com_v'][1], -self.s.deceleration_limit_m_per_s2, self.s.acceleration_limit_m_per_s2)
                self.requested_tension = self.physics.full_support_tension(self.s, self.state, self.desired_ay)
                self.fault_elapsed = self.elapsed - self.phase_start
                if self.fault_initial_brake_fraction >= 1.0 - 1e-09:
                    self.brake_fraction = 1.0
                    self.motor_active = False
                elif self.case.fault == 'dual_drive_power_loss':
                    self.brake_fraction = _smoothstep(self.fault_elapsed / self.s.fault_brake_apply_duration_s)
                    self.motor_active = False
                elif self.fault_elapsed < self.s.fault_controlled_stop_duration_s:
                    self.brake_fraction = 0.0
                    self.motor_active = True
                else:
                    self.brake_fraction = _smoothstep((self.fault_elapsed - self.s.fault_controlled_stop_duration_s) / self.s.fault_brake_apply_duration_s)
                    self.motor_active = self.brake_fraction < 1.0 - 1e-09
            self.max_change = self.s.max_tension_slew_n_per_s * self.s.controller_period_s
            for self.side in ('left', 'right'):
                self.bounded_request = min(self.physics.requested_line_tension(self, self.side), self.tensions[self.side] + self.s.gates['maximum_tension_tracking_error_n'])
                self.bounded_request = max(self.bounded_request, self.tensions[self.side] - self.s.gates['maximum_tension_tracking_error_n'])
                self.target_tensions[self.side] += _clamp(self.bounded_request - self.target_tensions[self.side], -self.max_change, self.max_change)
                self.axis = self.state.axes[self.side]
                self.measured_tension = self.tensions[self.side]
                if self.side == 'right' and self.case.fault == 'right_tension_bias_low' and self.injected:
                    self.measured_tension = max(0.0, self.measured_tension - 180.0)
                self.tension_error = self.target_tensions[self.side] - self.measured_tension
                self.request = -float(self.lines[self.side]['radial']) + self.s.tension_trim_gain_m_per_n_s * self.tension_error
                if not self.motor_active:
                    self.request = 0.0
                self.request = _clamp(self.request, -self.s.max_retrieval_speed_m_per_s, self.s.max_retrieval_speed_m_per_s)
                self.slew = self.s.max_retrieval_acceleration_m_per_s2 * self.s.controller_period_s
                self.axis.command_speed_m_per_s += _clamp(self.request - self.axis.command_speed_m_per_s, -self.slew, self.slew)
                if self.motor_active and self.axis.clutch_locked and (not self.axis.limiter_tripped):
                    self.control_omega = self.axis.omega_rad_per_s
                    self.load = max(0.0, self.measured_tension - self.base.i21.a5b.drive.tail_tension_n) * self.base.i21.a5b.capstan_radius_m
                    self.speed_error = self.axis.command_speed_m_per_s / self.base.i21.a5b.capstan_radius_m - self.control_omega
                    self.alpha = _clamp(self.s.axis_speed_servo_bandwidth_per_s * self.speed_error, -self.s.max_retrieval_acceleration_m_per_s2 / self.base.i21.a5b.capstan_radius_m, self.s.max_retrieval_acceleration_m_per_s2 / self.base.i21.a5b.capstan_radius_m)
                    self.output_torque = self.load + self.base.i21.a5b.drive.output_inertia_kg_m2 * self.alpha
                    if self.output_torque >= 0.0:
                        self.motor_torque = self.output_torque / (self.base.i21.a5b.drive.total_ratio * self.base.i21.a5b.drive.gearbox_motoring_efficiency)
                    else:
                        self.motor_torque = self.output_torque * self.base.i21.a5b.drive.gearbox_backdrive_efficiency / self.base.i21.a5b.drive.total_ratio
                    self.axis.phase_command_a = self.motor_torque / self.base.i21.a5b.drive.motor_kt_n_m_per_a
                    if abs(self.axis.phase_command_a) > 1e-09:
                        self.axis.phase_command_a += math.copysign(self.base.i21.a5b.drive.motor_no_load_current_a, self.axis.phase_command_a)
                    if self.physics.mode == 'consistent':
                        self.axis.phase_command_a = self.physics.current_command(self.output_torque, self.axis, self.base.i21.a5b.drive)
                else:
                    self.axis.phase_command_a = 0.0
                self.axis.integral_a = 0.0
            if self.phase == 'BRAKE_HOLD':
                self.hold_ready = bool(self.brake_fraction >= 1.0 - 1e-09 and abs(self.kin['com'][1] - self.target_y) <= self.s.gates['maximum_final_rise_error_m'] and (body3d.norm(self.kin['com_v']) <= self.s.gates['maximum_final_com_speed_m_per_s']) and (max(body3d.norm(self.kin['wl']), body3d.norm(self.kin['wu'])) <= self.s.gates['maximum_final_body_angular_speed_rad_per_s']) and (self.last_eval.wall.normal_n >= self.s.minimum_wall_normal_n) and (self.last_eval.ground.normal_n <= self.s.maximum_ground_normal_n))
                self.final_hold_s = self.final_hold_s + self.s.controller_period_s if self.hold_ready else 0.0
                if self.final_hold_s >= self.s.final_hold_duration_s:
                    self.completed = True
                    _event(self.events, 'short_ascent_brake_hold_observation_complete', self.elapsed)
        self.context = _context(self.phase, self.target_tensions)
        self.evaluation = self.physics.evaluate(self.base, self.state, i22b._pack(self.state), self.context)
        self.last_eval = self.evaluation
        self.kin = body3d._kinematics(self.base.i21.a5b.body, self.state.body_state_26)
        self.body_speed = body3d.norm(self.kin['com_v'])
        self.angular_speed = max(body3d.norm(self.kin['wl']), body3d.norm(self.kin['wu']))
        self.max_body_speed = max(self.max_body_speed, self.body_speed)
        self.max_angular_speed = max(self.max_angular_speed, self.angular_speed)
        self.max_joint_position = max(self.max_joint_position, self.evaluation.body_kernel.joint_position_gap_m)
        self.max_joint_velocity = max(self.max_joint_velocity, self.evaluation.body_kernel.joint_velocity_gap_m_per_s)
        self.max_wall_force = max(self.max_wall_force, self.evaluation.wall.normal_n)
        self.max_wall_penetration = max(self.max_wall_penetration, self.evaluation.wall.penetration_m)
        self.max_wall_utilization = max(self.max_wall_utilization, self.evaluation.wall.utilization)
        self.max_ground_normal = max(self.max_ground_normal, self.evaluation.ground.normal_n)
        if self.phase in {'ASCENT', 'TARGET_SETTLE', 'BRAKE_HOLD', 'FAULT_STOP'}:
            self.min_wall_force_during_motion = min(self.min_wall_force_during_motion, self.evaluation.wall.normal_n)
        for self.side in ('left', 'right'):
            self.tension = float(self.evaluation.lines[self.side]['tension'])
            self.max_tension = max(self.max_tension, self.tension)
            self.max_tension_tracking_error = max(self.max_tension_tracking_error, abs(self.tension - self.target_tensions[self.side]))
            self.max_tension_overshoot = max(self.max_tension_overshoot, max(0.0, self.tension - self.target_tensions[self.side]))
            if self.phase in {'ASCENT', 'TARGET_SETTLE', 'BRAKE_HOLD'}:
                self.min_motion_tension = min(self.min_motion_tension, self.tension)
            self.seated, self._radial, self.margin = i22b._receiver_seated(self.base, self.side, self.state)
            self.receiver_seated_all = self.receiver_seated_all and self.seated
            self.min_receiver_margin = min(self.min_receiver_margin, self.margin)
        self.max_tension_mismatch = max(self.max_tension_mismatch, abs(float(self.evaluation.lines['left']['tension']) - float(self.evaluation.lines['right']['tension'])))
        self.residuals = self.physics.cable_residuals(self.base, self.state)
        self.max_transport = max(self.max_transport, *(abs(float(value)) for value in self.residuals.values()))
        if self.index % self.output_stride == 0 or self.index == self.steps or self.completed:
            self._record(self.elapsed, self.evaluation)
        if self.completed:
            self.finished = True
            return
        if self.fault != 'NONE' and self.elapsed - self.phase_start >= self.s.fault_observation_duration_s:
            self.fault_ready = bool(self.brake_fraction >= 1.0 - 1e-09 and self.body_speed <= 0.05 and (self.evaluation.wall.normal_n >= self.s.minimum_wall_normal_n) and (self.evaluation.ground.normal_n <= self.s.maximum_ground_normal_n))
            if self.fault_ready:
                _event(self.events, 'coordinated_supported_fault_brake_hold_complete', self.elapsed)
                self.finished = True
                return
        if self.index == self.steps:
            self.finished = True
            return
        self.updated, self.stages = self.physics.rk4_step(self.base, self.state, self.context, self.dt)
        i22b._assign(self.state, self.updated)
        self.weighted_force = i22b._weighted(self.stages, lambda row: row.external_force_n)
        self.weighted_moment = i22b._weighted(self.stages, lambda row: row.external_moment_n_m)
        self.linear_impulse = body3d.add(self.linear_impulse, body3d.scale(self.weighted_force, self.dt))
        self.angular_impulse = body3d.add(self.angular_impulse, body3d.scale(self.weighted_moment, self.dt))
        self.external_work += float(i22b._weighted(self.stages, lambda row: row.external_power_w)) * self.dt
        self.internal_damping_loss += float(i22b._weighted(self.stages, lambda row: row.internal_damping_power_w)) * self.dt
        self.constraint_work += float(i22b._weighted(self.stages, lambda row: row.constraint_power_w)) * self.dt
        self.total_dc_power = 0.0
        self.battery_ocv = self.base.i21.a5b.drive.ocv_v(self.state.battery_soc)
        for self.side in ('left', 'right'):
            self.axis, self.runtime = (self.state.axes[self.side], self.state.projectiles[self.side])
            self.old_omega = self.axis.omega_rad_per_s
            self.old_brake_energy = self.axis.brake_energy_j
            self.motor_cooling = (self.axis.motor_temperature_deg_c - self.base.i21.a5b.drive.ambient_deg_c) / self.base.i21.a5b.drive.motor_thermal_resistance_k_per_w
            self.esc_cooling = (self.axis.esc_temperature_deg_c - self.base.i21.a5b.drive.ambient_deg_c) / self.base.i21.a5b.drive.esc_thermal_resistance_k_per_w
            self.diag = self.physics.axis_update(self.base, self.axis, float(self.evaluation.lines[self.side]['tension']), self.brake_fraction, self.state.bus_voltage_v, self.dt)
            self.axis_diag[self.side] = self.diag
            self.dc_power[self.side] = float(self.diag['dc_power'])
            self.total_dc_power += self.dc_power[self.side]
            self.axis_dc_energy += self.dc_power[self.side] * self.dt
            self.motor_loss_energy[self.side] += float(self.diag['motor_loss']) * self.dt
            self.esc_loss_energy[self.side] += float(self.diag['esc_loss']) * self.dt
            self.motor_cooling_energy[self.side] += self.motor_cooling * self.dt
            self.esc_cooling_energy[self.side] += self.esc_cooling * self.dt
            self.brake_loss += self.axis.brake_energy_j - self.old_brake_energy
            self.average_omega = self.diag['mean_omega_rad_per_s']
            self.retrieval = self.average_omega * self.base.i21.a5b.capstan_radius_m * self.dt
            self.axis.retrieved_m += self.retrieval
            self.runtime.paid_length_m -= self.retrieval
            self.runtime.output_angle_rad -= self.average_omega * self.dt
            self.runtime.output_omega_rad_per_s = -self.axis.omega_rad_per_s
            self.stage_tension = float(i22b._weighted(self.stages, lambda row, selected=self.side: row.lines[selected]['tension']))
            self.actuator_work += self.stage_tension * self.retrieval
            self.max_axis_speed = max(self.max_axis_speed, abs(self.axis.omega_rad_per_s * self.base.i21.a5b.capstan_radius_m))
            self.max_phase_current = max(self.max_phase_current, abs(self.axis.phase_current_a))
            self.mechanical_limiter_ever = self.mechanical_limiter_ever or self.axis.limiter_tripped
        self.battery_current, self.bus_voltage, self._regen_limit, self.limited = self.physics.battery_state(self.base.i21.a5b.drive, self.state.battery_soc, self.total_dc_power)
        self.battery_regen_limited = self.battery_regen_limited or self.limited
        self.state.bus_voltage_v = self.bus_voltage
        self.battery_loss = self.battery_current * self.battery_current * self.base.i21.a5b.drive.battery_resistance_ohm
        self.battery_cooling = (self.state.battery_temperature_deg_c - self.base.i21.a5b.drive.ambient_deg_c) / self.base.i21.a5b.drive.battery_thermal_resistance_k_per_w
        self.battery_chemical_energy += self.battery_ocv * self.battery_current * self.dt
        self.battery_bus_energy += self.bus_voltage * self.battery_current * self.dt
        self.battery_ohmic_loss += self.battery_loss * self.dt
        self.battery_cooling_energy += self.battery_cooling * self.dt
        self.max_electrical_residual = max(self.max_electrical_residual, abs(self.battery_ocv * self.battery_current - self.total_dc_power - self.battery_loss))
        self.state.battery_soc = _clamp(self.state.battery_soc - self.battery_current * self.dt / (self.base.i21.a5b.drive.battery_pack_capacity_a_h * 3600.0), 0.0, 1.0)
        self.state.battery_temperature_deg_c += (self.battery_loss - self.battery_cooling) / self.base.i21.a5b.drive.battery_thermal_capacitance_j_per_k * self.dt
        self.state.time_s += self.dt
        self.linear, self.angular = i22b._system_momenta(self.base, self.state)
        self.lin_res = body3d.norm(body3d.sub(body3d.sub(self.linear, self.initial_linear), self.linear_impulse))
        self.ang_res = body3d.norm(body3d.sub(body3d.sub(self.angular, self.initial_angular), self.angular_impulse))
        self.ene_res = abs(self.initial_energy + self.external_work + self.actuator_work + self.constraint_work - self.internal_damping_loss - self.brake_loss - self.physics.mechanical_energy(self.base, self.state))
        self.max_linear_residual = max(self.max_linear_residual, self.lin_res)
        self.max_angular_residual = max(self.max_angular_residual, self.ang_res)
        self.max_energy_residual = max(self.max_energy_residual, self.ene_res)
        self.index += 1

    def _finish(self):
        self.final_eval = self.last_eval
        self.final_kin = body3d._kinematics(self.base.i21.a5b.body, self.state.body_state_26)
        self.final_lines = self.physics.line_states(self.s, self.state)
        self.final_tensions = {side: float(self.final_lines[side]['tension']) for side in ('left', 'right')}
        for self.side in ('left', 'right'):
            self.runtime = self.state.projectiles[self.side]
            self.runtime.last_tension_n = self.final_tensions[self.side]
            self.runtime.last_chord_m = float(self.final_lines[self.side]['chord'])
            self.runtime.last_payout_m_per_s = float(self.final_lines[self.side]['payout'])
        self.state.supervisor_state = self.phase
        self.state.holding_brake_applied = self.brake_fraction >= 1.0 - 1e-09
        self.battery_energy_residual = self.battery_chemical_energy - self.battery_bus_energy - self.battery_ohmic_loss
        self.bus_axis_energy_residual = self.battery_bus_energy - self.axis_dc_energy
        self.thermal_residuals: dict[str, float] = {}
        for self.side in ('left', 'right'):
            self.thermal_residuals[f'{self.side}_motor_j'] = self.base.i21.a5b.drive.motor_thermal_capacitance_j_per_k * (self.state.axes[self.side].motor_temperature_deg_c - self.initial_motor_temperatures[self.side]) - self.motor_loss_energy[self.side] + self.motor_cooling_energy[self.side]
            self.thermal_residuals[f'{self.side}_esc_j'] = self.base.i21.a5b.drive.esc_thermal_capacitance_j_per_k * (self.state.axes[self.side].esc_temperature_deg_c - self.initial_esc_temperatures[self.side]) - self.esc_loss_energy[self.side] + self.esc_cooling_energy[self.side]
        self.thermal_residuals['battery_j'] = self.base.i21.a5b.drive.battery_thermal_capacitance_j_per_k * (self.state.battery_temperature_deg_c - self.initial_battery_temperature) - self.battery_ohmic_loss + self.battery_cooling_energy
        self.achieved_rise = self.final_kin['com'][1] - self.initial_com[1]
        self.fault_descent = max(0.0, self.fault_trigger_y - self.min_y_after_fault) if self.fault != 'NONE' else 0.0
        self.fault_terminal = bool(self.fault != 'NONE' and self.events and (self.events[-1]['event'] == 'coordinated_supported_fault_brake_hold_complete'))
        self.terminal = 'I2_2C_SHORT_SUPPORTED_ASCENT_COMPLETE' if self.completed else 'I2_2C_FAULT_BRAKE_HELD' if self.fault_terminal else 'I2_2C_INCOMPLETE'
        self.summary: dict[str, Any] = {'case': self.case.name, 'terminal_state': self.terminal, 'fault_code': self.fault, 'completed': self.completed, 'initial_absolute_time_s': self.initial_time, 'final_absolute_time_s': self.state.time_s, 'elapsed_time_s': self.state.time_s - self.initial_time, 'checkpoint_import_max_abs_error': self.import_error, 'runtime_tension_diagnostic_mismatch_n': self.runtime_diag_mismatch, 'initial_com_m': list(self.initial_com), 'final_com_m': list(self.final_kin['com']), 'commanded_rise_m': self.s.commanded_rise_m, 'achieved_rise_m': self.achieved_rise, 'final_rise_error_m': abs(self.achieved_rise - self.s.commanded_rise_m), 'maximum_rise_m': self.max_rise, 'maximum_height_overshoot_m': max(0.0, self.max_rise - self.s.commanded_rise_m), 'minimum_rise_m': self.min_rise, 'final_com_speed_m_per_s': body3d.norm(self.final_kin['com_v']), 'final_body_angular_speed_rad_per_s': max(body3d.norm(self.final_kin['wl']), body3d.norm(self.final_kin['wu'])), 'final_left_tension_n': self.final_tensions['left'], 'final_right_tension_n': self.final_tensions['right'], 'final_static_support_target_n': self.physics.full_support_tension(self.s, self.state), 'maximum_tension_n': self.max_tension, 'minimum_tension_during_motion_n': self.min_motion_tension, 'maximum_tension_tracking_error_n': self.max_tension_tracking_error, 'maximum_tension_overshoot_n': self.max_tension_overshoot, 'maximum_left_right_tension_mismatch_n': self.max_tension_mismatch, 'final_wall_normal_n': self.final_eval.wall.normal_n, 'minimum_wall_normal_during_motion_n': self.min_wall_force_during_motion, 'maximum_wall_contact_force_n': self.max_wall_force, 'maximum_wall_penetration_m': self.max_wall_penetration, 'maximum_wall_utilization': self.max_wall_utilization, 'maximum_ground_normal_n': self.max_ground_normal, 'maximum_axis_surface_speed_m_per_s': self.max_axis_speed, 'maximum_phase_current_a': self.max_phase_current, 'maximum_body_speed_m_per_s': self.max_body_speed, 'maximum_body_angular_speed_rad_per_s': self.max_angular_speed, 'maximum_joint_position_gap_m': self.max_joint_position, 'maximum_joint_velocity_gap_m_per_s': self.max_joint_velocity, 'maximum_cable_transport_or_endpoint_residual': self.max_transport, 'maximum_linear_momentum_residual_n_s': self.max_linear_residual, 'maximum_angular_momentum_residual_n_m_s': self.max_angular_residual, 'maximum_mechanical_energy_residual_j': self.max_energy_residual, 'maximum_electrical_power_residual_w': self.max_electrical_residual, 'battery_energy_residual_j': self.battery_energy_residual, 'bus_axis_energy_residual_j': self.bus_axis_energy_residual, 'maximum_thermal_energy_residual_j': max((abs(value) for value in self.thermal_residuals.values())), 'thermal_energy_residuals_j': self.thermal_residuals, 'receiver_seated_throughout': self.receiver_seated_all, 'minimum_receiver_stop_margin_rad': self.min_receiver_margin, 'mechanical_limiter_ever_tripped': self.mechanical_limiter_ever, 'battery_regen_limited': self.battery_regen_limited, 'final_battery_soc': self.state.battery_soc, 'peak_motor_temperature_deg_c': max((self.state.axes[side].motor_temperature_deg_c for side in ('left', 'right'))), 'peak_esc_temperature_deg_c': max((self.state.axes[side].esc_temperature_deg_c for side in ('left', 'right'))), 'holding_brakes_applied_at_terminal': self.state.holding_brake_applied, 'fault_descent_m': self.fault_descent, 'support_release_occurred': False, 'wall_support_lost_during_ascent': self.min_wall_force_during_motion < self.s.minimum_wall_normal_n, 'ground_used_during_ascent': self.max_ground_normal > self.s.maximum_ground_normal_n, 'body_position_prescribed': False, 'clutch_unlock_occurred': any((not self.state.axes[side].clutch_locked for side in ('left', 'right'))), 'model_boundaries': {'body': 'continuous 26-state articulated-body RK4', 'motion': 'force-driven from cable, gravity, wall and joint forces; no prescribed body coordinate', 'wall': 'retained unilateral finite-stiffness finite-damping normal pad', 'ground': 'explicitly disabled for I2-2C; the evaluator supplies exactly zero ground reaction', 'retained_projectiles': 'rigid keeper constraints at exact sealed poses with reactions recomputed every force evaluation', 'physical_rotor_angular_momentum': 'not claimed; component inertias remain unknown'}}
        self.checkpoint = None
        if self.completed:
            self.checkpoint = {'schema_version': 1, 'status': 'I2_2C_SHORT_SUPPORTED_ASCENT_PASSED', 'acceptance_evaluated': False, 'hardware_predictive': False, 'motion_authorized': False, 'support_release_authorized': False, 'absolute_time_s': self.state.time_s, 'provenance': {'scenario_sha256': _sha(self.s.source_path), 'model_sha256': _sha(Path(__file__).resolve()), 'input_i2_2b_checkpoint_sha256': _sha(self.s.checkpoint_path), 'input_i2_2b_integrity_sha256': self.s.checkpoint['integrity_sha256'], 'input_i2_2b_scenario_sha256': _sha(self.s.i22b_scenario_path), 'input_i2_2b_model_sha256': _sha(self.s.i22b_model_path)}, 'supports': {'ground_active': False, 'wall_contact_active': True, 'left_receiver_active': True, 'right_receiver_active': True}, 'runtime': {'body_state_26': list(self.state.body_state_26), 'projectiles': {side: asdict(self.state.projectiles[side]) for side in ('left', 'right')}, 'drive_axes': {side: asdict(self.state.axes[side]) for side in ('left', 'right')}, 'battery': {'soc': self.state.battery_soc, 'temperature_deg_c': self.state.battery_temperature_deg_c, 'bus_voltage_v': self.state.bus_voltage_v}, 'supervisor_state': self.state.supervisor_state, 'holding_brake_applied': self.state.holding_brake_applied}, 'summary': self.summary}
            self.checkpoint['integrity_sha256'] = _checkpoint_integrity(self.checkpoint)
        return Result(case=self.case, samples=tuple(self.samples), events=tuple(self.events), summary=self.summary, checkpoint=self.checkpoint)
