"""Experimental banded implicit reference with separately reported numerical loss.

Three-point average-vector-field quadrature for conservative forces; backward
velocity update and regularized Coulomb friction. No production integration.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from numba import njit
from scipy.linalg import solve_banded
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest
from simulation.scripts import r13_penalty_jacobian_probe as derivatives


@njit(cache=False)
def forces(old,delta,rest,mass,ea,stiffness,radius,mu,epsilon,dt):
    average=np.zeros_like(old)
    for node,weight in ((.1127016653792583,5./18),(.5,4./9),(.8872983346207417,5./18)):
        f,_,_,_,_,_=derivatives.evaluate(old+node*delta,rest,ea,stiffness,radius); average+=weight*f
    _,_,_,n,t,N=derivatives.evaluate(old+.5*delta,rest,ea,stiffness,radius)
    friction=np.zeros_like(old); heat=0.
    for i in range(len(rest)):
        velocity=((1-t[i])*delta[i]+t[i]*delta[i+1])/dt
        tangent=velocity-derivatives.dot(velocity,n[i])*n[i]; speed2=derivatives.dot(tangent,tangent)
        f=-mu*N[i]*tangent/np.sqrt(speed2+epsilon**2)
        friction[i]+=(1-t[i])*f; friction[i+1]+=t[i]*f
        heat+=mu*N[i]*speed2/np.sqrt(speed2+epsilon**2)*dt
    return average,friction,heat


def step(old,velocity,rest,mass,ea,stiffness,radius,mu,epsilon,external,dt,pinned=(),theta=1.,force_tolerance=1e-5):
    if not .5<=theta<=1.: raise ValueError('theta must lie in [0.5, 1]')
    if not np.isfinite(dt) or dt<=0: raise ValueError('positive finite timestep required')
    if not np.isfinite(epsilon) or epsilon<=0: raise ValueError('positive finite friction regularization required')
    if not np.isfinite(force_tolerance) or force_tolerance<=0: raise ValueError('positive finite force tolerance required')
    if any(i<0 or i>=len(old) or int(i)!=i for i in pinned): raise ValueError('invalid pinned node')
    if any(np.any(velocity[i]!=0) for i in pinned): raise ValueError('pinned node must have zero initial velocity')
    shape=old.shape; delta=dt*velocity.copy(); count=old.size
    scale=mass/(theta*dt**2)
    scale=scale.copy(); scale[:-1]+=ea/rest+stiffness*rest; scale[1:]+=ea/rest+stiffness*rest
    scale=np.repeat(scale,3)
    fixed=np.array([3*i+j for i in pinned for j in range(3)],dtype=int)
    delta.ravel()[fixed]=0.; scale[fixed]=1.
    phases=sorted(set((max(epsilon,1e-3),max(epsilon,1e-4),max(epsilon,1e-5),epsilon)),reverse=True)
    phase=0; current_epsilon=phases[0]
    def residual(d):
        d=d.reshape(shape); f,friction,_=forces(old,d,rest,mass,ea,stiffness,radius,mu,current_epsilon,dt)
        result=(mass[:,None]*(d-dt*velocity)/(theta*dt**2)-f-friction-external).ravel()
        result[fixed]=d.ravel()[fixed]
        return result
    calls=0
    for iteration in range(240):
        r=residual(delta); calls+=1; error=float(max(abs(r)))
        if error<force_tolerance:
            if phase==len(phases)-1: break
            phase+=1; current_epsilon=phases[phase]; continue
        # Block-neighbor sparsity: nine colors cover all coordinate columns.
        jac=np.zeros((11,count)); flat=delta.ravel()
        for node,weight in ((.1127016653792583,5./18),(.5,4./9),(.8872983346207417,5./18)):
            jac-=node*weight*derivatives.conservative(old+node*delta,rest,ea,stiffness,radius)
        jac-=derivatives.friction(old,delta,rest,stiffness,radius,mu,current_epsilon,dt)
        jac[5]+=np.repeat(mass/(theta*dt**2),3)
        for row in fixed:
            for column in range(max(0,row-5),min(count,row+6)): jac[5+row-column,column]=1. if row==column else 0.
        for offset in range(-5,6):
            columns=np.arange(max(0,-offset),min(count,count-offset))
            jac[5+offset,columns]/=scale[columns+offset]
        correction=solve_banded((5,5),jac,-r/scale,check_finite=True)
        correction[fixed]=0.
        objective=float(np.linalg.norm(r/scale)); factor=1.
        for _ in range(25):
            proposal=flat+factor*correction
            proposal[fixed]=0.
            trial=residual(proposal); calls+=1
            if np.linalg.norm(trial/scale)<objective: delta=proposal.reshape(shape); break
            factor*=.5
        else: raise RuntimeError(f'Newton line search failed: force residual {error:.6g} N')
    else: raise RuntimeError(f'Newton iteration budget exceeded: force residual {error:.6g} N')
    new=old+delta; new_velocity=(delta/dt-(1-theta)*velocity)/theta
    f,friction,heat=forces(old,delta,rest,mass,ea,stiffness,radius,mu,epsilon,dt)
    before=contact.evaluate(old,rest,ea,stiffness,radius); after=contact.evaluate(new,rest,ea,stiffness,radius)
    quadrature_error=after[1]+after[2]-before[1]-before[2]+np.sum(f*delta)
    numerical_loss=(theta-.5)*np.sum(mass[:,None]*(new_velocity-velocity)**2)
    return new,new_velocity,heat,numerical_loss,quadrature_error,error,iteration+1,calls


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--duration',type=float,default=1e-5)
    p.add_argument('--theta',type=float,default=1.)
    p.add_argument('--timesteps',type=float,nargs='+',default=[1e-6,5e-7])
    p.add_argument('--meshes',type=int,nargs='+',default=[32,64])
    p.add_argument('--epsilon',type=float,default=1e-6)
    p.add_argument('--case-budget',type=float,default=45.)
    a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite implicit probe')
    out.mkdir(parents=True); before=manifest(); rows=[]
    for mesh in a.meshes:
        source=ROOT/f'simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-{mesh}-initial.json'; fixture=json.loads(source.read_text()); c=fixture['cable']
        rest=np.array(c['reference_lengths']); mass=np.array(c['payload_masses']); mass[:-1]+=.5*c['density']*rest; mass[1:]+=.5*c['density']*rest
        initial=np.array(c['points']); external=np.array(fixture['external_force'])
        for dt0 in a.timesteps:
            count=int(np.ceil(a.duration/dt0)); dt=a.duration/count; x=initial.copy(); v=np.zeros_like(x); heat=0.; loss=0.; qerror=0.; trace=[]
            args=(rest,mass,c['ea'],1e9,.0325,.2,a.epsilon,external,dt)
            initial_energy=sum(contact.evaluate(x,rest,c['ea'],1e9,.0325)[1:3])
            forces(x,np.zeros_like(x),*args[:7],args[-1])  # compile before timing
            derivatives.conservative(x,rest,c['ea'],1e9,.0325)
            derivatives.friction(x,np.zeros_like(x),rest,1e9,.0325,.2,1e-6,dt)
            start=time.perf_counter(); failure=None; saved=None; restart_exact=False
            try:
                for index in range(count):
                    x,v,h,l,q,r,it,calls=step(x,v,*args,theta=a.theta); heat+=h; loss+=l; qerror+=q
                    trace.append({'time':(index+1)*dt,'speed':float(max(np.linalg.norm(v,axis=1))),'heat':heat,'numerical_kinetic_loss':loss,
                                  'quadrature_error':qerror,'force_residual_N':r,'iterations':it,'force_calls':calls})
                    if index+1==count//2: saved=(x.copy(),v.copy())
                    if time.perf_counter()-start>a.case_budget: raise RuntimeError(f'{a.case_budget}-second case budget exceeded')
                elapsed=time.perf_counter()-start
                if saved is not None:
                    xr,vr=saved
                    for _ in range(count-count//2): xr,vr,*_=step(xr,vr,*args,theta=a.theta)
                    restart_exact=np.array_equal(x,xr) and np.array_equal(v,vr)
            except Exception as exc: failure=str(exc)
            final_energy=.5*np.sum(mass[:,None]*v*v)+sum(contact.evaluate(x,rest,c['ea'],1e9,.0325)[1:3])
            closure=final_energy+heat+loss-np.sum(external*(x-initial))-initial_energy
            row={'mesh':mesh,'dt':dt,'theta':a.theta,'epsilon':a.epsilon,'duration':a.duration,'elapsed_s':elapsed if failure is None else time.perf_counter()-start,
                 'total_with_restart_s':time.perf_counter()-start,'restart_exact':restart_exact,'energy_closure_J':closure,'energy_identity_error_J':closure-qerror,
                 'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'trace':trace,'failure':failure,'final_positions':x,'final_velocity':v}
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('trace','final_positions','final_velocity')}),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'jacobian_sha256':hashlib.sha256(Path(derivatives.__file__).read_bytes()).hexdigest(),
        'scope':'Unqualified implicit prototype; numerical loss and friction regularization are not physical damping.'}))
