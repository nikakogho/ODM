"""Explicit fresh receiver/person state construction without fitting geometry.

This validates supplied kinematics and domains, not equilibrium or a command
policy. It never invokes the hard-coded supported fixture or edits the model.
"""
import json
import numpy as np
from scripts import compliant_receiver_person as receiver
from scripts import carrier_material_port as carrier, articulated_body as body
from scripts import mass_properties as numeric
from scripts.component_layout_inputs import exact, unique, provenance


FIELDS = ('equipment_q', 'equipment_v', 'terminal_position_m', 'terminal_velocity_m_s',
          'cable_gradients', 'cable_material_velocity_m_s', 'current_A', 'bus_V', 'ocv_V',
          'drive_heat_J', 'person_q', 'person_v', 'body_heat_J', 'receiver_heat_J')


def parse(raw, model):
    if not isinstance(raw,bytes) or len(raw)>1048576:
        raise ValueError('UTF-8 fresh initial-state JSON within 1 MiB required')
    try:
        doc=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
                       parse_constant=lambda _:(_ for _ in ()).throw(ValueError('Finite JSON required')))
    except (UnicodeError,RecursionError) as error:
        raise ValueError('Bounded UTF-8 JSON required') from error
    exact(doc,('schema','name','units','values','provenance','command'))
    if doc['schema']!='fresh-receiver-state-v1' or doc['units']!='SI-radians' or not isinstance(doc['name'],str) or not doc['name'].strip():
        raise ValueError('Named SI fresh-state document required')
    exact(doc['provenance'],(*FIELDS,'command'))
    for entry in doc['provenance'].values(): provenance(entry)
    command=doc['command'];exact(command,('duty','capacities_Nm','connected','isolated','dump'))
    if not -1<=scalar(command['duty'])<=1 or min(numeric.array(command['capacities_Nm'],(2,)))<0 or any(type(command[key]) is not bool for key in ('connected','isolated','dump')):
        raise ValueError('Explicit finite initial command and topology required')
    state,report=build(model,doc['values'])
    return state,report,doc


def scalar(value):
    return float(numeric.array([value], (1,))[0])


def build(model, values):
    if not isinstance(model, receiver.Model):
        raise ValueError('Explicit finite receiver/person model required')
    exact(values, FIELDS)
    base = model.base; n = base.drive.mechanical.cells; p = base.person.size
    q = numeric.array(values['equipment_q'], (9,)); v = numeric.array(values['equipment_v'], (9,))
    terminal = numeric.array(values['terminal_position_m'], (3,))
    terminal_v = numeric.array(values['terminal_velocity_m_s'], (3,))
    gradients = numeric.array(values['cable_gradients'], (n, 3))
    velocities = numeric.array(values['cable_material_velocity_m_s'], (n, 3))
    person_q = numeric.array(values['person_q'], (p,)); person_v = numeric.array(values['person_v'], (p,))
    drive_heat = numeric.array(values['drive_heat_J'], (9,))
    current, bus, ocv, body_heat, receiver_heat = [scalar(values[key]) for key in ('current_A','bus_V','ocv_V','body_heat_J','receiver_heat_J')]
    carrier.validate(base.drive.mechanical.carrier, q, v)
    body.validate(base.person, person_q, person_v)
    c = base.drive.gear.circuit
    if not 0 < bus < c.maximum_bus_voltage or not c.empty_voltage <= ocv <= c.full_voltage:
        raise ValueError('Initial electrical state outside model voltage domain')
    if min(*drive_heat, body_heat, receiver_heat) < 0:
        raise ValueError('Explicit nonnegative physical heat ledgers required')
    if np.any(np.linalg.norm(gradients, axis=1) <= 1e-12):
        raise ValueError('Nondegenerate cable-cell gradients required')
    rotation = carrier.frames(base.drive.mechanical.carrier, q)[0]
    outlet = q[:3] + rotation@np.array(base.drive.mechanical.carrier.outlet)
    closure = terminal-outlet-q[6]/n*gradients.sum(axis=0)
    if np.max(abs(closure)) > 1e-9:
        raise ValueError('Supplied cable does not close on the actual outlet and terminal')
    result = np.r_[q,v,terminal,terminal_v,gradients.ravel(),velocities.ravel(),current,bus,ocv,
                   drive_heat,person_q,person_v,body_heat,receiver_heat]
    if result.shape != (model.size,): raise ValueError('Complete model-owned state size required')
    return result, dict(cable_closure_m=float(np.max(abs(closure))), equilibrium_solved=False,
                       model_changed=False, scope='Explicit fresh kinematics and electrical/heat domains only. No preload fit, equilibrium, controller initialization or time continuation.')


def describe(model, state):
    """Lossless named representation, also usable for inspecting old states.

    This is not a persistent continuation export: no clock, events, numerical
    ledgers or controller history are included. Those must not be reset.
    """
    y = numeric.array(state, (model.size,)); n = model.base.drive.mechanical.cells
    d = model.base.drive_size; p = model.base.person.size; cable_end = 24+6*n
    result = dict(equipment_q=y[:9].tolist(),equipment_v=y[9:18].tolist(),
                  terminal_position_m=y[18:21].tolist(),terminal_velocity_m_s=y[21:24].tolist(),
                  cable_gradients=y[24:24+3*n].reshape(n,3).tolist(),
                  cable_material_velocity_m_s=y[24+3*n:cable_end].reshape(n,3).tolist(),
                  current_A=float(y[cable_end]),bus_V=float(y[cable_end+1]),ocv_V=float(y[cable_end+2]),
                  drive_heat_J=y[cable_end+3:d].tolist(),person_q=y[d:d+p].tolist(),
                  person_v=y[d+p:d+2*p].tolist(),body_heat_J=float(y[-2]),receiver_heat_J=float(y[-1]))
    restored,_ = build(model,result)
    if not np.array_equal(restored,y): raise ValueError('Exact physical-state representation required')
    return result
