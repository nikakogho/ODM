"""Exact end-state check against the committed pre-extraction implementation."""
from dataclasses import asdict,replace
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import types
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.src.odm_sim import r14_electrical_transfer as current
from simulation.src.odm_sim.r30_winding_inputs import reference

source=subprocess.check_output(['git','show','1ad7644:simulation/src/odm_sim/r14_electrical_transfer.py'],text=True)
old=types.ModuleType('simulation.src.odm_sim._committed_r14_reference');old.__package__='simulation.src.odm_sim';sys.modules[old.__name__]=old
exec(compile(source,'committed:1ad7644', 'exec'),old.__dict__)
m=current.from_inputs(reference());m=replace(m,transfer=replace(m.transfer,drive_off_time=12.,output_brake_start=12.,clutch_open_time=12.))
prior=old.Model(m.transfer,m.gear,m.current_limit,m.current_gain);a=current.initial(m);b=old.initial(prior)
checks=0
for n in range(150000):
    a=current.step(m,a);b=old.step(prior,b)
    if n%1000==0 or n==149999:
        if asdict(a)!=asdict(b):raise AssertionError('Changed states at step '+str(n))
        checks+=1
out=Path('work/r14-port-extraction-v1.json')
if out.exists():raise ValueError('Refusing overwrite')
out.write_text(json.dumps(dict(exact_checks=checks,steps=150000,reference_commit='1ad7644',
                              final=asdict(a),passed=True,source_sha256=hashlib.sha256(Path(current.__file__).read_bytes()).hexdigest()),indent=2))
print('Exact extraction checks passed:',checks)
