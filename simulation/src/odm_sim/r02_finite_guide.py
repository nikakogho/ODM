"""Finite circular frictionless contact span with evolving axial cable state.

Perfectly flexible cable, stationary rigid guide, maintained unilateral
contact only. Contact loss is detected and rejected, not clamped adhesive.
"""
from dataclasses import dataclass
import math
from . import stage12a3_guide_boundary as g


class ContactLoss(g.a.EnergyError): pass


@dataclass(frozen=True)
class Guide:
    radius: float = .05
    angle: float = math.pi/2
    center: tuple = (0.,0.,0.)
    radial: tuple = (1.,0.,0.)
    axis: tuple = (0.,0.,1.)

    def __post_init__(self):
        for name in ('radius','angle'): object.__setattr__(self,name,g.a.finite(getattr(self,name),name,positive=True))
        if self.angle>=2*math.pi: raise g.a.EnergyError('single guide arc must not overlap itself')
        object.__setattr__(self,'center',g.p.p.vector(self.center,'center'))
        object.__setattr__(self,'radial',g.unit(self.radial)); object.__setattr__(self,'axis',g.unit(self.axis))
        if abs(g.p.dot(self.radial,self.axis))>1e-12: raise g.a.EnergyError('guide radial and axis must be perpendicular')

    @property
    def length(self): return self.radius*self.angle

    @property
    def second(self): return g.p.p.cable.cross(self.axis,self.radial)

    def frame(self,y):
        theta=y/self.radius
        er=g.p.add(g.p.scale(self.radial,math.cos(theta)),g.p.scale(self.second,math.sin(theta)))
        tangent=g.p.add(g.p.scale(self.radial,-math.sin(theta)),g.p.scale(self.second,math.cos(theta)))
        return g.p.add(self.center,g.p.scale(er,self.radius)),er,tangent


def contact(guide,material,arc):
    positions=arc.positions
    if max(abs(positions[0]),abs(positions[-1]-guide.length))>1e-9: raise g.a.EnergyError('arc endpoints violate finite guide geometry')
    force=(0.,0.,0.); moment=(0.,0.,0.); samples=[]; minimum=math.inf
    for i,(stretch,v) in enumerate(zip(arc.stretches,arc.velocities)):
        y=(positions[i]+positions[i+1])/2; point,er,tangent=guide.frame(y)
        tension=material.ea*(stretch-1)
        normal_per_length=(tension-material.rho*v*v/stretch)/guide.radius
        minimum=min(minimum,normal_per_length)
        if normal_per_length<0: raise ContactLoss('required normal pressure is negative: cable detaches')
        df=g.p.scale(er,normal_per_length*stretch*arc.ds)
        force=g.p.add(force,df); moment=g.p.add(moment,g.p.p.cable.cross(point,df))
        samples.append({'point':point,'tangent':tangent,'normal_per_length':normal_per_length,'velocity':g.p.scale(tangent,v)})
    return {'force_on_cable':force,'moment_about_world_origin':moment,'minimum_normal_per_length':minimum,
        'normal_work_rate':sum(g.p.dot(g.p.scale(guide.frame((positions[i]+positions[i+1])/2)[1],row['normal_per_length']),row['velocity'])*arc.stretches[i]*arc.ds for i,row in enumerate(samples)),
        'arc_mass':material.rho*(arc.b-arc.a),'arc_energy':arc.inventory(material)['energy'],'samples':samples,
        'points':[guide.frame(y)[0] for y in positions]}


def advance(guide,material,states,dt):
    feed,arc,active=states
    if feed.b!=arc.a or arc.b!=active.a: raise g.a.EnergyError('material intervals must join')
    if max(abs(feed.positions[-1]),abs(active.left_position))>1e-9: raise g.a.EnergyError('straight-span endpoints must be local zero')
    contact(guide,material,arc)
    pairs=((feed,arc),(arc,active)); cuts=[]; boundaries=[]
    for left,right in pairs:
        il=(left.stretches[-1],left.velocities[-1]); ir=(right.stretches[0],right.velocities[0])
        common=g.a.face(material,il,ir,0); w=-common['velocity']/common['stretch']
        cuts.append(left.b+dt*w)
        boundaries.append((g.boundary(material,il,normal=1,w=w),g.boundary(material,ir,normal=-1,w=w)))
    c1,c2=cuts
    new=[]; ledgers=[]
    args=((feed,feed.a,c1,(feed.stretches[0],-feed.velocities[0]),boundaries[0][0]),
          (arc,c1,c2,boundaries[0][1],boundaries[1][0]),
          (active,c2,active.b,boundaries[1][1],(active.stretches[-1],-active.velocities[-1])))
    for state,lo,hi,lb,rb in args:
        updated,ledger=g.a.step(material,state,dt=dt,new_a=lo,new_b=hi,left_boundary=lb,right_boundary=rb)
        new.append(updated); ledgers.append(ledger)
    result=contact(guide,material,new[1])
    result.update(external_energy_input=sum(row['energy_input'] for row in ledgers),
                  numerical_energy_defect=sum(row['numerical_energy_defect'] for row in ledgers))
    return tuple(new),result
