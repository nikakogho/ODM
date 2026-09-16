"""Conservative structural coloring for the unchanged compiled interval RHS."""
from dataclasses import replace
from functools import lru_cache
import time
import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import csc_matrix
from scripts import compiled_interval_backend as compiled

h=compiled.h;quadrature=compiled.reference.quadrature


@lru_cache(maxsize=32)
def structure(n,active):
    size=14+6*n;root=list(range(14))+list(range(size,size+6));edges=list(range(14,17))+list(range(14+3*(n-1),14+3*n))+list(range(14+3*n,17+3*n))+list(range(14+3*n+3*(n-1),14+6*n))
    mask=np.zeros((size+6,size+6),dtype=bool);mask[np.ix_(root,root+edges)]=True
    for i in range(n):
        rows=list(range(14+3*i,17+3*i))+list(range(14+3*n+3*i,17+3*n+3*i));columns=list(range(14))
        for j in range(max(0,i-1),min(n,i+2)):columns+=list(range(14+3*j,17+3*j))+list(range(14+3*n+3*j,17+3*n+3*j))
        mask[np.ix_(rows,columns)]=True
    # Locked clutch reconstructs output speed from material speed and radius.
    mask[:,6]|=mask[:,size+2];mask[:,7]|=mask[:,size+2]
    mask=mask[np.ix_(active,active)];overlap=mask.T.astype(np.int32)@mask.astype(np.int32)>0
    groups=[]
    for column in sorted(range(len(active)),key=lambda j:-int(overlap[j].sum())):
        for group in groups:
            if not any(overlap[column,j] for j in group):group.append(column);break
        else:groups.append([column])
    mask.setflags(write=False)
    return mask,tuple(tuple(g) for g in groups)


def colored_jacobian(rhs,increment,initial,active,n):
    mask,groups=structure(n,tuple(map(int,active)));steps=1e-6*np.maximum(1.,abs(initial[active]+increment));matrix=np.zeros(mask.shape)
    for group in groups:
        delta=np.zeros_like(increment);delta[list(group)]=steps[list(group)]
        difference=rhs(increment+delta)-rhs(increment-delta)
        for j in group:matrix[mask[:,j],j]=difference[mask[:,j]]/(2*steps[j])
    return csc_matrix(matrix)


def advance(model,state,duration,*,duty=0.,clutch_capacity=0.,brake_capacity=150.,tolerance=1e-8,method='Radau',connected=True,isolated=False,dump=False):
    h.validate(model,state)
    if any(type(v) not in (int,float) or not np.isfinite(v) for v in (duration,duty,clutch_capacity,brake_capacity,tolerance)) or duration<=0 or not -1<=duty<=1 or min(clutch_capacity,brake_capacity)<0 or not 1e-12<=tolerance<=1e-3 or method not in ('Radau','BDF'):raise ValueError('Explicit finite interval and numerical controls')
    switches=dict(connected=connected,isolated=isolated,dump=dump);caps=(clutch_capacity,brake_capacity);before=h.accounted(model,state)
    chosen=h.drive.evaluate(model,state.physical,duty,caps,**switches)[1]['modes']
    if state.modes is not None and chosen!=state.modes:state=replace(state,events=(*state.events,dict(time=state.time,kind='interval_reselection',before=state.modes,after=chosen)))
    state=h.project(model,replace(state,modes=chosen),tuple(i for i,value in enumerate(chosen) if value==0))
    initial=np.array(state.physical);n=model.mechanical.cells;size=14+6*n;fixed=(*((6,7) if chosen[1]==0 else ()),*((size+2,) if chosen[0]==0 else ()));active=np.array([i for i in range(size+6) if i not in fixed]);origin=initial[active];gi=int(np.where(active==14)[0][0]);began=time.perf_counter();phase='integration';counts=dict(integration=0,quadrature=0)
    def physical(increment):
        y=initial.copy();y[active]=origin+increment
        if chosen[0]==0:y[size+2]=y[7]/h.drive.rigid.reel.geometry(model.mechanical,y[6])['radius']
        return y
    def evaluate(t,increment,probe):
        counts[phase]+=1
        if counts[phase]>50000 or time.perf_counter()-began>90:raise RuntimeError('Sparse interval budget')
        parts=(initial[14:14+3*n].reshape(n,3),increment[gi:gi+3*n].reshape(n,3))
        return h.drive.evaluate(model,physical(increment),duty,caps,selected=chosen,event_probe=probe,gradient_parts=parts,**switches)
    def rhs(t,increment):return evaluate(t,increment,True)[0][active]
    def jac(t,increment):return colored_jacobian(lambda z:rhs(t,z),increment,initial,active,n)
    sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,jac=jac,rtol=tolerance,atol=tolerance*.01,max_step=duration/5,dense_output=True)
    if not sol.success:raise RuntimeError(sol.message)
    phase='quadrature'
    for t,increment in zip(sol.t,sol.y.T):evaluate(float(t),increment,False)
    def rates(t):
        dy,row=evaluate(t,sol.sol(t),False);return np.r_[dy[size+6:],row['numerical_energy_defect_rate']]
    ledgers=np.zeros(12)
    for a,b in zip(sol.t[:-1],sol.t[1:]):ledgers+=quadrature.integrate(rates,float(a),float(b),(*range(9),10),atol=1e-12*(b-a)/duration)
    y=physical(sol.y[:,-1]);y[size+6:]+=ledgers[:-1];result=replace(state,physical=tuple(y),time=state.time+duration,numerical_defect=state.numerical_defect+float(ledgers[-1]));h.validate(model,result)
    return result,dict(energy_error=h.accounted(model,result)-before,phase_calls=counts,intervals=len(sol.t)-1,elapsed_s=time.perf_counter()-began,jacobian_groups=len(structure(n,tuple(map(int,active)))[1]),active_states=len(active),scope='Unchanged compiled fixed-mode equations with conservative structural colored Jacobian and sparse factorization; unpromoted')
