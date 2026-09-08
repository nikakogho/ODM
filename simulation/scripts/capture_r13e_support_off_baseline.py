"""One-time numeric trace before adding receiver/pad boundary ports."""
from dataclasses import asdict
import hashlib
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.scripts.run_regression import manifest

if __name__=='__main__':
    output=ROOT/'scenarios/r13_support_off_baseline.json'
    if output.exists(): raise RuntimeError('refusing to overwrite pre-change baseline')
    model,state=compiled_fixture(); controls=m.topology.Controls(duty=.1); original=state
    sources=manifest(); rows=[]
    for i in range(5):
        rows.append({'time':state.material.time,'packed':m.base.packed(state),'state':asdict(state)})
        if i<4: state=m.step(model,state,1e-6,controls)
    if manifest()!=sources: raise RuntimeError('baseline inputs changed during capture')
    report={'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT.parent,text=True).strip(),
            'scope':'Pre-boundary common-stage trace; no receiver/pad feedback.',
            'model':asdict(model),'initial_state':asdict(original),'controls':asdict(controls),'rows':rows,
            'source_manifest_before_capture':sources,'physics_sources':m.sources(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output.write_text(dumps(report),encoding='utf-8'); print(str(output))
