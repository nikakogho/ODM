"""Reselect an actual zero-slip root without an unqualified explicit time hop.

All already-held ports are included in the roundoff projection. Capacity is
checked by the existing complementarity selector; zero velocity does not force
sticking when the available torque is insufficient. No physical time is added.
Capacity-release roots are deliberately outside this helper's scope.
"""
from dataclasses import replace
from scripts import n04_model as a


def join(m,env,state,event,caps,fixed=()):
    if event not in ('clutch_zero_slip','brake_zero_slip'):raise ValueError('Actual zero-slip root required')
    if state.modes is None:raise ValueError('Explicit incoming port modes required')
    index=0 if event.startswith('clutch') else 1
    zeros=tuple(sorted({index,*[i for i,k in enumerate(state.modes) if k==0]}))
    projected=a.h.project(m,state,zeros,fixed)
    selected=a.h.select(m,projected.drive,caps,known_zero=zeros,environment=env,fixed=fixed)
    held=tuple(i for i,k in enumerate(selected) if k==0)
    mode='both' if len(held)==2 else 'clutch' if held==(0,) else 'brake' if held==(1,) else 'free'
    return replace(projected,modes=selected,drive=replace(projected.drive,mode=mode))
