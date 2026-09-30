"""Short common-runtime free-body sealed-piston qualification.

One uncalibrated aggregate piston, distributed cable and rotors; no gas flow,
no attachment/person mission. Refinement, actual restart, energy and momentum.
"""
import argparse,hashlib,json,time
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scripts import test_n10_mounted_runtime as fixture,n05_stiff_interval as stiff,variational_restart as restart,artifact_json,n10_internal_piston_port as piston
from experiments import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as environment


def totals(m,s):
    q=np.array(s.q);v=np.array(s.v);base=w.evaluate(m.mechanical,q,v);R,J=w.rotation(q[3:6]);x,pv=s.pneumatic_state[4:6]
    delta=piston.delta_mass(m.pneumatic_mount,q[3:6],[x])@np.r_[v[:6],pv]
    P=base['momentum']+delta[:3];L=base['angular_momentum']+np.cross(q[:3],delta[:3])+np.linalg.solve(J.T,delta[3:6])
    first=np.array([w.potential(replace(m.mechanical,gravity=(0.,0.,0.)),q)-w.potential(replace(m.mechanical,gravity=tuple(np.eye(3)[i])),q) for i in range(3)])
    first+=m.pneumatic.plant.piston_mass*R@np.array(m.pneumatic_mount.axes[0])*x
    return d.accounted(m,s),P,L,first,base['total_mass']


def trajectory(m,env,state,tol,deadline,end=.02):
    rows=[dict(state=asdict(state),totals=[np.asarray(z).tolist() for z in totals(m,state.drive)])];audits=[]
    while state.drive.time<end-1e-12:
        if time.perf_counter()>deadline:raise RuntimeError('Mounted runtime 600 s campaign review budget')
        state,row=stiff.advance(m,env,state,min(.005,end-state.drive.time),clutch_capacity=0.,brake_capacity=None,isolated=True,tolerance=tol,maximum_step=.0002)
        if not row['completed_interval']:raise RuntimeError('Unexpected physical mode event in zero-friction sealed reference')
        rows.append(dict(state=asdict(state),totals=[np.asarray(z).tolist() for z in totals(m,state.drive)]));audits.append(row)
        print(dict(tolerance=tol,time_s=state.drive.time,energy_J=row['energy_error_J']),flush=True)
    return state,rows,audits


def run(output):
    if output.exists():raise ValueError('Fresh mounted-runtime output required')
    output.mkdir();began=time.perf_counter();m,s=fixture.Tests().fixture('compiled');m=replace(m,pneumatic=replace(m.pneumatic,friction_coefficient=0.))
    env=environment.Environment(m.mechanical,());initial=h.State(s);sources=restart.sources()
    for f in (__file__,fixture.__file__,stiff.__file__):sources[str(Path(f))]=hashlib.sha256(Path(f).read_bytes()).hexdigest()
    protocol=dict(scope=__doc__,sources=sources,model=asdict(m),initial=asdict(initial),budget_s=600,energy_gate_J=1e-6,momentum_gate=1e-7,position_gate_m=1e-6,velocity_gate_m_s=1e-4)
    (output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8');result=dict(passed=False,scope=__doc__)
    try:
        runs=[];histories=[];E0,P0,L0,first,mass=totals(m,s);g=np.array(m.mechanical.gravity)
        for tol in (1e-8,1e-9):
            final,rows,audits=trajectory(m,env,initial,tol,began+600);errors=[]
            for r in rows:
                t=r['state']['drive']['time'];E,P,L,_,_=r['totals'];errors.append([abs(E-E0),max(abs(np.array(P)-P0-mass*g*t)),max(abs(np.array(L)-L0-np.cross(first,g)*t-.5*np.cross(P0,g)*t*t))])
            maximum=np.max(errors,axis=0);row=dict(tolerance=tol,errors=maximum.tolist(),passed=bool(np.all(maximum<=[1e-6,1e-7,1e-7])),rows=rows,audits=audits)
            (output/(str(tol)+'.json')).write_text(artifact_json.dumps(row),encoding='utf-8');runs.append({k:v for k,v in row.items() if k not in ('rows','audits')});histories.append(rows)
        def vector(r):
            s=r['state']['drive'];return np.r_[s['q'],s['v'],s['pneumatic_state']]
        n=m.mechanical.size;limits=np.r_[np.full(n,1e-6),np.full(n,1e-4),[1e-10,1e-5,1e-10,1e-5,1e-7,1e-4,1e-10,1e-5,1e-5,1e-5]]
        pair=np.max([abs(vector(a)-vector(b)) for a,b in zip(*histories)],axis=0)
        raw=json.loads(artifact_json.dumps(histories[1][2]['state']))
        midpoint=h.State(restart.restore(d.initial(m),raw['drive']),tuple(raw['modes']),raw['projection_work'],tuple(raw['events']))
        commands=[dict(time=0.,request=0.,clutch_capacity=0.,brake_capacity=None,isolated=True,pneumatic_control=asdict(s.pneumatic_control))]
        packed=restart.pack(m,env,midpoint,commands,dt=1e-6,energy_reference=E0);(output/'midpoint.json').write_text(artifact_json.dumps(packed),encoding='utf-8')
        mr,er,sr,*_=restart.unpack(artifact_json.dumps(packed));_,replay,_=trajectory(mr,er,sr,1e-9,began+600)
        restart_error=np.max([abs(vector(a)-vector(b)) for a,b in zip(replay,histories[1][2:])],axis=0)
        result.update(runs=runs,pair_errors=pair.tolist(),restart_errors=restart_error.tolist(),limits=limits.tolist(),passed=all(r['passed'] for r in runs) and bool(np.all(pair<=limits) and np.all(restart_error<=limits)))
    except Exception as error:result['failure']=repr(error)
    result.update(sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()),elapsed_s=time.perf_counter()-began)
    result['passed'] &= result['sources_unchanged'];(output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();raise SystemExit(0 if run(a.output)['passed'] else 1)
