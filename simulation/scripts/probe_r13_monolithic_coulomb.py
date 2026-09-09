"""Bounded six-turn endpoint-Coulomb experiment; no accepted-runtime adoption."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.r13_monolithic_coulomb import step
from simulation.scripts import r13_penalty_jacobian_probe as geometry
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fixture',type=Path,default=ROOT/'simulation/results/r13-prepared-40N-tail-v2/summary.json')
    p.add_argument('--output',type=Path,required=True); p.add_argument('--meshes',type=int,nargs='+',default=[32])
    p.add_argument('--steps',type=float,nargs='+',default=[1e-5,5e-6]); p.add_argument('--duration',type=float,default=.01)
    p.add_argument('--tail-force',type=float,default=40.); p.add_argument('--torque',type=float,default=5.)
    p.add_argument('--root-tolerance',type=float,default=1e-8); p.add_argument('--phase-budget',type=float,default=300.)
    p.add_argument('--warm-start',action='store_true',help='Save/replay the prior contact impulses as a numerical root guess')
    args=p.parse_args()
    if any(not np.isfinite(t) or t<=0 for t in (*args.steps,args.duration,args.root_tolerance,args.phase_budget)) or not np.isfinite(args.torque) or not np.isfinite(args.tail_force) or args.tail_force<0:
        p.error('Finite valid parameters required')
    for dt in args.steps:
        count=round(args.duration/dt)
        if count<1 or abs(count*dt-args.duration)>1e-12: p.error('Duration must contain complete steps')
    if args.output.exists(): p.error('Refusing overwrite')
    raw=args.fixture.read_bytes(); fixtures=json.loads(raw)['rows']
    if not set(args.meshes).issubset({r['mesh'] for r in fixtures}): p.error('Unknown mesh')
    before=manifest(); args.output.mkdir(parents=True); (args.output/'input-fixture.json').write_bytes(raw); rows=[]
    for fixture in fixtures:
        if fixture['mesh'] not in args.meshes: continue
        initial=np.array(fixture['positions']); rest=np.array(fixture['reference_lengths']); mass=np.zeros(len(initial))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        external=np.zeros_like(initial); external[-1]=args.tail_force*(initial[-1]-initial[-2])/np.linalg.norm(initial[-1]-initial[-2])
        model=Model(rest,mass,pinned=(0,),external_forces=external)
        if model.initial_force_residual(initial)>1e-6: raise ValueError('Initial force balance is not prepared')
        def energy(x,v,w):
            return model.energy(np.r_[x.ravel(),v.ravel(),0.,w,0.,0.])+np.sum(external*x)
        for dt in args.steps:
            count=round(args.duration/dt); x=initial.copy(); v=np.zeros_like(x); angle=0.; w=0.; heat=0.; numerical=0.; shaft=0.; work=0.
            e0=energy(x,v,w); trace=[]; failure=None; restart=False; saved=None; start=time.perf_counter(); calls=0; maximum_root=0.; angular_defect=0.
            maximum_tension=0.; maximum_normal=0.; maximum_friction=0.; maximum_angular_defect=0.
            previous=None; failure_witness=None; rejected_attempts=[]
            if count//2==0: saved=(x.copy(),v.copy(),angle,w,heat,numerical,shaft,work,previous)
            def advance(x,v,angle,w,index,deadline,previous):
                torque=args.torque*np.sin(np.pi*((index+1)*dt)/args.duration)**2
                return step(model,x,v,angle,w,dt,torque=torque,tolerance=args.root_tolerance,solver='banded',deadline=deadline,impulse_guess=previous)
            try:
                for index in range(count):
                    result=advance(x,v,angle,w,index,start+args.phase_budget,previous)
                    if result.rejected_root_attempts:
                        rejected_attempts.append(dict(step_index=index,attempts=result.rejected_root_attempts))
                    x,v,angle,w=result.positions,result.velocity,result.angle,result.omega
                    previous=result.impulses.copy() if args.warm_start else None
                    heat+=result.friction_heat_J; numerical+=result.algorithmic_loss_J; shaft+=result.shaft_work_J; work+=result.external_work_J
                    calls+=result.calls; maximum_root=max(maximum_root,result.residual_m_s); angular_defect+=result.axial_angular_defect_Nms
                    maximum_angular_defect=max(maximum_angular_defect,abs(angular_defect))
                    tensions=model.ea*np.maximum(np.linalg.norm(np.diff(x,axis=0),axis=1)/rest-1.,0.)
                    pressures=geometry.evaluate(x,rest,model.ea,model.stiffness,model.radius)[-1]
                    maximum_tension=max(maximum_tension,float(np.max(tensions)))
                    maximum_normal=max(maximum_normal,float(np.max(pressures)))
                    maximum_friction=max(maximum_friction,float(np.max(np.linalg.norm(result.impulses,axis=1)))/dt)
                    defect=energy(x,v,w)-e0+heat+numerical-shaft-work
                    trace.append(dict(time=(index+1)*dt,angle_rad=angle,omega_rad_s=w,heat_J=heat,numerical_loss_J=numerical,
                                      shaft_work_J=shaft,external_work_J=work,energy_defect_J=defect,
                                      maximum_displacement_m=float(np.max(np.linalg.norm(x-initial,axis=1))),
                                      maximum_tension_N=float(np.max(tensions)),maximum_element_normal_force_N=float(np.max(pressures)),
                                      angular_defect_Nms=angular_defect))
                    if abs(defect)>1e-7+1e-4*(abs(shaft)+abs(work)): raise RuntimeError('Monolithic numerical/physical ledger closure failed')
                    if index+1==count//2: saved=(x.copy(),v.copy(),angle,w,heat,numerical,shaft,work,None if previous is None else previous.copy())
                    if index%10==0: (args.output/'progress.json').write_text(dumps(dict(mesh=fixture['mesh'],dt=dt,completed=index+1,total=count,elapsed_s=time.perf_counter()-start)))
                forward=time.perf_counter()-start; replay_start=time.perf_counter(); xx,vv,aa,ww,hh,nn,ss,ee,pp=saved
                for index in range(count//2,count):
                    result=advance(xx,vv,aa,ww,index,replay_start+args.phase_budget,pp)
                    xx,vv,aa,ww=result.positions,result.velocity,result.angle,result.omega
                    pp=result.impulses.copy() if args.warm_start else None
                    hh+=result.friction_heat_J; nn+=result.algorithmic_loss_J; ss+=result.shaft_work_J; ee+=result.external_work_J
                    if index%10==0: (args.output/'progress.json').write_text(dumps(dict(mesh=fixture['mesh'],dt=dt,phase='replay',completed=index+1,total=count,elapsed_s=time.perf_counter()-replay_start)))
                restart=np.array_equal(x,xx) and np.array_equal(v,vv) and (angle,w,heat,numerical,shaft,work)==(aa,ww,hh,nn,ss,ee) and (not args.warm_start or np.array_equal(previous,pp))
            except Exception as exc:
                failure=str(exc); forward=time.perf_counter()-start
                failure_witness=getattr(exc,'witness',None)
            row=dict(mesh=fixture['mesh'],dt=dt,duration=args.duration,root_tolerance_m_s=args.root_tolerance,
                     failure=failure,failure_witness=failure_witness,rejected_root_attempts=rejected_attempts,restart_exact=restart,forward_elapsed_s=forward,total_elapsed_s=time.perf_counter()-start,
                     angle=angle,omega=w,trace=trace,heat_J=heat,numerical_loss_J=numerical,shaft_work_J=shaft,external_work_J=work,
                     numerical_loss_gate=numerical<=1e-7+.01*(abs(shaft)+abs(work)),maximum_root_residual_m_s=maximum_root,
                     accumulated_axial_angular_defect_Nms=angular_defect,maximum_accumulated_angular_defect_Nms=maximum_angular_defect,
                     maximum_tension_N=maximum_tension,maximum_element_normal_force_N=maximum_normal,
                     maximum_element_mean_friction_force_N=maximum_friction,
                     calls=calls,final_positions=x,final_velocity=v,final_impulse_guess=previous)
            rows.append(row); (args.output/'partial.json').write_text(dumps(dict(rows=rows)))
            console={k:v for k,v in row.items() if k not in ('trace','final_positions','final_velocity','final_impulse_guess','failure_witness','rejected_root_attempts')}
            console['rejected_root_attempt_count']=len(rejected_attempts)
            print(dumps(console),flush=True)
    (args.output/'summary.json').write_text(dumps(dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),
        fixture_sha256=hashlib.sha256(raw).hexdigest(),fixture_unchanged=raw==args.fixture.read_bytes(),
        method='monolithic-endpoint-coulomb-discrete-gradient',tail_force_N=args.tail_force,amplitude_Nm=args.torque,warm_start=args.warm_start,
        physical_parameters=dict(ea_N=model.ea,line_normal_stiffness_N_m2=model.stiffness,contact_radius_m=model.radius,
            friction_coefficient=model.mu,rotor_inertia_kg_m2=model.inertia,line_density_kg_m=.015,endpoint_added_mass_kg=.01,
            pinned_nodes=[0],carrier='fixed infinite z-axis cylinder',friction_law='endpoint Coulomb disk, no velocity smoothing',
            forcing='sin-squared torque sampled at step end; constant world tail force along initial trailing element',
            provenance='provisional numerical benchmark inputs, not measured hardware'),
        scope='Fixed carrier numerical experiment. Algorithmic loss is not physical heat; closure does not establish trajectory accuracy or R13 completion.')))


if __name__=='__main__': main()
