"""Frozen-payout coefficients and the native Stage 08A joint in matrix coordinates."""
from hashlib import sha256
import json
from math import atan2, cos, isfinite, sin, sqrt
from pathlib import Path

import numpy as np
from numba import njit
from simulation.src.odm_sim.stage12a2_energy_ports import cable_energy_port


ROOT = Path(__file__).resolve().parents[1]
BODY = 'simulation/scenarios/stage_08a_multibody_3d.json'
WALL = 'simulation/scenarios/integration_i2_supported_transition_3d.json'
ENTRY = 'project/entry-inputs.json'
BASE = 'project/nine-region-motion.json'
PLAN = 'project/contact-entry.json'


def read(name):
    return json.loads((ROOT/name).read_bytes())


def sources():
    old = read(BASE)['sources']
    paths = (BODY,WALL,ENTRY,BASE,PLAN,'scripts/nine_hold_decay_laws.py',
             'scripts/foot_response.py','scripts/timed_floor.py','scripts/contact_rows.py',
             'scripts/wide_contact_cases.py','scripts/contact_entry.py',
             'simulation/src/odm_sim/stage08a_multibody_3d.py',
             'simulation/src/odm_sim/stage12a2_energy_ports.py',
             'simulation/src/odm_sim/e02_engineering_inputs.py')
    pins = {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}
    if any(k in old and old[k]!=digest for k,digest in pins.items()):
        raise ValueError('Changed #630 input')
    return pins


def _joint_inputs():
    obj = read(BODY)['ball_joint']
    keys = ('relative_rotation_stiffness_local','relative_rotation_damping_local',
            'relative_soft_limit_local','limit_stiffness_local','limit_damping_local')
    values = tuple(tuple(map(float,obj[k]['value'])) for k in keys)
    if values != ((300.,300.,450.),(60.,60.,90.),(.3490658504,)*3,(2500.,)*3,(120.,)*3):
        raise ValueError('Different native joint')
    return values


K,C,LIMIT,EXTRA_K,EXTRA_C = _joint_inputs()


def constants(kg,paid):
    """Return per-line, per-tip, and per-segment damping in N s/m."""
    if kg not in (60,120) or not 0.<paid<=5.:
        raise ValueError('Outside the #630 inventory or endpoint cases')
    cable = read(ENTRY)['endpoints'][str(int(kg))]['cable']
    port = cable_energy_port(paid,paid,0.,0.,cable['ea_n'],
                             cable['termination_stiffness_n_per_m'],cable['damping_n_s_per_m'],
                             cable['termination_damping_n_s_per_m'])
    # foot_response scales only stiffness. contact_rows halves each row,
    # then wide_contact_cases halves each force again at mirrored tips.
    wall = read(WALL)['wall_contact']
    ratio = read(PLAN)['plan']['ratio']
    drag = read(BODY)['environment_and_solver']['linear_air_drag_each_body']['value']
    if (wall['normal_stiffness']['value']*ratio/4,wall['normal_capacity']['value']/4,
        wall['normal_damping']['value']/4,drag)!=(3750.,1500.,500.,0.):
        raise ValueError('Different wall or drag law')
    return dict(lineC=port['damping_n_s_per_m'],wallC=wall['normal_damping']['value']/4,
                drag=drag)


@njit(inline='always')
def _dot(R,S,i,j):
    return R[0,i]*S[0,j]+R[1,i]*S[1,j]+R[2,i]*S[2,j]


@njit
def joint(RL,RU,wL,wU):
    """World torque on upper, elastic J, dissipated W and minimum angular margin.

    The relative rotation vector and velocity are in the lower body's axes.
    A negative margin reports entry into the native soft-limit branch.
    """
    # Principal SO(3) logarithm of RL.T @ RU. Near pi the skew part loses
    # the rotation axis. That region is far outside all three soft limits.
    x = .5*(_dot(RL,RU,2,1)-_dot(RL,RU,1,2))
    y = .5*(_dot(RL,RU,0,2)-_dot(RL,RU,2,0))
    z = .5*(_dot(RL,RU,1,0)-_dot(RL,RU,0,1))
    c = .5*(_dot(RL,RU,0,0)+_dot(RL,RU,1,1)+_dot(RL,RU,2,2)-1.)
    s = sqrt(x*x+y*y+z*z)
    if not isfinite(c+s) or c<-.999999999:
        raise ValueError('Invalid or near-antipodal joint orientation')
    angle = atan2(s,c)
    scale = angle/s if s>=2e-12 else 0.
    v = np.array((x*scale,y*scale,z*scale))
    rate = wU-wL
    gradient = np.empty(3)
    drag = np.empty(3)
    energy = 0.
    loss = 0.
    margin = LIMIT[0]
    for i in range(3):
        speed = RL[0,i]*rate[0]+RL[1,i]*rate[1]+RL[2,i]*rate[2]
        if not isfinite(speed):
            raise ValueError('Nonfinite relative rate')
        left = LIMIT[i]-abs(v[i])
        margin = min(margin,left)
        gradient[i] = K[i]*v[i]
        energy += .5*K[i]*v[i]*v[i]
        damping = C[i]
        if left<0.:
            gradient[i] += (-left if v[i]>0. else left)*EXTRA_K[i]
            energy += .5*EXTRA_K[i]*left*left
            damping += EXTRA_C[i]
        drag[i] = damping*speed
        loss += drag[i]*speed
    # Apply the inverse transposed left Jacobian to the elastic gradient
    # alone, as in stage08a_multibody_3d._joint_rotation.
    if angle<1e-7:
        coeff = 1./12.+angle*angle/720.
    else:
        coeff = 1./(angle*angle)-(1.+cos(angle))/(2.*angle*sin(angle))
    first = np.cross(v,gradient)
    second = np.cross(v,first)
    local = -(gradient+.5*first+coeff*second+drag)
    torque = np.empty(3)
    for i in range(3):
        torque[i] = RL[i,0]*local[0]+RL[i,1]*local[1]+RL[i,2]*local[2]
    return torque,energy,loss,margin
