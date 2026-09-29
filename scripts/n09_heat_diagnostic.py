"""Bounded same-state temporal diagnosis of a rejected heat-ledger interval."""
import argparse,hashlib,json,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scripts import n09_supported_stress as stress,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    r=json.loads(args.input.read_text());source=stress.sources()
    if r['sources']!=source:raise ValueError('Exact source-bound saved state required')
    _,m,e,s,fixed,_,caps=stress.fixture(r['kind'],r['cells'],r['ea_N'],r['viscosity_N_s'])
    # The stress fixture currently creates NumPy scalar tuples; normalize the
    # template types without altering values before strict JSON restoration.
    s=replace(s,drive=replace(s.drive,q=tuple(map(float,s.drive.q)),v=tuple(map(float,s.drive.v)),circuit=tuple(map(float,s.drive.circuit))))
    s=stress.a.restart.restore(s,r['final_state']);rows=[]
    for tolerance in (1e-8,1e-9,1e-10):
        start=time.perf_counter();row=dict(tolerance=tolerance,initial_time_s=s.drive.time)
        try:
            end,info=stress.stiff.advance(m,e,s,.01,fixed=fixed,clutch_capacity=caps[0],brake_capacity=caps[1],
                isolated=True,method='Radau',tolerance=tolerance,maximum_step=.00025)
            row.update(completed=True,interval=info,final_state=asdict(end))
        except Exception as error:
            row.update(completed=False,failure=repr(error));tb=error.__traceback__
            while tb:
                if tb.tb_frame.f_code.co_name=='advance':
                    local=tb.tb_frame.f_locals
                    for name in ('correction','elapsed','calls','ledger_calls','phase'):
                        if name in local:row[name]=local[name]
                    if 'ledger' in local:row['quadrature_ledger_J']=local['ledger']
                    if 'final' in local and 'heat_indices' in local:row['solver_ledger_J']=local['final'][local['heat_indices']]-local['origin'][local['heat_indices']]
                    if 'solution' in local:row.update(nfev=local['solution'].nfev,njev=local['solution'].njev)
                tb=tb.tb_next
        row['wall_s']=time.perf_counter()-start;rows.append(row)
        print(artifact_json.normalize({k:v for k,v in row.items() if k!='final_state'}),flush=True)
    result=dict(cases=rows,sources_unchanged=source==stress.sources(),sources=source,
        input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),driver_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='One rejected interval at the same saved state; not a full trajectory qualification')
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(artifact_json.normalize(result),indent=2,allow_nan=False))
