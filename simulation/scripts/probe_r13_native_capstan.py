"""Fixed-geometry development integrator cost/refinement probe, not a seal."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--solver',choices=('Newton','CG'),default='Newton'); a=p.parse_args(); out=a.output.resolve()
    if out.exists(): raise SystemExit('Refusing to overwrite native capstan probe')
    out.mkdir(parents=True); before=manifest(); rows=[]
    binary=ROOT/'.experimental/native-probe-build/Release/odm_engine_probe.exe'; library=ROOT/'.experimental/mujoco-install/bin/mujoco.dll'
    env=dict(os.environ); env['PATH']=str(library.parent)+os.pathsep+env['PATH']
    source_dir=ROOT/'simulation/results/r13-fixed-material-capstan-chunked'
    inputs={'source_manifest':before,'library_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),
            'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'solver':a.solver,'scope':'No-slip refinement disabled to avoid its approximate tendon metric. No physical damping added.'}
    (out/'inputs.json').write_text(dumps(inputs))
    for mesh in (32,64):
        original=(source_dir/f'turns-6.0-mesh-{mesh}.xml').read_text()
        fixture=json.loads((source_dir/f'turns-6.0-mesh-{mesh}-initial.json').read_text()); force=np.array(fixture['external_force']).ravel()
        for requested_dt in (2e-6,1e-6,2e-7):
            duration=1e-4; steps=2*int(np.ceil(duration/requested_dt/2)); dt=duration/steps
            name=f'mesh-{mesh}-dt-{dt}'; root=ET.fromstring(original); root.find('option').attrib.update(integrator='discrete',timestep=str(dt),noslip_iterations='0',solver=a.solver)
            model=out/(name+'.xml'); model.write_text(ET.tostring(root,encoding='unicode'))
            initial=out/(name+'-initial.txt'); initial.write_text(' '.join(format(float(x),'.17g') for x in np.r_[np.zeros(2*len(force)),force]))
            result=out/(name+'-result.json'); row={'mesh':mesh,'dt':dt}
            try:
                process=subprocess.run([str(binary),str(model),str(initial),str(steps),str(result)],env=env,capture_output=True,text=True,timeout=45)
                (out/(name+'.log')).write_text(process.stdout+process.stderr)
                if process.returncode: raise RuntimeError(f'native exit {process.returncode}: {process.stderr}')
                r=json.loads(result.read_text()); row.update(r)
                row['maximum_final_speed']=float(max(np.linalg.norm(np.array(r['qvel']).reshape(-1,3),axis=1)))
                row['mechanical_energy_minus_external_work']=r['final_energy']-r['initial_energy']-force@np.array(r['qpos']); row['failure']=None
            except Exception as exc: row['failure']=str(exc)
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('qpos','qvel')}),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'sources_unchanged':before==manifest(),'scope':inputs['scope'],'R13_complete':False}))
