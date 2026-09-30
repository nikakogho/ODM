"""Equivalence-gated fast Newton candidate followed by the original impulse.

Only after force/metric/Jacobian comparisons pass is the unchanged mechanical
RHS advanced. A scoped hook changes the Newton matrix, not accepted physics.
"""
from pathlib import Path
from dataclasses import replace
from contextlib import nullcontext
import argparse,hashlib,time
import numpy as np
from scripts import artifact_json
from work import n09_swivel_loaded_probe as loader,n09_swivel_held_jacobian as fast
from work import n09_swivel_held_response as response
from work import n09_swivel_error_units as units
a=loader.a


def verify(m,e,s,fixed,direct_response=False):
    mm=m.mechanical;prepared=fast.Prepared(m,e,s.drive,fixed);q0=np.array(s.drive.q);v0=np.array(s.drive.v);rng=np.random.default_rng(30930);rows=[];began=time.perf_counter()
    for angle,speed in ((0.,0.),(0.,1.),(.002,-.4),(-.002,.4)):
        q=q0.copy();v=v0.copy();q[mm.swivel_index]+=angle;v[mm.swivel_index]=speed;v[1]=.003;v[mm.size-7]=-.002
        active=prepared.active;state=replace(s.drive,q=tuple(q),v=tuple(v))
        origin,rhs,_=a.d.interval(m,state,environment=e,fixed=fixed,isolated=True,clutch_capacity=0.,brake_capacity=145.,_event_probe=True)
        n=rhs.coordinate_count;expected=rhs(origin)[n:2*n];actual=prepared.response(q,v,state.circuit[0]);error=max(abs(expected-actual));gate=1e-8+1e-9*max(abs(expected))
        brake_reference=rhs.last_reactions['brake'];direct_acceleration_error=direct_brake_error=0.
        if direct_response:
            with response.installed():
                direct=rhs(origin)[n:2*n];direct_acceleration_error=float(max(abs(direct-expected)));direct_brake_error=abs(rhs.last_reactions['brake']-brake_reference)
        M,D,DD=prepared.metric(q);z=q.astype(complex);z[mm.swivel_index]+=1e-25j
        exact=a.w.mass(mm,z).imag[np.ix_(active,active)]/1e-25;metric_error=np.max(abs(D-exact))
        h=1e-5;plus=q.copy();minus=q.copy();plus[mm.swivel_index]+=h;minus[mm.swivel_index]-=h
        second=(prepared.metric(plus)[1]-prepared.metric(minus)[1])/(2*h);second_error=np.max(abs(DD-second))
        J=prepared.evaluate(state,False);derivatives=[]
        for _ in range(3):
            direction=rng.normal(size=len(origin));direction[:n]*=.01;direction[n:2*n]*=.1;direction[2*n:]*=.01;h=1e-7
            fd=(rhs(origin+h*direction)-rhs(origin-h*direction))/(2*h);predicted=J@direction
            rel=float(np.linalg.norm(fd[:2*n+3]-predicted[:2*n+3])/max(1.,np.linalg.norm(fd[:2*n+3])))
            derivatives.append(rel)
        rows.append(dict(angle_rad=angle,yaw_rate_rad_s=speed,acceleration_error=float(error),acceleration_gate=float(gate),metric_derivative_error=float(metric_error),
            metric_second_derivative_error=float(second_error),directional_relative_errors=derivatives,direct_acceleration_error=direct_acceleration_error,direct_brake_error_Nm=direct_brake_error,
            passed=bool(error<=gate and direct_acceleration_error<=gate and direct_brake_error<=1e-8 and metric_error<=1e-10 and second_error<=1e-10 and max(derivatives)<=1e-4)))
    return dict(rows=rows,passed=all(r['passed'] for r in rows),wall_s=time.perf_counter()-began)


def sources():
    return {**loader.initial.sources(),**{str(Path(p.__file__)):hashlib.sha256(Path(p.__file__).read_bytes()).hexdigest() for p in (fast,loader,response,units)},str(Path(__file__)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def main():
    p=argparse.ArgumentParser();p.add_argument('--initial',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--direct-response',action='store_true');p.add_argument('--error-units',choices=('uniform','held_yaw'),default='uniform');p.add_argument('--method',choices=('Radau','BDF'),default='Radau');args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh equivalence probe required')
    args.output.mkdir();before=sources();c,m,e,s,fixed=loader.load(args.initial);result=dict(scope=__doc__,sources=before,passed=False,direct_response=args.direct_response,error_units=args.error_units,method=args.method)
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(sources=before,direct_response=args.direct_response,error_units=args.error_units,method=args.method,duration_s=.02,tolerances=[1e-7,1e-8],
        acceleration_equivalence_gate='1e-8 + 1e-9 times peak',brake_equivalence_gate_Nm=1e-8,angle_comparison_gate_rad=1e-5,rate_comparison_gate_rad_s=1e-3,node_comparison_gate_m=1e-5,case_budget_s=120)),encoding='utf-8')
    try:
        result['verification']=verify(m,e,s,fixed,args.direct_response);(args.output/'verification.json').write_text(artifact_json.dumps(result['verification']),encoding='utf-8');print(artifact_json.dumps(result['verification']),flush=True)
        if not result['verification']['passed']:raise RuntimeError('Fast Newton candidate equivalence gate failed')
        cases=[]
        for tol in (1e-7,1e-8):
            v=np.array(s.drive.v);v[m.mechanical.swivel_index]=1.;kick=replace(s,drive=replace(s.drive,v=tuple(v)),modes=(2,0))
            with fast.installed(m,e,kick,fixed) as prepared, (response.installed() if args.direct_response else nullcontext({})) as counts:
                with (units.installed(m.mechanical,prepared.active) if args.error_units=='held_yaw' else nullcontext({})) as allocation:
                    row=loader.probe(m,e,s,fixed,tol,method=args.method)
                if allocation:
                    row['error_allocation']=allocation
                    for interval in row['intervals']:
                        interval['adapter_requested_absolute_tolerance']=interval['absolute_tolerance'];interval['absolute_tolerance']=allocation['actual_atol']
                row.update(jacobian_evaluations=prepared.jacobian_evaluations,force_only_evaluations=prepared.force_evaluations,direct_response_counts=counts)
            cases.append(row);(args.output/('probe-'+str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8');print(artifact_json.dumps({k:v for k,v in row.items() if k not in ('samples','intervals','initial_state','final_state')}),flush=True)
            if not row['completed'] or not row['energy_passed']:break
        result['cases']=[{k:v for k,v in row.items() if k not in ('samples','intervals','initial_state','final_state')} for row in cases]
        if len(cases)==2 and all(r['completed'] and r['energy_passed'] for r in cases):
            A=cases[0]['samples'];B=cases[1]['samples'];mm=m.mechanical
            if len(A)!=len(B) or any(abs(x['drive']['time']-y['drive']['time'])>1e-12 for x,y in zip(A,B)):raise ValueError('Same output clock required')
            angle=max(abs(x['drive']['q'][mm.swivel_index]-y['drive']['q'][mm.swivel_index]) for x,y in zip(A,B))
            rate=max(abs(x['drive']['v'][mm.swivel_index]-y['drive']['v'][mm.swivel_index]) for x,y in zip(A,B))
            node=max(np.max(abs(np.asarray(x['drive']['q'][7:7+3*mm.cells])-y['drive']['q'][7:7+3*mm.cells])) for x,y in zip(A,B))
            result['comparison']=dict(angle_error_rad=angle,yaw_rate_error_rad_s=rate,node_position_error_m=node)
            result['passed']=bool(angle<=1e-5 and rate<=1e-3 and node<=1e-5)
    except Exception as error:result['failure']=repr(error)
    result['sources_unchanged']=before==sources();(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print(artifact_json.dumps({k:v for k,v in result.items() if k not in ('sources','verification','cases')}),flush=True)


if __name__=='__main__':main()
