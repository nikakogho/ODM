"""Quasistatic, sagittal force and moment balance of the virtual two-segment model."""
from dataclasses import dataclass
from math import atan2, cos, sin, radians, degrees
from scipy.optimize import brentq

from scripts import static_entry as prior

read,h,ROOT,require = prior.read,prior.h,prior.ROOT,prior.require
floor = prior.hold.floor


def turn(v,a):
    y,z = v[-2:]
    return (cos(a)*y-sin(a)*z,sin(a)*y+cos(a)*z)


@dataclass
class Model:
    kg: int
    flat: float
    upperMass: float
    gravity: float
    stiffness: float
    spring: float
    limit: float
    lower: tuple
    upper: tuple
    eye: tuple
    anchor: tuple
    tips: tuple
    wall: float
    sole: tuple

    @property
    def weight(self):
        return (self.kg+30)*self.gravity

    def torso(self,a):
        # Between the soft limits the resisting slope exceeds the largest
        # gravity slope. There is at most one zero for this lower inclination.
        def residual(b):
            return self.upperMass*self.gravity*turn(self.upper,b)[1]-self.spring*(b-a)
        return brentq(residual,a-self.limit,a+self.limit,xtol=1e-14)

    def solve(self,a,f,edge,*,upper=None):
        # Coordinates referred to the lower mass centre. +y up, +z to wall.
        b = self.torso(a) if upper is None else upper
        joint = turn(self.lower,a)
        uz = joint[1]+turn(self.upper,b)[1]
        massZ = uz*self.upperMass/(self.kg+30)
        tip = turn(self.sole[edge],a-self.flat)
        y = -joint[0]-tip[0]
        footZ = joint[1]+tip[1]
        points = [turn(v,a) for v in self.tips]
        eyeY,eyeZ = turn(self.eye,a)
        head = self.anchor[0]-y-eyeY
        require(head>0 and 0<=f<=1,'Invalid force direction')
        # z is the world position of the lower centre. Each pair of
        # unsaturated wall points is one parallel spring. Start with the
        # first row to touch, then add the second if it is also compressed.
        limits = [self.wall-v[1] for v in points]
        k = self.stiffness
        q = self.weight*f/head
        target = self.anchor[1]-eyeZ
        z = (q*target+k*min(limits))/(q+k)
        if z>max(limits):
            z = (q*target+k*sum(limits))/(q+2*k)
        loads = [k*max(0.,z-u) for u in limits]
        normal = q*(target-z)
        require(abs(normal-sum(loads))<1e-8,'Horizontal imbalance')
        moment = normal*eyeY-sum(n*v[0] for n,v in zip(loads,points,strict=True))
        moment -= self.weight*f*(eyeZ-massZ)
        ground = self.weight*(1-f)
        residual = moment-ground*(footZ-massZ)
        return dict(lower=a,upper=b,y=y,z=z,ground=ground,normal=normal,rows=loads,
                    pitch=residual,required=massZ+moment/ground if ground else None,
                    contact=footZ,centre=massZ,tipY=y+joint[0])

    def balance(self,f,span=radians(1)):
        back,front = [self.solve(self.flat,f,j) for j in (0,1)]
        if back['pitch']>=0>=front['pitch']:
            return dict(front,mode='flat',contact=front['required'] if f<1 else front['contact'],pitch=0.)
        # At positive rotation the front edge is lower. On the other
        # side the rear edge is lower. Never solve across that switch.
        side = int(front['pitch']>0)
        end = self.flat+span*(1 if side else -1)
        def function(angle):
            return self.solve(angle,f,side)['pitch']
        angle = brentq(function,*sorted([self.flat,end]),xtol=1e-14)
        return dict(self.solve(angle,f,side),mode=('rear','front')[side])


def model(kg,profile,feet,cfg,anchor):
    R = floor.frame.registration(kg)[0]
    flat = atan2(R[1,2],R[1,1])
    body,geo = cfg['body'],cfg['geometry']
    p = cfg['person']
    lower = kg*p['lower_fraction']+7.01
    ring = feet[profile]['dense'][0]
    bottom = [v for v in ring if abs(v[1]-min(x[1] for x in ring))<1e-8]
    sole = tuple(tuple(x/1000 for x in func(bottom,key=lambda v:v[2])[1:]) for func in (min,max))
    return Model(kg,flat,kg+30-lower,9.80665,7500.,300.,radians(20),
                 tuple(body['lower_com_to_joint_local_m'][1:]),tuple(body['joint_to_upper_com_local_m'][1:]),
                 tuple(geo['left_eye_lower_local_m'][1:]),tuple(anchor[1:]),
                 tuple(tuple(v[1:]) for v in read(h.entry.mid.source.OUTPUT)['meanTips']),
                 geo['wall_plane_z_m'],sole)
