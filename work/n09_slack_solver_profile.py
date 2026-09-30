"""Observe Radau error/Newton channels without changing its calculations.

Internal accepted steps still lack the adapter's independent heat/event audit;
they are diagnostic data, not restartable accepted physical trajectory states.
"""
from pathlib import Path
from dataclasses import asdict
from collections import Counter,deque
import argparse,hashlib,time
import numpy as np
from scipy.integrate._ivp import radau
from scripts import n05_stiff_interval as stiff,artifact_json,n09_brake_only_tangent as tangent
from work import n09_branch_matrix_probe as loader,n09_direct_probe as probe


def main():
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh bounded profile required')
    args.output.mkdir();old,m,e,s,fixed=loader.load(args.input);before=probe.sources()
    if any(old['sources'].get(k)!=v for k,v in loader.cp.a.source_manifest().items()):raise ValueError('Unchanged physical model required')
    y,rhs,finish=loader.cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
    prepared=tangent.Prepared(m,e,s.drive,fixed);rhs(y);prepared.evaluate(m,e,s.drive,fixed,False);n=rhs.coordinate_count
    names=[f'q:{i}' for i in prepared.active]+[f'v:{i}' for i in prepared.active]+['current','bus','ocv','motor_heat','battery_heat','controller_heat','dump_heat','snubber_heat','mesh_heat','output_heat','clutch_heat','brake_heat','environment_heat']
    original_norm=radau.norm;original_collocation=radau.solve_collocation_system;original_solve=stiff.solve_ivp
    counters={k:Counter() for k in ('error_top','newton_top','newton_failed_top')};latest={};steps=[];last=deque(maxlen=30);iterations=Counter()
    def norm(x):
        kind='error' if x.ndim==1 else 'newton';scores=abs(x) if x.ndim==1 else np.max(abs(x),axis=0);i=int(np.argmax(scores))
        counters[kind+'_top'][names[i]]+=1;latest[kind]=dict(channel=names[i],scaled_max=float(scores[i]),norm=float(original_norm(x)))
        return original_norm(x)
    def collocation(*a,**kw):
        result=original_collocation(*a,**kw);ok,count,_,rate=result;iterations[f'{ok}:{count}']+=1
        if not ok and 'newton' in latest:counters['newton_failed_top'][latest['newton']['channel']]+=1
        last.append(dict(time_relative_s=float(a[1]),step_s=float(a[3]),converged=bool(ok),iterations=int(count),rate=rate,latest=dict(latest)))
        return result
    class Observed(radau.Radau):
        def _step_impl(self):
            result=super()._step_impl()
            if result[0]:steps.append(dict(time_relative_s=float(self.t),step_s=float(self.t-self.t_old),nfev=self.nfev,njev=self.njev,nlu=self.nlu,latest=dict(latest)))
            return result
    def solve(*a,**kw):return original_solve(*a,**{**kw,'method':Observed})
    protocol=dict(scope=__doc__,sources=before,input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),duration_s=.01,budget_s=120.,
                  scipy_radau_sha256=hashlib.sha256(Path(radau.__file__).read_bytes()).hexdigest(),script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');began=time.perf_counter();failure=None;row=None;end=s
    radau.norm=norm;radau.solve_collocation_system=collocation;stiff.solve_ivp=solve
    try:end,row=stiff.advance(m,e,s,.01,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,tolerance=1e-6,maximum_step=.001,mechanical_jacobian='brake-only-local',error_scale='brake-guide-v1')
    except Exception as error:failure=repr(error)
    finally:radau.norm=original_norm;radau.solve_collocation_system=original_collocation;stiff.solve_ivp=original_solve
    result=dict(protocol=protocol,completed=failure is None,failure=failure,interval=row,final_state=asdict(end),counters=counters,iterations=iterations,last_collocations=list(last),
                internal_steps=steps,wall_s=time.perf_counter()-began,sources_unchanged=before==probe.sources())
    (args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:result[k] for k in ('completed','failure','counters','iterations','wall_s')},flush=True)


if __name__=='__main__':main()
