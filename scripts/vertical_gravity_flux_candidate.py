"""Opt-in gravity-balanced reconstruction for an upward taut vertical cable.

Same constitutive law and mechanical state. No arbitrary 3D, slack, contact,
or lifecycle qualification. This candidate is never substituted by default.
"""
import numpy as np
from scripts import ale_flux_reel as original


def evaluate(m,y,drive_force=0.,forces=((0.,0.,0.),(0.,0.,0.)),gradient_parts=None):
    y=np.asarray(y,dtype=float);n=m.cells
    if y.shape!=(14+6*n,) or not np.all(np.isfinite(y)):raise ValueError('Complete finite vertical candidate state')
    g=y[14:14+3*n].reshape(n,3);v=y[14+3*n:].reshape(n,3);gravity=np.asarray(m.gravity)
    if gravity[0]!=0 or gravity[2]!=0 or gravity[1]>0 or np.any(g[:,[0,2]]!=0) or np.any(g[:,1]<=1):
        raise ValueError('Upward taut vertical cable and downward vertical gravity required')
    if np.any(v[:,[0,2]]!=0) or np.any(y[[3,5,11,13]]!=0):raise ValueError('Vertical endpoint/material velocities required')
    dy,row=original.evaluate(m,y,drive_force,forces,gradient_parts)
    rho=m.material.density;length=y[6];h=length/n;speed=np.sqrt(m.material.ea/rho)
    stress,_,_=original.f.batch_law(m.material,g,gradient_parts)
    half=rho*gravity*h/2
    # Reconstruct physical endpoint tension at faces instead of cell centers.
    left=row['endpoint_tractions'][0]+half;right=row['endpoint_tractions'][1]-half
    # Original clamping is nonlinear. Refuse cases where adding a correction
    # after its clamp would no longer equal the reconstructed boundary law.
    inlet=y[3:6]+y[7]*g[0]
    raw_left=stress[0,1]+rho*speed*(v[0,1]-inlet[1])
    raw_right=stress[-1,1]+rho*speed*(y[12]-v[-1,1])
    if min(raw_left,raw_right,left[1],right[1])<=0:raise ValueError('Positive unclamped original and reconstructed boundary tensions required')
    # For the axial mode, use the departure from hydrostatic stress jump
    # (p_right - p_left + rho*gravity*h) in dissipative strain flux only.
    # The central interior momentum flux is unchanged by symmetric face shifts.
    delta_face=np.zeros((n+1,6));delta_face[1:-1,:3]=-gravity*h/(2*speed)
    delta_face[0,3:]=-half;delta_face[-1,3:]=half
    change=(delta_face[:-1]-delta_face[1:])/h;change[:,3:]/=rho
    dg,dv=change[:,:3],change[:,3:]
    carrier=m.dry_mass+rho*(m.total_length-length);winding=original.geometry(m,length)
    da=half/carrier;du=float(half@g[0])/winding['effective_mass'];dh=half/m.hook_mass
    corrected=dy.copy();corrected[3:6]+=da;corrected[7]+=du;corrected[11:14]+=dh
    corrected[14:14+3*n]+=dg.ravel();corrected[14+3*n:]+=dv.ravel()
    # Analytic energy-rate change due to the new flux and reciprocal endpoints.
    # This diagnostic changes no force and is not inferred from a target state.
    energy_rate_change=float(h*np.sum(stress*dg+rho*v*dv)+carrier*y[3:6]@da+winding['effective_mass']*y[7]*du+m.hook_mass*y[11:14]@dh)
    centers=h*(np.cumsum(dg,axis=0)-.5*dg)
    gravity_rate_change=float(-rho*h*(sum(centers)@gravity))
    return corrected,dict(row,endpoint_tractions=np.vstack((left,right)),
        numerical_energy_defect_rate=row['numerical_energy_defect_rate']-energy_rate_change-gravity_rate_change,
        gravity_geometry_defect_rate=row['gravity_geometry_defect_rate']-gravity_rate_change,
        scope='Opt-in vertical taut gravity-face reconstruction; physical endpoint forces updated reciprocally. No 3D/slack/eventful adoption.')
