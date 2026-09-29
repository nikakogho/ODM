"""Independent circular-guide integral limit; prescribed instantaneous geometry.

Not a solved contact equilibrium or a cable-through-guide mission. It tests
spatial and quadrature accuracy against analytic force, energy and friction heat.
"""
import argparse,json
from pathlib import Path
import numpy as np
from experiments import variational_winding as w
from scripts import n09_guide_contact as contact,artifact_json


def case(n,order=8,angle=np.pi/2):
    radius=.26;diameter=.005;depth=.001;stiffness=100000.;mu=.2;rate=.5;stretch=1.001
    R=radius+diameter/2-depth;L=R*angle/stretch;s=np.linspace(0.,1.,n+1);theta=angle*s
    points=R*np.column_stack((np.cos(theta),np.sin(theta),np.zeros_like(theta)))
    model=w.Model(cells=n,outlet=tuple(points[0]),diameter=diameter);q,v=w.initial(model,length=L)
    q[7:7+3*n]=points[1:].ravel();v[6]=rate
    tangents=np.column_stack((-np.sin(theta),np.cos(theta),np.zeros_like(theta)))
    v[7:7+3*n]=(s[1:,None]*rate*stretch*tangents[1:]).ravel()
    guide=(contact.Sphere((0.,0.,0.),radius,stiffness,mu),)
    f,heat,energy,info=contact.evaluate(model,q,v,guide,order)
    speed=rate*stretch;factor=mu*speed/np.sqrt(speed**2+guide[0].speed_regularization**2)
    normal_integral=np.array([np.sin(angle),1-np.cos(angle),0.])*L/angle
    tangent_integral=np.array([np.cos(angle)-1,np.sin(angle),0.])*L/angle
    reaction=stiffness*depth*(-normal_integral+factor*tangent_integral)
    exact_heat=factor*stiffness*depth*L*speed;exact_energy=.5*stiffness*depth**2*L
    error=np.linalg.norm(info['reaction_N']-reaction);force_gate=2.+.005*np.linalg.norm(reaction)
    return dict(cells=n,order=order,angle_rad=float(angle),reaction_N=info['reaction_N'],exact_reaction_N=reaction,
        energy_J=energy,exact_energy_J=exact_energy,heat_rate_W=heat,exact_heat_rate_W=exact_heat,
        force_error_N=float(error),force_gate_N=float(force_gate),force_pass=bool(error<=force_gate),
        energy_relative_error=float(abs(energy-exact_energy)/exact_energy),heat_relative_error=float(abs(heat-exact_heat)/exact_heat))


def campaign():
    rows=[case(n,order,angle) for angle in (np.pi/4,np.pi/2) for n in (4,8,16,32,64) for order in (4,8,16)]
    return dict(cases=rows,scope='Analytic prescribed-circle guide quadrature/spatial limit; not contact equilibrium, runtime or real fairlead qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    r=campaign();args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(r),encoding='utf-8')
    print([v for v in r['cases'] if v['order']==8])
