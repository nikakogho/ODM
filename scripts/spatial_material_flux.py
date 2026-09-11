"""Provisional 3D material-gradient/momentum ALE finite volumes.

Extends the existing R09 flux idea to vectors. No contact, spool or body join.
Numerical energy defect remains separate from physical heat.
"""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Material:
    ea: float = 100.
    density: float = .2

    def __post_init__(self):
        if any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in (self.ea,self.density)):raise ValueError('Positive finite material parameters')

    def law(self,gradient):
        g=np.asarray(gradient,dtype=float)
        if g.shape!=(3,) or not np.all(np.isfinite(g)):raise ValueError('Finite spatial material gradient')
        length=float(np.linalg.norm(g))
        if length<=1e-12:raise ValueError('Collapsed material cell')
        strain=max(0.,length-1.)
        return self.ea*strain*g/length,.5*self.ea*strain**2,np.sqrt(self.ea/self.density) if strain else 0.


def face(material,left,right,speed):
    if not np.isfinite(speed):raise ValueError('Finite material cut speed')
    rows=[]
    for gradient,velocity in (left,right):
        velocity=np.asarray(velocity,dtype=float)
        if velocity.shape!=(3,) or not np.all(np.isfinite(velocity)):raise ValueError('Finite material velocity')
        stress,potential,wave=material.law(gradient);gradient=np.asarray(gradient)
        energy=potential+.5*material.density*(velocity@velocity)
        rows.append((np.r_[gradient,material.density*velocity,energy],np.r_[-velocity-speed*gradient,-stress-speed*material.density*velocity,-stress@velocity-speed*energy],wave))
    bound=abs(speed)+max(row[2] for row in rows)
    flux=(rows[0][1]+rows[1][1])/2-bound*(rows[1][0]-rows[0][0])/2
    return flux,bound


def inventory(material,a,b,gradient,velocity):
    g=np.asarray(gradient);v=np.asarray(velocity)
    if g.ndim!=2 or g.shape[1]!=3 or v.shape!=g.shape or len(g)<2 or not np.all(np.isfinite(v)) or not np.isfinite(a+b) or b<=a:raise ValueError('Finite complete spatial material domain')
    h=(b-a)/len(g);potential=sum(material.law(x)[1] for x in g)
    return dict(mass=material.density*(b-a),momentum=material.density*h*np.sum(v,axis=0),energy=float(h*(potential+.5*material.density*np.sum(v*v))))


def step(material,a,b,gradient,velocity,dt,new_a,new_b,left=None,right=None,periodic=False):
    before=inventory(material,a,b,gradient,velocity);g=np.asarray(gradient);v=np.asarray(velocity);n=len(g);old_h=(b-a)/n
    if not np.isfinite(dt) or dt<=0 or not np.isfinite(new_a+new_b) or new_b<=new_a:raise ValueError('Resolved finite step/domain')
    if periodic and abs((new_b-new_a)-(b-a))>64*np.finfo(float).eps*max(abs(a),abs(b),abs(new_a),abs(new_b),b-a):raise ValueError('Periodic translated cuts keep fixed domain length')
    if periodic:left=(g[-1],v[-1]);right=(g[0],v[0])
    if left is None or right is None:raise ValueError('Explicit incoming/outgoing face states')
    values=[left,*list(zip(g,v)),right];wa=(new_a-a)/dt;wb=(new_b-b)/dt;h=(new_b-new_a)/n
    rows=[face(material,values[i],values[i+1],wa+(wb-wa)*i/n) for i in range(n+1)]
    bound=max(x[1] for x in rows)
    if dt*bound/min(old_h,h)>.5+1e-12:raise ValueError('Material flux CFL exceeds 0.5')
    flux=np.array([row[0] for row in rows]);new_g=(old_h*g+dt*(flux[:-1,:3]-flux[1:,:3]))/h
    new_v=(old_h*material.density*v+dt*(flux[:-1,3:6]-flux[1:,3:6]))/(h*material.density)
    after=inventory(material,new_a,new_b,new_g,new_v)
    if dt*(max(material.law(x)[2] for x in new_g)+max(abs(wa),abs(wb)))/min(old_h,h)>.5+1e-12:raise ValueError('Newly active tension requires smaller step')
    energy_input=dt*(flux[0,6]-flux[-1,6])
    return new_g,new_v,dict(mass_input=material.density*((new_b-new_a)-(b-a)),momentum_input=dt*(flux[0,3:6]-flux[-1,3:6]),energy_input=float(energy_input),numerical_energy_defect=float(before['energy']+energy_input-after['energy']),left_position_increment=-dt*flux[0,:3])
