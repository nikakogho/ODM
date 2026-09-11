"""Generate explicit provisional dual spring-launch scenarios, not hardware data."""
import argparse,sys
from dataclasses import replace
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import twin_articulated_inputs as inputs,test_twin_articulated_drive as fixture


def document(case,dt,unequal=False):
    m=fixture.ArticulatedDriveTests().model();e=inputs.single.e;lines=[];mm=m.mechanical.cable
    if unequal:
        base=mm.mechanical;second=replace(base,cells=3,ea=300.,density=.025,diameter=.006,width=.06,core_radius=.04,total_length=30.,hook_mass=.3,drum_center=(.1,0.,.1),axis=(1.,0.,0.))
        mm=replace(mm,line_models=(base,second));m=replace(m,mechanical=replace(m.mechanical,cable=mm))
    for i in (0,1):lines.append(e.Environment(mm.component(i),(e.Spring(e.Point('upper',mm.outlets[i]),e.Point('hook'),1.1,1000.,0.,'compression'),)))
    m=replace(m,mechanical=replace(m.mechanical,cable_environment=inputs.d.body.environment.Environment(mm,tuple(lines))))
    state=inputs.c.State(inputs.c.h.State(inputs.d.initial(m)));receivers=[]
    for i in (0,1):
        x,_=inputs.c.hook(m,state,i);center=x+np.array((.002 if i==0 else .006,1. if case=='miss-second' and i==1 else 0.,0.))
        receivers.append(inputs.c.Receiver(center=tuple(map(float,center)),stiffness=1000.,damping=2.,capacity=.5 if case=='weak-second' and i==1 else 1000.))
    commands=[dict(time=0.,requests=[0.,0.],clutch_capacities=[0.,0.],brake_capacities=[0.,0.],isolated=False),dict(time=.02,requests=[-10.,-20.],clutch_capacities=[1.,1.],brake_capacities=[0.,0.],isolated=case=='isolation')]
    return inputs.document(m,tuple(receivers),state,commands,dt,.04,('unequal-' if unequal else '')+'articulated-dual-'+case)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=('capture','miss-second','weak-second','isolation'),default='capture');p.add_argument('--dt',type=float,default=1e-4);p.add_argument('--unequal',action='store_true');a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    doc=document(a.case,a.dt,a.unequal);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(inputs.common.canonical(doc));print(a.output)
