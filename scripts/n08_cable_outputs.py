"""Output-focused fixed-material diagnostic, not a coupled mission claim."""
import argparse,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp,DOP853
from scripts import n08_fixed_material as f,artifact_json

KINDS=('long_line_launch','sag','slack_pickup','abrupt_stop','asymmetric_pull','support_loss')


def fixture(kind,n,ea=250000.,rho=.015,viscosity=0.):
    if kind not in KINDS:raise ValueError('Named engineering subcase required')
    if not np.all(np.isfinite([ea,rho,viscosity])) or ea<=0 or rho<=0 or viscosity<0:raise ValueError('Physical cable input domain')
    L=16. if kind=='long_line_launch' else 8.;added=(164.754012404+rho*(20-L),.8)
    d,o=f.inertia(n,L,rho,added);g=np.zeros(3);external=np.zeros((2,3));fixed=False
    p=np.column_stack((np.linspace(0,L,n+1),np.zeros((n+1,2))));v=np.zeros_like(p)
    if kind=='long_line_launch':v[:,0]=np.linspace(0,17.,n+1);duration=.04
    elif kind=='slack_pickup':p[:,0]*=(L-.1)/L;v[:,0]=np.linspace(0,.35,n+1);duration=.4
    elif kind=='abrupt_stop':
        p[:,0]*=1+1600./ea;external[0,0]=-1600.;v[:,0]=np.linspace(-.5,0.,n+1);fixed=True;duration=.35
    else:
        g=np.array([0.,-9.81,0.]);p,tau=f.equilibrium(n,L,ea,rho,g,(300.,-100.,50.))
        external=np.vstack((-tau[0]-(added[0]+rho*L/(2*n))*g,tau[-1]-(added[1]+rho*L/(2*n))*g));duration=.2
        if kind=='sag':v[:,1]=.001*np.sin(np.pi*np.arange(n+1)/n)
        if kind=='support_loss':external[0]=0.;duration=.3
    origin=np.r_[p.ravel(),v.ravel(),np.zeros(8)]
    return dict(kind=kind,cells=n,length_m=L,ea_N=ea,density_kg_m=rho,viscosity_N_s=viscosity,added_kg=added,
        diagonal=d,off=o,gravity=g,external=external,origin=origin,fixed_last=fixed,duration_s=duration)


def external_at(c,t):
    force=c['external'].copy()
    if c['kind']=='asymmetric_pull':
        u=min(1.,max(0.,t/.02));force[0]+=np.array([100.,0.,100.])*(3*u*u-2*u*u*u)
    return force


def run(c,*,fraction=.2,tolerance=1e-9,budget=600.):
    if not 0<fraction<=.4 or not 1e-12<=tolerance<=1e-6 or not 0<budget<=1800.:raise ValueError('Bounded N08 diagnostic numerics')
    n=c['cells'];h=c['length_m']/n;origin=c['origin'];size=3*(n+1);began=time.perf_counter();calls=0
    def evaluation(t,z):return f.evaluate(z,origin,c['diagonal'],c['off'],h,c['ea_N'],c['viscosity_N_s'],c['gravity'],external_at(c,t),c['fixed_last'])
    initial=evaluation(0.,np.zeros_like(origin));energy0=initial[1]
    initial_ke=.5*np.sum(origin[size:2*size].reshape(n+1,3)*(f.matrix(c['diagonal'],c['off'])@origin[size:2*size].reshape(n+1,3)))
    strain=np.linalg.norm(np.diff(origin[:size].reshape(n+1,3),axis=0),axis=1)/h-1
    scale=max(1.,initial_ke+.5*c['ea_N']*h*float(np.sum(np.maximum(strain,0.)**2)))
    extrema=dict(energy_error_J=0.,endpoint_force_N=[0.,0.],segment_force_N=0.,endpoint_speed_m_s=[0.,0.],maximum_slack_segments=0)
    def audit(t,z):
        dy,E,T,ports=evaluation(t,z);state=origin+z;velocity=state[size:2*size].reshape(n+1,3)
        extrema['energy_error_J']=max(extrema['energy_error_J'],abs(E-energy0-z[-8]+z[-7]))
        extrema['endpoint_force_N']=np.maximum(extrema['endpoint_force_N'],np.linalg.norm(ports,axis=1)).tolist()
        extrema['endpoint_speed_m_s']=np.maximum(extrema['endpoint_speed_m_s'],np.linalg.norm(velocity[[0,-1]],axis=1)).tolist()
        extrema['segment_force_N']=max(extrema['segment_force_N'],float(max(T)))
        extrema['maximum_slack_segments']=max(extrema['maximum_slack_segments'],int(np.sum(T==0.)))
        return dict(time_s=float(t),endpoint_position_m=state[:size].reshape(n+1,3)[[0,-1]].tolist(),endpoint_velocity_m_s=velocity[[0,-1]].tolist(),
            node_position_m=state[:size].reshape(n+1,3).tolist(),node_velocity_m_s=velocity.tolist(),
            endpoint_force_N=ports.tolist(),endpoint_impulse_N_s=z[-6:].reshape(2,3).tolist(),heat_J=float(z[-7]),external_work_J=float(z[-8]))
    def rhs(t,z):
        nonlocal calls
        calls+=1
        if calls%1000==0 and time.perf_counter()-began>budget:raise RuntimeError('N08 fixed-material diagnostic case budget reached')
        return evaluation(t,z)[0]
    class Audited(DOP853):
        def step(self):
            old=self.t;message=super().step()
            if self.status!='failed':
                audit(self.t,self.y)
                if self.t>old:audit((old+self.t)/2,self.dense_output()((old+self.t)/2))
            return message
    acoustic=fraction*h/np.sqrt(c['ea_N']/c['density_kg_m'])
    viscous=np.inf if c['viscosity_N_s']==0 else fraction*c['density_kg_m']*h*h/c['viscosity_N_s']
    times=np.linspace(0.,c['duration_s'],201);audit(0.,np.zeros_like(origin))
    solution=solve_ivp(rhs,(0.,c['duration_s']),np.zeros_like(origin),method=Audited,rtol=tolerance,atol=tolerance*.01,
        max_step=min(acoustic,viscous),t_eval=times)
    rows=[audit(t,z) for t,z in zip(solution.t,solution.y.T)]
    scale=max(scale,max(abs(row['external_work_J']) for row in rows));gate=1e-6+1e-5*scale
    return dict(passed=bool(solution.success and extrema['energy_error_J']<=gate),completed=bool(solution.success),energy_gate_J=gate,
        config={k:v for k,v in c.items() if k not in ('diagonal','off','origin')},extrema=extrema,samples=rows,
        final_nodes_m=(origin[:size]+solution.y[:size,-1]).reshape(n+1,3).tolist(),calls=calls,wall_s=time.perf_counter()-began,
        numerics=dict(fraction=fraction,tolerance=tolerance),
        scope='Fixed-material consistent-inertia decision diagnostic. Aggregate endpoint mass, not a fitted person or harness. No rotor, electrical, payout or receiver-capture outcome predicted.')


def campaign(output,kinds=KINDS,meshes=(1,8,16),ea=250000.,rho=.015,viscosity=0.,fraction=.2,tolerance=1e-9):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True);files=[Path(__file__),Path(f.__file__)]
    sources=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files};before=sources();cases=[]
    for kind in kinds:
        for n in meshes:
            name=f'{kind}-{n}';result=run(fixture(kind,n,ea,rho,viscosity),fraction=fraction,tolerance=tolerance)
            (output/(name+'.json')).write_text(artifact_json.dumps(result),encoding='utf-8');cases.append(dict(name=name,passed=result['passed'],wall_s=result['wall_s'],extrema=result['extrema']))
            print(cases[-1],flush=True)
    report=dict(passed=all(r['passed'] for r in cases) and before==sources(),cases=cases,sources=before,sources_unchanged=before==sources())
    (output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8');return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--kinds',nargs='+',choices=KINDS,default=KINDS);p.add_argument('--meshes',nargs='+',type=int,default=[1,8,16]);p.add_argument('--ea',type=float,default=250000.);p.add_argument('--rho',type=float,default=.015);p.add_argument('--viscosity',type=float,default=0.);p.add_argument('--fraction',type=float,default=.2);p.add_argument('--tolerance',type=float,default=1e-9);args=p.parse_args()
    raise SystemExit(0 if campaign(args.output,args.kinds,args.meshes,args.ea,args.rho,args.viscosity,args.fraction,args.tolerance)['passed'] else 1)
