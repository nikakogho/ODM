"""Compiled evaluation of the readable ALE/material equations, no fast-math.

Experimental backend. The reference remains the acceptance oracle. State is
the translating-carrier layout; fixed mode keeps its first six entries zero.
"""
import numpy as np
from numba import njit


def parameters(m):
    gravity=getattr(m,'gravity',(0.,0.,0.))
    scheme=getattr(m,'transport','upwind')
    if scheme not in ('upwind','centered','energy_centered'):raise ValueError('Unknown transport scheme')
    return np.array((m.cells,m.ea,m.density,m.hook_mass,m.hardware_inertia,m.total_length,
                     m.core_radius,m.diameter**2/(4*m.width*m.packing),m.viscosity,
                     getattr(m,'dry_carrier_mass',160.),*gravity,('upwind','centered','energy_centered').index(scheme)),dtype=float)


@njit(cache=True)
def mobility_raw(a,y):
    n=int(a[0]);rho=a[2];length=y[6];h=length/n;g=(y[8:11]-y[:3])/h
    stored=a[5]-length;r=np.sqrt(a[6]**2+a[7]*stored);rp=-a[7]/(2*r)
    inertia=a[4]+rho*(a[6]**2*stored+.5*a[7]*stored**2);rotor_mass=inertia/r**2
    body=a[9]+rho*stored;m0=rho*h*.5
    effective=rotor_mass+m0*np.dot(g,g)-m0*m0*np.dot(g,g)/(body+m0)
    response=np.zeros(4);response[3]=1/effective;response[:3]=-m0*g/(body+m0)*response[3]
    return r,rp,response


@njit(cache=True)
def evaluate_raw(a,y,hook_force,body_force,drive_force,moving):
    n=int(a[0]);ea=a[1];rho=a[2];mh=a[3];length=y[6];u=y[7];h=length/n
    if not 0<length<a[5]:raise ValueError('Material inventory outside domain')
    p=np.empty((n+1,3));v=np.empty((n+1,3));edges=np.empty((n,3));unit=np.empty((n,3));gradient=np.empty((n,3))
    p[0]=y[:3]
    for k in range(n):
        p[k+1]=y[8+3*k:11+3*k];v[k+1]=y[8+3*n+3*k:11+3*n+3*k]
    g=(p[1]-p[0])/h;v[0]=y[3:6]+u*g
    force=np.zeros((n+1,3));masses=np.empty(n+1);weights=np.ones(n+1);weights[0]=weights[n]=.5
    energy=0.;loss=0.;peak=0.;momentum=np.zeros(3)
    elastic_stress=np.empty((n,3));elastic_magnitude=np.empty(n)
    for k in range(n+1):
        masses[k]=rho*h*weights[k]
        for j in range(3):force[k,j]=masses[k]*a[10+j]
        energy+=masses[k]*(.5*np.dot(v[k],v[k])-np.dot(p[k],a[10:13]))
        for j in range(3):momentum[j]+=masses[k]*v[k,j]
    for k in range(n):
        edges[k]=p[k+1]-p[k];distance=np.sqrt(np.sum(edges[k]*edges[k]))
        if distance<=1e-12:raise ValueError('Collapsed cable element')
        unit[k]=edges[k]/distance;gradient[k]=edges[k]/h
        strain=max(0.,distance/h-1.);elastic=ea*strain;rate=np.sum((v[k+1]-v[k])*unit[k])
        elastic_stress[k]=elastic*unit[k];elastic_magnitude[k]=elastic
        tension=max(0.,elastic+a[8]*rate/h) if strain>0 else 0.
        for j in range(3):
            force[k,j]+=tension*unit[k,j];force[k+1,j]-=tension*unit[k,j]
        loss+=(tension-elastic)*rate;energy+=.5*h*ea*strain*strain;peak=max(peak,tension)
    force[n]+=hook_force+mh*a[10:13]
    speeds=np.linspace(-u,0.,n+1)
    flow=np.zeros((n+2,3));flow[0]=rho*speeds[0]*v[0]
    for k in range(1,n+1):
        speed=(speeds[k-1]+speeds[k])/2
        donor=k if speed>=0 else k-1
        for j in range(3):flow[k,j]=rho*speed*((v[k-1,j]+v[k,j])/2 if a[13] else v[donor,j])
    acceleration=np.empty((n+1,3));position_rate=np.empty((n+1,3))
    for k in range(n+1):
        speed=speeds[k]
        index=0 if k==0 else n-1 if k==n else k if speed>=0 else k-1
        for j in range(3):
            acceleration[k,j]=(force[k,j]+(flow[k+1,j]-flow[k,j])-rho*u/n*weights[k]*v[k,j])/masses[k]
            local=(gradient[k-1,j]+gradient[k,j])/2 if a[13] and 0<k<n else gradient[index,j]
            if a[13]==2 and 0<k<n:
                denominator=elastic_magnitude[k-1]+elastic_magnitude[k]
                if denominator>0.:
                    total=elastic_stress[k-1,j]+elastic_stress[k,j]
                    local=total/denominator+total/(2*ea)
            position_rate[k,j]=v[k,j]+speed*local
    stored=a[5]-length;r=np.sqrt(a[6]**2+a[7]*stored);rp=-a[7]/(2*r)
    inertia=a[4]+rho*(a[6]**2*stored+.5*a[7]*stored**2);rotor_mass=inertia/r**2
    carrier_mass=a[9]+rho*stored;m0=masses[0]
    bias=u*((position_rate[1]-y[3:6])/h-g*u/(n*h));force0=m0*acceleration[0]
    strain=max(0.,np.sqrt(np.dot(g,g))-1.)
    material_term=.5*ea*strain**2+.5*rho*u*u*(np.dot(g,g)-1.)
    reel_rhs=drive_force+np.dot(force0,g)-np.dot(m0*bias,g)-material_term+rotor_mass*rp/r*u*u
    response=np.zeros(4)
    if moving:
        body_rhs=body_force+carrier_mass*a[10:13]+force0-m0*bias-rho*u*u*g
        effective=rotor_mass+m0*np.dot(g,g)-m0*m0*np.dot(g,g)/(carrier_mass+m0)
        du=(reel_rhs-m0*np.dot(g,body_rhs)/(carrier_mass+m0))/effective
        body_acc=(body_rhs-m0*g*du)/(carrier_mass+m0)
        response[3]=1/effective;response[:3]=-m0*g/(carrier_mass+m0)*response[3]
    else:
        effective=rotor_mass+m0*np.dot(g,g);du=reel_rhs/effective;body_acc=np.zeros(3)
        response[3]=1/effective
    acceleration[n]*=m0/(m0+mh)
    energy+=(.5*rotor_mass*u*u+.5*mh*np.dot(v[n],v[n])+.5*carrier_mass*np.dot(y[3:6],y[3:6])
             -carrier_mass*np.dot(a[10:13],y[:3])-mh*np.dot(a[10:13],p[n]))
    momentum+=mh*v[n]+carrier_mass*y[3:6]
    power=drive_force*u+np.dot(hook_force,v[n])+np.dot(body_force,y[3:6])
    d=np.empty_like(y);d[:3]=y[3:6] if moving else np.zeros(3);d[3:6]=body_acc;d[6]=u;d[7]=du
    d[8:8+3*n]=position_rate[1:].ravel();d[8+3*n:8+6*n]=acceleration[1:].ravel();d[-2]=loss;d[-1]=power
    return d,energy+y[-2]-y[-1],momentum,peak,response,r,rp


@njit(cache=True)
def launch_rhs(a,y,moving):
    n=int(a[0]);x=y[8+3*(n-1)]-y[0]
    hook=np.array((350./.45*max(0.,.45-(x-.1)),0.,0.))
    body=-hook if moving else np.zeros(3)
    return evaluate_raw(a,y,hook,body,0.,moving)[0]


@njit(cache=True)
def launch_run(a,y,duration,cap,cfl,moving=False):
    clock=0.;count=0;error=0.;peak=0.;n=int(a[0]);zero=np.zeros(3)
    e0=evaluate_raw(a,y,zero,zero,0.,moving)[1]
    frames=np.zeros((int(duration/.001)+3,5));sample=0;next_sample=0.
    while clock<duration-1e-12:
        dt=min(cap,cfl*(y[6]/n)/(np.sqrt(a[1]/a[2])+abs(y[7])),duration-clock)
        k1=launch_rhs(a,y,moving);k2=launch_rhs(a,y+dt*k1/2,moving)
        k3=launch_rhs(a,y+dt*k2/2,moving);k4=launch_rhs(a,y+dt*k3,moving)
        y=y+dt*(k1+2*k2+2*k3+k4)/6;clock+=dt;count+=1
        row=evaluate_raw(a,y,zero,zero,0.,moving);error=max(error,abs(row[1]-e0));peak=max(peak,row[3])
        if clock>=next_sample or clock>=duration-1e-12:
            frames[sample]=np.array((clock,y[8+3*(n-1)],y[6],row[3],y[7]));sample+=1;next_sample+=.001
    return y,count,error,peak,frames[:sample]
