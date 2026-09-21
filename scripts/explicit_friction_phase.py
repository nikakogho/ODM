"""Fixed Coulomb phase for either rotating drive or appended-person layouts.

Reuses the existing port law, with explicit friction heat indices so appended
body coordinates cannot be overwritten by the old last-two-state convention.
"""
import numpy as np
from scripts import ale_port_phase as reference

Transition=reference.Transition


def select(model,y,duty,caps,*,mechanical,base,known_zero=(),exclude=(),**switches):
    if len(caps)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in caps):raise ValueError('Two finite nonnegative port capacities')
    dy,_=base(model,y,duty,caps=(0.,0.),**switches);q=np.asarray(y[:9]);v=np.asarray(y[9:18]);c=mechanical.carrier
    current=reference.current;radius=current.cable.carrier.geometry(c,q[6])[0];alpha=c.diameter**2/(4*c.width*c.packing)
    incidence=np.zeros((9,2));incidence[6]=[-1/radius,1/radius];incidence[8,0]=1.
    target=-alpha/(2*radius**3)*v[6]**2*np.array([-1.,1.])
    return current.reduced_coulomb.choose(current.cable.carrier.mass(c,q),incidence,v,dy[9:18],target,np.array(caps),known_zero=known_zero,exclude=exclude)['modes']


def evaluate(model,y,duty=0.,caps=(0.,0.),*,mechanical,base,friction_heat_indices,modes,probe=False,connected=True,isolated=False,dump=False,gradient_parts=None):
    if not isinstance(modes,tuple) or len(modes)!=2 or any(type(x) is not int or x not in (-1,0,1,2) for x in modes) or type(probe) is not bool:
        raise ValueError('Explicit fixed modes and boolean probe')
    if len(caps)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in caps) or any(mode==2 and cap!=0 for mode,cap in zip(modes,caps)):
        raise ValueError('Nonnegative capacities and zero capacity on free ports')
    y=np.asarray(y,dtype=float);ids=np.asarray(friction_heat_indices)
    if ids.shape!=(2,) or not np.issubdtype(ids.dtype,np.integer) or len(set(ids))!=2 or np.any(ids<24+6*mechanical.cells) or np.any(ids>=len(y)):
        raise ValueError('Two explicit distinct friction heat coordinates')
    if tuple(ids)!=(34+6*mechanical.cells,35+6*mechanical.cells):
        raise ValueError('Clutch/brake heat must belong to the actual-current drive prefix')
    dy,row=base(model,y,duty,caps=(0.,0.),connected=connected,isolated=isolated,dump=dump,gradient_parts=gradient_parts)
    current=reference.current;q,v=y[:9],y[9:18];c=mechanical.carrier
    radius=current.cable.carrier.geometry(c,q[6])[0];alpha=c.diameter**2/(4*c.width*c.packing)
    incidence=np.zeros((9,2));incidence[6]=[-1/radius,1/radius];incidence[8,0]=1.
    response=np.linalg.solve(current.cable.carrier.mass(c,q),incidence);mobility=incidence.T@response
    target=-alpha/(2*radius**3)*v[6]**2*np.array([-1.,1.]);slip=incidence.T@v
    static=np.array([1e100 if probe and mode==0 else cap for mode,cap in zip(modes,caps)])
    selected=current.reduced_coulomb.modes.fixed_mode(mobility,incidence.T@dy[9:18]-target,np.eye(2),np.ones(2),np.zeros((2,2)),static,np.array(caps),np.zeros(2),modes)
    if selected is None:raise Transition('capacity')
    tolerance=64*np.finfo(float).eps*np.sum(abs(incidence),axis=0)*max(float(max(abs(v))),1e-30)
    reversed_ports=[i for i,mode in enumerate(modes) if mode in (-1,1) and mode*slip[i]<-tolerance[i]]
    if reversed_ports and not probe:raise Transition('zero_slip',reversed_ports)
    if not probe and any(mode==0 and abs(slip[i])>1e-10 for i,mode in enumerate(modes)):raise ValueError('Static phase requires synchronized rates')
    force=selected['forces'];dy=dy.copy();dy[9:18]+=response@force
    heat=np.array([-f*s if mode in (-1,1) else 0. for f,s,mode in zip(force,slip,modes)])
    if not probe and min(heat)<-1e-10:raise ValueError('Negative physical friction heat')
    dy[ids]=heat if probe else np.maximum(heat,0.)
    correction=float(force@slip+sum(heat))
    result=dict(row,modes=modes,port_forces=force,slip=slip,power_residual=float(row['power_residual']+correction),
        scope='Fixed friction phase with explicit heat ownership; root-search probes are not accepted physical states')
    if 'internal_port_balance' in row:result['internal_port_balance']=row['internal_port_balance']+correction
    return dy,result
