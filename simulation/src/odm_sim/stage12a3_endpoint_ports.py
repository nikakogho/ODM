"""Non-integrated moving-endpoint preflight. No new timeline physics enabled."""
from dataclasses import dataclass
from . import stage10a_flexible_cable_benchmarks as cable
from .stage12a2_energy_ports import finite, cable_energy_port, EnergyError

ZERO = (0., 0., 0.)


def vector(value, name):
    if not isinstance(value, (tuple, list)) or len(value) != 3:
        raise EnergyError(name + ' must be a 3-vector')
    return tuple(finite(x, name) for x in value)


@dataclass(frozen=True)
class Endpoint:
    """Instantaneous rigid endpoint; all vectors in one inertial world frame.

    offset_world_m must be rotated by the owning rigid-body integrator each
    step. This object does not prescribe or advance the body's orientation.
    """
    center_m: tuple
    velocity_m_per_s: tuple = ZERO
    angular_velocity_rad_per_s: tuple = ZERO
    offset_world_m: tuple = ZERO

    def __post_init__(self):
        for name in ('center_m', 'velocity_m_per_s', 'angular_velocity_rad_per_s', 'offset_world_m'):
            object.__setattr__(self, name, vector(getattr(self, name), name))

    @property
    def position(self): return cable.add(self.center_m, self.offset_world_m)

    @property
    def velocity(self):
        return cable.add(self.velocity_m_per_s, cable.cross(self.angular_velocity_rad_per_s, self.offset_world_m))

    def wrench(self, force):
        force = vector(force, 'force')
        torque = cable.cross(self.offset_world_m, force)
        point_power = cable.dot(force, self.velocity)
        rigid_power = cable.dot(force, self.velocity_m_per_s) + cable.dot(torque, self.angular_velocity_rad_per_s)
        return {'force_n': force, 'torque_about_center_n_m': torque,
                'point_power_w': point_power, 'rigid_power_w': rigid_power,
                'power_transfer_residual_w': rigid_power - point_power}


def reduced_pair(a, b, *, length, payout, ea, termination_k, cable_c, termination_c):
    delta = cable.sub(b.position, a.position)
    chord = cable.norm(delta)
    if chord <= 1e-12: raise EnergyError('coincident endpoints have no cable direction')
    direction = cable.scale(delta, 1. / chord)
    radial = cable.dot(cable.sub(b.velocity, a.velocity), direction)
    law = cable_energy_port(length, chord, radial, payout, ea, termination_k, cable_c, termination_c)
    force = cable.scale(direction, law['tension_n'])
    wa, wb = a.wrench(force), b.wrench(cable.scale(force, -1.))
    power = wa['rigid_power_w'] + wb['rigid_power_w']
    moment = cable.add(cable.add(cable.cross(a.center_m, force), wa['torque_about_center_n_m']),
                       cable.add(cable.cross(b.center_m, wb['force_n']), wb['torque_about_center_n_m']))
    return {'a': wa, 'b': wb, 'law': law, 'endpoint_power_w': power,
            'total_force_n': cable.add(force, wb['force_n']), 'total_moment_n_m': moment,
            'energy_residual_w': law['stored_energy_rate_w'] + power + law['damping_power_w'] - law['boundary_power_w'] - law['material_flux_power_w']}


def distributed_endpoints(a, b, internal_positions, internal_velocities, rest_lengths, ea, damping, *, force_law='legacy'):
    """Wrap the unchanged Stage10A fixed-material force kernel at both ends.

    Interior nodes are NOT advanced here. No payout/remeshing, cable mass
    transport, guide contact or termination dynamics are implemented.
    """
    p = (a.position, *(vector(v, 'node position') for v in internal_positions), b.position)
    v = (a.velocity, *(vector(v, 'node velocity') for v in internal_velocities), b.velocity)
    rest = tuple(finite(x, 'rest length', positive=True) for x in rest_lengths)
    ea = finite(ea, 'EA', positive=True); damping = finite(damping, 'damping', nonnegative=True)
    result = cable.distributed_axial_forces(p, v, rest, ea, damping)
    if force_law not in ('legacy', 'taut_only_candidate'):
        raise EnergyError('unknown distributed force law')
    if force_law == 'taut_only_candidate':
        # Explicit candidate only: remove dashpot force in geometrically
        # slack segments. Preserve all taut-segment operations exactly.
        forces = list(result['nodal_forces_n']); tensions = list(result['segment_tensions_n'])
        for i, strain in enumerate(result['segment_strains']):
            if strain <= 0. and tensions[i] > 0.:
                delta = cable.sub(p[i+1],p[i]); pair = cable.scale(delta,tensions[i]/cable.norm(delta))
                forces[i] = cable.sub(forces[i],pair); forces[i+1] = cable.add(forces[i+1],pair)
                tensions[i] = 0.
        total_force = ZERO; total_moment = ZERO
        for position, force in zip(p,forces):
            total_force = cable.add(total_force,force)
            total_moment = cable.add(total_moment,cable.cross(position,force))
        result = {**result,'nodal_forces_n':tuple(forces),'segment_tensions_n':tuple(tensions),
                  'internal_force_residual_n':cable.norm(total_force),'internal_moment_residual_n_m':cable.norm(total_moment)}
    wa = a.wrench(result['nodal_forces_n'][0]); wb = b.wrench(result['nodal_forces_n'][-1])
    internal_power = sum(cable.dot(f, speed) for f, speed in zip(result['nodal_forces_n'][1:-1], v[1:-1]))
    stored_rate = loss = 0.
    for i, strain in enumerate(result['segment_strains']):
        delta = cable.sub(p[i+1], p[i]); direction = cable.scale(delta, 1/cable.norm(delta))
        rate = cable.dot(cable.sub(v[i+1], v[i]), direction)
        elastic = ea * max(strain, 0.)
        stored_rate += elastic * rate
        loss += (result['segment_tensions_n'][i] - elastic) * rate
    power = wa['rigid_power_w'] + wb['rigid_power_w'] + internal_power
    return {**result, 'force_law':force_law, 'a': wa, 'b': wb, 'internal_node_power_w': internal_power,
            'stored_energy_rate_w': stored_rate, 'damping_power_w': loss,
            'energy_residual_w': stored_rate + power + loss}
