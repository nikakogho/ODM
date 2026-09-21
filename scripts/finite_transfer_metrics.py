"""Dimensional comparison of the current two-segment receiver/drive layout."""
import numpy as np
from scripts import carrier_material_port as carrier


LIMITS=dict(position_m=1e-4,rotation_rad=1e-4,translation_rate_m_s=1e-3,
            rotation_coordinate_rate_rad_s=1e-3,motor_angle_rad=1e-3,
            gear_angle_rad=1e-4,motor_rate_rad_s=1e-2,current_A=1e-2,
            bus_V=1e-3,cable_position_m=1e-4,cable_material_velocity_m_s=1e-3,
            cable_tension_N=.1)


def cable_sample(model,state,labels):
    n=model.cells;y=np.asarray(state,dtype=float);length=y[6];start=model.carrier.total_length-length
    if not np.isfinite(length) or not 0<length<model.carrier.total_length:raise ValueError('Positive deployed length within inventory required')
    labels=np.asarray(labels,dtype=float)
    if labels.ndim!=1 or not len(labels) or not np.all(np.isfinite(labels)) or np.min(labels)<start-1e-12 or np.max(labels)>model.carrier.total_length+1e-12:raise ValueError('Labels must lie in common deployed material')
    h=length/n;g=y[24:24+3*n].reshape(n,3);v=y[24+3*n:24+6*n].reshape(n,3)
    r=carrier.frames(model.carrier,y[:9])[0];outlet=y[:3]+r@np.asarray(model.carrier.outlet)
    nodes=np.vstack([outlet,outlet+h*np.cumsum(g,axis=0)])
    xi=np.clip((labels-start)/h,0.,n);index=np.minimum(n-1,np.floor(xi).astype(int));fraction=xi-index
    positions=nodes[index]+h*fraction[:,None]*g[index]
    tension=model.carrier.ea*np.maximum(0.,np.linalg.norm(g[index],axis=1)-1.)
    # Conservative cell averages, not pointwise exact velocities or face fluxes.
    return positions,v[index],tension


def compare_states(coarse,first,fine,second):
    a=np.asarray(first,dtype=float);b=np.asarray(second,dtype=float);na=36+6*coarse.cells;nb=36+6*fine.cells
    if a.shape!=(na+20,) or b.shape!=(nb+20,) or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):raise ValueError('Complete finite two-segment receiver states')
    def values(y,n):
        return dict(position_m=np.r_[y[:3],y[18:21],y[n:n+3],y[6]],rotation_rad=np.r_[y[3:6],y[n+3:n+9]],translation_rate_m_s=np.r_[y[9:12],y[21:24],y[n+9:n+12],y[15]],rotation_coordinate_rate_rad_s=np.r_[y[12:15],y[n+12:n+18]],motor_angle_rad=y[7:8],gear_angle_rad=y[8:9],motor_rate_rad_s=y[16:17],current_A=y[n-12:n-11],bus_V=y[n-11:n-10])
    x,z=values(a,na),values(b,nb);errors={k:float(np.max(abs(x[k]-z[k]))) for k in x}
    if coarse.carrier.total_length!=fine.carrier.total_length:raise ValueError('Same material inventory required')
    total=coarse.carrier.total_length;labels=np.linspace(max(total-a[6],total-b[6]),total,65)
    left=cable_sample(coarse,a,labels);right=cable_sample(fine,b,labels)
    errors.update({k:float(np.max(abs(x-z))) for k,x,z in zip(('cable_position_m','cable_material_velocity_m_s','cable_tension_N'),left,right)})
    return errors


def compare_temporal_states(model, first, second):
    """Same-mesh temporal comparison using corresponding ALE cell averages.

    Common physical material-label sampling is retained for continuous cable
    positions. For discontinuous cell-average velocity/tension, sampling at a
    cell boundary can switch adjacent cells after roundoff-size payout changes.
    Compare the corresponding ALE averages instead. This is not a cross-mesh
    interpolation rule or an assertion that material cell boundaries coincide.
    """
    errors=compare_states(model,first,model,second)
    n=model.cells;a=np.asarray(first,dtype=float);b=np.asarray(second,dtype=float)
    ga=a[24:24+3*n].reshape(n,3);gb=b[24:24+3*n].reshape(n,3)
    va=a[24+3*n:24+6*n];vb=b[24+3*n:24+6*n]
    ta=model.carrier.ea*np.maximum(0.,np.linalg.norm(ga,axis=1)-1.)
    tb=model.carrier.ea*np.maximum(0.,np.linalg.norm(gb,axis=1)-1.)
    errors['cable_material_velocity_m_s']=float(np.max(abs(va-vb)))
    errors['cable_tension_N']=float(np.max(abs(ta-tb)))
    return errors
