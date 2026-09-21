"""Structural audit of receiver unloading; never infer isolation from low current."""
import math
import numpy as np
from scripts import person_event_continuation as history


def finite(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError('Finite scalar required')
    return value


def inspect(case, parent, cells):
    if type(cells) is not int or cells < 2:
        raise ValueError('Explicit mesh required')
    n = 36 + 6*cells
    size = n + 20  # This audit is explicitly for the current two-segment model.
    initial = np.asarray(case['initial'], dtype=float)
    if initial.shape != (size,) or not np.all(np.isfinite(initial)) or not np.array_equal(initial, parent['samples'][-1]['physical']):
        raise ValueError('Exact finite brake endpoint required')
    t0 = finite(parent['samples'][-1]['time'])
    if len(case['steps']) != 30:
        raise ValueError('Complete 150 ms unload trace required')
    old_events = parent['events']
    if case['events'][:len(old_events)] != old_events or len(case['events']) != len(old_events)+1:
        raise ValueError('Prior events plus one command boundary required')
    event = case['events'][-1]
    if event['kind'] != 'command' or abs(finite(event['time'])-t0) > 1e-12:
        raise ValueError('Original-clock unload command required')
    projection = finite(case['projection_work'])
    if abs(sum(finite(e['projection_work']) for e in case['events'])-projection)>1e-14:
        raise ValueError('Event work mismatch')
    heat = np.r_[np.arange(n-9,n),size-2,size-1]
    previous = initial
    for index, row in enumerate(case['steps']):
        if abs(finite(row['time'])-(t0+.005*(index+1)))>1e-12:
            raise ValueError('Complete original-clock sampling required')
        y = np.asarray(row['physical'], dtype=float)
        if y.shape != (size,) or not np.all(np.isfinite(y)):
            raise ValueError('Finite complete state required')
        if np.any(y[heat] < previous[heat]-1e-12):
            raise ValueError('Heat reset')
        if row['modes'] != [0,0] or y[15] != 0 or y[17] != 0:
            raise ValueError('Both locks must persist')
        actual = dict(current_A=float(y[n-12]),motor_rate_rad_s=float(y[16]),
                      person_speed=float(np.linalg.norm(y[n+9:n+12])),
                      equipment_speed=float(np.linalg.norm(y[9:12])))
        if any(finite(row[k]) != v for k,v in actual.items()):
            raise ValueError('Metadata does not match physical state')
        if finite(row['projection_work']) != projection:
            raise ValueError('Unexplained projection work')
        for key in ('numerical_defect','energy_error','mesh_torque_Nm','clutch_reaction_Nm','brake_reaction_Nm'):
            finite(row[key])
        previous = y
    if finite(case['numerical_defect']) != case['steps'][-1]['numerical_defect']:
        raise ValueError('Final defect mismatch')
    events=tuple({**e,**{k:tuple(e[k]) for k in ('ports','before','after','capacities')}} for e in case['events'])
    history.validate_state(history.State(tuple(y),time=case['steps'][-1]['time'],modes=(0,0),numerical_defect=case['numerical_defect'],projection_work=projection,events=events))
    return dict(person_speed_m_s=actual['person_speed'],equipment_speed_m_s=actual['equipment_speed'],
                body_quiet=max(actual['person_speed'],actual['equipment_speed'])<.001,
                isolated=False,scope='Both ports locked and electronics still powered. No guard dwell or isolated hold inferred.')
