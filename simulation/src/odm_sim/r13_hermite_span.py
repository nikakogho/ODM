"""C1 piecewise material span with explicit global geometric Jacobians.

Internal mesh labels interpolate the moving endpoint labels. Material velocity
subtracts tangent times mesh-label rate; using geometric mesh velocity instead
would lose ALE mass/energy consistency. This primitive supplies integration,
not a stand-alone unconstrained acceleration solve.
"""
import numpy as np
from . import r13_taut_quadrature as taut
from . import r13_spatial_ale as spatial
from .stage12a2_energy_ports import EnergyError


def check(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db):
    p,t,g,d,da,db=map(np.asarray,(positions,tangents,position_jacobians,tangent_jacobians,da,db))
    if p.ndim!=2 or p.shape[1]!=3 or len(p)<2 or t.shape!=p.shape or g.ndim!=3 or g.shape[:2]!=p.shape or d.shape!=g.shape or da.shape!=(g.shape[2],) or db.shape!=da.shape:
        raise EnergyError('piecewise material span dimensions disagree')
    if any(not np.all(np.isfinite(x)) for x in (p,t,g,d,da,db)) or not np.isfinite(a) or not np.isfinite(b) or np.real(b-a)<=0:
        raise EnergyError('invalid piecewise material span')
    return p,t,g,d,da,db


def point(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db,cell,u):
    p,t,g,d,da,db=check(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db)
    cells=len(p)-1
    if type(cell) is not int or not 0<=cell<cells or not 0<=np.real(u)<=1:
        raise EnergyError('piecewise span evaluation outside element')
    return raw_point(p,t,g,d,a,b,da,db,cell,u)


def raw_point(p,t,g,d,a,b,da,db,cell,u):
    cells=len(p)-1
    h=(b-a)/cells; dh=(db-da)/cells
    h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
    x=h00*p[cell]+h10*h*t[cell]+h01*p[cell+1]+h11*h*t[cell+1]
    jac=h00*g[cell]+h01*g[cell+1]+h10*(h*d[cell]+np.outer(t[cell],dh))+h11*(h*d[cell+1]+np.outer(t[cell+1],dh))
    tangent=((6*u*u-6*u)*p[cell]+(3*u*u-4*u+1)*h*t[cell]+(-6*u*u+6*u)*p[cell+1]+(3*u*u-2*u)*h*t[cell+1])/h
    fraction=(cell+u)/cells; label_gradient=(1-fraction)*da+fraction*db
    material=jac-np.outer(tangent,label_gradient)
    return {'point':x,'geometric':jac,'material':material,'tangent':tangent,'label':a+(b-a)*fraction}


def integrals(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db,density,ea,gravity=(0.,0.,0.),order=8,velocity=None):
    p,t,g,d,da,db=check(positions,tangents,position_jacobians,tangent_jacobians,a,b,da,db)
    if density<=0 or ea<=0 or not np.isfinite(density) or not np.isfinite(ea): raise EnergyError('positive span density and EA required')
    gravity=np.asarray(gravity)
    if gravity.shape!=(3,) or not np.all(np.isfinite(gravity)): raise EnergyError('invalid span gravity')
    cells=len(p)-1; h=(b-a)/cells; dtype=np.result_type(p,t,g,d,a,b,float)
    matrix=np.zeros((g.shape[2],g.shape[2]),dtype=dtype) if velocity is None else 0.
    potential=0.; nodes,weights=spatial.quadrature(order)
    if velocity is not None:
        velocity=np.asarray(velocity)
        if velocity.shape!=(g.shape[2],) or not np.all(np.isfinite(velocity)): raise EnergyError('invalid span kinetic velocity')
        gv=g@velocity; dv=d@velocity; av=da@velocity; bv=db@velocity; hv=(bv-av)/cells
    for cell in range(cells):
        def tangent(u):
            return ((6*u*u-6*u)*p[cell]+(3*u*u-4*u+1)*h*t[cell]+(-6*u*u+6*u)*p[cell+1]+(3*u*u-2*u)*h*t[cell+1])/h
        for u,w in zip(nodes,weights):
            if velocity is None:
                row=raw_point(p,t,g,d,a,b,da,db,cell,u)
                matrix+=density*h*w*row['material'].T@row['material']; position=row['point']
            else:
                h00=2*u**3-3*u*u+1; h10=u**3-2*u*u+u; h01=-2*u**3+3*u*u; h11=u**3-u*u
                position=h00*p[cell]+h10*h*t[cell]+h01*p[cell+1]+h11*h*t[cell+1]
                fraction=(cell+u)/cells
                speed=h00*gv[cell]+h01*gv[cell+1]+h10*(h*dv[cell]+t[cell]*hv)+h11*(h*dv[cell+1]+t[cell+1]*hv)-tangent(u)*((1-fraction)*av+fraction*bv)
                matrix+=.5*density*h*w*(speed@speed)
            potential-=density*h*w*(gravity@position)
        potential+=taut.elastic_integral(tangent,ea,h,nodes,weights)
    return matrix,potential


def nodal_data(q,cells,a_index,b_index):
    """Independent position/tangent pairs first, two material-label indices.

This layout is for a reference fixture, not the final body's global layout.
The general integrator accepts arbitrary global Jacobians above.
"""
    q=np.asarray(q); n=len(q)
    if type(cells) is not int or cells<1 or a_index==b_index or min(a_index,b_index)<6*(cells+1) or max(a_index,b_index)>=n:
        raise EnergyError('invalid independent span coordinate layout')
    block=q[:6*(cells+1)].reshape(cells+1,2,3); p=block[:,0]; t=block[:,1]
    g=np.zeros((cells+1,3,n)); d=np.zeros_like(g)
    for k in range(cells+1): g[k,:,6*k:6*k+3]=np.eye(3); d[k,:,6*k+3:6*k+6]=np.eye(3)
    da=np.eye(n)[a_index]; db=np.eye(n)[b_index]
    return p,t,g,d,q[a_index],q[b_index],da,db
