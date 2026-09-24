"""Fixed-material, energy-consistent nodal reference with endpoint masses.

Reuses the existing nodal law. No ALE feed, reel, person or backend promotion.
Geometry is explicitly resolved; no hydrostatic forces inferred from averages.
"""
import numpy as np
from simulation.src.odm_sim import r10_planar_cable as nodal


def evaluate(model,length,endpoint_masses,y,forces):
    if model.dimension!=3 or model.viscosity!=0 or model.hardening!=0 or model.floor is not None or any(model.pinned):
        raise ValueError('Explicit undamped, contact-free, unpinned spatial reference required')
    if type(length) not in (int,float) or not np.isfinite(length) or length<=0:raise ValueError('Positive material length required')
    added=np.asarray(endpoint_masses,dtype=float);y=np.asarray(y,dtype=float)
    n=model.cells;size=3*(n+1)
    if added.shape!=(2,) or not np.all(np.isfinite(added)) or min(added)<0 or y.shape!=(2*size,):raise ValueError('Complete endpoint masses and nodal state required')
    p=y[:size].reshape(n+1,3);v=y[size:].reshape(n+1,3)
    state=nodal.State(0.,length,tuple(map(tuple,p)),tuple(map(tuple,v)),impulse=(0.,0.,0.))
    row=nodal.evaluate(model,state,end_forces=forces);a=row['acceleration'].copy();g=np.asarray(model.gravity)
    half=model.rho*length/(2*n)
    a[[0,-1]]=(half*a[[0,-1]]+added[:,None]*g)/(half+added)[:,None]
    energy=row['energy']+float(np.sum(added*(.5*np.sum(v[[0,-1]]**2,axis=1)-p[[0,-1]]@g)))
    momentum=row['momentum']+np.sum(added[:,None]*v[[0,-1]],axis=0)
    angular=row['angular_momentum']+np.sum(np.cross(p[[0,-1]],added[:,None]*v[[0,-1]]),axis=0)
    strain=np.linalg.norm(np.diff(p,axis=0),axis=1)/(length/n)-1
    return np.r_[row['position_rate'].ravel(),a.ravel()],dict(energy=energy,momentum=momentum,angular_momentum=angular,
        work=row['work'],strain=strain,tension=model.ea*np.maximum(strain,0.),mass=row['mass']+sum(added),
        scope='Fixed material resolved nodal reference. No numerical defect ledger or physical damping; no reel/person/ALE qualification.')


def fixture(n,gravity=(0.,-9.81,0.),traction=(1.,-2.,1.),length=3.):
    model=nodal.Model(dimension=3,cells=n,ea=10000.,rho=.2,viscosity=0.,gravity=gravity,contact_damping=0.)
    h=length/n;g=np.asarray(gravity);p=np.asarray(traction)-model.rho*((np.arange(n)+.5)*h)[:,None]*g
    gradients=p/np.linalg.norm(p,axis=1)[:,None]+p/model.ea
    positions=np.vstack((np.zeros(3),h*np.cumsum(gradients,axis=0)))
    masses=(40.,.45);end_mass=np.asarray(masses)+model.rho*h/2
    forces=np.vstack((-p[0]-end_mass[0]*g,p[-1]-end_mass[1]*g))
    y=np.r_[positions.ravel(),np.zeros(3*(n+1))]
    return model,length,masses,y,forces
