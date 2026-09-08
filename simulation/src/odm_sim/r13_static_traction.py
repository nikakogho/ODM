"""Instantaneous sticking feasibility with finite brake and contact capacities.

This is an independently checked constrained-force solve, not a time-stepping
static/kinetic transition model. The contact-force distribution may be
nonunique; a feasible LP solution is not a unique local stress prediction.
"""
import numpy as np
from scipy.optimize import linprog
from . import r13_sliding_traction as sliding
from .stage12a2_energy_ports import finite, EnergyError


def incidence(model,q,u):
    _,geom,b,t,_=sliding.chain.arc_point(model,q,u)
    result=t@(b-geom); result[14]-=model.cable.radius; return result


def solve(model,state,mu_static,brake_limit,force=None,method='highs'):
    finite(mu_static,'static friction coefficient',nonnegative=True); finite(brake_limit,'brake torque capacity',nonnegative=True)
    if method not in ('highs','highs-ds','highs-ipm'): raise EnergyError('unsupported static feasibility method')
    if model.cable.quadrature_order<model.arc_degree+1: raise EnergyError('insufficient static contact resolution')
    base=sliding.chain.evaluate(model,state,force,check_contact=False); q=np.array(state.q); v=np.array(state.v)
    contacts=sliding.ports(model,state); j=np.column_stack([c['incidence'] for c in contacts]); count=j.shape[1]
    if max(abs(j.T@v))>1e-9 or abs(v[14])>1e-9: raise EnergyError('state is outside instantaneous sticking domain')
    mass=base['mass']; inverse=np.linalg.inv(mass); _,constraint=sliding.chain.constraint(model,q)
    invc=inverse@constraint.T; mobility=inverse-invc@np.linalg.solve(constraint@invc,constraint@inverse)
    brake=np.zeros(len(q)); brake[14]=1.; direction=mobility@brake; compliance=float(brake@direction)
    if compliance<=0: raise EnergyError('nonpositive brake mobility')
    brake_free=-float(brake@base['acceleration'])/compliance
    brake_response=-(brake@mobility@j)/compliance
    free=base['acceleration']+direction*brake_free
    mobility=mobility-np.outer(direction,direction)/compliance
    response=mobility@j
    normals=np.array([c['normal_constant'] for c in contacts]); na=np.array([c['normal_acceleration'] for c in contacts])
    normal_free=normals+na@free; normal_response=na@response
    capacity=mu_static*np.array([c['length_weight'] for c in contacts])
    eps=1e-25; nodes=sliding.chain.spatial.quadrature(model.cable.quadrature_order)[0]
    target=np.array([-float((incidence(model,q.astype(complex)+1j*eps*v,u).imag/eps)@v) for u in nodes])
    equality=j.T@response; rhs=target-j.T@free
    # Variables are signed contact forces and nonnegative absolute-value
    # auxiliaries. Minimum L1 selects one feasible field, not a physical unique
    # traction distribution. Independently verify the physical residuals below.
    identity=np.eye(count); zero=np.zeros((count,count))
    aub=np.vstack((np.c_[identity-capacity[:,None]*normal_response,zero],
                   np.c_[-identity-capacity[:,None]*normal_response,zero],
                   np.c_[-normal_response,zero],np.c_[identity,-identity],np.c_[-identity,-identity],
                   np.r_[brake_response,np.zeros(count)][None,:],np.r_[-brake_response,np.zeros(count)][None,:]))
    bub=np.r_[capacity*normal_free,capacity*normal_free,normal_free,np.zeros(2*count),brake_limit-brake_free,brake_limit+brake_free]
    eqscale=np.maximum(1e-8,np.maximum(np.max(abs(equality),axis=1),abs(rhs)))
    ubscale=np.maximum(1e-8,np.maximum(np.max(abs(aub),axis=1),abs(bub)))
    result=linprog(np.r_[np.zeros(count),np.ones(count)],A_ub=aub/ubscale[:,None],b_ub=bub/ubscale,
                   A_eq=np.c_[equality,zero]/eqscale[:,None],b_eq=rhs/eqscale,
                   bounds=[(None,None)]*count+[(0,None)]*count,method=method,
                   options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
    if result.status==2: return {'feasible':False,'solver_status':2,'message':result.message,'method':method}
    if not result.success: raise EnergyError(f'static feasibility solver failed: {result.message}')
    forces=result.x[:count]; acceleration=free+response@forces; normal=normal_free+normal_response@forces
    brake_torque=float(brake_free+brake_response@forces)
    residual=float(np.max(abs(j.T@acceleration-target)))
    capacity_violation=float(max(0.,np.max(abs(forces)-capacity*normal),abs(brake_torque)-brake_limit,-np.min(normal)))
    if residual>1e-7 or capacity_violation>1e-8: raise EnergyError('static feasibility certificate failed independent residual check')
    return {'feasible':True,'solver_status':0,'method':method,'acceleration':acceleration,'forces':forces,'normal':normal,
            'brake_torque':brake_torque,'sticking_acceleration_residual':residual,'capacity_violation':capacity_violation,
            'contact_force_power':float((j.T@v)@forces),'brake_power':float(v[14]*brake_torque),
            'constraint_acceleration_change':float(np.max(abs(constraint@(acceleration-base['acceleration']))))}
