"""One budgeted final temporal run after saved engineering-output diagnosis.

Does not erase the first ladder failure, strict instantaneous initialization
failure, or internal spatial-rate discrepancy. Scope is short held outputs.
"""
import hashlib,json,time
from pathlib import Path
from scripts import artifact_json
from work import n09_swivel_residual_qualified_mesh as prior


def run():
    out=Path('work/n09-swivel-196-time-followup-v1')
    if out.exists():raise ValueError('Fresh follow-up output required')
    out.mkdir();began=time.perf_counter();old=prior.final.old
    folder=Path('work/n09-swivel-196-output-decision-v1');receipt=json.loads((folder/'summary.json').read_bytes())
    prior.verify_sources(receipt)
    if receipt['passed'] or not receipt['sources_unchanged'] or not receipt['temporal'][1]['passed']:raise ValueError('Exact retained failed ladder and passing final pair required')
    paths=[folder/'summary.json',folder/'196-3e-07.json',folder/'196-1e-07.json',Path('work/n09-swivel-196-prolongated-v2/196.json'),Path('work/n09-swivel-tight-recovery-v1/100-1e-08.json')]
    manifest={**receipt['sources'],str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=dict(scope=__doc__,passed=False,budget_s=1800,temporal_ladder=[3e-7,1e-7,3e-8],sources=manifest,inputs=inputs,strict_initial_acceleration_gate_passed=False,n09_complete=False)
    (out/'protocol.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    try:
        m,e,s,fixed=old.load(paths[3].parent,196)
        old.local.Prepared(m,e,s.drive,fixed).evaluate(s.drive,False)
        y,rhs,_=old.base.a.d.interval(m,s.drive,clutch_capacity=0.,brake_capacity=145.,isolated=True,fixed=fixed,environment=e,_event_probe=True)
        with old.base.response.installed():rhs(y)
        with old.local.installed(),prior.final.reviewed_budget():row=old.base.segmented_probe(m,e,s,fixed,3e-8,began+1800,out/'prefix.json')
        (out/'196-3e-08.json').write_text(artifact_json.dumps(row),encoding='utf-8')
        if not row['completed'] or not row['energy_passed']:raise RuntimeError('Physical/heat trajectory gate failed')
        cases=[json.loads(p.read_bytes()) for p in paths[1:3]]+[row]
        result['temporal']=[old.spatial.compare(m,e,a,m,e,b,temporal=True) for a,b in zip(cases,cases[1:])]
        if not all(r['passed'] for r in result['temporal']):raise RuntimeError('Two successive temporal gates required')
        cm,ce,_,_=old.load(Path('work/n09-swivel-next-mesh-v3'),100)
        result['spatial']=old.spatial.compare(cm,ce,json.loads(paths[4].read_bytes()),m,e,row,temporal=False)
        result['passed']=result['spatial']['passed']
    except Exception as error:result['failure']=repr(error)
    result.update(elapsed_s=time.perf_counter()-began,sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in {**manifest,**inputs}.items()))
    result['passed'] &= result['sources_unchanged'] and result['elapsed_s']<=1800
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','inputs')},flush=True)


if __name__=='__main__':run()
