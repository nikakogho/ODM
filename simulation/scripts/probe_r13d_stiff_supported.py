"""Stiff cable with physical spring/pad boundaries, not the final wall layout."""
from dataclasses import replace,asdict
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_switched_material as m,r13_adaptive_trial as adaptive,r13_support_boundary as boundary
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.tests.r13_stiff_fixture import fixture
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--duration',type=float,default=1e-4)
    parser.add_argument('--seconds-budget',type=float,default=60.)
    parser.add_argument('--evaluation-budget',type=int,default=2000)
    args=parser.parse_args(); out=args.output
    if out.exists(): raise SystemExit('Refusing to overwrite stiff support probe')
    if not np.isfinite(args.duration) or args.duration<=0: raise SystemExit('Invalid duration')
    if not np.isfinite(args.seconds_budget) or args.seconds_budget<=0 or args.evaluation_budget<1: raise SystemExit('Invalid case budget')
    out.mkdir(parents=True); before=manifest(); settings=adaptive.Settings(rtol=1e-8,atol=1e-11,evaluation_budget=3000)
    cases=[(cells,*fixture(cells)) for cells in (1,2)]
    inputs={'cases':[{'cells':cells,'model':asdict(mod),'state':asdict(s)} for cells,mod,s in cases],
            'adaptive_settings':asdict(settings),'duration':args.duration,'seconds_budget':args.seconds_budget,
            'evaluation_budget':args.evaluation_budget,'source_manifest':before,'physics_sources':m.sources(),
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Horizontal preloaded receiver plus passive floor support; not the actual forward-wall ascent layout. No generalized balancing actuators.'}
    (out/'inputs.json').write_text(dumps(inputs),encoding='utf-8'); rows=[]
    for cells,model,start in cases:
        for count in (4,8):
            selected=replace(model,adaptive=settings); state=start; energy=m.accounted(selected,state); trace=[]; begin=time.perf_counter(); failure=None
            original_evaluate=m.base.evaluate; calls=0; force_seconds=0.
            def counted(*positional,**keywords):
                global calls,force_seconds
                if calls>=args.evaluation_budget or time.perf_counter()-begin>args.seconds_budget: raise RuntimeError('whole-case computation budget exhausted')
                calls+=1; entered=time.perf_counter()
                try: return original_evaluate(*positional,**keywords)
                finally: force_seconds+=time.perf_counter()-entered
            m.base.evaluate=counted
            try:
                for i in range(count+1):
                    row=m.evaluate(selected,state)
                    trace.append({'time':state.material.time,'energy_error':m.accounted(selected,state)-energy,
                                  'normal':row['minimum_normal_per_length'],'joint_gap':row['joint_gap'],
                                  'receiver_position':state.material.q[6:9],'body_position':state.material.q[3:6]})
                    if i==count//2: snapshot=json.loads(dumps(m.snapshot(selected,state)))
                    if i<count: state=m.step(selected,state,args.duration/count,event_tolerance=1e-11)
                restart=m.restore(selected,snapshot)
                for _ in range(count-count//2): restart=m.step(selected,restart,args.duration/count,event_tolerance=1e-11)
                restart_exact=restart==state
            except Exception as exc: failure={'type':type(exc).__name__,'reason':str(exc)}; restart_exact=False
            finally: m.base.evaluate=original_evaluate
            row={'cells':cells,'macrosteps':count,'failure':failure,'elapsed_s':time.perf_counter()-begin,
                 'trace':trace,'final':m.base.packed(state),'restart_exact':restart_exact,
                 'force_calls':calls,'force_elapsed_s':force_seconds}
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows}),encoding='utf-8')
            print(dumps({k:row[k] for k in ('cells','macrosteps','failure','elapsed_s')}),flush=True)
    complete=all(r['failure'] is None for r in rows)
    report={'probe_complete':complete,'rows':rows,'inputs_unchanged':before==manifest(),'R13_complete':False,
            'inputs_sha256':hashlib.sha256((out/'inputs.json').read_bytes()).hexdigest(),
            'scope':inputs['scope']}
    (out/'summary.json').write_text(dumps(report),encoding='utf-8')
