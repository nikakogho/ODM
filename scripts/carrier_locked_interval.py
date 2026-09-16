"""Bounded smooth rotating-current intervals with exact locked coordinates.

No transition localization. A capacity crossing raises and returns no accepted
state. Initial slip is not erased. This is not the general hybrid integrator.
"""
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import carrier_current_join as current,carrier_static_ports as static


class CapacityTransition(RuntimeError):pass


def advance(m,state,duration,*,clutch=False,brake=False,caps=(100.,100.),duty=0.,connected=True,isolated=False,dump=False,method='DOP853',maximum_step=1e-5,tolerance=1e-9):
    if type(duration) not in (int,float) or not np.isfinite(duration) or not 0<duration<=.05 or type(maximum_step) not in (int,float) or not np.isfinite(maximum_step) or not 0<maximum_step<=duration or type(tolerance) not in (int,float) or not 1e-12<=tolerance<=1e-6 or method not in ('DOP853','RK45','Radau'):raise ValueError('Bounded explicit numerical settings')
    if len(caps)!=2 or any(type(x) not in (int,float) or not np.isfinite(x) or x<0 for x in caps):raise ValueError('Finite nonnegative capacities')
    y=np.asarray(state,dtype=float);switches=dict(connected=connected,isolated=isolated,dump=dump)
    current.evaluate(m,y,duty,**switches)
    lock=static.Sticking(m.mechanical.carrier,y[:9],y[9:18],clutch=clutch,brake=brake);n=len(lock.q)
    origin=np.r_[lock.q,lock.v,y[18:],0.];calls=0;began=time.perf_counter();maximum_load=np.zeros(2)
    def expand(z):
        q=lock.expand(z[:n]);v=lock.mapping(z[:n])@z[n:2*n]
        return np.r_[q,v,z[2*n:-1]]
    def rhs(t,increment):
        nonlocal calls
        calls+=1
        if calls>100000 or time.perf_counter()-began>120:raise RuntimeError('Locked-interval evaluation budget')
        z=origin+increment;whole=expand(z)
        # Passive accumulated heats do not enter the force law. RK trial
        # combinations need not be positive, so evaluate physics using the
        # valid initial ledgers, while integrating their rates independently.
        # The accepted accumulated values are retained and validated below.
        probe=whole.copy();probe[-9:]=y[-9:]
        dy,row=current.evaluate(m,probe,duty,**switches)
        matrix=static.c.mass(m.mechanical.carrier,whole[:9]);acc,_,loads=lock.response(z[:n],z[n:2*n],dy[9:18],matrix)
        for kind,value in loads.items():
            index=0 if kind=='clutch' else 1;maximum_load[index]=max(maximum_load[index],abs(value))
            if abs(value)>caps[index]+1e-10:raise CapacityTransition(f'{kind} reaction {value} exceeds {caps[index]}; event localization required')
        return np.r_[z[n:2*n],acc,dy[18:],row['numerical_energy_defect_rate']]
    result=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,max_step=maximum_step)
    if not result.success:raise RuntimeError(result.message)
    final=expand(origin+result.y[:,-1]);before=current.evaluate(m,y,duty,**switches)[1];after=current.evaluate(m,final,duty,**switches)[1]
    return final,dict(energy_error=float(after['accounted']+result.y[-1,-1]-before['accounted']),numerical_defect=float(result.y[-1,-1]),maximum_load=maximum_load.tolist(),calls=calls,elapsed_s=time.perf_counter()-began,scope='Fixed algebraic locks only; no accepted continuation through capacity or slip transition')
