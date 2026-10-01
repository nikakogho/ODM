"""Nonlinear floating elastic-support dynamics for the local S2 reference.

Exact finite carrier/person rotations and tension-only straps, with linear
elastic beam strain in carrier coordinates. Generalized inertia and velocity
bias follow owned material point/section kinematics. Not a winding mission.
"""
import numpy as np
from experiments import variational_winding as w
from work.n11_floating_modes import skew


class Dynamics:
    def __init__(self,model):self.model=model;self.size=model.size

    def kinematics(self,q):
        m=self.model;s=m.static;n=self.size;dtype=np.result_type(q,float);Rc,Jc=w.rotation(q[3:6]);Rp,Jp=w.rotation(q[9:12]);Rp=Rp@m.Rperson
        u=np.asarray(m.base_u,dtype=dtype).copy();u[s.active]+=q[12:];points=[];rotors=[]
        def carrier(p,B=None):
            arm=Rc@(p if B is None else p+B@u);J=np.zeros((3,n),dtype=dtype);J[:,:3]=np.eye(3);J[:,3:6]=-skew(arm)@Jc
            if B is not None:J[:,12:]=Rc@B[:,s.active]
            return q[:3]+arm,J
        p,J=carrier(m.core_center);points.append((m.core_mass,p,J));W=np.zeros((3,n),dtype=dtype);W[:,3:6]=Jc;rotors.append((Rc@m.core_inertia@Rc.T,W))
        for mass,pos,B,H,I in m.samples:
            p,J=carrier(pos,B);points.append((mass,p,J));local,Jlocal=w.rotation(H@u);W=np.zeros((3,n),dtype=dtype);W[:,3:6]=Jc;W[:,12:]=Rc@Jlocal@H[:,s.active]
            rotors.append((Rc@local@I@local.T@Rc.T,W))
        J=np.zeros((3,n),dtype=dtype);J[:,6:9]=np.eye(3);points.append((s.humanmass,m.person_center+q[6:9],J));W=np.zeros((3,n),dtype=dtype);W[:,9:12]=Jp;rotors.append((Rp@m.human_inertia@Rp.T,W))
        return points,rotors

    def metric_bias(self,q,v):
        points,rotors=self.kinematics(q);shifted_points,shifted_rotors=self.kinematics(np.asarray(q,dtype=complex)+1e-25j*v)
        n=self.size;M=np.zeros((n,n));bias=np.zeros(n)
        for (mass,p,J),(_,_,Jcomplex) in zip(points,shifted_points):
            M+=mass*J.T@J;bias+=mass*J.T@(Jcomplex.imag@v/1e-25)
        for (I,W),(_,Wcomplex) in zip(rotors,shifted_rotors):
            omega=W@v;M+=W.T@I@W;bias+=W.T@(I@(Wcomplex.imag@v/1e-25)+np.cross(omega,I@omega))
        return M,bias

    def force(self,q,v):
        m=self.model;s=m.static;n=self.size;base=m.evaluate(q,False);F=base['force'].copy();heat=0.
        Rc,Jc=w.rotation(q[3:6]);Rp,Jp=w.rotation(q[9:12]);Rp=Rp@m.Rperson;u=m.base_u.copy();u[s.active]+=q[12:]
        for k,i in enumerate(s.eye_ids):
            arm=Rc@(s.nodes[i]+u[6*i:6*i+3]);eye=q[:3]+arm;Je=np.zeros((3,n));Je[:,:3]=np.eye(3);Je[:,3:6]=-skew(arm)@Jc
            for j in range(3):Je[:,12+list(s.active).index(6*i+j)]=Rc[:,j]
            human_arm=Rp@s.anchors[k];anchor=m.person_center+q[6:9]+human_arm;Ja=np.zeros((3,n));Ja[:,6:9]=np.eye(3);Ja[:,9:12]=-skew(human_arm)@Jp
            delta=eye-anchor;length=np.linalg.norm(delta);jac=(delta/length)@(Je-Ja);rate=jac@v;elastic=base['tensions'][k]
            if base['extensions'][k]<=0:continue
            load=max(0.,elastic+s.c['straps'][k]['damping_N_s_m']*rate);F-=jac*(load-elastic);heat+=(load-elastic)*rate
        return F,heat,base

    def rhs(self,t,y):
        n=self.size;q=y[:n];v=y[n:2*n];M,bias=self.metric_bias(q,v);F,heat,_=self.force(q,v)
        return np.r_[v,np.linalg.solve(M,F-bias),heat]

    def energy(self,y):
        n=self.size;M,_=self.metric_bias(y[:n],np.zeros(n));return self.model.evaluate(y[:n],False)['potential']+.5*y[n:2*n]@M@y[n:2*n]+y[-1]
