"""Evolving brake/rope stop with mode events, refinement and full restart."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_hybrid_restart as restart
m=restart.hybrid; chain=m.contact.sliding.chain


def fixture():
    storage=chain.winding.Helix(density=.2); stored=4*np.pi*storage.arc_per_radian; feed=.3/1.02; arc=.05*np.pi/2/1.02
    cable=chain.spatial.Model(length=float(stored+feed+arc+1.),density=.2,rotor_inertia=.0001)
    p,_=chain.winding.point(storage,float(stored)); model=chain.Model(cable,storage,storage_offset=(.05-storage.radius,-.3,float(-p[2])))
    q=np.zeros(17); q[6:9]=(-1.02,.05,0.); q[12]=stored+feed; q[13]=q[12]+arc; q[15]=stored; q[16]=-4*np.pi
    s=chain.consistent_state(model,q); model,s=chain.refine_arc(model,s,2); base=chain.evaluate(model,s)
    force=-base['mass']@base['acceleration']; force[12]-=.1; force[13]-=.1
    v=np.zeros(len(s.q)); v[14]=2.; s=chain.consistent_state(model,s.q,v)
    return model,m.State(s),m.contact.Contact(mu_static=.5,mu_kinetic=.3,brake_torque=1.),force


def trial(dt,event_tolerance=1e-10):
    model,state,config,force=fixture(); start=time.perf_counter(); initial=chain.evaluate(model,state.mechanical); trace=[]; failure=None; midpoint=None
    steps=round(.0004/dt)
    for i in range(steps+1):
        row=chain.evaluate(model,state.mechanical); s=state.mechanical
        trace.append({'time':s.time,'q':s.q,'v':s.v,'friction_heat':state.friction_heat,'projection_work':state.projection_work,'static_work':state.static_work,
                      'energy_error':row['energy']+state.friction_heat-s.work-s.constraint_work-state.projection_work-state.static_work-initial['energy'],
                      'constraint_gap':row['constraint_gap'],'constraint_speed':row['constraint_speed'],
                      'momentum_errors':[float(np.linalg.norm(a-b)) for a,b in zip(initial['momenta'],row['momenta'])],
                      'modes':state.modes,'event_count':len(state.events)})
        if i==steps//2: midpoint=restart.restore(model,config,json.loads(json.dumps(restart.snapshot(model,state,config))))
        if i==steps: break
        try: state=m.step(model,state,dt,config,force,event_tolerance=event_tolerance)
        except Exception as exc:
            failure={'type':type(exc).__name__,'reason':str(exc),'last_returned_time':state.mechanical.time}; break
    same=False
    if failure is None:
        resumed=midpoint
        for _ in range(steps-steps//2): resumed=m.step(model,resumed,dt,config,force,event_tolerance=event_tolerance)
        same=resumed==state
    return {'dt':dt,'event_tolerance':event_tolerance,'elapsed_s':time.perf_counter()-start,'trace':trace,'failure':failure,'events':state.events,'restart_exact':same}


if __name__=='__main__':
    out=ROOT/'results/r13d-hybrid'; out.mkdir(parents=True,exist_ok=True)
    hashes=restart.sources(); script_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(); rows=[]
    for dt in (2e-5,1e-5,5e-6):
        rows.append(trial(dt)); row=rows[-1]
        print(json.dumps({'dt':dt,'elapsed_s':row['elapsed_s'],'failure':row['failure'],'events':len(row['events']),'restart_exact':row['restart_exact']}),flush=True)
        (out/'partial.json').write_text(json.dumps({'rows':rows,'sources':hashes,'script_hash':script_hash},indent=2)+'\n',encoding='utf-8')
    complete=all(r['failure'] is None for r in rows)
    changes=[float(np.max(abs(np.array(a['trace'][-1]['v'])-np.array(b['trace'][-1]['v'])))) for a,b in zip(rows,rows[1:])]
    gates={'complete':complete,'rotor_stopped':complete and max(abs(r['trace'][-1]['v'][14]) for r in rows)<1e-9,
           'energy_under_1e_9_J':max(abs(t['energy_error']) for r in rows for t in r['trace'])<1e-9,
           'momentum_under_1e_8':max(max(t['momentum_errors']) for r in rows for t in r['trace'])<1e-8,
           'projection_work_under_1e_12_J':max(abs(t['projection_work']) for r in rows for t in r['trace'])<1e-12,
           'static_work_under_1e_12_J':max(abs(t['static_work']) for r in rows for t in r['trace'])<1e-12,
           'constraint_gap_under_1e_9_m':max(t['constraint_gap'] for r in rows for t in r['trace'])<1e-9,
           'restart_exact':all(r['restart_exact'] for r in rows),
           'refinement':complete and changes[-1]<max(1e-7,changes[0]*.6),
           'events_localized':complete and all(r['events'] for r in rows) and max(e['bracket_end']-e['time'] for r in rows for e in r['events'])<1.01e-10,
           'sources_unchanged':hashes==restart.sources() and script_hash==hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report={'checkpoint':'R13.d evolving hybrid traction reference','R13_complete':False,'gates':gates,'passed':all(gates.values()),'rows':rows,'velocity_changes':changes,'sources':hashes,'script_hash':script_hash}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'velocity_changes':changes}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
