"""Experimental hydrostatic reconstruction in the conservative ALE operator.

Reconstructed acoustic faces; original first-order material transport.
Stored energy remains the original cell-average energy, with its numerical
defect reported explicitly. Not a subcell-energy or slack/event qualification.
"""
import numpy as np
from scripts import ale_flux_reel as original
from scripts.curved_cell_reconstruction import reconstruct


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    dy,row=original.evaluate(m,y,drive_force,forces,gradient_parts)
    y=np.asarray(y,dtype=float);n=m.cells;rho=m.material.density;ea=m.material.ea
    h=y[6]/n;u=y[7];c=np.sqrt(ea/rho);gravity=np.asarray(m.gravity)
    g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3)
    reconstruction=[reconstruct(cell,ea,rho,float(h),gravity) for cell in g]
    p=np.array([r['face_tractions'] for r in reconstruction])
    gf=p/np.linalg.norm(p,axis=2)[:,:,None]+p/ea
    stress,_,wave=original.f.batch_law(m.material,g,gradient_parts)
    inlet=y[3:6]+u*g[0]
    directions=np.array([p[0,0],p[-1,1]])
    lengths=np.linalg.norm(directions,axis=1);directions/=lengths[:,None]
    tensions=lengths+rho*c*np.array([(v[0]-inlet)@directions[0],(y[11:14]-v[-1])@directions[1]])
    if min(tensions)<=0:raise ValueError('Reconstructed taut boundary clamp would activate')
    endpoints=tensions[:,None]*directions
    endpoint_delta=endpoints-row['endpoint_tractions']
    delta=np.zeros((n+1,6))
    delta[0,3:]=-endpoint_delta[0];delta[-1,3:]=-endpoint_delta[1]
    old_wave=np.maximum(wave[:-1],wave[1:])
    # Only acoustic flux changes. ALE transport remains conservative and
    # first order in the stored cell averages, including its |cut speed| term.
    delta[1:-1,:3]=-.5*(c*(gf[1:,0]-gf[:-1,1])-old_wave[:,None]*np.diff(g,axis=0))
    delta[1:-1,3:]=-.5*(p[:-1,1]+p[1:,0]-stress[:-1]-stress[1:])-.5*rho*(c-old_wave)[:,None]*np.diff(v,axis=0)
    change=(delta[:-1]-delta[1:])/h;change[:,3:]/=rho
    dg,dv=change[:,:3],change[:,3:]
    carrier=m.dry_mass+rho*(m.total_length-y[6]);winding=original.geometry(m,y[6])
    da=endpoint_delta[0]/carrier;du=float(endpoint_delta[0]@g[0])/winding['effective_mass'];dh=-endpoint_delta[1]/m.hook_mass
    corrected=dy.copy();corrected[3:6]+=da;corrected[7]+=du;corrected[11:14]+=dh
    corrected[14:14+3*n]+=dg.ravel();corrected[14+3*n:]+=dv.ravel()
    energy_change=float(h*np.sum(stress*dg+rho*v*dv)+carrier*y[3:6]@da+winding['effective_mass']*u*du+m.hook_mass*y[11:14]@dh)
    centers=h*(np.cumsum(dg,axis=0)-.5*dg)
    gravity_change=float(-rho*h*np.sum(centers,axis=0)@gravity)
    return corrected,dict(row,endpoint_tractions=endpoints,
        numerical_energy_defect_rate=row['numerical_energy_defect_rate']-energy_change-gravity_change,
        gravity_geometry_defect_rate=row['gravity_geometry_defect_rate']-gravity_change,
        reconstruction_max_error=max(r['average_error'] for r in reconstruction),
        scope='Experimental taut curved acoustic reconstruction with original ALE transport and cell-average energy. Numerical defect is not physical heat. No slack/contact/event or production qualification.')
