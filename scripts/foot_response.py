"""Initial acceleration of the unoccupied body with stationary line lengths."""
from itertools import combinations

import numpy as np

from scripts import equal_length as equal

path,slip = equal.path,equal.slip
V,h = path.V,path.h
require = path.require
ZERO = (0.,0.,0.)
TOL = 1.e-7


def reactions(free,response,normal,tangent,mu):
    """Enumerate rigid floor contact modes from rest, retaining distinct solutions.

    The first n columns of response are changes in acceleration per newton
    of upward force, the final column is for horizontal force. All active
    edges have the same horizontal acceleration since they lie in one plane.
    """
    n = len(normal)
    solutions = []
    def accept(forces):
        acc = free+response@forces
        vertical = normal@acc
        horizontal = float(tangent@acc)
        N = float(sum(forces[:-1]))
        H = float(forces[-1])
        if (np.any(forces[:-1]<-TOL) or np.any(vertical<-TOL) or abs(H)>mu*N+TOL or
                np.max(abs(vertical*forces[:-1]),initial=0.)>1e-6):
            return
        if abs(horizontal)>TOL and abs(H+np.sign(horizontal)*mu*N)>TOL:
            return
        if any(np.max(abs(forces-s['forces']))<1e-6 for s in solutions):
            return
        mode = 'free' if N<TOL else 'stick' if abs(horizontal)<=TOL else 'slide'
        solutions.append(dict(forces=forces,acc=acc,mode=mode,normal=N,horizontal=H,
                              footAccel=horizontal,normalAccel=vertical))
    accept(np.zeros(n+1))
    for count in range(1,n+1):
        for subset in combinations(range(n),count):
            indices = list(subset)
            for direction in (0,-1,1):
                basis = np.eye(n+1)[:,indices]
                check = normal[indices]
                if direction:
                    basis[-1,:] = -direction*mu
                else:
                    basis = np.column_stack((basis,np.eye(n+1)[:,-1]))
                    check = np.vstack((check,tangent))
                try:
                    r = np.linalg.solve(check@response@basis,-check@free)
                except np.linalg.LinAlgError:
                    continue
                accept(basis@r)
    return solutions


def experiment(original,cfg,kg,shape):
    dyn,state,eyes,_ = h.run.inputs.adapt(*original,cfg)
    scene = path.base.replace(dyn.i22b,wall_stiffness_n_per_m=dyn.i22b.wall_stiffness_n_per_m*path.base.PLAN['ratio'])
    ports = h.run.inputs.energy.PhysicsPorts(eyes,'consistent')
    R = path.pitch.floor.frame.registration(kg)[0]
    local = np.array(shape['dense'])@R.T/1000
    return scene,state,ports,local


def response(context,q,paid,mu):
    scene,state,ports,local = context
    a = scene.i21.a5b
    pl = (0.,q['y'],q['z'])
    ql,qu = path.quaternion(q['lower']),path.quaternion(q['upper'])
    hinge = V.add(pl,V.rotate(ql,a.body.lower_com_to_joint_local_m))
    pu = V.add(hinge,V.rotate(qu,a.body.joint_to_upper_com_local_m))
    y = V._pack(pl,ql,ZERO,ZERO,pu,qu,ZERO,ZERO)
    kin = V._kinematics(a.body,y)
    wall,loads,_ = path.base.wide.split(scene,kin,path.read_tips())
    require(not wall.saturated,'Outside virtual wall model')
    force,moment = wall.force_n,wall.torque_about_lower_n_m
    tensions = []
    for k in ('left','right'):
        runtime = state.projectiles[k]
        runtime.paid_length_m = paid
        line = ports.line_state(a,k,y,runtime)
        require(abs(line['payout'])<1e-10 and abs(line['radial'])<1e-10,'Initial speed')
        tensions.append(line['tension'])
        force = V.add(force,line['lower_force'])
        moment = V.add(moment,line['lower_torque'])
    R = np.array([V.rotate(ql,u) for u in np.eye(3)])
    feet = local@R+np.array(hinge)
    require(abs(feet[0,:,1].min()-feet[1,:,1].min())<1e-9 and feet[:,:,1].min()>-1e-9,'Invalid sole heights')
    touched = feet[feet[:,:,1]<1e-9,2]-pl[2]
    edges = []
    if len(touched):
        edges = [float(touched.min())]
        if np.ptp(touched)>1e-8:
            edges.append(float(touched.max()))
    # Symmetry reduces the pair of feet to a single set of vertical reactions.
    # At rest the normal at z sees y'' - z*alpha, the tangent z'' - y*alpha.
    normal = np.array([[1.,0.,-z,0.] for z in edges]).reshape(-1,4)
    tangent = np.array([0.,1.,-pl[1],0.])
    def evaluate(forces):
        floor = (0.,float(sum(forces[:-1])),float(forces[-1]))
        torque = (-pl[1]*floor[2]-float(np.dot(edges,forces[:-1])),0.,0.)
        kernel = V.body_derivative(a.body,y,lower_force_n=V.add(force,floor),
                                   lower_torque_n_m=V.add(moment,torque))
        d = kernel.derivative
        require(kernel.joint_position_gap_m<1e-9 and max(abs(d[k]) for k in (7,11,12,20,24,25))<1e-6,
                'Check sagittal symmetry')
        return np.array([d[8],d[9],d[10],d[23]])
    free = evaluate(np.zeros(len(edges)+1))
    matrix = np.column_stack([evaluate(v)-free for v in np.eye(len(edges)+1)])
    answers = reactions(free,matrix,normal,tangent,mu)
    for solution in answers:
        require(np.max(abs(solution['acc']-evaluate(solution['forces'])))<1e-7,'Nonlinear response')
    return answers,dict(gap=float(feet[:,:,1].min()),edges=len(edges),tensions=tensions,wall=loads)
