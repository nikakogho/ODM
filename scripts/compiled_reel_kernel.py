"""Unpromoted compiled evaluation of the existing Rusanov ALE equations.

No fastmath, physical parameter change, flux substitution or ledger correction.
"""
import numpy as np
from numba import njit
from scripts import ale_flux_reel as reference


@njit(cache=False)
def raw(y,ea,rho,total,dry,hook_mass,gravity,r,rp,rotor,rotor_derivative,drive_force,forces,base,increment,use_parts):
    n=(len(y)-14)//6;h=y[6]/n;u=y[7];hdot=u/n;g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    stress=np.zeros((n,3));potential=np.zeros(n);wave=np.zeros(n);direction=np.zeros((n,3))
    for i in range(n):
        norm=np.sqrt(np.sum(g[i]*g[i]));strain=norm-1
        if use_parts:
            bn=np.sqrt(np.sum(base[i]*base[i]));strain=bn-1+np.sum(2*base[i]*increment[i]+increment[i]*increment[i])/(norm+bn)
        strain=max(0.,strain);direction[i]=g[i]/norm;stress[i]=ea*strain*direction[i];potential[i]=.5*ea*strain*strain
        if strain>0:wave[i]=np.sqrt(ea/rho)
    inlet=y[3:6]+u*g[0]
    left_tension=max(0.,np.sqrt(np.sum(stress[0]*stress[0]))+rho*wave[0]*np.sum((v[0]-inlet)*direction[0]))*direction[0]
    correction=rho*abs(u)*(v[0]-inlet);left=left_tension+correction
    right=max(0.,np.sqrt(np.sum(stress[-1]*stress[-1]))+rho*wave[-1]*np.sum((y[11:14]-v[-1])*direction[-1]))*direction[-1]
    faces=np.zeros((n+1,6));faces[0,:3]=-y[3:6];faces[0,3:]=-left+rho*u*inlet;faces[n,:3]=-y[11:14];faces[n,3:]=-right
    for i in range(n-1):
        speed=-u*(1-(i+1)/n);bound=abs(speed)+max(wave[i],wave[i+1]);dg=g[i+1]-g[i]
        if use_parts:dg=base[i+1]-base[i]+increment[i+1]-increment[i]
        faces[i+1,:3]=(-v[i]-v[i+1]-speed*(g[i]+g[i+1])-bound*dg)/2
        faces[i+1,3:]=(-stress[i]-stress[i+1]-speed*rho*(v[i]+v[i+1])-bound*rho*(v[i+1]-v[i]))/2
    dg=np.zeros((n,3));dv=np.zeros((n,3))
    for i in range(n):
        dg[i]=(faces[i,:3]-faces[i+1,:3]-hdot*g[i])/h
        dv[i]=(faces[i,3:]-faces[i+1,3:]-rho*hdot*v[i])/(rho*h)+gravity
    carrier=dry+rho*(total-y[6]);acc=(left-rho*u*u*g[0]+forces[0])/carrier+gravity
    du=(drive_force+np.sum(left*g[0])-potential[0]-.5*rho*u*u*(np.sum(g[0]*g[0])-1)+rotor*rp/r*u*u)/rotor
    hook_acc=(-right+forces[1])/hook_mass+gravity
    dy=np.zeros_like(y);dy[:3]=y[3:6];dy[3:6]=acc;dy[6]=u;dy[7]=du;dy[8:11]=y[11:14];dy[11:14]=hook_acc;dy[14:14+3*n]=dg.ravel();dy[14+3*n:]=dv.ravel()
    free=np.sum(potential)+.5*rho*np.sum(v*v)
    energy=h*free+.5*carrier*np.sum(y[3:6]*y[3:6])+.5*rotor*u*u+.5*hook_mass*np.sum(y[11:14]*y[11:14])
    rate=hdot*free+h*np.sum(stress*dg+rho*v*dv)+carrier*np.sum(y[3:6]*acc)-.5*rho*u*np.sum(y[3:6]*y[3:6])+rotor*u*du+.5*rotor_derivative*u**3+hook_mass*np.sum(y[11:14]*hook_acc)
    momentum=carrier*y[3:6]+hook_mass*y[11:14]+rho*h*np.sum(v,axis=0)
    gs=np.zeros(3);dgs=np.zeros(3);centers=np.zeros(3);center_rates=np.zeros(3)
    for i in range(n):
        gs+=g[i];dgs+=dg[i];centers+=y[:3]+h*(gs-.5*g[i]);center_rates+=y[3:6]+hdot*(gs-.5*g[i])+h*(dgs-.5*dg[i])
    ge=-carrier*np.sum(gravity*y[:3])-hook_mass*np.sum(gravity*y[8:11])-rho*h*np.sum(centers*gravity)
    gr=rho*u*np.sum(gravity*y[:3])-carrier*np.sum(gravity*y[3:6])-hook_mass*np.sum(gravity*y[11:14])-rho*hdot*np.sum(centers*gravity)-rho*h*np.sum(center_rates*gravity)
    power=drive_force*u+np.sum(forces[0]*y[3:6])+np.sum(forces[1]*y[11:14])
    tractions=np.empty((2,3));tractions[0]=left_tension;tractions[1]=right
    return dy,energy+ge,momentum,y[8:11]-y[:3]-h*gs,power-rate-gr,-np.sum(gravity*momentum)-gr,power,inlet,tractions,correction


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    y=np.asarray(y,dtype=float);forces=np.asarray(forces,dtype=float);n=m.cells
    if y.shape!=(14+6*n,) or not np.all(np.isfinite(y)) or not np.isfinite(drive_force) or forces.shape!=(2,3) or not np.all(np.isfinite(forces)):raise ValueError('Complete finite compiled mechanical inputs')
    if not 0<y[6]<m.total_length:raise ValueError('Free/stored material exhausted')
    g=y[14:14+3*n].reshape(n,3)
    if np.min(np.linalg.norm(g,axis=1))<=1e-12:raise ValueError('Collapsed material cell')
    base=np.zeros_like(g);inc=np.zeros_like(g)
    if gradient_parts is not None:
        base,inc=map(np.asarray,gradient_parts)
        if base.shape!=g.shape or inc.shape!=g.shape or not np.all(np.isfinite(base)) or not np.all(np.isfinite(inc)) or not np.array_equal(base+inc,g) or np.min(np.linalg.norm(base,axis=1))<=1e-12:raise ValueError('Exact finite gradient parts')
    geo=reference.geometry(m,y[6]);result=raw(y,m.material.ea,m.material.density,m.total_length,m.dry_mass,m.hook_mass,np.asarray(m.gravity),geo['radius'],geo['radius_derivative'],geo['effective_mass'],geo['effective_mass_derivative'],drive_force,forces,base,inc,gradient_parts is not None)
    dy,energy,momentum,closure,defect,gdefect,power,inlet,tractions,correction=result
    return dy,dict(energy=energy,momentum=momentum,total_mass=m.dry_mass+m.hook_mass+m.material.density*m.total_length,closure=closure,numerical_energy_defect_rate=defect,gravity_geometry_defect_rate=gdefect,external_power=power,inlet_velocity=inlet,endpoint_tractions=tractions,outlet_numerical_force=correction,radius=geo['radius'],storage_model='constant-radius' if m.winding is None else 'equivalent-annulus',scope='Compiled unchanged mechanical equations; unpromoted runtime candidate')
