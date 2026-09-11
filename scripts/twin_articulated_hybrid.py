"""Four-port event solver for the common articulated two-current system.

Uses the same bounded bracket policy as twin_hybrid, with the full body mass
and harness forces in mode selection. Not a continuous-collision solver.
"""
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_drive as drive, twin_hybrid as rigid
from experiments.variational_hybrid import Transition

State=rigid.State


def incidence(m,q):
    n=m.cable.size
    return np.vstack((rigid.incidence(m.cable,np.asarray(q)[:n]),np.zeros((m.person.size,4))))


def system(m,s):
    q=np.asarray(s.q);v=np.asarray(s.v)
    acc,_,row=drive.rhs(m,q,v,np.asarray(s.circuit),(0.,0.),s.isolated,s.bms_open,False)
    g=incidence(m.mechanical,q);target=np.zeros(4)
    for i in (0,1):
        mm=m.mechanical.cable.component(i);index=m.mechanical.cable.indices(i)
        r=rigid.ports.radius(mm,q[index[6]]);alpha=mm.diameter**2/(4*mm.width*mm.packing)
        target[2*i:2*i+2]=alpha/(2*r**3)*v[index[6]]**2*np.array((1.,-1.))
    return row['mass'],g,acc,target


def select(m,s,caps,known_zero=(),exclude=()):
    matrix,g,acc,target=system(m,s)
    return rigid.reduction.choose(matrix,g,np.asarray(s.v),acc,target,caps,known_zero,exclude)['modes']


def fixed_check(m,s,caps,selected):
    matrix,g,acc,target=system(m,s)
    mobility,relative,free=rigid.reduction.system(matrix,g,np.asarray(s.v),acc,target)
    row=rigid.reduction.modes.fixed_mode(mobility,free,np.eye(4),np.ones(4),np.zeros((4,4)),np.asarray(caps),np.asarray(caps),np.zeros(4),selected)
    if row is None:raise Transition('capacity')
    tolerance=64*np.finfo(float).eps*np.sum(abs(g),axis=0)*max(float(np.max(np.abs(s.v))),1e-30)
    reverse=[i for i,mode in enumerate(selected) if mode in (-1,1) and mode*relative[i]<-tolerance[i]]
    if reverse:raise Transition('zero_slip',reverse)


def trial(m,s,dt,caps,requests,isolated,event_probe=False):
    selected=s.modes;static=[]
    for i in (0,1):
        a,b=selected[2*i:2*i+2]
        static.append('both' if a==b==0 else 'clutch' if a==0 else 'brake' if b==0 else 'free')
    def friction(q,v):
        # Electrical assembly calls this on cable coordinates only.
        g=rigid.incidence(m.mechanical.cable,q);force=np.zeros(len(q));heat=np.zeros(4)
        for i,mode in enumerate(selected):
            if mode not in (-1,1):continue
            speed=float(g[:,i]@v);tol=64*np.finfo(float).eps*sum(abs(g[:,i]))*max(float(np.max(abs(v))),1e-30)
            if mode*speed<-tol:raise Transition('zero_slip',(i,))
            force-=g[:,i]*mode*caps[i];heat[i]=caps[i]*max(0.,mode*speed)
        return force,heat
    try:end=drive.step(m,replace(s.drive,modes=tuple(static)),dt,requests,isolated,tuple(caps[::2]),tuple(caps[1::2]),friction,_event_probe=event_probe)
    except drive.CapacityTransition:raise Transition('capacity')
    if not event_probe:fixed_check(m,end,caps,selected)
    return replace(s,drive=end)


def project(m,s,indices):
    if not indices:return s
    q=np.asarray(s.drive.q);v=np.asarray(s.drive.v);matrix=drive.body.mass(m.mechanical,q)
    before=float(.5*v@matrix@v);g=incidence(m.mechanical,q)[:,indices]
    response=np.linalg.solve(matrix,g);v=v-response@np.linalg.solve(g.T@response,g.T@v)
    return replace(s,drive=replace(s.drive,v=tuple(map(float,v))),projection_work=s.projection_work+float(.5*v@matrix@v-before))


def accounted(m,s):return drive.accounted(m,s.drive)-s.projection_work


def step(m,s,dt,*,clutch_capacities=(0.,0.),brake_capacities=(0.,0.),requests=(0.,0.),isolated=None,event_tolerance=1e-10):
    drive.validate(m,s.drive);rigid.finite(dt,'step',positive=True);rigid.finite(event_tolerance,'event tolerance',positive=True)
    if len(clutch_capacities)!=2 or len(brake_capacities)!=2:raise ValueError('Two clutch and brake capacities')
    caps=tuple(x for pair in zip(clutch_capacities,brake_capacities) for x in pair)
    for cap in caps:rigid.finite(cap,'capacity',nonnegative=True)
    end_time=s.drive.time+dt;zeros=() if s.modes is None else tuple(i for i,mode in enumerate(s.modes) if mode==0)
    chosen=select(m,s.drive,caps,zeros)
    if s.modes is not None and chosen!=s.modes:s=replace(s,events=(*s.events,dict(time=s.drive.time,bracket_end=s.drive.time,reason='interval_reselection',before=s.modes,after=chosen)))
    s=replace(s,modes=chosen)
    for _ in range(32):
        remaining=min(dt,end_time-s.drive.time)
        if remaining<=0:return s
        try:return trial(m,s,remaining,caps,requests,isolated)
        except Transition as failure:
            low=0.;high=remaining;accepted=s;last=failure
            for _ in range(60):
                if high-low<=min(event_tolerance,dt*1e-5):break
                mid=(low+high)/2
                try:accepted=trial(m,s,mid,caps,requests,isolated);low=mid
                except Transition as found:high=mid;last=found
            old=s.modes;zero={i for i,mode in enumerate(old) if mode==0}
            if last.reason=='zero_slip':zero.update(last.indices)
            if last.reason=='capacity':accepted=trial(m,accepted,high-low,caps,requests,isolated,True)
            accepted=project(m,accepted,tuple(sorted(zero)))
            selected=select(m,accepted.drive,caps,tuple(sorted(zero)),(old,) if last.reason=='capacity' else ())
            if selected==old and low<=event_tolerance:raise RuntimeError('Unresolved articulated twin zero-time transition')
            event=dict(time=accepted.drive.time,bracket_start=s.drive.time+low,bracket_end=s.drive.time+high,reason=last.reason,before=old,after=selected)
            s=replace(accepted,modes=selected,events=(*s.events,event))
    raise RuntimeError('Articulated twin hybrid event budget exhausted')
