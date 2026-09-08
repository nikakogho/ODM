"""Bounded solver-cost diagnostic; settings are not adopted by this probe."""
import argparse
import hashlib
from pathlib import Path
import sys
import time
import xml.etree.ElementTree as ET
import numpy as np
import mujoco
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


def main(source,out):
    if out.exists(): raise SystemExit('Refusing to overwrite solver probe')
    out.mkdir(parents=True); before=manifest(); original=source.read_text(); rows=[]
    # All use identical physical geometry, masses, stiffness and timestep.
    for solver,cone,noslip,tolerance in (('Newton','elliptic',10,1e-12),('Newton','elliptic',10,1e-8),('Newton','elliptic',10,1e-6),('Newton','elliptic',10,1e-4)):
        root=ET.fromstring(original); option=root.find('option')
        option.attrib.update(solver=solver,cone=cone,noslip_iterations=str(noslip),tolerance=str(tolerance))
        xml=ET.tostring(root,encoding='unicode'); model=mujoco.MjModel.from_xml_string(xml); data=mujoco.MjData(model)
        # Initial endpoint loads from the exact source-bound fixture.
        import json
        fixture=json.loads(source.with_name(source.stem+'-initial.json').read_text())
        data.qfrc_applied[:]=np.array(fixture['external_force']).ravel()
        start=time.perf_counter(); mujoco.mj_forward(model,data); initial_time=time.perf_counter()-start
        initial_iterations=data.solver_niter.copy(); start=time.perf_counter()
        mujoco.mj_step(model,data,nstep=10); elapsed=time.perf_counter()-start; mujoco.mj_forward(model,data)
        rows.append({'solver':solver,'cone':cone,'noslip':noslip,'tolerance':tolerance,'forward_s':initial_time,'ten_steps_s':elapsed,
                     'initial_iterations':initial_iterations,'final_iterations':data.solver_niter.copy(),
                     'contacts':data.ncon,'qpos':data.qpos.copy(),'qvel':data.qvel.copy(),
                     'warnings':[int(w.number) for w in data.warning]})
        (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in rows[-1].items() if k not in ('qpos','qvel')}),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
                                         'xml_sha256':hashlib.sha256(original.encode()).hexdigest(),
                                         'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                         'mujoco':mujoco.__version__,'scope':'Ten-step cost diagnostic, not physical qualification.'}))


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source',type=Path,required=True); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(); main(a.source,a.output)
