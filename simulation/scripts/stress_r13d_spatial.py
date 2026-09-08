"""Stronger closed-spatial reference cases, with failed domains preserved."""
from dataclasses import replace
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_spatial_ale as m


def trial(dt,order=8,speed=1.5,duration=.02):
    arc=.05*np.pi/2/1.04; model=m.Model(length=float(2+arc),quadrature_order=order)
    q=np.array((.075,-1.04,0.,0.,0.,0.,-1.04,.05,.025,0.,0.,0.,1.,1+arc,0.))
    v=np.zeros(15); v[12:14]=speed; v[9:12]=(.2,-.1,.3); v[:3]=(-.5,.3,.2)
    s=m.State(tuple(map(float,q)),tuple(map(float,v))); initial=m.evaluate(model,s,check_contact=False)
    start=time.perf_counter(); error=linear=angular=0.; normal=initial['minimum_normal_per_length']; trace=[]; failure=None
    for i in range(round(duration/dt)+1):
        row=m.evaluate(model,s,check_contact=False); error=max(error,abs(row['energy']-s.work-initial['energy']))
        dp=[float(np.linalg.norm(b-a)) for a,b in zip(initial['momenta'],row['momenta'])]
        linear=max(linear,dp[0]); angular=max(angular,dp[1]); normal=min(normal,row['minimum_normal_per_length'])
        if i%max(1,round(.0005/dt))==0: trace.append({'time':s.time,'q':s.q,'v':s.v,'energy_error':row['energy']-initial['energy'],'normal':row['minimum_normal_per_length']})
        if i==round(duration/dt): break
        try: s=m.step(model,s,dt)
        except m.EnergyError as exc:
            failure={'reason':str(exc),'last_valid_time':s.time,'trial_end_time':s.time+dt}; break
    return {'dt':dt,'quadrature_order':order,'transfer_speed':speed,'duration':duration,'elapsed_s':time.perf_counter()-start,
            'energy_error':error,'linear_error':linear,'angular_error':angular,'minimum_normal':normal,
            'final_q':s.q,'final_v':s.v,'failure':failure,'trace':trace,'configuration':vars(model)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,default=ROOT/'results/r13d-spatial-stress-resolved')
    out=parser.parse_args().output; out.mkdir(parents=True,exist_ok=True)
    paths=(Path(__file__),ROOT/'src/odm_sim/r13_spatial_ale.py',ROOT/'src/odm_sim/r13_taut_quadrature.py')
    hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rows=[]
    for dt in (1e-4,5e-5,2.5e-5):
        rows.append(trial(dt)); print(json.dumps({k:v for k,v in rows[-1].items() if k not in ('trace','configuration','final_q','final_v')}),flush=True)
    quadrature=trial(5e-5,16); fast=trial(5e-5,speed=10.,duration=.001)
    changes=[float(np.max(abs(np.array(a['final_v'])-np.array(b['final_v'])))) for a,b in zip(rows,rows[1:])]
    quad_change=float(np.max(abs(np.array(rows[1]['final_v'])-np.array(quadrature['final_v']))))
    gates={'no_unexpected_domain_failure':all(r['failure'] is None for r in (*rows,quadrature)),
           'energy_under_1e_7_J':max(r['energy_error'] for r in rows)<1e-7,
           'momentum_under_1e_8':max(max(r['linear_error'],r['angular_error']) for r in rows)<1e-8,
           'refinement':changes[-1]<max(1e-10,changes[0]*.25),
           'quadrature_under_1e_6_m_s':quad_change<1e-6,
           'fast_flow_contact_loss_detected':fast['failure'] is not None and 'unilateral' in fast['failure']['reason'],
           'sources_unchanged':hashes=={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    report={'checkpoint':'R13.d spatial stress reference only','R13_complete':False,'gates':gates,'passed':all(gates.values()),'rows':rows,
            'quadrature':quadrature,'fast_flow_failure':fast,'velocity_changes':changes,'quadrature_velocity_change':quad_change,'sources':hashes}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('rows','quadrature','fast_flow_failure','sources')}),flush=True)
    raise SystemExit(0 if report['passed'] else 1)
