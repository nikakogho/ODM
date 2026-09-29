"""Prospective numerical allocation check; retained physical state is unchanged.

Imports a diagnostic origin only after exact physical-source, model and input
checks. This is not a source-identical solver restart or full release witness.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,hashlib,json,time
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,n09_state_comparison as compare,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh evidence required')
    args.output.mkdir();path=Path('work/n09-direct-support-release-v2/raw.json');raw=json.loads(path.read_text())
    before=cp.sources();physical=cp.a.source_manifest()
    if not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in physical.items()):raise ValueError('Exact unchanged physical equations required')
    initial=json.loads(Path('work/n09-direct-initial16-v4/summary.json').read_text());c=raw['input'];m,e,template,_=cp.a.build(c)
    if artifact_json.normalize(asdict(m))!=raw['model'] or initial['input']!=c:raise ValueError('Physical model/input agreement required')
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))
    e=cp.a.restart.restore(cp.legacy.native_template(e),initial['environment'])
    s=cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(0,0))),raw['frames'][-1]['state']);cp.a.d.validate(m,s.drive)
    base=cp.a.energy(m,e,cp.a.restart.restore(cp.legacy.native_template(replace(template,modes=(0,0))),initial['state']))
    if abs(s.drive.time-.09)>1e-10:raise ValueError('Accepted 90 ms diagnostic origin required')
    protocol=dict(source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),start_s=.09,target_s=.1,settings=[1e-6,1e-7],maximum_step_s=.001,
        error_scale='free-guide-v1',method='Radau',jacobian_step=1e-7,per_interval_budget_s=120.,full_state_comparison_gate=1e-5,
        sources=before,physical_sources=physical,scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    began=time.perf_counter();y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=(),isolated=True,clutch_capacity=120.,brake_capacity=145.);rhs(y);warm=time.perf_counter()-began;rows={}
    for name,tol in [('base',1e-6),('fine',1e-7)]:
        began=time.perf_counter()
        try:
            end,row=stiff.advance(m,e,s,.01,fixed=(),clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=tol,maximum_step=.001,
                method='Radau',jacobian_step=1e-7,error_scale='free-guide-v1',diagnostics=lambda d:dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base)))
            result=dict(completed=row['event'] is None and abs(end.drive.time-.1)<1e-10,final_state=asdict(end),interval=row,energy_error_J=abs(cp.a.energy(m,e,end)-base),energy_gate_J=raw['energy_gate_J'])
            result['energy_passed']=result['energy_error_J']<=result['energy_gate_J']
        except Exception as error:result=dict(completed=False,failure=repr(error))
        result.update(tolerance=tol,sources_unchanged=before==cp.sources(),wall_s=time.perf_counter()-began)
        rows[name]=result;(args.output/(name+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8');print(name,{k:v for k,v in result.items() if k not in ('final_state','interval')},flush=True)
    agreement=compare.compare(rows['base']['final_state'],rows['fine']['final_state'],gate=1e-5) if all(r.get('completed') and r.get('energy_passed') for r in rows.values()) else None
    (args.output/'summary.json').write_text(artifact_json.dumps(dict(cases={k:{a:b for a,b in v.items() if a not in ('final_state','interval')} for k,v in rows.items()},comparison=agreement,
        sources=before,sources_unchanged=before==cp.sources(),warmup_s=warm,scope=__doc__)),encoding='utf-8')


if __name__=='__main__':main()
