"""One-time pre-thermal numeric baseline; refuses to overwrite its fixture."""
from dataclasses import replace, asdict
import hashlib
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.test_r13_switched_material import fixture
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    output=ROOT/'scenarios/r13_thermal_off_baseline.json'
    if output.exists(): raise RuntimeError('refusing to overwrite pre-change baseline')
    model,state=fixture(); model=replace(model,material=replace(model.material,numerical_backend='compiled'))
    controls=m.topology.Controls(duty=.1); original=state; rows=[]
    sources=manifest()
    for i in range(5):
        rows.append({'time':state.material.time,'packed':m.base.packed(state),'state':asdict(state)})
        if i<4: state=m.step(model,state,1e-6,controls)
    report={'source_commit':'5f67eec','scope':'Pre-thermal common-stage numeric baseline; no resistance feedback.',
            'model':asdict(model),'initial_state':asdict(original),'controls':asdict(controls),'rows':rows,
            'source_manifest_before_capture':sources,'physics_sources':m.sources(),
            'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output.write_text(dumps(report),encoding='utf-8')
    print(str(output))
