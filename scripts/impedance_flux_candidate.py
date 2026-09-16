"""Unpromoted fixed-material entropy-dissipative vector cable flux.

Different impedances for longitudinal/transverse waves reduce the scalar
Rusanov over-damping. No ALE outlet, contact or lifecycle adoption is implied.
"""
import numpy as np
from scipy.integrate import solve_ivp
from scripts import spatial_material_flux as material_flux
from scripts.implicit_flux_trial import sparsity


def stress_jump(material,left,right,jump=None):
    left=np.asarray(left);right=np.asarray(right)
    a=np.linalg.norm(left,axis=1);b=np.linalg.norm(right,axis=1)
    sl=material_flux.batch_law(material,left)[0];sr=material_flux.batch_law(material,right)[0]
    delta=right-left if jump is None else jump
    result=sr-sl;taut=(a>1)&(b>1)
    change=np.sum((right+left)*delta,axis=1)/(a+b)
    result[taut]=material.ea*((1-1/b[taut,None])*delta[taut]+left[taut]*(change[taut]/(a[taut]*b[taut]))[:,None])
    return result


def corrections(material,left,right,velocity_jump,gradient_jump=None,floor=1e-6):
    if type(floor) not in (int,float) or not np.isfinite(floor) or not 0<floor<=1:raise ValueError('Explicit positive bounded impedance floor')
    left=np.asarray(left);right=np.asarray(right);dv=np.asarray(velocity_jump)
    if left.shape!=right.shape or dv.shape!=left.shape or not np.all(np.isfinite(dv)):raise ValueError('Matching finite face states')
    ds=stress_jump(material,left,right,gradient_jump)
    lengths=np.maximum(np.linalg.norm(left,axis=1),np.linalg.norm(right,axis=1))
    directions=left+right;norm=np.linalg.norm(directions,axis=1)
    fallback=norm<1e-12;directions[fallback]=left[fallback];norm=np.linalg.norm(directions,axis=1);directions/=norm[:,None]
    axial=np.sqrt(material.ea/material.density)
    # Keep the longitudinal impedance bounded through the taut/slack kink.
    # Using the mean stretch can assign almost zero impedance to a face with
    # nonzero tensile stress jump. This is a numerical flux, not slack stiffness.
    longitudinal=np.full_like(lengths,axial)
    transverse=axial*np.maximum(floor,np.sqrt(np.maximum(0,1-1/lengths)))
    zl=material.density*longitudinal;zt=material.density*transverse
    inverse=ds/zt[:,None]+directions*(np.sum(directions*ds,axis=1)*(1/zl-1/zt))[:,None]
    direct=dv*zt[:,None]+directions*(np.sum(directions*dv,axis=1)*(zl-zt))[:,None]
    defect=.5*np.sum(ds*inverse+dv*direct,axis=1)
    return inverse,direct,defect


def derivative(material,length,values,reference=None,*,floor=1e-6,report=False):
    if type(length) not in (int,float) or not np.isfinite(length) or length<=0:raise ValueError('Positive material length')
    delta=np.asarray(values,dtype=float)
    if delta.ndim!=1 or len(delta)%6 or len(delta)<12 or not np.all(np.isfinite(delta)):raise ValueError('Complete finite periodic state')
    delta=delta.reshape(-1,6);base=np.zeros_like(delta) if reference is None else np.asarray(reference).reshape(delta.shape)
    y=base+delta;g=y[:,:3];v=y[:,3:];h=length/len(y)
    stress=material_flux.batch_law(material,g)[0]
    right=np.roll(g,-1,axis=0);dg=np.roll(base[:,:3],-1,axis=0)-base[:,:3]+np.roll(delta[:,:3],-1,axis=0)-delta[:,:3]
    dv=np.roll(base[:,3:],-1,axis=0)-base[:,3:]+np.roll(delta[:,3:],-1,axis=0)-delta[:,3:]
    inv,direct,defect=corrections(material,g,right,dv,dg,floor)
    central_jump=dg+np.roll(dg,1,axis=0)
    central=stress_jump(material,np.roll(g,1,axis=0),right,central_jump)
    result=np.column_stack(((dv+np.roll(dv,1,axis=0)+inv-np.roll(inv,1,axis=0))/(2*h),
                            (central+direct-np.roll(direct,1,axis=0))/(2*material.density*h)))
    if not report:return result.ravel()
    energy_rate=float(h*np.sum(stress*result[:,:3]+material.density*v*result[:,3:]))
    return result.ravel(),dict(numerical_dissipation_rate=float(sum(defect)),energy_rate=energy_rate,momentum_rate=(material.density*h*sum(result[:,3:])).tolist())


def solve(material,length,g,v,duration,tolerance=1e-9):
    if not np.isfinite(duration+tolerance) or duration<=0 or not 1e-12<=tolerance<=1e-6:raise ValueError('Bounded finite integration controls')
    material_flux.batch_inventory(material,0,length,g,v)
    initial=np.column_stack((g,v)).ravel();calls=0
    def rhs(t,dy):
        nonlocal calls
        calls+=1
        if calls>30000:raise RuntimeError('Candidate RHS budget exceeded')
        return derivative(material,length,dy,initial)
    sol=solve_ivp(rhs,(0,duration),np.zeros_like(initial),method='Radau',jac_sparsity=sparsity(len(g)),rtol=tolerance,atol=tolerance*.01,max_step=duration/20)
    if not sol.success:raise RuntimeError(sol.message)
    final=(initial+sol.y[:,-1]).reshape(-1,6)
    energies=[material_flux.batch_inventory(material,0,length,*((initial+z).reshape(-1,6)[:,i:i+3] for i in (0,3)))['energy'] for z in sol.y.T]
    return final[:,:3],final[:,3:],dict(rhs_calls=calls,accepted_steps=len(sol.t)-1,maximum_energy_increase=float(max(np.diff(energies))),numerical_energy_loss=float(energies[0]-energies[-1]))
