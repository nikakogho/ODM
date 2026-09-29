"""Prospective N-output-v1 comparison of moving-cable component probes."""
import argparse,copy,json
from pathlib import Path
import numpy as np
from scripts import artifact_json


def compare(a,b):
    for row in (a,b):
        if not row['completed'] or not row['passed'] or not row['sources_unchanged']:raise ValueError('Complete conservative source-frozen cases required')
        times=np.array([v['time_s'] for v in row['samples']])
        if len(times)<2 or not np.all(np.isfinite(times)) or times[0]!=0. or not np.all(np.diff(times)>0) or abs(times[-1]-row['duration_s'])>1e-12:raise ValueError('Complete strictly ordered shared timeline')
    ca,cb=copy.deepcopy(a['config']),copy.deepcopy(b['config']);ca['cable'].pop('cells');cb['cable'].pop('cells')
    if ca!=cb or a.get('constitutive')!=b.get('constitutive') or a['kind']!=b['kind'] or a['duration_s']!=b['duration_s'] or a['sources']!=b['sources']:raise ValueError('Same physical problem and source required')
    if [v['time_s'] for v in a['samples']]!=[v['time_s'] for v in b['samples']]:raise ValueError('Exact common sample times required')
    errors={};passes={}
    for key,budget,vector in (('endpoint_position_m',.002,True),('endpoint_velocity_m_s',.005,True),('paid_length_m',.002,False),('material_rate_m_s',.005,False),('endpoint_cable_force_N',2.,True)):
        left=np.array([v[key] for v in a['samples']]);right=np.array([v[key] for v in b['samples']])
        if not np.all(np.isfinite(left)) or not np.all(np.isfinite(right)):raise ValueError('Finite output histories required')
        delta=np.linalg.norm(left-right,axis=1) if vector else abs(left-right)
        norm=np.maximum(np.linalg.norm(left,axis=1),np.linalg.norm(right,axis=1)) if vector else np.maximum(abs(left),abs(right))
        allowed=budget+(.005*norm if key=='endpoint_cable_force_N' else 0.)
        errors[key]=dict(maximum=float(max(delta)),maximum_budget_ratio=float(max(delta/allowed)));passes[key]=bool(np.all(delta<=allowed))
    peak=abs(a['peak_endpoint_cable_force_N']-b['peak_endpoint_cable_force_N']);limit=2.+.005*max(a['peak_endpoint_cable_force_N'],b['peak_endpoint_cable_force_N'])
    errors['peak_endpoint_cable_force_N']=dict(maximum=peak,maximum_budget_ratio=peak/limit);passes['peak_endpoint_cable_force_N']=peak<=limit
    event_errors={}
    for key in ('reversal','capacity_boundary','empty_boundary'):
        first=a['solver']['events'][key];second=b['solver']['events'][key]
        error=None if len(first)!=len(second) else max([abs(x-y) for x,y in zip(first,second)]+[0.])
        event_errors[key]=dict(counts=[len(first),len(second)],maximum_s=error,passed=error is not None and error<=.0001)
    # Internal-node interpolations are diagnostics; they do not close old R gates.
    diagnostic={}
    for key in ('node_position_m','node_mesh_velocity_m_s'):
        worst=0.;sa=np.linspace(0,1,a['cells']+1);sb=np.linspace(0,1,b['cells']+1)
        for left,right in zip(a['samples'],b['samples']):
            arr=np.array(left[key]);fine=np.array(right[key]);interp=np.column_stack([np.interp(sb,sa,arr[:,i]) for i in range(3)])
            worst=max(worst,float(np.max(np.linalg.norm(interp-fine,axis=1))))
        diagnostic[key]=worst
    return dict(passed=all(passes.values()) and all(v['passed'] for v in event_errors.values()),checks=passes,errors=errors,events=event_errors,
        internal_diagnostic=diagnostic,meshes=[a['cells'],b['cells']],kind=a['kind'],scope='Endpoint/material numerical comparison, not full mission or historical nodal gate')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--first',type=Path,required=True);p.add_argument('--second',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    r=compare(json.loads(args.first.read_text()),json.loads(args.second.read_text()));args.output.mkdir(parents=True)
    (args.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8');print(r)
