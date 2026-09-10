"""Experimental passive inelastic velocity-level contact projection.

No position correction. A caller must independently bound actual post-step
penetration; this primitive alone is not continuous collision detection.
"""
import numpy as np
from . import r09_transport as transport
from simulation.src.odm_sim.r14_transfer_1d import geometry
from simulation.src.odm_sim.stage12a2_energy_ports import finite


def closest(a,b,c,d):
    u=b-a;v=d-c;w=a-c;aa=float(u@u);bb=float(u@v);cc=float(v@v);dd=float(u@w);ee=float(v@w)
    if min(aa,cc)<=1e-24:raise ValueError('Collapsed contact segment')
    candidates=[];det=aa*cc-bb*bb
    if det>1e-14*aa*cc:
        s=(bb*ee-cc*dd)/det;t=(aa*ee-bb*dd)/det
        if 0<=s<=1 and 0<=t<=1:candidates.append((s,t))
    for s in (0.,1.):candidates.append((s,max(0.,min(1.,(ee+s*bb)/cc))))
    for t in (0.,1.):candidates.append((max(0.,min(1.,(t*bb-dd)/aa)),t))
    s,t=min(candidates,key=lambda st:float(np.linalg.norm(w+st[0]*u-st[1]*v)))
    offset=w+s*u-t*v;distance=float(np.linalg.norm(offset))
    if distance<=1e-12:raise ValueError('Coincident contact normal is undefined')
    return distance,s,t,offset/distance


def configuration(m,y):
    if m.transport not in ('centered','energy_centered'):raise ValueError('Contact projection requires a velocity-independent mesh map')
    n=m.cells;h=y[6]/n;p=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)))
    g=transport.geometry_gradient(p,h,m.ea,m.transport,y[7]);beta=np.linspace(1.,0.,n+1)
    r,j,_=geometry(m.winding(),float(y[6]));m0=m.density*h/2;body=m.dry_carrier_mass+m.density*(m.total_length-y[6])
    matrix=np.zeros((4,4));matrix[:3,:3]=(body+m0)*np.eye(3);matrix[:3,3]=m0*g[0];matrix[3,:3]=m0*g[0]
    matrix[3,3]=j/r**2+m0*(g[0]@g[0])
    masses=np.full(n,m.density*h);masses[-1]=m0+m.hook_mass
    return p,g,beta,np.linalg.inv(matrix),masses


def velocities(m,y):return np.concatenate((y[3:6],[y[7]],y[8+3*m.cells:8+6*m.cells]))


def monotone_clear(p,diameter):
    chord=p[-1]-p[0];length=float(np.linalg.norm(chord))
    return length>0. and bool(np.all(np.diff(p@chord/length)>diameter+1e-12))


def minimum_distance(m,y,diameter):
    n=m.cells;p=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)))
    if monotone_clear(p,diameter):return float('inf')
    try:return min((closest(p[i],p[i+1],p[j],p[j+1])[0] for i in range(n) for j in range(i+2,n) if (j-i-1)*y[6]/n>=2*diameter),default=float('inf'))
    except ValueError:return 0.


def project(m,y,diameter,dt,*,iterations=100,tolerance=1e-9):
    finite(diameter,'diameter',positive=True);finite(dt,'contact step',positive=True)
    if m.transport not in ('centered','energy_centered'):raise ValueError('Contact projection requires a velocity-independent mesh map')
    n=m.cells;p=np.vstack((y[:3],y[8:8+3*n].reshape(n,3)))
    gradients=transport.geometry_gradient(p,y[6]/n,m.ea,m.transport,y[7])
    speed=float(np.max(np.linalg.norm(y[8+3*n:8+6*n].reshape(n,3),axis=1)))+abs(y[7])*float(np.max(np.linalg.norm(gradients,axis=1)))+float(np.linalg.norm(y[3:6]))
    if monotone_clear(p,diameter+2*speed*dt):return y.copy(),0.,dict(impulses=0,iterations=0,velocity_violation=0.)
    p,g,beta,inverse,masses=configuration(m,y);n=m.cells;z=velocities(m,y);constraints=[]
    for i in range(n):
        for j in range(i+2,n):
            if (j-i-1)*y[6]/n<2*diameter:continue
            distance,s,t,normal=closest(p[i],p[i+1],p[j],p[j+1]);gap=distance-diameter
            if gap<-tolerance:raise ValueError('Initial nonpenetration constraint violated')
            nodal=np.zeros((n+1,3));nodal[i]+=(1-s)*normal;nodal[i+1]+=s*normal
            nodal[j]-=(1-t)*normal;nodal[j+1]-=t*normal
            eta=np.concatenate((nodal[0],[-float(np.sum(nodal[1:]*g[1:]*beta[1:,None]))],nodal[1:].ravel()))
            response=np.concatenate((inverse@eta[:4],(eta[4:].reshape(n,3)/masses[:,None]).ravel()))
            mobility=float(eta@response)
            if mobility<=0.:raise ValueError('Nonpositive contact mobility')
            constraints.append((eta,response,mobility,-max(0.,gap)/dt))
    heat=0.;count=0
    for iteration in range(iterations):
        for eta,response,mobility,target in constraints:
            speed=float(eta@z)
            if speed<target-tolerance:
                impulse=(target-speed)/mobility
                heat-=impulse*speed+.5*impulse**2*mobility
                z+=impulse*response;count+=1
        violation=max((target-float(eta@z) for eta,response,mobility,target in constraints),default=0.)
        if violation<=tolerance:break
    else:raise ValueError('Unresolved simultaneous contact projection')
    out=y.copy();out[3:6]=z[:3];out[7]=z[3];out[8+3*n:8+6*n]=z[4:]
    return out,float(heat),dict(impulses=count,iterations=iteration+1,velocity_violation=max(0.,violation))
