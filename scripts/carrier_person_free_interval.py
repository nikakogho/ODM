"""Short free-port body/strap trajectories; no clutch/brake event claims."""
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import carrier_person_join as join,passive_rate_quadrature as quadrature


def advance(m,state,duration,*,duty=0.,method='DOP853',maximum_step=.0002,tolerance=1e-9):
    if type(duration) not in (int,float) or not 0<duration<=.02 or type(maximum_step) not in (int,float) or not 0<maximum_step<=duration or method not in ('DOP853','RK45') or type(tolerance) not in (int,float) or not 1e-12<=tolerance<=1e-6:
        raise ValueError('Bounded short explicit free-port settings')
    if m.drive.mechanical.fixed_hook is not None or m.contacts:
        raise ValueError('This free interval excludes world anchors and environmental contacts')
    y=np.asarray(state,dtype=float);before=join.evaluate(m,y,duty)[1]
    n=m.drive_size;cells=m.drive.mechanical.cells;heats=np.r_[np.arange(n-9,n),m.size-1]
    origin=np.r_[y,0.];calls=0;start=time.perf_counter()
    def rhs(t,increment):
        nonlocal calls
        calls+=1
        if calls>50000 or time.perf_counter()-start>90:raise RuntimeError('Free body-join interval budget')
        whole=origin+increment;probe=whole[:-1].copy();probe[heats]=y[heats]
        parts=(y[24:24+3*cells].reshape(cells,3),increment[24:24+3*cells].reshape(cells,3))
        dy,row=join.evaluate(m,probe,duty,gradient_parts=parts)
        return np.r_[dy,row['numerical_energy_defect_rate']]
    result=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,rtol=tolerance,atol=tolerance*.01,max_step=maximum_step,dense_output=True)
    if not result.success:raise RuntimeError(result.message)
    indices=np.r_[heats,m.size];ledger=np.zeros(len(indices))
    for a,b in zip(result.t[:-1],result.t[1:]):
        ledger+=quadrature.integrate(lambda t:rhs(t,result.sol(t))[indices],float(a),float(b),tuple(range(10)),atol=1e-12*(b-a)/duration)
    correction=float(max(abs(ledger-result.y[indices,-1])))
    if correction>10*tolerance:raise RuntimeError('Independent body/strap heat quadrature disagreement')
    change=result.y[:,-1].copy();change[indices]=ledger;final=(origin+change)[:-1]
    after=join.evaluate(m,final,duty)[1]
    return final,dict(energy_error=float(after['accounted']+ledger[-1]-before['accounted']),numerical_defect=float(ledger[-1]),
        quadrature_correction=correction,momentum_error=float(max(abs(after['momentum']-before['momentum']-before['total_mass']*np.asarray(m.person.gravity)*duration))),
        angular_change=float(max(abs(after['angular_momentum']-before['angular_momentum']))),
        calls=calls,accepted_steps=len(result.t)-1,wall_s=time.perf_counter()-start,
        scope='Both mechanical friction ports disabled; explicit body and reciprocal straps, not supported lift or a lock/slip hybrid.')
