"""Unpromoted directional interior flux with actual current and sparse intervals.

This changes a numerical flux, not the physical constitutive law. Original
boundary/drive equations remain intact. No legacy checkpoint is published.
"""
from types import SimpleNamespace
import numpy as np
from scripts import compiled_interval_backend as compiled, sparse_interval_backend as sparse, impedance_flux_candidate as flux

def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    dy,row=compiled.kernel.evaluate(m,y,drive_force,forces,gradient_parts)
    y=np.asarray(y);n=m.cells;rho=m.material.density;h=y[6]/n
    g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    stress,_,wave=compiled.kernel.reference.f.batch_law(m.material,g,gradient_parts)
    dg=np.diff(g,axis=0) if gradient_parts is None else np.diff(gradient_parts[0],axis=0)+np.diff(gradient_parts[1],axis=0)
    dv=np.diff(v,axis=0);inverse,direct,_=flux.corrections(m.material,g[:-1],g[1:],dv,dg)
    speed=np.maximum(wave[:-1],wave[1:])[:,None]
    # Central flux and ALE upwind terms cancel algebraically. Retain only
    # changed dissipation, avoiding subtraction of large central stresses.
    internal=.5*np.column_stack((speed*dg-inverse,rho*speed*dv-direct))
    faces=np.vstack((np.zeros(6),internal,np.zeros(6)));delta=(faces[:-1]-faces[1:])/h;delta[:,3:]/=rho
    dy[14:14+3*n]+=delta[:,:3].ravel();dy[14+3*n:]+=delta[:,3:].ravel()
    rate=float(h*np.sum(stress*delta[:,:3]+rho*v*delta[:,3:]))
    centers=h*(np.cumsum(delta[:,:3],axis=0)-.5*delta[:,:3]);gravity=float(-rho*h*(sum(centers)@np.asarray(m.gravity)))
    return dy,dict(row,numerical_energy_defect_rate=row['numerical_energy_defect_rate']-rate-gravity,gravity_geometry_defect_rate=row['gravity_geometry_defect_rate']-gravity,scope='Directional numerical interior flux candidate; original outlet/current equations, no rotating-body/guide qualification or checkpoint adoption')

reel=SimpleNamespace(**{**vars(compiled.reel),'evaluate':evaluate})
rigid=SimpleNamespace(**{**vars(compiled.rigid),'reel':reel})
drive=SimpleNamespace(**{**vars(compiled.drive),'evaluate':compiled.injected(compiled.evaluate,rigid=rigid)})
h=SimpleNamespace(**{**vars(compiled.h),'drive':drive})
_advance=compiled.injected(sparse.advance,h=h)
def advance(*args,**kwargs):
    state,report=_advance(*args,**kwargs)
    return state,dict(report,scope='Unpromoted directional interior flux, actual-current fixed modes and sparse Jacobian; not the original scalar-flux backend')
implicit=SimpleNamespace(**{**vars(compiled.implicit),'advance':advance,'h':h})
hybrid_advance=compiled.injected(compiled.events.advance,implicit=implicit)
