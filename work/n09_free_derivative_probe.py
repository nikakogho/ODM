"""Bounded derivative-stencil diagnosis of the failed free-support interval.

Uses the accepted 90 ms prefix as diagnostic input, never credits it as a
complete 200 ms case. Same physical RHS, ledger, tolerances and 10 ms target;
only the centered numerical Jacobian perturbation changes.
"""
from pathlib import Path
from dataclasses import asdict,replace
import argparse,hashlib,json,time
import numpy as np
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,n09_state_comparison as compare,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh diagnostic required')
    args.output.mkdir();raw_path=Path('work/n09-direct-support-release-v2/raw.json');initial_path=Path('work/n09-direct-initial16-v4/summary.json')
    raw=json.loads(raw_path.read_text());before=cp.sources()
    if not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in before.items()):raise ValueError('Physical source identity required')
    c,m,e,template,fixed,base,_,_,_=cp.unpack(cp.from_initial_receipt(json.loads(initial_path.read_text())))
    if artifact_json.normalize(c)!=raw['input'] or artifact_json.normalize(asdict(m))!=raw['model']:raise ValueError('Exact diagnostic model/input required')
    saved=raw['frames'][-1];s=cp.a.restart.restore(cp.legacy.native_template(template),saved['state']);cp.a.d.validate(m,s.drive)
    if abs(s.drive.time-.09)>1e-10:raise ValueError('Declared accepted 90 ms origin required')
    manifest={**before,'work/n09_free_derivative_probe.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(source_receipt_sha256=hashlib.sha256(raw_path.read_bytes()).hexdigest(),
        start_s=s.drive.time,duration_s=.01,jacobian_steps=[1e-7,1e-8],interval_budget_s=120.,tolerance=1e-6,maximum_step_s=.001,sources=manifest,scope=__doc__)),encoding='utf-8')
    began=time.perf_counter();y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=(),isolated=True,clutch_capacity=120.,brake_capacity=145.);rhs(y)
    warm=time.perf_counter()-began;rows={}
    for name,step in [('smaller',1e-7),('smallest',1e-8)]:
        began=time.perf_counter()
        def diagnostic(d):return dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base))
        try:
            end,row=stiff.advance(m,e,s,.01,fixed=(),clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=1e-6,maximum_step=.001,
                method='Radau',mechanical_jacobian='finite',jacobian_step=step,diagnostics=diagnostic)
            result=dict(completed=row['event'] is None and abs(end.drive.time-.1)<1e-10,event=row['event'],final_state=asdict(end),interval=row,
                energy_error_J=abs(cp.a.energy(m,e,end)-base),energy_gate_J=raw['energy_gate_J'])
            result['energy_passed']=result['energy_error_J']<=result['energy_gate_J']
        except Exception as error:result=dict(completed=False,failure=repr(error))
        result.update(jacobian_step=step,wall_s=time.perf_counter()-began,sources_unchanged=before==cp.sources())
        rows[name]=result;(args.output/(name+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8');print(dict(case=name,**{k:v for k,v in result.items() if k not in ('final_state','interval')}),flush=True)
    agreement=None
    if all(r.get('completed') and r.get('energy_passed') for r in rows.values()):agreement=compare.compare(rows['smaller']['final_state'],rows['smallest']['final_state'],gate=1e-6)
    (args.output/'summary.json').write_text(artifact_json.dumps(dict(cases={k:{s:v for s,v in r.items() if s not in ('interval','final_state')} for k,r in rows.items()},
        full_state_agreement=agreement,explicit_warmup_s=warm,scope=__doc__,sources=manifest,sources_unchanged=before==cp.sources())),encoding='utf-8')


if __name__=='__main__':main()
