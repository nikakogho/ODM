"""Representation-normalized comparison of complete hybrid continuation state."""
import numpy as np
from scripts import artifact_json


def compare(x,y,gate=1e-8):
    x=artifact_json.normalize(x);y=artifact_json.normalize(y)
    if set(x)!=set(y) or set(x['drive'])!=set(y['drive']):raise ValueError('Matching complete state schemas required')
    differences={}
    for key in ('q','v','circuit'):
        a=np.asarray(x['drive'][key]);b=np.asarray(y['drive'][key])
        if a.shape!=b.shape or a.ndim!=1 or not len(a) or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):raise ValueError('Finite equal vector state shapes required')
        differences[key]=float(np.max(abs(a-b)))
    differences.update({k:abs(x['drive'][k]-y['drive'][k]) for k in ('time','brake_heat','clutch_heat','environment_heat')})
    differences['projection_work']=abs(x['projection_work']-y['projection_work'])
    discrete=all(x[k]==y[k] for k in ('modes','events')) and all(x['drive'][k]==y['drive'][k] for k in ('mode','isolated','bms_open'))
    return dict(passed=discrete and max(differences.values())<=gate,differences=differences,discrete_state_equal=discrete,gate=gate)
