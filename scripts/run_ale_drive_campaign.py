"""Short actual-current ALE reel campaign, with manual isolation on one clock."""
import argparse,json,hashlib,sys,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ale_reel_drive as j


def case(kind,scale):
    m=j.Model();initial=j.initial(m,speed=0.);y=np.r_[initial,0.];before=j.evaluate(m,initial)[1];start=time.perf_counter();minimum=0.;calls=0
    for begin,end in ((0.,.01),(.01,.02)):
        isolated=kind=='isolation' and begin>=.01;duty=0. if kind=='coast' else -.1 if kind=='retrieve' else .1
        origin=y.copy()
        def rhs(t,increment):
            nonlocal minimum,calls
            calls+=1
            if calls>100000:raise RuntimeError('Declared actual-current campaign budget')
            z=origin+increment;dy,row=j.evaluate(m,z[:-1],duty,connected=not isolated,isolated=isolated);minimum=min(minimum,row['numerical_energy_defect_rate']);return np.r_[dy,row['numerical_energy_defect_rate']]
        solution=solve_ivp(rhs,(begin,end),np.zeros_like(y),rtol=1e-9,atol=1e-11,method='DOP853',max_step=scale*2e-5)
        if not solution.success:raise RuntimeError(solution.message)
        y=origin+solution.y[:,-1]
    after=j.evaluate(m,y[:-1],0.,connected=kind!='isolation',isolated=kind=='isolation')[1]
    return dict(kind=kind,dt_scale=scale,model=asdict(m),final_state=y[:-1].tolist(),numerical_energy_defect=float(y[-1]),minimum_trial_defect_rate=minimum,energy_residual=float(after['accounted']+y[-1]-before['accounted']),momentum_error=float(max(abs(after['momentum']-before['momentum']))),closure_error=float(max(abs(after['closure']))),actual_current=after['actual_current'],rhs_calls=calls,elapsed_s=time.perf_counter()-start)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    paths=[Path(__file__),Path(j.__file__),Path(j.reel.__file__),Path(j.reel.f.__file__),Path(j.reel.storage.__file__),Path(j.geared.__file__),Path('simulation/src/odm_sim/r08_circuit.py'),Path('simulation/src/odm_sim/stage12a2_energy_ports.py')];sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};rows=[]
    paths.append(Path(j.environment_port.__file__));sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    for kind in ('payout','retrieve','coast','isolation'):
        for scale in (1.,.5):rows.append(case(kind,scale));print({k:v for k,v in rows[-1].items() if k not in ('model','final_state')},flush=True)
    refinement=max(float(max(abs(np.array(a['final_state'])-b['final_state']))) for a,b in zip(rows[::2],rows[1::2]))
    checks=dict(refinement=refinement<1e-6,energy=max(abs(r['energy_residual']) for r in rows)<1e-6,momentum=max(r['momentum_error'] for r in rows)<1e-10,closure=max(r['closure_error'] for r in rows)<1e-10,net_defect=min(r['numerical_energy_defect'] for r in rows)>-1e-10,sources_unchanged=sources=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    result=dict(passed=all(checks.values()),checks=checks,refinement_error=refinement,rows=rows,source_manifest=sources,scope='20 ms actual-current, compliant gear and rigid reel coupling; manual isolation at 10 ms. No clutch/brake, automatic BMS events, body rotation or empirical hardware qualification.')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(checks);raise SystemExit(0 if result['passed'] else 1)
