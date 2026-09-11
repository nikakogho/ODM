"""Exact state/clock/physical-input parity of the new configured entry point."""
import argparse,json,hashlib
from pathlib import Path


def compare(configured,legacy):
    if not configured['completed_horizon'] or not configured['sources_unchanged'] or not legacy['completed_horizon'] or not legacy['source_unchanged']:raise ValueError('Completed frozen runs')
    doc=configured['input_document']
    for key in ('model','environment','receiver','controller_parameters','controller_period'):
        if doc[key]!=legacy[key]:raise ValueError('Matching complete physical inputs')
    if doc['observer']!='elastic':raise ValueError('Legacy parity requires explicit elastic observer')
    normal=lambda row:{k.replace('\\','/'):v for k,v in row.items()}
    old,new=normal(legacy['source_manifest']),normal(configured['source_manifest'])
    required={'experiments/variational_winding.py','experiments/variational_electrical.py','work/material_runtime/controller.py'}
    if not required<=set(old) or not set(old)<=set(new) or any(old[k]!=new[k] for k in old):raise ValueError('All legacy sources must be identical')
    return dict(passed=configured['final_state']==legacy['final_state'] and configured['supervisor']==legacy['supervisor'] and configured['energy_reference']==legacy['energy_reference'],scope='Exact complete state and supervisor parity at matched inputs; not changed-geometry qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('configured',type=Path);p.add_argument('legacy',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=compare(json.loads(a.configured.read_text()),json.loads(a.legacy.read_text()));result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (a.configured,a.legacy)};result['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result);raise SystemExit(0 if result['passed'] else 1)
