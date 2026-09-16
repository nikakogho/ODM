"""Assess retained completed rows after report-only NumPy serialization failure."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);q=p.parse_args()
    if q.output.exists():p.error('Fresh output required')
    files=[q.input/f'{n}-{step}-{method}.json' for n,step,method in [(8,.0002,'Radau'),(16,.0002,'Radau'),(32,.0002,'Radau'),(64,.0002,'Radau'),(64,.0001,'Radau'),(64,.0002,'BDF')]]
    rows=[json.loads(f.read_text()) for f in files];manifest=json.loads((q.input/'manifest.json').read_text());errors=[]
    for a,b in zip(rows[:3],rows[1:4]):
        errors.append(dict(cells=[a['cells'],b['cells']],position=max(abs(x['height']-y['height']) for x,y in zip(a['trace'],b['trace'])),velocity=max(abs(x['velocity']-y['velocity']) for x,y in zip(a['trace'],b['trace'])),port=max(float(np.max(abs(np.array(x['port_forces'])-y['port_forces']))) for x,y in zip(a['trace'],b['trace']))))
    time_error=max(float(np.max(abs(np.array(rows[3]['final'])-r['final']))) for r in rows[4:]);limits=manifest['prospective_limits']
    checks=dict(finest_position=errors[-1]['position']<limits['position_m'],finest_velocity=errors[-1]['velocity']<limits['velocity_m_s'],finest_port=errors[-1]['port']<limits['port_torque_Nm'],time_and_solver=time_error<limits['time_state'],energy=max(r['maximum_energy_error'] for r in rows)<limits['energy_J'],modes=all(t['modes']==[0,2] for r in rows for t in r['trace']),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in manifest['sources'].items()))
    report=dict(passed=all(checks.values()),checks=checks,mesh_errors=errors,time_solver_full_state_error=time_error,input_hashes={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files+[q.input/'manifest.json',q.input/'failure.json',Path(__file__)]},scope='Same prospective gates on six saved runs after report serialization failure; no numerical rerun or threshold change. 5 ms vertical preloaded motion only.')
    q.output.mkdir(parents=True);(q.output/'summary.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
