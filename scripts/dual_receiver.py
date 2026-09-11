"""Two ideal receiver events on one shared twin mechanical/electrical clock.

Endpoint-bracketed capture is not general continuous collision detection.
"""
from dataclasses import dataclass,replace
import numpy as np
from scripts import twin_hybrid as h,twin_environment as te
from experiments import variational_environment as e
from experiments.variational_capture import Receiver


@dataclass(frozen=True)
class Attachment:
    anchor: tuple | None = None
    crossed: bool = False
    failed: bool = False
    fracture_heat: float = 0.
    events: tuple = ()


@dataclass(frozen=True)
class State:
    hybrid: h.State
    attachments: tuple = (Attachment(),Attachment())


def validate(m,s):
    h.drive.validate(m,s.hybrid.drive)
    if not isinstance(s.attachments,tuple) or len(s.attachments)!=2 or not all(isinstance(a,Attachment) for a in s.attachments):raise ValueError('Two attachment states')
    for i,a in enumerate(s.attachments):
        if type(a.crossed) is not bool or type(a.failed) is not bool or type(a.fracture_heat) not in (int,float) or not np.isfinite(a.fracture_heat) or a.fracture_heat<0:raise ValueError('Typed topology and nonnegative fracture ledger')
        if a.anchor is not None and (not isinstance(a.anchor,tuple) or len(a.anchor)!=3 or not np.all(np.isfinite(a.anchor)) or not a.crossed):raise ValueError('Finite captured anchor')
        if a.anchor is None and (a.failed or a.fracture_heat):raise ValueError('Failure requires captured anchor')
        if not isinstance(a.events,tuple):raise ValueError('Complete receiver history')
        previous=-1.;kinds=[]
        for event in a.events:
            if not isinstance(event,dict):raise ValueError('Typed receiver event')
            kind=event.get('kind');keys={'time','bracket_start','bracket_end','line','kind'}|({'radial_error'} if kind in ('capture','miss') else {'load','released_energy'})
            if kind not in ('capture','miss','receiver_failure') or set(event)!=keys or type(event['line']) is not int or event['line']!=i:raise ValueError('Exact line-specific receiver event')
            if any(type(event[k]) not in (int,float) or not np.isfinite(event[k]) for k in keys-{'line','kind'}):raise ValueError('Finite event quantities')
            if not previous<=event['time']<=s.hybrid.drive.time or not 0<=event['bracket_start']<=event['time']<=event['bracket_end']<=s.hybrid.drive.time+1e-9:raise ValueError('Ordered bounded receiver clock')
            if any(event[k]<0 for k in keys&{'radial_error','load','released_energy'}):raise ValueError('Nonnegative receiver event quantities')
            previous=event['time'];kinds.append(kind)
        expected=[] if not a.crossed else ['miss'] if a.anchor is None else ['capture','receiver_failure'] if a.failed else ['capture']
        if kinds!=expected:raise ValueError('Receiver topology and history disagree')
        if abs(sum(event.get('released_energy',0.) for event in a.events)-a.fracture_heat)>1e-12:raise ValueError('Fracture ledger and event release disagree')


def hook(m,s,line):
    if line not in (0,1):raise ValueError('Two line indices')
    index=m.mechanical.indices(line)[7+3*(m.mechanical.mechanical.cells-1):10+3*(m.mechanical.mechanical.cells-1)]
    return np.asarray(s.hybrid.drive.q)[index],np.asarray(s.hybrid.drive.v)[index]


def model(m,receivers,s):
    base=m.environment
    if base is None:base=te.Environment(m.mechanical,tuple(e.Environment(m.mechanical.component(i)) for i in (0,1)))
    lines=list(base.lines)
    for i,(receiver,attachment) in enumerate(zip(receivers,s.attachments)):
        if attachment.anchor is not None and not attachment.failed:lines[i]=replace(lines[i],springs=(*lines[i].springs,e.Spring(e.Point('world',attachment.anchor),e.Point('hook'),0.,receiver.stiffness,receiver.damping)))
    return replace(m,environment=replace(base,lines=tuple(lines)))


def load(m,receiver,s,line):
    attachment=s.attachments[line]
    if attachment.anchor is None or attachment.failed:return 0.
    x,v=hook(m,s,line);return float(np.linalg.norm(receiver.stiffness*(x-attachment.anchor)+receiver.damping*v))


def accounted(m,receivers,s):return h.accounted(model(m,receivers,s),s.hybrid)+sum(a.fracture_heat for a in s.attachments)


def step(m,receivers,s,dt,**commands):
    validate(m,s)
    if not isinstance(receivers,tuple) or len(receivers)!=2 or not all(isinstance(r,Receiver) for r in receivers):raise ValueError('Two explicit receivers')
    if not isinstance(s.attachments,tuple) or len(s.attachments)!=2 or not all(isinstance(a,Attachment) for a in s.attachments):raise ValueError('Two attachment states')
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
            delta=position-receiver.center;radial=delta-float(delta@receiver.normal)*np.asarray(receiver.normal);captured=np.linalg.norm(radial)<=receiver.aperture;record.update(kind='capture' if captured else 'miss',radial_error=float(np.linalg.norm(radial)));attachment=replace(attachment,crossed=True,anchor=tuple(map(float,position)) if captured else None,events=(*attachment.events,record))
        else:
            released=.5*receiver.stiffness*float((position-attachment.anchor)@(position-attachment.anchor));record.update(kind='receiver_failure',load=load(m,receiver,right,line),released_energy=released);attachment=replace(attachment,failed=True,fracture_heat=attachment.fracture_heat+released,events=(*attachment.events,record))
        attachments=list(right.attachments);attachments[line]=attachment;s=replace(right,attachments=tuple(attachments))
    raise RuntimeError('Dual receiver event budget exhausted')
