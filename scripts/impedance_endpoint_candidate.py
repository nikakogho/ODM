"""Directional flux with freely translating endpoint masses; unpromoted."""
import numpy as np
from scipy.sparse import lil_matrix
from scripts import flux_endpoint_masses as base,impedance_flux_candidate as flux

Model=base.Model
initial=base.initial
unpack=base.unpack


def evaluate(m,y,forces=((0.,0.,0.),(0.,0.,0.))):
    x,u,g,v=unpack(m,y);external=np.asarray(forces,dtype=float)
    if external.shape!=(2,3) or not np.all(np.isfinite(external)):raise ValueError('Two finite external force ports')
    stress,potential,wave=base.f.batch_law(m.material,g);rho=m.material.density;h=m.length/m.cells
    directions=g/np.linalg.norm(g,axis=1)[:,None]
    left=max(0.,np.linalg.norm(stress[0])+rho*wave[0]*((v[0]-u[0])@directions[0]))*directions[0]
    right=max(0.,np.linalg.norm(stress[-1])+rho*wave[-1]*((u[1]-v[-1])@directions[-1]))*directions[-1]
    inv,direct,defect=flux.corrections(m.material,g[:-1],g[1:],np.diff(v,axis=0))
    interior=np.column_stack((-(v[:-1]+v[1:]+inv)/2,-(stress[:-1]+stress[1:]+direct)/2))
    faces=np.vstack((np.r_[-u[0],-left],interior,np.r_[-u[1],-right]))
    changes=(faces[:-1]-faces[1:])/h;changes[:,3:]/=rho
    acceleration=(external+np.vstack((left,-right)))/np.asarray(m.masses)[:,None]
    dy=np.r_[u.ravel(),acceleration.ravel(),changes[:,:3].ravel(),changes[:,3:].ravel()]
    loss=float(sum(defect)+(left-stress[0])@(v[0]-u[0])+(right-stress[-1])@(u[1]-v[-1]))
    energy=float(h*(sum(potential)+.5*rho*np.sum(v*v))+.5*np.sum(np.asarray(m.masses)[:,None]*u*u))
    energy_rate=float(h*np.sum(stress*changes[:,:3]+rho*v*changes[:,3:])+np.sum(np.asarray(m.masses)[:,None]*u*acceleration))
    return dy,dict(energy=energy,energy_rate=energy_rate,numerical_dissipation_rate=loss,external_power=float(np.sum(external*u)),momentum=rho*h*sum(v)+np.sum(np.asarray(m.masses)[:,None]*u,axis=0),closure=x[1]-x[0]-h*sum(g),endpoint_tractions=np.vstack((left,right)))


def sparsity(n):
    size=12+6*n;out=lil_matrix((size+1,size+1),dtype=int)
    out[:6,6:12]=1
    for i in range(n):
        rows=list(range(12+3*i,15+3*i))+list(range(12+3*n+3*i,15+3*n+3*i))
        columns=[]
        for j in range(max(0,i-1),min(n,i+2)):
            columns+=list(range(12+3*j,15+3*j))+list(range(12+3*n+3*j,15+3*n+3*j))
        if i==0:columns+=list(range(6,9))
        if i==n-1:columns+=list(range(9,12))
        for row in rows:out[row,columns]=1
    out[6:9,6:9]=1;out[6:9,12:15]=1;out[6:9,12+3*n:15+3*n]=1
    out[9:12,9:12]=1;out[9:12,9+3*n:12+3*n]=1;out[9:12,9+6*n:12+6*n]=1
    out[-1,:-1]=1
    return out.tocsr()
