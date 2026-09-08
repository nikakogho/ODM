"""Set-valued Coulomb mode reference with acceleration-dependent capacities.

Supports dependent contact rows and partial sticking. A mode solve is
instantaneous; it is not by itself a contact event integrator.
"""
import math
import numpy as np
from scipy.optimize import linprog
from .stage12a2_energy_ports import EnergyError


def validate(p,v,free,j,n0,na,static,kinetic,target):
    size=len(v); count=len(n0)
    if p.shape!=(size,size) or free.shape!=(size,) or j.shape!=(size,count) or na.shape!=(count,size) or static.shape!=(count,) or kinetic.shape!=(count,) or target.shape!=(count,):
        raise EnergyError('Coulomb mode dimensions disagree')
    if not 1<=count<=16: raise EnergyError('Coulomb reference supports one to sixteen scalar contacts')
    if any(not np.all(np.isfinite(a)) for a in (p,v,free,j,n0,na,static,kinetic,target)): raise EnergyError('nonfinite Coulomb mode input')
    if np.any(kinetic<0) or np.any(static<kinetic): raise EnergyError('invalid Coulomb coefficients')
    # Congruence scaling preserves inertia/signature. The original absolute
    # test on a mixed-unit, million-scale mobility confused eigensolver
    # roundoff at its constrained nullspace with physical negative mobility.
    # Do not alter p or clip its eigenvalues; force and energy checks still
    # use the original operator. Small entries retain the old absolute floor.
    scale=np.sqrt(np.maximum(1.,np.abs(np.diag(p))))
    normalized=p/np.outer(scale,scale)
    if np.max(abs(normalized-normalized.T))>1e-10 or np.min(np.linalg.eigvalsh((normalized+normalized.T)/2))<-1e-10:
        raise EnergyError('Coulomb mobility is not passive')


def fixed_mode(p,free,j,n0,na,static,kinetic,target,modes):
    """Return a feasible force certificate for a specified mode, or None."""
    size=len(free); count=len(modes); slip=[k for k,s in enumerate(modes) if s in (-1,1)]; stick=[k for k,s in enumerate(modes) if s==0]
    forces=np.zeros(count); slope=np.zeros((count,size))
    for k in slip:
        forces[k]=-modes[k]*kinetic[k]*n0[k]; slope[k]=-modes[k]*kinetic[k]*na[k]
    operator=np.eye(size)-p@j@slope; offset=free+p@j@forces
    if stick:
        columns=j[:,stick]
        block=np.block([[operator,-p@columns],[columns.T,np.zeros((len(stick),len(stick)))]])
        rhs=np.r_[offset,target[stick]]; solution=np.linalg.lstsq(block,rhs,rcond=1e-12)[0]
        if np.max(abs(block@solution-rhs))>1e-8*max(1.,float(np.max(abs(rhs)))): return None
        acceleration=solution[:size]; forces[stick]=solution[size:]
    else:
        try: acceleration=np.linalg.solve(operator,offset)
        except np.linalg.LinAlgError: return None
    normal=n0+na@acceleration
    if np.min(normal)<-1e-8: return None
    for k in slip: forces[k]+=slope[k]@acceleration
    if stick:
        caps=static[stick]*np.maximum(0.,normal[stick])
        if np.any(abs(forces[stick])>caps+1e-9):
            # Dependent contact rows can redistribute the same generalized
            # force. A minimum-norm failure is not a proof of infeasibility.
            columns=p@j[:,stick]; rhs=acceleration-free-p@j[:,slip]@forces[slip]
            scale=np.maximum(1e-8,np.maximum(np.max(abs(columns),axis=1),abs(rhs)))
            result=linprog(np.zeros(len(stick)),A_eq=columns/scale[:,None],b_eq=rhs/scale,
                           bounds=[(-float(cap),float(cap)) for cap in caps],method='highs',
                           options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
            if result.status==2: return None
            if not result.success: raise EnergyError(f'Coulomb static redistribution solver failed: {result.message}')
            forces[stick]=result.x
    residual=float(np.max(abs(acceleration-free-p@j@forces)))
    if residual>1e-8*max(1.,float(np.max(abs(acceleration)))): return None
    return {'modes':tuple(modes),'forces':forces,'acceleration':acceleration,'normal':normal,'force_residual':residual}


def ordered_modes(options):
    """Exactly the stable product/sort order, without materializing 3**N tuples."""
    lower=[0]*(len(options)+1); upper=lower.copy()
    for k in range(len(options)-1,-1,-1):
        counts=[int(x in (-1,1)) for x in options[k]]
        lower[k]=lower[k+1]+min(counts); upper[k]=upper[k+1]+max(counts)
    def visit(k,left,prefix):
        if not lower[k]<=left<=upper[k]: return
        if k==len(options):
            yield tuple(prefix); return
        for mode in options[k]:
            prefix.append(mode)
            yield from visit(k+1,left-int(mode in (-1,1)),prefix)
            prefix.pop()
    for count in range(lower[0],upper[0]+1): yield from visit(0,count,[])


def choose(mobility,velocity,free_acceleration,incidence,normal_constant,normal_acceleration,static,kinetic,target=None,max_modes=30000,known_zero=(),exclude=()):
    p,v,free,j,n0,na,static,kinetic=[np.asarray(x,dtype=float) for x in (mobility,velocity,free_acceleration,incidence,normal_constant,normal_acceleration,static,kinetic)]
    target=np.zeros(len(n0)) if target is None else np.asarray(target,dtype=float)
    validate(p,v,free,j,n0,na,static,kinetic,target)
    if type(max_modes) is not int or max_modes<1: raise EnergyError('invalid Coulomb mode search budget')
    relative=j.T@v
    tolerance=64*np.finfo(float).eps*np.sum(abs(j),axis=0)*max(float(np.max(abs(v))),1e-30)
    relative=np.where(abs(relative)<=tolerance,0.,relative)
    for index in known_zero:
        if type(index) is not int or not 0<=index<len(relative) or abs(relative[index])>1e-9:
            raise EnergyError('inconsistent known zero-slip constraint')
        relative[index]=0.
    options=[(2,) if cap==0 else ((0,1,-1) if speed==0 else (int(math.copysign(1.,speed)),)) for speed,cap in zip(relative,static)]
    tried=0
    for modes in ordered_modes(options):
        if tuple(modes) in exclude: continue
        tried+=1
        if tried>max_modes: raise EnergyError('Coulomb mode search budget exhausted; no physical verdict')
        row=fixed_mode(p,free,j,n0,na,static,kinetic,target,modes)
        if row is None: continue
        relative_acceleration=j.T@row['acceleration']-target
        if any(relative[k]==0 and mode in (-1,1) and mode*relative_acceleration[k]<-1e-9 for k,mode in enumerate(modes)): continue
        loss=-float(row['forces']@relative)
        if loss<-1e-9: continue
        return {**row,'power_loss':max(0.,loss),'relative_acceleration':relative_acceleration,'modes_tested':tried}
    raise EnergyError('no admissible Coulomb mode; contact inconsistency or lost contact')


def advance(mobility,velocity,force,incidence,normal_constant,normal_acceleration,static,kinetic,dt,known_zero=()):
    """Exact event flow for frozen geometry, constant force/normal coefficients.

    Returned zero-slip memory must accompany velocity on a continued/restarted
    flow. Projection work is recorded as numerical error, never friction heat.
    """
    from .stage12a2_energy_ports import finite
    finite(dt,'Coulomb event interval',positive=True)
    p=np.asarray(mobility,dtype=float); v=np.asarray(velocity,dtype=float).copy(); f=np.asarray(force,dtype=float); j=np.asarray(incidence,dtype=float)
    metric=np.linalg.pinv(p,rcond=1e-12); remaining=dt; elapsed=0.; displacement=np.zeros(len(v)); heat=np.zeros(j.shape[1]); projection_work=0.; events=[]
    zeros=tuple(known_zero)
    for _ in range(256):
        if remaining<=0: break
        row=choose(p,v,p@f,j,normal_constant,normal_acceleration,static,kinetic,known_zero=zeros)
        relative=j.T@v; relative[list(zeros)]=0.; rates=j.T@row['acceleration']
        stops=[-relative[k]/rates[k] if mode in (-1,1) and relative[k]*rates[k]<0 else math.inf for k,mode in enumerate(row['modes'])]
        h=min(remaining,*stops)
        if h<=0: raise EnergyError('nonpositive Coulomb event segment')
        delta=v*h+.5*row['acceleration']*h*h
        for k,mode in enumerate(row['modes']):
            if mode in (-1,1):
                loss=-row['forces'][k]*(j[:,k]@delta)
                if loss<-1e-10: raise EnergyError('Coulomb event creates contact energy')
                heat[k]+=max(0.,loss)
        displacement+=delta; v+=h*row['acceleration']; elapsed+=h; remaining=max(0.,dt-elapsed)
        zeros=tuple(k for k,mode in enumerate(row['modes']) if mode==0 or stops[k]<=h*(1+1e-12))
        if zeros:
            columns=j[:,list(zeros)]; before=.5*v@metric@v
            v-=p@columns@np.linalg.lstsq(columns.T@p@columns,columns.T@v,rcond=1e-12)[0]
            projection_work+=float(.5*v@metric@v-before)
        events.append({'time':elapsed,'modes':row['modes'],'zero_contacts':zeros,'normal':row['normal'].tolist()})
        if remaining<=dt*1e-14: remaining=0.
    if remaining>0: raise EnergyError('Coulomb event budget exhausted')
    return {'velocity':v,'displacement':displacement,'heat':heat,'external_work':float(f@displacement),
            'numerical_projection_work':projection_work,'zero_contacts':zeros,'events':events}
