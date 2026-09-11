"""Two ideal receiver events coupled to the articulated four-port system."""
from dataclasses import replace
import numpy as np
from scripts import twin_articulated_hybrid as h,dual_receiver as rigid

Attachment=rigid.Attachment
State=rigid.State
Receiver=rigid.Receiver


def cable_state(m,s):return replace(s,hybrid=replace(s.hybrid,drive=h.drive.cable_state(m,s.hybrid.drive)))


def validate(m,s):
    h.drive.validate(m,s.hybrid.drive);rigid.validate(m.circuit_model(),cable_state(m,s))


def hook(m,s,line):return rigid.hook(m.circuit_model(),cable_state(m,s),line)


def load(m,receiver,s,line):return rigid.load(m.circuit_model(),receiver,cable_state(m,s),line)


def model(m,receivers,s):
    joined=rigid.model(m.circuit_model(),receivers,cable_state(m,s))
    return replace(m,mechanical=replace(m.mechanical,cable_environment=joined.environment))


def accounted(m,receivers,s):return h.accounted(model(m,receivers,s),s.hybrid)+sum(a.fracture_heat for a in s.attachments)


def step(m,receivers,s,dt,**commands):
    validate(m,s)
    if not isinstance(receivers,tuple) or len(receivers)!=2 or not all(isinstance(r,Receiver) for r in receivers):raise ValueError('Two explicit receivers')
    if type(dt) not in (int,float) or not np.isfinite(dt) or dt<=0:raise ValueError('Positive finite timestep')
    end=s.hybrid.drive.time+dt
    for _ in range(8):
        remaining=min(dt,end-s.hybrid.drive.time)
        if remaining<=0:return s
        current=model(m,receivers,s)
        def event(state):
            for i,(receiver,attachment) in enumerate(zip(receivers,state.attachments)):
                if not attachment.crossed and float((hook(m,state,i)[0]-receiver.center)@receiver.normal)>=0:return i,'plane'
                if attachment.anchor is not None and not attachment.failed and load(m,receiver,state,i)>receiver.capacity:return i,'failure'
            return None
        def trial(t):return replace(s,hybrid=h.step(current,s.hybrid,t,**commands))
        pending=event(s)
        if pending is not None:right=s;low=high=0.
        else:
            candidate=trial(remaining)
            if event(candidate) is None:return candidate
            low=0.;high=remaining;right=candidate
            for _ in range(50):
                if high-low<=min(1e-10,dt*1e-5):break
                mid=(low+high)/2;probe=trial(mid)
                if event(probe) is not None:high=mid;right=probe
                else:low=mid
        line,kind=event(right);receiver=receivers[line];attachment=right.attachments[line];position,_=hook(m,right,line)
        record=dict(time=right.hybrid.drive.time,bracket_start=s.hybrid.drive.time+low,bracket_end=s.hybrid.drive.time+high,line=line)
        if kind=='plane':
            delta=position-receiver.center;radial=delta-float(delta@receiver.normal)*np.asarray(receiver.normal);captured=np.linalg.norm(radial)<=receiver.aperture
            record.update(kind='capture' if captured else 'miss',radial_error=float(np.linalg.norm(radial)))
            attachment=replace(attachment,crossed=True,anchor=tuple(map(float,position)) if captured else None,events=(*attachment.events,record))
        else:
            released=.5*receiver.stiffness*float((position-attachment.anchor)@(position-attachment.anchor))
            record.update(kind='receiver_failure',load=load(m,receiver,right,line),released_energy=released)
            attachment=replace(attachment,failed=True,fracture_heat=attachment.fracture_heat+released,events=(*attachment.events,record))
        attachments=list(right.attachments);attachments[line]=attachment;s=replace(right,attachments=tuple(attachments))
    raise RuntimeError('Articulated dual receiver event budget exhausted')
