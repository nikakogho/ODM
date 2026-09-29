"""Opt-in diagonal-coordinate trial around unchanged shared solve_ivp call.

This process-local adapter is not a production default. It transforms events,
dense output and physical error scales along with the RHS/Jacobian; the caller
still performs the same independent heat and physical diagnostics.
"""
from pathlib import Path
import hashlib,unittest
import numpy as np
from scripts import n05_stiff_interval as stiff,n09_state_balance as balance,artifact_json
from work.n09_route_development import retrieve_probe as probe


def adapter(original,records):
    def solve(fun,t_span,y0,**kwargs):
        jac=kwargs['jac'];duration=t_span[1]-t_span[0];J=jac(t_span[0],y0);scale=balance.prepare(J,duration)
        A=np.eye(len(J))-duration*J
        records.append(dict(scale=scale.tolist(),reference_coefficient_s=duration,
            condition_unscaled=float(np.linalg.cond(A)),condition_scaled=float(np.linalg.cond(A*scale[None,:]/scale[:,None]))))
        opts=dict(kwargs);opts['atol']=np.asarray(kwargs['atol'])/scale
        opts['jac']=lambda t,u:jac(t,scale*u)*scale[None,:]/scale[:,None]
        wrapped=[]
        for event in kwargs.get('events',()):
            def transformed(t,u,event=event):return event(t,scale*u)
            transformed.terminal=getattr(event,'terminal',False);transformed.direction=getattr(event,'direction',0.)
            wrapped.append(transformed)
        opts['events']=wrapped
        result=original(lambda t,u:fun(t,scale*u)/scale,t_span,np.asarray(y0)/scale,**opts)
        result.y=balance.physical_values(result.y,scale)
        if result.sol is not None:
            dense=result.sol;result.sol=lambda t:balance.physical_values(dense(t),scale)
        if result.y_events is not None:result.y_events=[x*scale if x.size else x for x in result.y_events]
        return result
    return solve


def main():
    out=Path('work/n09-balanced-preload-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();source={**probe.sources(),str(Path(balance.__file__)):hashlib.sha256(Path(balance.__file__).read_bytes()).hexdigest(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_n09_state_balance'))
    if not tested.wasSuccessful():raise RuntimeError('Scaling regression failed')
    original=stiff.solve_ivp;rows=[]
    try:
        for name,duration in [('short',.1),('join',1.05)]:
            records=[];stiff.solve_ivp=adapter(original,records)
            r=probe.run(duration);r['coordinate_scaling']=records;r['scaling_sources']=source
            r['scaling_sources_unchanged']=source=={**probe.sources(),str(Path(balance.__file__)):hashlib.sha256(Path(balance.__file__).read_bytes()).hexdigest(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
            (out/(name+'.json')).write_text(artifact_json.dumps(r),encoding='utf-8')
            row={k:r[k] for k in ('completed','accepted_end_s','failure','energy_passed','sources_unchanged','scaling_sources_unchanged','wall_s')};rows.append(row);print(name,row,flush=True)
            if not r['completed']:break
    finally:stiff.solve_ivp=original
    (out/'summary.json').write_text(artifact_json.dumps(dict(tests=tested.testsRun,cases=rows,production_default_changed=False,mission_qualified=False)),encoding='utf-8')


if __name__=='__main__':main()
