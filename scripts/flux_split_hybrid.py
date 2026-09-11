"""Bracketed fixed-mode RK4 candidate for split ALE reel friction ports."""
from dataclasses import dataclass,replace
import numpy as np
from scripts import flux_split_drive as drive


@dataclass(frozen=True)
class State:
    physical:tuple
    time:float=0.
    modes:tuple|None=None
    numerical_defect:float=0.
    projection_work:float=0.
    events:tuple=()


def initial(m,**kwargs):return State(tuple(drive.initial(m,**kwargs)))


def validate(m,s):
    if not isinstance(s,State) or not isinstance(s.physical,tuple) or not isinstance(s.events,tuple) or any(type(x) not in (float,int) or not np.isfinite(x) for x in (s.time,s.numerical_defect,s.projection_work)) or s.time<0:raise ValueError('Complete finite hybrid state and ledgers')
    def valid_modes(value):return isinstance(value,tuple) and len(value)==2 and all(type(x) is int and x in (-1,0,1,2) for x in value)
    if s.modes is not None and not valid_modes(s.modes):raise ValueError('Two valid friction modes')
    drive.evaluate(m,s.physical);previous=-1.
    for event in s.events:
        if not isinstance(event,dict):raise ValueError('Event object required')
        expected={'time','kind','before','after'} if event.get('kind')=='interval_reselection' else {'time','kind','before','after','bracket_start','bracket_end'}
        if set(event)!=expected or event['kind'] not in ('interval_reselection','capacity','zero_slip') or not valid_modes(event['before']) or not valid_modes(event['after']):raise ValueError('Complete typed event history')
        if type(event['time']) not in (int,float) or not np.isfinite(event['time']) or not previous<=event['time']<=s.time or event['time']<0:raise ValueError('Ordered finite event time')
        if 'bracket_start' in event and (any(type(event[k]) not in (float,int) or not np.isfinite(event[k]) for k in ('bracket_start','bracket_end')) or not 0<=event['bracket_start']<=event['time']<=event['bracket_end']):raise ValueError('Finite ordered event bracket')
        previous=event['time']


def project(m,s,indices):
    if not indices:return s
    y=np.array(s.physical);size=14+6*m.mechanical.cells;winding=drive.rigid.reel.geometry(m.mechanical,y[6]);r=winding['radius'];metric=np.diag([winding['effective_mass'],m.gear.output_inertia]);v=y[[7,size+2]].copy();before=.5*v@metric@v;incidence=np.array([[-1/r,1/r],[1.,0.]])[:,indices];response=np.linalg.solve(metric,incidence);v-=response@np.linalg.solve(incidence.T@response,incidence.T@v)
    if 1 in indices:v[0]=0.
    if 0 in indices:v[1]=v[0]/r
    y[[7,size+2]]=v;work=float(.5*v@metric@v-before)
    return replace(s,physical=tuple(y),projection_work=s.projection_work+work)


def trial(m,s,dt,duty,caps,switches,probe=False):
    def rhs(z):
        dy,row=drive.evaluate(m,z[:-1],duty,caps,selected=s.modes,event_probe=probe,**switches);return np.r_[dy,row['numerical_energy_defect_rate']]
    y=np.r_[s.physical,s.numerical_defect];a=rhs(y);b=rhs(y+dt*a/2);c=rhs(y+dt*b/2);d=rhs(y+dt*c);z=y+dt*(a+2*b+2*c+d)/6
    drive.evaluate(m,z[:-1],duty,caps,selected=s.modes,event_probe=probe,**switches)
    result=replace(s,physical=tuple(z[:-1]),numerical_defect=float(z[-1]),time=s.time+dt)
    return result if probe else project(m,result,tuple(i for i,value in enumerate(s.modes) if value==0))


def step(m,s,dt,duty=0.,caps=(0.,0.),event_tolerance=1e-12,**switches):
    validate(m,s)
    if type(dt) not in (float,int) or not 0<dt<=1e-5 or type(event_tolerance) not in (float,int) or not 0<event_tolerance<=1e-8:raise ValueError('Bounded hybrid interval and bracket tolerance')
    c=m.gear.circuit;wave=np.sqrt(m.mechanical.material.ea/m.mechanical.material.density);frequency=np.sqrt(m.gear.mesh_stiffness*(1/(m.gear.ratio**2*c.inertia)+1/m.gear.output_inertia))
    if dt>min(drive.rigid.environment_step_limit(m),.05*s.physical[6]/m.mechanical.cells/(wave+abs(s.physical[7])),c.inductance/(c.motor_resistance+c.esc_resistance+c.snubber_resistance)/10,.05/frequency):raise ValueError('Resolved material/electrical/gear/receiver interval required')
    end=s.time+dt;chosen=drive.evaluate(m,s.physical,duty,caps,**switches)[1]['modes']
    if s.modes is not None and chosen!=s.modes:s=replace(s,events=(*s.events,dict(time=s.time,kind='interval_reselection',before=s.modes,after=chosen)))
    s=replace(s,modes=chosen)
    for _ in range(16):
        remaining=end-s.time
        if remaining<=0:return s
        try:return trial(m,s,remaining,duty,caps,switches)
        except drive.Transition as failure:
            lo=0.;hi=remaining;reason=failure
            for _ in range(80):
                if hi-lo<=event_tolerance:break
                mid=(lo+hi)/2
                try:trial(m,s,mid,duty,caps,switches);lo=mid
                except drive.Transition as current:hi=mid;reason=current
            event=trial(m,s,hi,duty,caps,switches,probe=True)
            # A capacity-event probe still obeys the old static kinematics up
            # to the event. Roundoff velocity must not select the new slip sign.
            constraints=tuple(sorted(set(reason.indices)|{i for i,value in enumerate(s.modes) if value==0}))
            event=project(m,event,constraints)
            chosen=drive.evaluate(m,event.physical,duty,caps,**switches)[1]['modes']
            if chosen==s.modes:raise RuntimeError('Bracket did not produce a resolved mode change')
            event=replace(event,modes=chosen,events=(*event.events,dict(time=event.time,kind=reason.reason,bracket_start=s.time+lo,bracket_end=s.time+hi,before=s.modes,after=chosen)));s=event
    raise RuntimeError('Declared hybrid event budget')


def accounted(m,s):return drive.evaluate(m,s.physical)[1]['accounted']+s.numerical_defect-s.projection_work
