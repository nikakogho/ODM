"""Optional fixed-material cable XML; not the accepted R13 runtime.

All strand mass is assigned once to vertices. Tension-only spatial tendons
store axial energy; an optional one-dimensional flex supplies contact geometry,
not extra mass or elastic forces. MuJoCo is imported only by engine clients.
"""
from dataclasses import dataclass
import math
import xml.etree.ElementTree as ET
from .stage12a2_energy_ports import EnergyError,finite


@dataclass(frozen=True)
class Cable:
    points: tuple
    reference_lengths: tuple
    payload_masses: tuple
    density: float = .015
    ea: float = 2.5e6
    radius: float = .0025
    pinned: tuple = ()
    def __post_init__(self):
        n=len(self.points)
        if n<2 or len(self.reference_lengths)!=n-1 or len(self.payload_masses)!=n: raise EnergyError('fixed-material cable dimensions disagree')
        for point in self.points:
            if len(point)!=3: raise EnergyError('cable point requires three coordinates')
            for x in point: finite(x,'cable point')
        for a,b in zip(self.points,self.points[1:]):
            if math.dist(a,b)<=0: raise EnergyError('coincident adjacent cable points')
        for value in self.reference_lengths: finite(value,'reference interval',positive=True)
        for value in self.payload_masses: finite(value,'payload mass',nonnegative=True)
        for name in ('density','ea','radius'): finite(getattr(self,name),name,positive=True)
        if len(set(self.pinned))!=len(self.pinned) or any(type(i) is not int or not 0<=i<n for i in self.pinned): raise EnergyError('invalid pinned material indices')

    @property
    def masses(self):
        result=list(self.payload_masses)
        for i,length in enumerate(self.reference_lengths):
            half=.5*self.density*length; result[i]+=half; result[i+1]+=half
        return tuple(result)


def numbers(values): return ' '.join(format(float(x),'.17g') for x in values)


def document(cable,dt,gravity=(0.,0.,0.),*,contact=False,friction=.2):
    finite(dt,'engine timestep',positive=True)
    if len(gravity)!=3: raise EnergyError('gravity needs three coordinates')
    for value in gravity: finite(value,'gravity')
    finite(friction,'contact friction',nonnegative=True)
    if type(contact) is not bool: raise EnergyError('contact flag must be boolean')
    root=ET.Element('mujoco',model='R13 fixed-material experimental cable')
    option=ET.SubElement(root,'option',timestep=format(dt,'.17g'),gravity=numbers(gravity),integrator='RK4',cone='elliptic',solver='Newton',tolerance='1e-12',iterations='100')
    ET.SubElement(option,'flag',autoreset='disable',energy='enable')
    world=ET.SubElement(root,'worldbody'); bodies=[]; vertices=[]
    for i,(point,mass) in enumerate(zip(cable.points,cable.masses)):
        if i in cable.pinned:
            ET.SubElement(world,'site',name=f'cable_site_{i}',pos=numbers(point),size='.001')
            bodies.append('world'); vertices.extend(point)
        else:
            body=ET.SubElement(world,'body',name=f'cable_node_{i}',pos=numbers(point))
            inertia=.4*mass*cable.radius**2
            ET.SubElement(body,'inertial',pos='0 0 0',mass=format(mass,'.17g'),diaginertia=numbers((inertia,)*3))
            for axis in ((1,0,0),(0,1,0),(0,0,1)): ET.SubElement(body,'joint',type='slide',axis=numbers(axis))
            ET.SubElement(body,'site',name=f'cable_site_{i}',size='.001')
            bodies.append(f'cable_node_{i}'); vertices.extend((0.,0.,0.))
    tendons=ET.SubElement(root,'tendon')
    for i,length in enumerate(cable.reference_lengths):
        tendon=ET.SubElement(tendons,'spatial',name=f'cable_edge_{i}',stiffness=format(cable.ea/length,'.17g'),springlength=numbers((0.,length)),damping='0')
        for j in (i,i+1): ET.SubElement(tendon,'site',site=f'cable_site_{j}')
    if contact:
        flex=ET.SubElement(ET.SubElement(root,'deformable'),'flex',name='cable_contact',dim='1',body=' '.join(bodies),vertex=numbers(vertices),
                           element=' '.join(str(x) for i in range(len(cable.points)-1) for x in (i,i+1)),radius=format(cable.radius,'.17g'))
        ET.SubElement(flex,'edge',stiffness='0',damping='0')
        ET.SubElement(flex,'contact',condim='1' if friction==0 else '3',selfcollide='none',friction=numbers((friction,0.,0.)),solref='.0001 1',solimp='.9 .95 .001')
    return root


def xml(cable,dt,gravity=(0.,0.,0.),**kwargs):
    return ET.tostring(document(cable,dt,gravity,**kwargs),encoding='unicode')
