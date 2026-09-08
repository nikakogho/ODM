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


def document(cable,dt,gravity=(0.,0.,0.),*,contact=False,friction=.2,contact_chunk_edges=None):
    finite(dt,'engine timestep',positive=True)
    if len(gravity)!=3: raise EnergyError('gravity needs three coordinates')
    for value in gravity: finite(value,'gravity')
    finite(friction,'contact friction',nonnegative=True)
    if type(contact) is not bool: raise EnergyError('contact flag must be boolean')
    if contact_chunk_edges is not None and (type(contact_chunk_edges) is not int or contact_chunk_edges<1):
        raise EnergyError('contact chunk size must be a positive integer')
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
        deformable=ET.SubElement(root,'deformable')
        size=contact_chunk_edges or len(cable.reference_lengths)
        for start in range(0,len(cable.reference_lengths),size):
            stop=min(start+size,len(cable.reference_lengths)); count=stop-start
            # Each edge belongs to exactly one contact flex. Shared boundary
            # vertices reference existing bodies: no new mass or tendon.
            name='cable_contact' if start==0 else f'cable_contact_{start}'
            flex=ET.SubElement(deformable,'flex',name=name,dim='1',body=' '.join(bodies[start:stop+1]),vertex=numbers(vertices[3*start:3*(stop+1)]),
                               element=' '.join(str(x) for i in range(count) for x in (i,i+1)),radius=format(cable.radius,'.17g'))
            ET.SubElement(flex,'edge',stiffness='0',damping='0')
            # All cable-cable contact is disabled in this bounded prototype,
            # including between chunks; environment geoms retain type 1.
            ET.SubElement(flex,'contact',contype='2',conaffinity='1',condim='1' if friction==0 else '3',selfcollide='none',friction=numbers((friction,0.,0.)),solref='.0001 1',solimp='.9 .95 .001')
    return root


def xml(cable,dt,gravity=(0.,0.,0.),**kwargs):
    return ET.tostring(document(cable,dt,gravity,**kwargs),encoding='unicode')
