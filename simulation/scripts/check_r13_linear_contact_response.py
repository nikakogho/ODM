"""Frozen tangent-system cross-check isolates nonlinear solver from mesh model."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from scipy.linalg import solve_banded
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.src.odm_sim.r13_reporting import dumps


def product(band,value):
    result=np.zeros_like(value)
    for offset in range(-5,6):
        columns=np.arange(max(0,-offset),min(len(value),len(value)-offset))
        result[columns+offset]+=band[5+offset,columns]*value[columns]
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite linear checks')
    a.output.mkdir(parents=True); rows=[]
    source=ROOT/'simulation/results/r13-capstan-common-endpoints/summary.json'
    fixtures=json.loads(source.read_text())['rows']
    nonlinear=json.loads((ROOT/'simulation/results/r13-smooth-small-midpoint/summary.json').read_text())['rows']
    for fixture in fixtures:
        x=np.array(fixture['positions']); rest=np.array(fixture['reference_lengths']); mass=np.zeros(len(x))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        K=-jac.conservative(x,rest,2.5e6,1e9,.0325)[:,3:-3]
        D=-jac.friction(x,np.zeros_like(x),rest,1e9,.0325,.2,1e-6,1.)[:,3:-3]
        radial=x.copy(); radial[:,2]=0.; radial/=np.linalg.norm(radial,axis=1)[:,None]
        weights=mass.copy(); weights[[0,-1]]=0.; weights/=sum(weights)
        forcing=(weights[:,None]*radial)[1:-1].ravel(); m=np.repeat(mass[1:-1],3)
        for dt in (.001,.0005,.00025):
            duration=.01; count=round(duration/dt); u=np.zeros_like(m); v=np.zeros_like(m); peak=0.; peak_node=None
            matrix=.5*K+D/dt; matrix=matrix.copy(); matrix[5]+=2*m/dt**2
            for index in range(count):
                force=np.sin(np.pi*(index+.5)*dt/duration)**2*forcing
                delta=solve_banded((5,5),matrix,force-product(K,u)+2*m*v/dt)
                u+=delta; v=2*delta/dt-v
                lengths=np.linalg.norm(u.reshape(-1,3),axis=1)
                if max(lengths)>peak: peak=float(max(lengths)); peak_node=int(np.argmax(lengths))+1
            reference=next(r for r in nonlinear if r['mesh']==fixture['mesh'] and r['dt']==dt)
            expected=np.array(reference['final_positions'])[1:-1]-x[1:-1]
            scale=float(max(np.linalg.norm(expected,axis=1)))
            row={'mesh':fixture['mesh'],'dt':dt,'linear_peak_displacement_m':peak,'linear_peak_node':peak_node,
                 'nonlinear_peak_displacement_m':max(r['maximum_displacement_m'] for r in reference['trace']),
                 'final_absolute_difference_m':float(np.max(np.abs(expected.ravel()-u))),
                 'relative_final_difference':float(np.max(np.abs(expected.ravel()-u)))/max(scale,1e-30)}
            rows.append(row)
    report={'rows':rows,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'jacobian_sha256':hashlib.sha256(Path(jac.__file__).read_bytes()).hexdigest(),'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'scope':'Independent linear time stepping using checked tangent matrices; not a continuum contact validation.'}
    (a.output/'summary.json').write_text(dumps(report)); print(dumps(report))
