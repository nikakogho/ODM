"""One bounded existing-BDF method check at the failed free-body interval."""
from pathlib import Path
from dataclasses import asdict,replace
import json,time,hashlib,argparse
from scripts import n09_direct_checkpoint as cp,n05_stiff_interval as stiff,artifact_json


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh evidence required')
    args.output.mkdir();path=Path('work/n09-direct-support-release-v2/raw.json');raw=json.loads(path.read_text());before=cp.sources()
    if not raw['sources_unchanged'] or any(raw['sources'].get(k)!=v for k,v in before.items()):raise ValueError('Physical source identity required')
    c,m,e,template,_,base,_,_,_=cp.unpack(cp.from_initial_receipt(json.loads(Path('work/n09-direct-initial16-v4/summary.json').read_text())))
    s=cp.a.restart.restore(cp.legacy.native_template(template),raw['frames'][-1]['state'])
    if abs(s.drive.time-.09)>1e-10:raise ValueError('Accepted 90 ms prefix required')
    protocol=dict(method='BDF',tolerance=1e-6,jacobian_step=1e-7,maximum_step_s=.001,start_s=.09,target_s=.1,interval_budget_s=120.,
        sources=before,raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    began=time.perf_counter();y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=(),isolated=True,clutch_capacity=120.,brake_capacity=145.);rhs(y);warm=time.perf_counter()-began
    began=time.perf_counter()
    try:
        end,row=stiff.advance(m,e,s,.01,fixed=(),clutch_capacity=120.,brake_capacity=145.,isolated=True,tolerance=1e-6,maximum_step=.001,
            method='BDF',jacobian_step=1e-7,diagnostics=lambda d:dict(energy_error_J=abs(cp.a.energy(m,e,replace(s,drive=d))-base)))
        result=dict(completed=row['event'] is None and abs(end.drive.time-.1)<1e-10,final_state=asdict(end),interval=row,energy_error_J=abs(cp.a.energy(m,e,end)-base),energy_gate_J=raw['energy_gate_J'])
    except Exception as error:result=dict(completed=False,failure=repr(error))
    result.update(sources_unchanged=before==cp.sources(),wall_s=time.perf_counter()-began,warmup_s=warm,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
