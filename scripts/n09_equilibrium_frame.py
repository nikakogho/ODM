"""Exact world translation for better-conditioned local guide coordinates.

Changes no physical relative geometry. Rotations, material inventory, rotor
phases, velocities, local pickup points and force laws are unchanged.
"""
from dataclasses import replace
import numpy as np
from scripts import n09_rolling_guide as rolling
from experiments import variational_environment as environment


def translate(m,env,q,shift):
    q=np.asarray(q);shift=np.asarray(shift)
    if q.shape!=(m.size,) or shift.shape!=(3,) or not np.all(np.isfinite(q)) or not np.all(np.isfinite(shift)):
        raise ValueError('Finite full coordinates and three-component translation required')
    if m.lower_mass:raise ValueError('Articulated lower body translation is not supported by this helper')
    base=env.base if type(env) is rolling.Environment else env
    if type(base) is not environment.Environment:raise ValueError('Known spring/contact environment required')
    result=q.copy()
    starts=[0,*range(7,7+3*m.cells,3)]
    if m.person_mass:starts.append(m.size-8)
    for start in starts:result[start:start+3]+=shift
    def point(p):return replace(p,position=tuple(np.asarray(p.position)+shift)) if p.body=='world' else p
    springs=tuple(replace(s,a=point(s.a),b=point(s.b)) for s in base.springs)
    moved=replace(base,springs=springs)
    return result,replace(env,base=moved) if type(env) is rolling.Environment else moved
