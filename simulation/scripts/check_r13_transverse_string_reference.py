"""Independent small-deflection forced-string modal reference."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import probe_r13_implicit_penalty as solver
from simulation.src.odm_sim.r13_reporting import dumps


def analytical(s,t,length,tension,density,q,duration):
    n=np.arange(1,402,2,dtype=float); omega=n*np.pi/length*np.sqrt(tension/density); Omega=2*np.pi/duration
    acceleration=4*q/(n*np.pi*density)
    amplitude=.5*acceleration*((1-np.cos(omega*t))/omega**2-(np.cos(Omega*t)-np.cos(omega*t))/(omega**2-Omega**2))
    return np.sin(np.outer(s,n*np.pi/length))@amplitude


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--force-tolerance',type=float,default=1e-5)
    p.add_argument('--load-per-length',type=float,default=.1); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite transverse reference')
    a.output.mkdir(parents=True); rows=[]
    for cells in (8,16,32):
        for dt in (.0005,.00025,.000125):
            length=.1; tension=13.2; ea=2.5e6; density=.015/(1+tension/ea); q=a.load_per_length; duration=.01
            s=np.linspace(0,length,cells+1); x=np.column_stack((np.full_like(s,.1),np.zeros_like(s),s)); initial=x.copy(); v=np.zeros_like(x)
            rest=np.full(cells,length/cells/(1+tension/ea)); mass=np.zeros(cells+1); mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest
            base=np.zeros_like(x); base[1:-1,0]=q*length/cells
            maximum_error=0.; reference_peak=0.; observed_peak=0.; heat=0.; numerical=0.; residual=0.
            for index in range(round(duration/dt)):
                force=base*np.sin(np.pi*(index+.5)*dt/duration)**2
                x,v,h,l,quad,r,*_=solver.step(x,v,rest,mass,ea,1e9,.0325,0.,1e-6,force,dt,pinned=(0,cells),theta=.5,force_tolerance=a.force_tolerance)
                expected=analytical(s,(index+1)*dt,length,tension,density,q,duration)
                maximum_error=max(maximum_error,float(max(abs(x[:,0]-initial[:,0]-expected))))
                reference_peak=max(reference_peak,float(max(abs(expected)))); observed_peak=max(observed_peak,float(max(abs(x[:,0]-initial[:,0]))))
                heat+=h; numerical+=l; residual=max(residual,r)
            row={'cells':cells,'dt':dt,'load_per_length_N_m':q,'force_tolerance_N':a.force_tolerance,'maximum_absolute_error_m':maximum_error,'relative_trace_error':maximum_error/reference_peak,
                 'reference_peak_m':reference_peak,'observed_peak_m':observed_peak,'friction_heat_J':heat,'numerical_loss_J':numerical,'maximum_force_residual_N':residual}
            rows.append(row); print(dumps(row),flush=True)
    finest=rows[-1]
    gates={'fine_trace_within_two_percent':finest['relative_trace_error']<.02,
           'no_artificial_heat_or_kinetic_loss':all(r['friction_heat_J']==0 and r['numerical_loss_J']==0 for r in rows),
           'temporal_error_decreases':all(next(r for r in rows if r['cells']==n and r['dt']==.000125)['relative_trace_error']<next(r for r in rows if r['cells']==n and r['dt']==.0005)['relative_trace_error'] for n in (8,16,32))}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'solver_sha256':hashlib.sha256(Path(solver.__file__).read_bytes()).hexdigest(),
        'scope':'Small-deflection tensioned free-span limit, no contact, 201 odd continuum modes. Nonlinear axial stretching retained in simulator but not analytical reference.'}))
