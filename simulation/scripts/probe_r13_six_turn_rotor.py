"""Six-turn fixed-carrier rotor/cable torque-response campaign."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_rotating_implicit_step as model
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--method',choices=('regularized','proximal','conic-proximal','discrete-gradient','adaptive-discrete-gradient'),default='regularized')
    p.add_argument('--torques',type=float,nargs='+',default=[5.,-5.]); p.add_argument('--timesteps',type=float,nargs='+',default=[.0005,.00025])
    p.add_argument('--fixture',type=Path,default=ROOT/'simulation/results/r13-capstan-refined-leads/summary.json')
    p.add_argument('--duration',type=float,default=.01); p.add_argument('--case-budget',type=float,default=120.); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite six-turn rotor evidence')
    a.output.mkdir(parents=True); source_before=manifest(); source=a.fixture; fixtures=json.loads(source.read_text())['rows']; rows=[]
    from simulation.scripts import r13_proximal_rotor_step as proximal
    for fixture in fixtures:
        for amplitude in a.torques:
            for dt0 in a.timesteps:
                x=np.array(fixture['positions']); initial=x.copy(); v=np.zeros_like(x); rest=np.array(fixture['reference_lengths']); inertia=.002
                mass=np.zeros(len(x)); mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
                count=round(a.duration/dt0); dt=a.duration/count; angle=0.; omega=0.; heat=0.; work=0.; quadrature=0.; saved=None; trace=[]; failure=None; restart=False
                initial_energy=sum(model.base.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3]); start=time.perf_counter()
                def advance(xx,vv,aa,ww,index):
                    torque=amplitude*np.sin(np.pi*(index+.5)*dt/a.duration)**2
                    if a.method!='regularized':
                        if a.method=='adaptive-discrete-gradient':
                            result,attempts=proximal.adaptive_step(xx,vv,aa,ww,rest,mass,inertia,2.5e6,1e9,.0325,.2,np.zeros_like(xx),torque,dt,pinned=(0,len(xx)-1),oracle=True,discrete_gradient=True)
                            return (*result,attempts),torque
                        result=proximal.step(xx,vv,aa,ww,rest,mass,inertia,2.5e6,1e9,.0325,.2,np.zeros_like(xx),torque,dt,pinned=(0,len(xx)-1),oracle=a.method!='proximal',discrete_gradient=a.method=='discrete-gradient')
                        return (*result,0),torque
                    return model.step(xx,vv,aa,ww,rest,mass,inertia,2.5e6,1e9,.0325,.2,1e-6,np.zeros_like(xx),torque,dt,pinned=(0,len(xx)-1)),torque
                try:
                    for index in range(count):
                        before=angle; result,torque=advance(x,v,angle,omega,index); x,v,angle,omega,h,q,r,it,calls=result
                        heat+=h; work+=torque*(angle-before); quadrature+=q
                        energy=sum(model.base.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*np.sum(mass[:,None]*v*v)+.5*inertia*omega**2
                        trace.append({'time':(index+1)*dt,'angle_rad':angle,'omega_rad_s':omega,'torque_Nm':torque,
                            'maximum_displacement_m':float(np.max(np.linalg.norm(x-initial,axis=1))),'heat_J':heat,'shaft_work_J':work,
                            'energy_closure_J':energy+heat-work-initial_energy,'quadrature_J':quadrature,'force_residual_N_equivalent':r,'iterations':it,'calls':calls})
                        if abs(energy+heat-work-initial_energy)>1e-7+1e-4*abs(work):
                            raise RuntimeError('Physical energy-closure gate failed; quadrature ledger is not physical energy')
                        if index+1==count//2: saved=(x.copy(),v.copy(),angle,omega,heat,work)
                        if (index+1)%20==0 or index+1==count:
                            (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'amplitude_Nm':amplitude,'dt':dt,'phase':'forward','completed_steps':index+1,'total_steps':count,'elapsed_s':time.perf_counter()-start}))
                        if time.perf_counter()-start>a.case_budget: raise RuntimeError('Case time budget exceeded; not a completed result')
                    elapsed=time.perf_counter()-start; xr,vr,ar,wr,hr,workr=saved
                    for index in range(count//2,count):
                        oldangle=ar; result,torque=advance(xr,vr,ar,wr,index); xr,vr,ar,wr,h,*_=result; hr+=h; workr+=torque*(ar-oldangle)
                        if (index+1)%20==0 or index+1==count:
                            (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'amplitude_Nm':amplitude,'dt':dt,'phase':'restart','completed_steps':index+1-count//2,'total_steps':count-count//2,'elapsed_s':time.perf_counter()-start}))
                    restart=np.array_equal(x,xr) and np.array_equal(v,vr) and angle==ar and omega==wr and heat==hr and work==workr
                except Exception as exc:
                    failure=str(exc); elapsed=time.perf_counter()-start
                    if hasattr(exc,'witness'):
                        (a.output/f'failure-witness-{len(rows)}.json').write_text(dumps(exc.witness))
                row={'mesh':fixture['mesh'],'amplitude_Nm':amplitude,'dt':dt,'duration':a.duration,'elapsed_with_possible_JIT_s':elapsed,
                    'failure':failure,'restart_exact':restart,'trace':trace,'final_positions':x,'final_velocity':v,'angle':angle,'omega':omega}
                rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('trace','final_positions','final_velocity')}),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'source_manifest':source_before,'sources_unchanged':source_before==manifest(),'method':a.method,
        'residual_units':'N force residual' if a.method=='regularized' else 'm/s projected impulse certificate',
        'selected_kernel_sha256':hashlib.sha256(Path(model.__file__ if a.method=='regularized' else proximal.__file__).read_bytes()).hexdigest(),
        'model_sha256':hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest(),'friction_sha256':hashlib.sha256(Path(model.friction.__file__).read_bytes()).hexdigest(),
        'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Six turns, refined fixed-end leads, evolving rotor on fixed carrier. No gearbox, battery, storage or supported body.'}))
