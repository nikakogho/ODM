"""Matched EA/L massless free-span comparator, not the constant-k R14 model."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from work.r09_closed_reel_independent import Model
from simulation.src.odm_sim.r14_transfer_1d import geometry


def evaluate(m,y):
    length,u,x,v,flux,work=y;r,j,rp=geometry(m.winding(),float(length));mass=j/r**2
    strain=max(0.,x/length-1);tension=m.ea*strain
    launch=350./.45*max(0.,.45-(x-.1))
    # -dU/dL for U=EA*(x-L)^2/(2L), not just tension when L evolves.
    force=tension+.5*m.ea*strain**2
    d=np.array((u,force/mass+rp/r*u*u,v,(launch-tension)/m.hook_mass,.5*m.density*u**3,launch*v))
    energy=.5*mass*u*u+.5*m.hook_mass*v*v+.5*m.ea*length*strain**2
    return d,energy+flux-work,tension


def run(dt):
    m=Model(ea=6000.);y=np.array((.1,0.,.1,0.,0.,0.));error=peak=0.
    for _ in range(round(.6/dt)):
        f=lambda z:evaluate(m,z)[0]
        a=f(y);b=f(y+dt*a/2);c=f(y+dt*b/2);d=f(y+dt*c)
        y=y+dt*(a+2*b+2*c+d)/6
        _,e,t=evaluate(m,y);error=max(error,abs(e));peak=max(peak,t)
    return dict(dt=dt,final=y.tolist(),maximum_energy_error_j=error,peak_tension_n=peak)


if __name__=='__main__':
    out=Path('work/r09-massless-comparison-v1.json')
    if out.exists():raise ValueError('Refusing overwrite')
    rows=[run(dt) for dt in (2e-5,1e-5)]
    out.write_text(json.dumps(dict(rows=rows,scope='Matched EA/L constitutive comparator; free-span mass omitted'),indent=2))
    print(json.dumps(rows,indent=2))
