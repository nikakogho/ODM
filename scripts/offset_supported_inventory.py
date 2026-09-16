"""Fresh supported layouts with an offset outlet, not a fitted harness model."""
from dataclasses import replace
import numpy as np
from scripts import ideal_supported_inventory as base


def initial(cells=8,offset=(.1,.15,.03)):
    if not isinstance(offset,tuple) or len(offset)!=3 or any(type(v) not in (int,float) or not np.isfinite(v) or abs(v)>.5 for v in offset):
        raise ValueError('Three finite explicit body-local outlet coordinates within 0.5 m')
    m,y,duty,info=base.initial(cells)
    # This constructs a NEW geometry. The free span is translated to retain
    # its initial material strain, and the ideal anchor is declared at its
    # resulting endpoint. It does not teleport an anchor in a running state.
    rotated=base.current.cable.carrier.frames(m.mechanical.carrier,y[:9])[0]@np.array(offset)
    y=y.copy();y[18:21]+=rotated
    body=replace(m.mechanical.carrier,outlet=tuple(map(float,offset)))
    m=replace(m,mechanical=replace(m.mechanical,carrier=body,fixed_hook=tuple(y[18:21])))
    derivative,row=base.current.evaluate(m,y,duty,(150.,0.))
    return m,y,duty,dict(info,outlet_body_m=offset,initial_acceleration=derivative[9:18].tolist(),
        closure=row['closure'].tolist(),scope='Fresh off-center outlet geometry; initial gravitational torque is not balanced by an invented harness restraint. Not an articulated body or physical harness fit.')
