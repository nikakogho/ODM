"""Unoccupied sagittal replay with prescribed lengths and inelastic floor impulses."""
from math import cos,sin

import numpy as np

from scripts import response_study as prior

kernel,path,require = prior.kernel,prior.path,prior.require
V,turn = kernel.V,kernel.slip.turn


def schedule(t,start,matched,extra):
    """Two smooth ramps, each one second with a half-second dwell."""
    def ramp(x):
        x = min(1.,max(0.,x))
        return x**3*(10+x*(-15+6*x)),30*x*x*(1-x)**2
    a,b = ramp(t)
    c,d = ramp(t-1.5)
    return start+(matched-start)*a-extra*c,(matched-start)*b-extra*d


def step_floor(m,q,v,acc,mass,dt,mu):
    # A vertical floor impulse at z contributes -z times the impulse to pitch.
    # Friction acts in the plane of the floor. The last coordinate adds gap/dt
    # to the outgoing edge speeds without changing the body's mass matrix.
    arms = np.array([turn(p,q[2]-m.flat) for p in m.sole])+turn(m.lower,q[2])
    gaps = q[0]+arms[:,0]
    J = np.array([[1.,0.,-arms[0,1],0.],[1.,0.,-arms[1,1],0.],[0.,1.,-q[0],0.]])
    normal = np.column_stack((J[:2],gaps))
    tangent = np.append(J[-1],0.)
    matrix = np.vstack((np.linalg.solve(mass,J.T),np.zeros(3)))
    ans = kernel.reactions(np.append(v/dt+acc,1/dt**2),matrix,normal,tangent,mu)
    require(len(ans)==1,f'Floor solve returned {len(ans)} modes')
    r = ans[0]
    out = dt*r['acc'][:4]
    load = J.T@r['forces']
    return out,load,r,gaps


def advance(ctx,m,q,v,paid,speed,dt,mu):
    scene,state,ports,local = ctx
    a = scene.i21.a5b
    b = a.body
    q,v0 = q.tolist(),v.tolist()
    pl,vl = (0.,*q[:2]),(0.,*v0[:2])
    ql,qu = path.quaternion(q[2]),path.quaternion(q[3])
    wl,wu = (v0[2],0.,0.),(v0[3],0.,0.)
    rl = V.rotate(ql,b.lower_com_to_joint_local_m)
    ru = V.rotate(qu,b.joint_to_upper_com_local_m)
    joint = V.add(pl,rl)
    pu = V.add(joint,ru)
    vu = V.add(vl,V.add(V.cross(wl,rl),V.cross(wu,ru)))
    y = V._pack(pl,ql,vl,wl,pu,qu,vu,wu)
    kin = V._kinematics(b,y)
    tips = path.read_tips()
    wall,loads,err = path.base.wide.split(scene,kin,tips)
    require(not wall.saturated and err<1e-7,'Wall law exceeded')
    force,moment = wall.force_n,wall.torque_about_lower_n_m
    # The upper centre velocity maps from the four generalized rates by B.
    B = np.array([[1.,0.,-rl[2],-ru[2]],[0.,1.,rl[1],ru[1]]])
    mass = np.diag([b.lower_mass_kg,b.lower_mass_kg,b.lower_inertia_local_kg_m2[0],
                    b.upper_inertia_local_kg_m2[0]])+b.upper_mass_kg*B.T@B
    require(abs(q[3]-q[2])<m.limit,'Joint outside linear range')
    energy = .5*v@mass@v+m.weight*kin['com'][1]+.5*m.spring*(q[3]-q[2])**2
    loss = b.air_drag_each_n_s_per_m*(V.dot(vl,vl)+V.dot(vu,vu))
    for tip in tips:
        arm = V.rotate(ql,tip)
        depth = pl[2]+arm[2]-scene.wall_plane_z_m
        if depth>0:
            energy += .25*scene.wall_stiffness_n_per_m*depth**2
            loss += .5*scene.wall_damping_n_s_per_m*max(0.,vl[2]+arm[1]*v[2])**2
    power = 0.
    pulls = []
    for side in ('left','right'):
        runtime = state.projectiles[side]
        runtime.paid_length_m = paid
        runtime.output_omega_rad_per_s = speed/a.capstan_radius_m
        line = ports.line_state(a,side,y,runtime)
        force = V.add(force,line['lower_force'])
        moment = V.add(moment,line['lower_torque'])
        pulls.append(line['tension'])
        port = line['energy_port']
        energy += port['stored_energy_j']
        power += port['boundary_power_w']+port['material_flux_power_w']
        loss += port['damping_power_w']
    def evaluate(floor):
        result = V.body_derivative(b,y,lower_force_n=V.add(force,(0.,*floor[:2])),
            lower_torque_n_m=V.add(moment,(floor[2],0.,0.)))
        d = result.derivative
        require(result.joint_velocity_gap_m_per_s<1e-8 and max(abs(d[k]) for k in (7,11,12,20,24,25))<1e-6,
                'Sagittal reduction failed')
        return np.array([d[8],d[9],d[10],d[23]]),result
    acc,base = evaluate(kernel.ZERO)
    loss += base.joint_damping_power_w
    out,load,r,gaps = step_floor(m,q,v,acc,mass,dt,mu)
    check,_ = evaluate(load)
    balance = max(abs((out-v)/dt-check))
    # Verify the reduced sole support against both dense foot drawings.
    dense = joint[1]+cos(q[2])*local[:,:,1]-sin(q[2])*local[:,:,2]
    gap = dense.min()
    require(max(abs(dense.min(axis=1)-min(gaps)))<1e-8,'Sole reduction failed')
    return out,dict(gap=gap,energy=energy,power=power,loss=loss,work=dt*load@((out+v)/2),
        forceError=balance,mode=r['mode'],floor=r['normal'],friction=r['horizontal'],
        rear=r['forces'][0],front=r['forces'][1],wall=sum(loads),weak=min(loads)*2,
        com=kin['com'][1],pull=sum(pulls)/2,slipSpeed=r['footAccel']*dt)
