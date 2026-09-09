"""Exercise built native engine without depending on development Python bindings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.probe_r13_compiled_contact_engine import xml,exact
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--mode',choices=('endpoint','low'),default='endpoint'); a=p.parse_args(); out=a.output.resolve()
    if out.exists(): raise SystemExit('Refusing to overwrite native probe')
    out.mkdir(parents=True); before=manifest(); rows=[]; duration=.001
    binary=ROOT/'.experimental/native-probe-build/Release/odm_engine_probe.exe'
    library=ROOT/'.experimental/mujoco-install/bin/mujoco.dll'
    env=dict(os.environ); env['PATH']=str(library.parent)+os.pathsep+env['PATH']
    provenance={'upstream_commit':subprocess.check_output(['git','-C',str(ROOT/'.experimental/mujoco'),'rev-parse','HEAD'],text=True).strip(),
                'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'library_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),
                'native_source_sha256':hashlib.sha256((ROOT/'simulation/native/engine_probe/main.cpp').read_bytes()).hexdigest(),
                'source_manifest':before,'mode':a.mode,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'inputs.json').write_text(dumps(provenance))
    for cells in (16,32,64):
        for fraction in (.1,1.,10.):
            steps=2*int(np.ceil(duration/(fraction/cells/np.sqrt(2.5e6/.015))/2)); dt=duration/steps
            name=f'cells-{cells}-fraction-{fraction}'; model=out/(name+'.xml'); initial=out/(name+'-initial.txt'); result=out/(name+'-result.json')
            model.write_text(xml(cells,dt).replace('integrator="RK4"','integrator="discrete"'))
            q=np.zeros(cells*3); equilibrium=100./2.5e6*np.arange(1,cells+1)/cells; q[::3]=equilibrium
            if a.mode=='endpoint':
                q[-3]+=1e-8; eq,ev=exact(cells,duration,1e-8); oscillation_energy=.5*2.5e6*cells*1e-16
            else:
                mass=np.full(cells,.015/cells); mass[-1]=.1+.015/cells/2
                k=np.diag(np.full(cells,2*2.5e6*cells)); k[-1,-1]=2.5e6*cells
                for i in range(cells-1): k[i,i+1]=k[i+1,i]=-2.5e6*cells
                inv=1/np.sqrt(mass); values,vectors=np.linalg.eigh(inv[:,None]*k*inv[None,:])
                mode=inv*vectors[:,0]; mode*=1e-5/max(abs(mode)); q[::3]+=mode
                omega=np.sqrt(values[0]); eq=mode*np.cos(omega*duration); ev=-mode*omega*np.sin(omega*duration)
                oscillation_energy=.5*mode@k@mode
            v=np.zeros_like(q); f=np.zeros_like(q); f[-3]=100.
            initial.write_text(' '.join(format(float(x),'.17g') for x in np.r_[q,v,f]))
            row={'cells':cells,'fraction':fraction,'dt':dt}
            try:
                process=subprocess.run([str(binary),str(model),str(initial),str(steps),str(result)],env=env,capture_output=True,text=True,timeout=60)
                (out/(name+'.log')).write_text(process.stdout+process.stderr)
                if process.returncode: raise RuntimeError(f'native exit {process.returncode}: {process.stderr}')
                r=json.loads(result.read_text())
                row.update(r); row['position_error']=float(max(abs(np.array(r['qpos'])[::3]-equilibrium-eq)))
                row['velocity_error']=float(max(abs(np.array(r['qvel'])[::3]-ev)))
                row['mechanical_energy_error']=r['final_energy']-r['initial_energy']-100.*(r['qpos'][-3]-q[-3])
                row['relative_numerical_loss']=-row['mechanical_energy_error']/oscillation_energy; row['failure']=None
            except Exception as exc: row['failure']=str(exc)
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('qpos','qvel')}),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'sources_unchanged':before==manifest(),
                                          'scope':'Experimental implicit axial accuracy characterization; no adoption or full R13 seal.'}))
