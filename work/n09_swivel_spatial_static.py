"""Static spatial screen for the same swivel package at 16/28/52 cells.

The four straight-inlet cells remain fixed; contact and free-span cells double.
Decision outputs use existing 2 mm / 2 N+0.5% / 0.005 rad gates. Internal
shape is reported separately; this is not a dynamic spatial-convergence pass.
"""
import argparse,hashlib,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scripts import artifact_json,n09_rolling_guide as guide
from work import n09_swivel_loaded_initial as initial


def outputs(m,e,s):
    mm=m.mechanical;q=np.array(s.drive.q);v=np.array(s.drive.v)
    _,_,_,contact=guide.evaluate(mm,q,v,e.guide,e.order)
    hook=7+3*(mm.cells-1)
    return dict(equipment=q[:3].tolist(),person=q[mm.size-8:mm.size-5].tolist(),hook=q[hook:hook+3].tolist(),yaw=float(q[mm.swivel_index]),
        guide_force=np.asarray(contact['owner_reaction_N']).tolist(),receiver=e.base.springs[-1].evaluate(mm,q,v)[0][hook:hook+3].tolist(),
        material_knots=initial.a.w.reference_knots(mm,q[6]).tolist(),nodes=q[7:7+3*mm.cells].reshape(-1,3).tolist())


def compare(a,b):
    checks={}
    for key in ('equipment','person','hook'):
        error=float(np.linalg.norm(np.array(a[key])-b[key]));checks[key]=dict(error=error,gate=.002,passed=error<=.002)
    for key in ('guide_force','receiver'):
        error=float(np.linalg.norm(np.array(a[key])-b[key]));gate=float(2+.005*np.linalg.norm(b[key]));checks[key]=dict(error=error,gate=gate,passed=error<=gate)
    error=abs(a['yaw']-b['yaw']);checks['yaw']=dict(error=error,gate=.005,passed=error<=.005)
    # Compare nodal positions at actual common material stations, not node IDs.
    stations=np.array(a['material_knots'][1:]);fine=np.array(b['nodes']);mapped=np.array([np.interp(stations,b['material_knots'][1:],fine[:,i]) for i in range(3)]).T
    return dict(checks=checks,passed=all(x['passed'] for x in checks.values()),internal_shape_max_m=float(max(np.linalg.norm(np.array(a['nodes'])-mapped,axis=1))))


def run(output):
    if output.exists():raise ValueError('Fresh static mesh screen required')
    output.mkdir();began=time.perf_counter();sources={**initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()};cases=[];failure=None
    protocol=dict(scope=__doc__,meshes=[[8,4],[16,8],[32,16]],budget_s=1200,source_manifest=sources,spatial_dynamic_qualified=False)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    try:
        for contact,free in protocol['meshes']:
            if time.perf_counter()-began>1200:raise RuntimeError('Static mesh review budget')
            c,m,e,s,fixed,report=initial.seed(contact_cells=contact,free_cells=free)
            s,equilibrium=initial.solve(m,e,s,fixed,budget_s=300)
            row=dict(contact_cells=contact,free_cells=free,cells=m.mechanical.cells,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,equilibrium=equilibrium,outputs=outputs(m,e,s))
            cases.append(row);(output/(str(m.mechanical.cells)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8')
            print(dict(cells=m.mechanical.cells,passed=equilibrium['passed'],elapsed_s=time.perf_counter()-began),flush=True)
            if not equilibrium['passed']:raise RuntimeError('Static equilibrium gate failed')
        comparisons=[compare(a['outputs'],b['outputs']) for a,b in zip(cases,cases[1:])]
    except Exception as error:failure=repr(error);comparisons=[]
    unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in sources.items())
    result=dict(**protocol,passed=failure is None and len(comparisons)==2 and all(c['passed'] for c in comparisons) and unchanged and time.perf_counter()-began<=1200,
        comparisons=comparisons,failure=failure,sources_unchanged=unchanged,elapsed_s=time.perf_counter()-began,completed_cells=[c['cells'] for c in cases])
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k!='source_manifest'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.output)['passed'] else 1)
