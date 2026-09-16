"""Independent instantaneous angular-transport audit; never a force correction."""
import numpy as np
from scripts import carrier_cable_join as c


def rate(m,y,*,drive=None,hook_force=(0.,0.,0.)):
    y=np.asarray(y);dy,row=c.evaluate(m,y,drive=drive,hook_force=hook_force)
    q,v=y[:9],y[9:18];n=m.cells;rho=m.carrier.density;h=q[6]/n;hdot=v[6]/n
    r,_,_,_,jac=c.carrier.frames(m.carrier,q);point=q[:3]+r@np.array(m.carrier.outlet);mount_v=jac@v
    g=y[24:24+3*n].reshape(n,3);cv=y[24+3*n:].reshape(n,3);dg=dy[24:24+3*n].reshape(n,3);dv=dy[24+3*n:].reshape(n,3)
    centers=point+h*(np.cumsum(g,axis=0)-.5*g)
    center_rates=mount_v+hdot*(np.cumsum(g,axis=0)-.5*g)+h*(np.cumsum(dg,axis=0)-.5*dg)
    auxiliary=np.r_[point,mount_v,q[6],v[6],y[18:24],g.ravel(),cv.ravel()]
    operator=c.base.evaluate if m.flux=='scalar' else c.directional.evaluate
    _,boundary=operator(c.mechanical(m),auxiliary,forces=(np.zeros(3),hook_force))
    traction=boundary['endpoint_tractions'][0]+boundary['outlet_numerical_force']
    material_v=mount_v+v[6]*g[0];gravity=np.array(m.carrier.gravity)
    carrier_moment=m.carrier.dry_mass*q[:3]+rho*(m.carrier.total_length-q[6])*(q[:3]+r@np.array(m.carrier.drum_center))
    extra=np.zeros(9) if drive is None else np.asarray(drive)
    _,rotation_jac=c.carrier.reference.rotation(q[3:6])
    external_drive=np.cross(q[:3],extra[:3])+np.linalg.solve(rotation_jac.T,extra[3:6])
    # Open-system carrier law, derived without its numerical acceleration.
    carrier_rate=np.cross(point,traction-rho*v[6]*material_v)+np.cross(carrier_moment,gravity)+external_drive
    field_rate=rho*hdot*np.cross(centers,cv).sum(axis=0)+rho*h*(np.cross(center_rates,cv)+np.cross(centers,dv)).sum(axis=0)
    hook_rate=m.carrier.hook_mass*np.cross(y[18:21],dy[21:24])
    external=np.cross(carrier_moment+rho*h*centers.sum(axis=0)+m.carrier.hook_mass*y[18:21],gravity)+external_drive+np.cross(y[18:21],np.asarray(hook_force)+row['anchor_reaction'])
    predicted=carrier_rate+field_rate+hook_rate
    return dict(predicted_rate=predicted,external_torque=external,discrete_angular_source=predicted-external,scope='Diagnostic spatial angular source, not absorbed into physical momentum or fed into forces')
