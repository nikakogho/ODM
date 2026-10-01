"""Bounded local floating elastic dynamics with explicit linearization checks.

Midpoint solutions are compared at half step and against expm. The actual
nonlinear strap law is checked at every observation; leaving the all-taut
linearization is a retained failure, not permission to simulate compression.
This does not implement launch, spool rotation, capture or control.
"""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from scipy.linalg import expm
from scripts import artifact_json
from work import n11_coupled_static as coupled,n11_floating_modes as floating


def propagate(M,K,D,seed,h,count,restart_at=None):
    n=len(M);A=np.block([[np.zeros((n,n)),np.eye(n)],[-np.linalg.solve(M,K),-np.linalg.solve(M,D)]])
    operator=np.linalg.solve(np.eye(2*n)-.5*h*A,np.eye(2*n)+.5*h*A);y=np.array(seed);heat=0.;rows=[y.copy()];saved=None;replay=None
    stride=round(.01/h)
    for j in range(count):
        before=y;y=operator@y;mid=.5*(before[n:]+y[n:]);heat+=h*(mid@D@mid)
        if (j+1)%stride==0:rows.append(y.copy())
        if restart_at is not None and j+1==restart_at:saved=(y.copy(),heat,j+1)
    if saved is not None:
        other,other_heat,j=saved
        for _ in range(j,count):
            before=other;other=operator@other;mid=.5*(before[n:]+other[n:]);other_heat+=h*(mid@D@mid)
        replay=bool(np.array_equal(other,y) and other_heat==heat)
    return dict(final=y,heat_J=heat,rows=np.array(rows),replay_exact=replay),A


def run(source,equilibrium,output):
    if output.exists():raise ValueError('Fresh local release required')
    c=json.loads((source/'input.json').read_bytes());d=json.loads((source/'design.json').read_bytes());m=coupled.Model(c,d,json.loads(coupled.route.DETAIL.read_bytes()),1e8,1e6);r=m.solve()
    supplied=json.loads(equilibrium.read_bytes())
    if not supplied['passed'] or not np.allclose(r['unknowns'],supplied['unknowns'],atol=1e-10,rtol=0):raise ValueError('Unchanged passing finite-interface equilibrium required')
    model=floating.Model(m,r);linear=model.linearize();M,K,D=[linear[k] for k in ('mass','stiffness','damping')];n=len(M)
    if not linear['passed']:raise ValueError('Passing local equilibrium/tangent required')
    paths=(source/'input.json',source/'design.json',equilibrium,Path(__file__),Path(floating.__file__),Path(coupled.__file__))
    before={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};output.mkdir(parents=True);cases={}
    for name,coordinate,speed in [('small_sideways',0,.0001),('small_roll',5,.0001),('sideways_5cm_s',0,.05),('roll_0_1rad_s',5,.1)]:
        seed=np.zeros(2*n);seed[n+coordinate]=speed;E0=.5*seed[n:]@M@seed[n:];pair=[]
        for label,h in [('normal',.0001),('tight',.00005)]:
            count=round(1./h);result,A=propagate(M,K,D,seed,h,count,restart_at=count//2);observations=[]
            for j,y in enumerate(result['rows']):
                q,v=y[:n],y[n:];actual=model.evaluate(q,False);force_error=actual['force']+K@q
                observations.append(dict(time_s=j*.01,minimum_strap_N=min(actual['tensions']),maximum_strap_N=max(actual['tensions']),
                    slack_count=int(sum(actual['extensions']<=0)),force_linearization_error_N=float(max(abs(force_error))),
                    maximum_carrier_rotation_rad=float(np.linalg.norm(q[3:6])),maximum_person_rotation_rad=float(np.linalg.norm(q[9:12]))))
            y=result['final'];energy=.5*y[:n]@K@y[:n]+.5*y[n:]@M@y[n:]+result['heat_J'];oracle=expm(A)@seed
            result.update(observations=observations,initial_energy_J=E0,energy_balance_error_J=abs(energy-E0),
                exact_linear_oracle_error=float(max(abs(y-oracle))),step_s=h)
            pair.append(result)
        dq=float(max(abs(pair[0]['rows'][:,:n]-pair[1]['rows'][:,:n]).flat));dv=float(max(abs(pair[0]['rows'][:,n:]-pair[1]['rows'][:,n:]).flat))
        checks=dict(step_pair=dq<1e-5 and dv<1e-3,replay=all(p['replay_exact'] for p in pair),energy=all(p['energy_balance_error_J']<1e-7 for p in pair),
            within_taut_linearization=all(o['slack_count']==0 for p in pair for o in p['observations']),
            force_linearization=all(o['force_linearization_error_N']<1. for p in pair for o in p['observations']))
        cases[name]=dict(checks=checks,passed=all(checks.values()),maximum_coordinate_pair_difference=dq,maximum_rate_pair_difference=dv,
            maximum_force_error_N=max(o['force_linearization_error_N'] for p in pair for o in p['observations']),
            maximum_slack_count=max(o['slack_count'] for p in pair for o in p['observations']),
            oracle_errors=[p['exact_linear_oracle_error'] for p in pair])
        for label,value in zip(('normal','tight'),pair):(output/(name+'-'+label+'.json')).write_text(artifact_json.dumps(value),encoding='utf-8')
        print(dict(case=name,**cases[name]),flush=True)
    after={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result=dict(scope=__doc__,cases=cases,all_requested_disturbances_passed=all(c['passed'] for c in cases.values()),
        sources_unchanged=before==after,source_hashes=before,full_mission_admitted=False,
        limits='Linearized dynamics about a fixed-length finite-interface equilibrium; nonlinear force/tautness checks detect exit, not repair it. 10 ms observation grid; no continuous collision claim.')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--equilibrium',type=Path,required=True);p.add_argument('--output',type=Path,required=True);x=p.parse_args();run(x.source,x.equilibrium,x.output)
