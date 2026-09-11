"""Fixed-material spatial flux cable with two freely translating endpoint masses.

No payout, storage, gravity, body rotation or contact. Boundary impedance and
interior Rusanov dissipation are numerical defects, never physical heat.
"""
from dataclasses import dataclass,field
import numpy as np
from scripts import spatial_material_flux as f


@dataclass(frozen=True)
class Model:
    material:f.Material=field(default_factory=f.Material)
    length:float=1.
    masses:tuple=(40.,.45)
    cells:int=8

    def __post_init__(self):
        if not isinstance(self.material,f.Material) or type(self.cells) is not int or self.cells<2 or self.cells>512:raise ValueError('Explicit bounded cable model')
        if not isinstance(self.masses,tuple) or len(self.masses)!=2 or any(type(v) not in (int,float) or not np.isfinite(v) or v<=0 for v in (self.length,*self.masses)):raise ValueError('Positive length and endpoint masses')


def initial(m,gradient=(1.01,0.,0.),velocity=(0.,0.,0.)):
    g=np.tile(gradient,(m.cells,1));v=np.tile(velocity,(m.cells,1));f.batch_inventory(m.material,0.,m.length,g,v)
    return np.r_[np.zeros(3),m.length*np.asarray(gradient),velocity,velocity,g.ravel(),v.ravel()]


def unpack(m,y):
    y=np.asarray(y,dtype=float)
    if y.shape!=(12+6*m.cells,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite endpoint/cable state')
    return y[:6].reshape(2,3),y[6:12].reshape(2,3),y[12:12+3*m.cells].reshape(m.cells,3),y[12+3*m.cells:].reshape(m.cells,3)


def evaluate(m,y,forces=((0.,0.,0.),(0.,0.,0.))):
    x,u,g,v=unpack(m,y);force=np.asarray(forces,dtype=float)
    if force.shape!=(2,3) or not np.all(np.isfinite(force)):raise ValueError('Two finite external endpoint forces')
    stress,potential,wave=f.batch_law(m.material,g);rho=m.material.density;h=m.length/m.cells
    flux,_=f.batch_faces(m.material,g,v,np.zeros(m.cells-1))
    directions=g/np.linalg.norm(g,axis=1)[:,None]
    left=max(0.,np.linalg.norm(stress[0])+rho*wave[0]*((v[0]-u[0])@directions[0]))*directions[0]
    right=max(0.,np.linalg.norm(stress[-1])+rho*wave[-1]*((u[1]-v[-1])@directions[-1]))*directions[-1]
    faces=np.vstack((np.r_[-u[0],-left],flux[:,:6],np.r_[-u[1],-right]))
    changes=(faces[:-1]-faces[1:])/h;changes[:,3:]/=rho
    acceleration=(force+np.vstack((left,-right)))/np.asarray(m.masses)[:,None]
    dy=np.r_[u.ravel(),acceleration.ravel(),changes[:,:3].ravel(),changes[:,3:].ravel()]
    interior=.5*np.maximum(wave[:-1],wave[1:])*(np.sum(np.diff(stress,axis=0)*np.diff(g,axis=0),axis=1)+rho*np.sum(np.diff(v,axis=0)**2,axis=1))
    defect=float(sum(interior)+(left-stress[0])@(v[0]-u[0])+(right-stress[-1])@(u[1]-v[-1]))
    energy=float(h*(sum(potential)+.5*rho*np.sum(v*v))+.5*np.sum(np.asarray(m.masses)[:,None]*u*u))
    momentum=h*rho*np.sum(v,axis=0)+np.sum(np.asarray(m.masses)[:,None]*u,axis=0)
    return dy,dict(energy=energy,momentum=momentum,numerical_dissipation_rate=defect,external_power=float(np.sum(force*u)),closure=x[1]-x[0]-h*np.sum(g,axis=0),endpoint_tractions=np.vstack((left,right)),scope='Fixed-material endpoint translation candidate; no payout or angular-momentum qualification')
