"""Same-state release of a verified held-port capacity root.

No explicit time hop, velocity impulse or increased capacity. The existing
Coulomb complementarity solver selects the outgoing slip direction. This is
only for a caller which has just located a capacity root, not an arbitrary
command to suppress a valid holding mode.
"""
import numpy as np
from scripts import n04_model as a


def select(m, env, state, event, caps, fixed=()):
    if event not in ('clutch_capacity', 'brake_capacity'):
        raise ValueError('Located capacity root required')
    index = 0 if event.startswith('clutch') else 1
    if state.modes is None or state.modes[index] != 0 or caps[index] <= 0:
        raise ValueError('Positive-capacity incoming held port required')
    mass, mobility, incidence, acceleration, target = a.h.system(m, state.drive, env, fixed)
    relative = incidence.T @ np.asarray(state.drive.v)
    zeros = tuple(i for i, k in enumerate(state.modes) if k == 0)
    if any(abs(relative[i]) > 1e-9 for i in zeros):
        raise ValueError('Capacity release requires held-port zero velocity')
    row = a.h.modes.fixed_mode(mobility, incidence.T @ acceleration-target,
        np.eye(2), np.ones(2), np.zeros((2, 2)), np.asarray(caps),
        np.asarray(caps), np.zeros(2), state.modes)
    # Allow the independently computed reaction's numerical roundoff only.
    # A failed certificate is not permission to force a slipping mode.
    if row is None or abs(abs(row['forces'][index])-caps[index]) > 1e-7+1e-9*caps[index]:
        raise ValueError('Incoming state is not a verified capacity root')
    chosen = a.h.select(m, state.drive, caps, known_zero=zeros,
        exclude=(state.modes,), environment=env, fixed=fixed)
    if chosen[index] not in (-1, 1):
        raise ValueError('Capacity root did not select released-port slip')
    return chosen
