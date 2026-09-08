"""Quaternion/world-velocity view of the closed material reference.

Each force evaluation chooses a frozen inertial basis at the carrier pose.
Velocities are rotated, NEVER made relative to the carrier. This is a change
of coordinates, not a moving reference frame or a reconstructed physical state.
The low-order cable, finite-inventory and unilateral-contact limits remain.
"""
from dataclasses import dataclass, replace
import numpy as np
from . import r13_storage_chain as chain
from . import stage08a_multibody_3d as body
from .stage12a2_energy_ports import EnergyError, finite


@dataclass(frozen=True)
class State:
    # Three world points, wxyz carrier quaternion, material/relative coordinates.
    q: tuple
    # Three world velocities, WORLD angular velocity, material/relative rates.
    v: tuple
    time: float = 0.
    work: float = 0.
    constraint_work: float = 0.


def validate(model, state):
    n = chain.coordinate_count(model)
    if len(state.q) != n + 1 or len(state.v) != n:
        raise EnergyError('world material coordinate count disagrees with arc degree')
    for x in (*state.q, *state.v, state.time, state.work, state.constraint_work):
        finite(x, 'world material state')
    if state.time < 0 or abs(np.linalg.norm(state.q[9:13]) - 1.) > 1e-10:
        raise EnergyError('invalid world time or nonunit quaternion')


def quaternion_from_vector(vector):
    angle=float(np.linalg.norm(vector))
    return (float(np.cos(angle/2)), *map(float,.5*np.sinc(angle/(2*np.pi))*np.asarray(vector)))


def from_chart(state):
    """Explicit initial conversion; not a restart repair."""
    r = np.array(state.q[9:12]); _, j = chain.spatial.rotation(r)
    quat = quaternion_from_vector(r)
    q = (*state.q[:9], *quat, *state.q[12:])
    v = (*state.v[:9], *(j @ state.v[9:12]), *state.v[12:])
    return State(tuple(map(float, q)), tuple(map(float, v)), state.time,
                 state.work, state.constraint_work)


def local_view(model, state):
    validate(model, state)
    r = np.asarray(body.quat_matrix(state.q[9:13])); origin = np.array(state.q[3:6])
    q = np.concatenate((state.q[:9], np.zeros(3), state.q[13:]))
    v = np.array(state.v)
    for k in (0, 3, 6):
        q[k:k+3] = r.T @ (q[k:k+3] - origin)
        v[k:k+3] = r.T @ v[k:k+3]
    v[9:12] = r.T @ v[9:12]
    for index in chain.internal_node_indices(model):
        q[index:index+3]=r.T@(q[index:index+3]-origin)
        q[index+3:index+6]=r.T@q[index+3:index+6]
        v[index:index+3]=r.T@v[index:index+3]
        v[index+3:index+6]=r.T@v[index+3:index+6]
    local_model = replace(model, cable=replace(model.cable,
                           gravity=tuple(map(float, r.T @ model.cable.gravity))))
    local_state = chain.State(tuple(map(float, q)), tuple(map(float, v)),
                              state.time, state.work, state.constraint_work)
    chain.validate(local_model, local_state)
    return local_model, local_state, r, origin


def velocity_transform(model,rotation):
    transform=np.eye(chain.coordinate_count(model))
    for k in (0,3,6,9,*range(16+model.arc_degree,chain.coordinate_count(model),3)):
        transform[k:k+3,k:k+3]=rotation.T
    return transform


def evaluate(model, state, force=None, check_contact=True):
    """Force contains world forces/torque and conjugate material/rotor forces."""
    lm, ls, r, origin = local_view(model, state)
    force = np.zeros(len(state.v)) if force is None else np.asarray(force, dtype=float)
    if force.shape != (len(state.v),) or not np.all(np.isfinite(force)):
        raise EnergyError('invalid world generalized force')
    transform = velocity_transform(model,r)
    row = chain.evaluate(lm, ls, transform @ force, check_contact=check_contact)
    result = dict(row)
    result['acceleration'] = transform.T @ row['acceleration']
    result['mass'] = transform.T @ row['mass'] @ transform
    result['unconstrained_rhs'] = transform.T @ row['unconstrained_rhs']
    result['constraint'] = row['constraint'] @ transform
    total_mass = model.cable.carrier_mass + model.cable.right_mass + row['material_mass']
    result['energy'] -= total_mass * np.dot(model.cable.gravity, origin)
    p, h = row['momenta']; p = r @ p
    result['momenta'] = (p, r @ h + np.cross(origin, p))
    result['qdot'] = np.concatenate((state.v[:9],
        body.quat_derivative_world(state.q[9:13], state.v[9:12]), state.v[12:]))
    return result


def step(model, state, dt, force=None):
    """Common-stage quaternion RK4; normalize roundoff after a resolved step."""
    finite(dt, 'world material timestep', positive=True)
    lm, ls, _, _ = local_view(model, state)
    h = chain.minimum_interval(model,ls.q)
    if dt*np.sqrt(model.cable.ea/model.cable.density) > .05*h:
        raise EnergyError('unresolved world material wave timestep')
    nq = len(state.q); nv = len(state.v)
    y = np.array((*state.q, *state.v, state.work, state.constraint_work))
    def unpack(z, fraction):
        q = z[:nq].copy()
        q[9:13] = body.quat_normalize(tuple(q[9:13]))
        return State(tuple(map(float,q)), tuple(map(float,z[nq:nq+nv])),
                     state.time+fraction*dt, float(z[-2]), float(z[-1]))
    def rhs(z, fraction):
        s = unpack(z, fraction)
        row = evaluate(model, s, force)
        return np.concatenate((row['qdot'], row['acceleration'],
                               (row['power'],row['constraint_power'])))
    k1=rhs(y,0); k2=rhs(y+dt*k1/2,.5); k3=rhs(y+dt*k2/2,.5); k4=rhs(y+dt*k3,1)
    result=unpack(y+dt*(k1+2*k2+2*k3+k4)/6,1)
    evaluate(model,result,force)
    return result
