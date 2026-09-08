"""Quaternion crossing with actual Coulomb events, work ledgers and restart."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_world_hybrid as m
from simulation.scripts.run_r13d_hybrid import fixture


def trial(dt):
    model,state,config,force=fixture(); s=m.world.from_chart(state.mechanical)
    q=np.array(s.q); v=np.array(s.v); quat=m.world.body.quat_from_axis_angle((0.,0.,1.),np.pi-1e-5)
    r=np.array(m.world.body.quat_matrix(quat)); origin=np.array((.2,-.1,.3)); omega=np.array((0.,0.,.1))
    for k in (0,3,6):
        q[k:k+3]=origin+r@q[k:k+3]
        v[k:k+3]=r@v[k:k+3]+np.cross(omega,q[k:k+3]-origin)
        force[k:k+3]=r@force[k:k+3]
    q[9:13]=quat; v[9:12]=omega; force[9:12]=r@force[9:12]
    state=replace(state,mechanical=replace(s,q=tuple(map(float,q)),v=tuple(map(float,v))))
    initial=m.world.evaluate(model,state.mechanical); trace=[]; failure=None; restored=None
    steps=round(.0004/dt); start=time.perf_counter()
    for i in range(steps+1):
        s=state.mechanical; row=m.world.evaluate(model,s)
        trace.append({'time':s.time,'q':s.q,'v':s.v,'modes':state.modes,'events':len(state.events),
                      'heat':state.friction_heat,'projection_work':state.projection_work,'static_work':state.static_work,
                      'energy_error':row['energy']+state.friction_heat-s.work-s.constraint_work-state.projection_work-state.static_work-initial['energy'],
                      'momentum_error':[float(np.linalg.norm(a-b)) for a,b in zip(initial['momenta'],row['momenta'])],
                      'constraint_gap':row['constraint_gap']})
        if i==steps//2: restored=m.restore(model,config,json.loads(json.dumps(m.snapshot(model,state,config))))
        if i==steps: break
        try: state=m.step(model,state,dt,config,force,event_tolerance=1e-12)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc),'last_returned_time':s.time}; break
    exact=False
    if failure is None:
        for _ in range(steps-steps//2): restored=m.step(model,restored,dt,config,force,event_tolerance=1e-12)
        exact=restored==state
    return {'dt':dt,'elapsed_s':time.perf_counter()-start,'failure':failure,'restart_exact':exact,'trace':trace,'events':state.events}


if __name__=='__main__':
    out=ROOT/'results/r13d-world-orientation'; out.mkdir(parents=True,exist_ok=True)
    hashes=m.sources(); script_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); rows=[]
    for dt in (1e-5,5e-6):
        row=trial(dt); rows.append(row)
        (out/'partial.json').write_text(json.dumps({'rows':rows,'sources':hashes,'script_hash':script_hash},indent=2)+'\n',encoding='utf-8')
        print(json.dumps({k:row[k] for k in ('dt','elapsed_s','failure','restart_exact')}),flush=True)
    complete=all(r['failure'] is None for r in rows)
    change=float(np.max(abs(np.array(rows[0]['trace'][-1]['v'])-rows[1]['trace'][-1]['v'])))
    gates={'complete':complete,'restart_exact':all(r['restart_exact'] for r in rows),
           'pi_crossed':complete and all(r['trace'][0]['q'][9]>0>r['trace'][-1]['q'][9] for r in rows),
           'rotor_stopped':complete and all(abs(r['trace'][-1]['v'][14])<1e-9 for r in rows),
           'events_resolved':complete and all(r['events'] for r in rows),
           'energy_under_1e_8_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-8,
           'momentum_under_1e_7':max(max(t['momentum_error']) for r in rows for t in r['trace'])<1e-7,
           'constraint_under_1e_9_m':max(t['constraint_gap'] for r in rows for t in r['trace'])<1e-9,
           'velocity_refinement_under_1e_7':complete and change<1e-7,
           'sources_unchanged':hashes==m.sources() and script_hash==hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    gates={key:bool(value) for key,value in gates.items()}
    report={'checkpoint':'R13.d unrestricted world orientation','R13_complete':False,'passed':all(gates.values()),'gates':gates,'rows':rows,'velocity_change':change,'sources':hashes,'script_hash':script_hash}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'velocity_change':change}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
