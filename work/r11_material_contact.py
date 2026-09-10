"""Experimental potential-consistent contact addition to reduced ALE dynamics.

The baseline ALE residual remains; this does not declare full energy closure.
"""
from dataclasses import replace
import numpy as np
from . import r09_moving_carrier as material
from . import r11_self_contact as contact


def evaluate(m,c,y,**forces):
    d,row=material.evaluate(m,y,**forces)
    return augment(m,c,y,d,row)


def augment(m,c,y,d,row,*,compiled=False):
    n=m.cells;length,u=y[6:8];h=length/n
    p=np.vstack((y[:3],y[8:8+3*n].reshape(-1,3)))
    gradients=np.diff(p,axis=0)/h;g=gradients[0]
    v=np.vstack((y[3:6]+u*g,y[8+3*n:8+6*n].reshape(-1,3)))
    total=contact.cable(c,p,v,float(h),compiled=compiled)
    if total['pairs']==0:
        row.update(contact_energy=0.,contact_heat_rate=0.,contact_reel_force=0.,contact_pairs=0)
        return d,row
    if total['energy']>0. and h<=2*c.diameter:
        raise ValueError('Active contact below local-neighborhood validity bound')
    elastic=contact.cable(replace(c,damping=0.),p,v,float(h),compiled=compiled) if c.damping and total['energy']>0. else total
    upwind=material.transport.geometry_gradient(p,h,m.ea,m.transport,u)
    beta=np.linspace(1.,0.,n+1)
    q=-float(np.sum(elastic['force']*upwind*beta[:,None]))-elastic['energy']/length
    force=total['force'];rhs=np.concatenate((force[0],[force[0]@g+q]))
    if 'matrix' in row:response=np.linalg.solve(row['matrix'],rhs)
    else:
        m0=m.density*h/2;body=m.dry_carrier_mass+m.density*(m.total_length-length)
        du=row['response'][3]*(rhs[3]-m0*(g@force[0])/(body+m0))
        response=np.concatenate(((force[0]-m0*g*du)/(body+m0),[du]))
    d[3:6]+=response[:3];d[7]+=response[3]
    masses=np.full(n,m.density*h);masses[-1]=m.density*h/2+m.hook_mass
    d[8+3*n:8+6*n]+=(force[1:]/masses[:,None]).ravel()
    d[-2]+=total['loss']
    if 'energy' in row:row['energy']+=total['energy']
    row['accounted']+=total['energy']
    row.update(contact_energy=total['energy'],contact_heat_rate=total['loss'],contact_reel_force=q,contact_pairs=total['pairs'])
    return d,row
