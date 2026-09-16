"""Same directional ALE momentum flux, evaluated without large-stress subtraction.

Unpromoted arithmetic candidate. Uses the existing constitutive stress-jump
identity and leaves boundary forces, kinematics and physical heat unchanged.
"""
import numpy as np
from types import SimpleNamespace
from scripts import directional_drive_candidate as original
from scripts import inventory_kernel,carrier_locked_interval as interval


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    dy,row=original.evaluate(m,y,drive_force,forces,gradient_parts)
    y=np.asarray(y);n=m.cells;rho=m.material.density;h=y[6]/n;u=y[7];hdot=u/n
    g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    stress,_,wave=original.compiled.kernel.reference.f.batch_law(m.material,g,gradient_parts)
    direction=g/np.linalg.norm(g,axis=1)[:,None];pressure=np.linalg.norm(stress,axis=1)
    jump=np.diff(g,axis=0) if gradient_parts is None else np.diff(gradient_parts[0],axis=0)+np.diff(gradient_parts[1],axis=0)
    ds=original.flux.stress_jump(m.material,g[:-1],g[1:],jump)
    _,direct,_=original.flux.corrections(m.material,g[:-1],g[1:],np.diff(v,axis=0),jump)
    speed=-u*(1-np.arange(1,n)/n)
    transport=np.zeros((n+1,3));inlet=y[3:6]+u*g[0];transport[0]=rho*u*inlet
    transport[1:n]=-.5*speed[:,None]*rho*(v[:-1]+v[1:])-.5*direct-.5*abs(speed[:,None])*rho*np.diff(v,axis=0)
    stress_force=np.zeros((n,3))
    if n>2:stress_force[1:-1]=.5*original.flux.stress_jump(m.material,g[:-2],g[2:],jump[:-1]+jump[1:])
    left_velocity=rho*wave[0]*float((v[0]-inlet)@direction[0]);right_velocity=rho*wave[-1]*float((y[11:14]-v[-1])@direction[-1])
    stress_force[0]=min(pressure[0],-left_velocity)*direction[0]-rho*abs(u)*(v[0]-inlet)+.5*ds[0]
    stress_force[-1]=max(-pressure[-1],right_velocity)*direction[-1]+.5*ds[-1]
    stable=(stress_force+transport[:-1]-transport[1:]-rho*hdot*v)/(rho*h)+np.array(m.gravity)
    old=dy[14+3*n:].reshape(n,3).copy();dy[14+3*n:]=stable.ravel()
    changed_rate=float(rho*h*np.sum(v*(stable-old)))
    return dy,dict(row,numerical_energy_defect_rate=row['numerical_energy_defect_rate']-changed_rate,scope='Unpromoted stable directional momentum-flux arithmetic; same boundary forces and physical laws')


def adapters():
    current=interval.current;cable=current.cable
    carrier=SimpleNamespace(**{**vars(cable.carrier),'acceleration':inventory_kernel.acceleration})
    directional=SimpleNamespace(**{**vars(cable.directional),'evaluate':evaluate})
    fast_cable=SimpleNamespace(**{**vars(cable),'carrier':carrier,'directional':directional,'evaluate':inventory_kernel.injected(cable.evaluate,carrier=carrier,directional=directional)})
    fast_current=SimpleNamespace(**{**vars(current),'cable':fast_cable,'evaluate':inventory_kernel.injected(current.evaluate,cable=fast_cable)})
    return fast_current,inventory_kernel.injected(interval.advance,current=fast_current)
