"""Conservative directional-face delta on the existing translating ALE reel.

Only internal cable faces change. Outlet, carrier and reel equations are reused
unchanged. Numerical energy-rate differences are reported, never force feedback.
"""
import numpy as np
from scripts import ale_flux_reel as base,impedance_flux_candidate as flux

Model=base.Model
initial=base.initial
geometry=base.geometry


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.))):
    dy,row=base.evaluate(m,y,drive_force,forces);y=np.asarray(y);n=m.cells;rho=m.material.density;h=y[6]/n;u=y[7]
    g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    stress=base.f.batch_law(m.material,g)[0];speeds=-u*(1-np.arange(1,n)/n)
    old,_=base.f.batch_faces(m.material,g,v,speeds)
    inverse,direct,_=flux.corrections(m.material,g[:-1],g[1:],np.diff(v,axis=0))
    elastic=np.column_stack((-(v[:-1]+v[1:]+inverse)/2,-(stress[:-1]+stress[1:]+direct)/2))
    states=np.column_stack((g,rho*v))
    advection=-(speeds[:,None]*(states[:-1]+states[1:])+abs(speeds[:,None])*np.diff(states,axis=0))/2
    delta_faces=np.vstack((np.zeros(6),elastic+advection-old[:,:6],np.zeros(6)))
    delta=(delta_faces[:-1]-delta_faces[1:])/h;delta[:,3:]/=rho
    dy[14:14+3*n]+=delta[:,:3].ravel();dy[14+3*n:]+=delta[:,3:].ravel()
    energy_change=float(h*np.sum(stress*delta[:,:3]+rho*v*delta[:,3:]))
    center_rate_change=h*(np.cumsum(delta[:,:3],axis=0)-.5*delta[:,:3])
    gravity_change=float(-rho*h*(sum(center_rate_change)@np.asarray(m.gravity)))
    row=dict(row,numerical_energy_defect_rate=row['numerical_energy_defect_rate']-energy_change-gravity_change,
             gravity_geometry_defect_rate=row['gravity_geometry_defect_rate']-gravity_change,
             scope='Unpromoted directional interior faces on existing ideal translating ALE reel; no resolved guide, angular/body rotation or drive adoption')
    return dy,row
