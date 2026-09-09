"""Retain the highest-residual frozen friction solve in one short trajectory."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_penalty_contact as model
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite friction witness')
    out.mkdir(parents=True); before=manifest()
    source=ROOT/'simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-32-initial.json'; fixture=json.loads(source.read_text())
    c=fixture['cable']; rest=np.array(c['reference_lengths']); mass=np.array(c['payload_masses']); mass[:-1]+=.5*c['density']*rest; mass[1:]+=.5*c['density']*rest
    x=np.array(c['points']); v=np.zeros_like(x); external=np.array(fixture['external_force']); dt=1e-4/2020
    worst=-1.; witness=None
    for index in range(2020):
        f,_,_,n,t,N=model.evaluate(x,rest,c['ea'],1e9,.0325)
        input_velocity=v.copy(); v,_,_,residual,_=model.friction(v,mass,n,t,N,.2,dt/2)
        if residual>worst:
            worst=residual; witness={'step':index,'phase':'before_conservative','velocity':input_velocity,'mass':mass,'normals':n.copy(),'weights':t.copy(),'normal_force':N.copy(),'dt':dt/2,'residual':residual}
        middle=v+dt/2*(f+external)/mass[:,None]; x=x+dt*middle
        f,_,_,n,t,N=model.evaluate(x,rest,c['ea'],1e9,.0325); input_velocity=middle+dt/2*(f+external)/mass[:,None]
        v,_,_,residual,_=model.friction(input_velocity,mass,n,t,N,.2,dt/2)
        if residual>worst:
            worst=residual; witness={'step':index,'phase':'after_conservative','velocity':input_velocity.copy(),'mass':mass,'normals':n.copy(),'weights':t.copy(),'normal_force':N.copy(),'dt':dt/2,'residual':residual}
    (out/'witness.json').write_text(dumps(witness))
    (out/'inputs.json').write_text(dumps({'source_manifest':before,'sources_unchanged':before==manifest(),
        'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}))
    print(dumps({k:witness[k] for k in ('step','phase','dt','residual')}))
