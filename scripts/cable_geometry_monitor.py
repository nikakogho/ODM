"""Cable closure on an explicit physical state, independent of force evaluation."""
import numpy as np
from scripts import carrier_cable_join as cable


def error(mechanical,state):
    y=np.asarray(state,dtype=float);n=mechanical.cells
    if y.ndim!=1 or len(y)<24+6*n or not np.all(np.isfinite(y)) or y[6]<=0:
        raise ValueError('Finite full mechanical prefix and positive paid length')
    r=cable.carrier.frames(mechanical.carrier,y[:9])[0]
    point=y[:3]+r@np.asarray(mechanical.carrier.outlet)
    return y[18:21]-point-y[6]*np.mean(y[24:24+3*n].reshape(n,3),axis=0)
