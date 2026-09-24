"""Uncorrected-energy, resolved-geometry motion and genuine slack crossings."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp,DOP853
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import resolved_cable_reference as reference
from scripts import resolved_cable_kernel as kernel
from scripts.run_selected_regression import sources


def run(n,kind,fraction,compiled=False,tolerance=1e-9,incremental=False):
    m,L,masses,y,forces=reference.fixture(n);size=len(y)//2
    duration=1.2
    if kind=='in-plane':
        y[size:]=(.001*np.sin(np.pi*np.arange(n+1)/n)[:,None]*np.array([0.,1.,0.])).ravel()
    else:
        m,L,masses,y,forces=reference.fixture(n,gravity=(0.,0.,0.),traction=(10.,0.,0.),length=1.)
        forces[-1]=0.;duration=.1
        if kind=='release':y[size+3*n]=-.1
        else:
            forces[:]=0.;y[:size]=np.column_stack((np.linspace(0,.999,n+1),np.zeros((n+1,2)))).ravel();y[size+3*n]=.1
    initial=reference.evaluate(m,L,masses,y,forces)[1]
    net=initial['mass']*np.array(m.gravity)+forces.sum(axis=0)
    node_mass=np.full(n+1,m.rho*L/n);node_mass[[0,-1]]/=2;node_mass[[0,-1]]+=masses
    gravity=np.array(m.gravity)
    origin=np.r_[y,0.,np.zeros(3)]
    if incremental:kernel.increment_rhs(np.zeros_like(origin),origin,node_mass,L/n,m.ea,gravity,forces)
    elif compiled:kernel.rhs(origin,node_mass,L/n,m.ea,gravity,forces)
    start=time.perf_counter();calls=0
    def rhs(t,z):
        nonlocal calls
        calls+=1
        if time.perf_counter()-start>180:raise RuntimeError('Resolved reference campaign wall budget')
        if incremental:return kernel.increment_rhs(z,origin,node_mass,L/n,m.ea,gravity,forces)
        if compiled:return kernel.rhs(z,node_mass,L/n,m.ea,gravity,forces)
        dy,row=reference.evaluate(m,L,masses,z[:2*size],forces)
        positions=z[:size].reshape(n+1,3)
        ext=node_mass[:,None]*np.array(m.gravity);ext[[0,-1]]+=forces
        return np.r_[dy,row['work'],np.sum(np.cross(positions,ext),axis=0)]
    events=[]
    for i in range(n if kind!='in-plane' else 0):
        def crossing(t,z,i=i):
            edge=z[3*(i+1):3*(i+2)]-z[3*i:3*(i+1)]
            if incremental:edge=edge+(origin[3*(i+1):3*(i+2)]-origin[3*i:3*(i+1)])
            return np.linalg.norm(edge)/(L/n)-1
        crossing.direction=0;crossing.terminal=False;events.append(crossing)
    snapshots=[]
    sample_times=np.linspace(0,duration,201)
    def audit(t,z):
        if incremental:z=z+origin
        row=reference.evaluate(m,L,masses,z[:2*size],forces)[1]
        snapshots.append(dict(time_s=float(t),energy_error_J=float(row['energy']-z[-4]-initial['energy']),
            momentum_error=float(np.linalg.norm(row['momentum']-initial['momentum']-t*net)),
            angular_error=float(np.linalg.norm(row['angular_momentum']-initial['angular_momentum']-z[-3:])),
            minimum_strain=float(min(row['strain'])),maximum_strain=float(max(row['strain'])),
            slack_segments=int(sum(row['strain']<0)),maximum_speed=float(max(np.linalg.norm(z[size:2*size].reshape(-1,3),axis=1)))))
    class AuditedDOP853(DOP853):
        def step(self):
            message=super().step()
            if self.status!='failed':audit(self.t,self.y)
            return message
    # Keep accepted-step diagnostics but not every dense-output polynomial.
    solution=solve_ivp(rhs,(0,duration),np.zeros_like(origin) if incremental else origin,method=AuditedDOP853,rtol=tolerance,atol=tolerance*.001,
        max_step=fraction*(L/n)/np.sqrt(m.ea/m.rho),t_eval=sample_times,dense_output=False,events=events)
    if not solution.success:raise RuntimeError(solution.message)
    for t,z in zip(solution.t,solution.y.T):audit(t,z)
    snapshots.sort(key=lambda row:row['time_s'])
    maximum=lambda k:max(abs(s[k]) for s in snapshots)
    crossings=[dict(segment=i,times_s=list(map(float,t))) for i,t in enumerate(solution.t_events or []) if len(t)]
    transition=True if kind=='in-plane' else bool(crossings) and (max(s['slack_segments'] for s in snapshots)>0) and max(s['maximum_strain'] for s in snapshots)>0
    gates=dict(completion=solution.success,energy=maximum('energy_error_J')<1e-9,momentum=maximum('momentum_error')<1e-9,
        angular=maximum('angular_error')<1e-9,transition_observed=transition)
    if kind=='in-plane':gates['bounded_speed']=maximum('maximum_speed')<.01
    sampled=solution.y+origin[:,None] if incremental else solution.y
    return dict(passed=all(gates.values()),gates=gates,cells=n,kind=kind,duration_s=duration,acoustic_step_fraction=fraction,
        maxima={k:maximum(k) for k in ('energy_error_J','momentum_error','angular_error','maximum_speed')},
        crossing_events=crossings,maximum_slack_segments=max(s['slack_segments'] for s in snapshots),calls=calls,wall_s=time.perf_counter()-start,
        sample_times_s=sample_times.tolist(),sample_states=sampled[:2*size].T.tolist(),audits=snapshots,compiled=compiled,tolerance=tolerance,incremental=incremental,
        scope='Resolved fixed-material cable with endpoint masses, external work only; no defect correction. Not reel/person integration.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--tight-extra',action='store_true');p.add_argument('--increment-retension',action='store_true');p.add_argument('--increment-refined',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);before=sources();rows=[]
    cases=((64,'in-plane',.4),(128,'in-plane',.4),(16,'release',.4),(16,'release',.2),(16,'retension',.4),(16,'retension',.2)) if a.tight_extra else ((8,'in-plane',.4),(16,'in-plane',.4),(32,'in-plane',.4),(16,'in-plane',.2),(16,'release',.4),(16,'release',.2),(16,'retension',.4),(16,'retension',.2))
    if a.increment_retension:cases=((16,'retension',.4),(16,'retension',.2))
    if a.increment_refined:cases=((16,'retension',.1),(16,'retension',.05),(16,'retension',.025))
    for n,kind,fraction in cases:
        name=f'{kind}-{n}-{fraction}.json'
        result=run(n,kind,fraction,compiled=a.tight_extra or a.increment_retension or a.increment_refined,tolerance=3e-14 if a.increment_refined else (1e-12 if a.increment_retension else (1e-11 if a.tight_extra and kind!='in-plane' else 1e-9)),incremental=a.increment_retension or a.increment_refined);(a.output/name).write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
        row=dict(file=name,**{k:v for k,v in result.items() if k not in ('sample_states','sample_times_s','audits')});rows.append(row)
        print({k:v for k,v in row.items() if k!='crossing_events'},flush=True)
    report=dict(passed=all(r['passed'] for r in rows) and before==sources(),cases=rows,source_manifest=before,sources_unchanged=before==sources())
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
