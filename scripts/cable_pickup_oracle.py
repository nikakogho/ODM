"""Entropy-admissible exact axial pickup shock and an independent flux screen."""
import numpy as np
from scipy.integrate import solve_ivp
from scripts import impedance_flux_candidate as flux


def states(ea=100.,rho=.2,left=1.02,right=.98):
    if not all(type(x) in (int,float) and np.isfinite(x) for x in (ea,rho,left,right)) or ea<=0 or rho<=0 or not 0<right<1<left:raise ValueError('Positive material and taut-left/slack-right front')
    tension=ea*(left-1);speed=np.sqrt(tension/(rho*(left-right)));vl=-speed*(left-right)
    loss=tension*(-vl)-speed*(.5*ea*(left-1)**2+.5*rho*vl*vl)
    return np.array([left,0,0,vl,0,0]),np.array([right,0,0,0,0,0]),float(speed),float(loss)


def case(n):
    m=flux.material_flux.Material(100.,.2);left,right,speed,loss=states();length=2.;duration=.01;h=length/n
    x=(np.arange(n)+.5)*h;initial=np.where((x<1)[:,None],left,right);calls=0
    def rhs(t,z):
        nonlocal calls
        calls+=1
        if calls>50000:raise RuntimeError('Pickup screen RHS budget')
        y=z.reshape(n,6);extended=np.vstack((left,y,right));g=extended[:,:3];v=extended[:,3:]
        stress=flux.material_flux.batch_law(m,g)[0]
        inverse,direct,_=flux.corrections(m,g[:-1],g[1:],np.diff(v,axis=0))
        faces=np.column_stack((-(v[:-1]+v[1:]+inverse)/2,-(stress[:-1]+stress[1:]+direct)/2))
        dy=(faces[:-1]-faces[1:])/h;dy[:,3:]/=m.density;return dy.ravel()
    sol=solve_ivp(rhs,(0,duration),initial.ravel(),method='DOP853',rtol=1e-9,atol=1e-11,max_step=.1*h/np.sqrt(m.ea/m.density))
    if not sol.success:raise RuntimeError(sol.message)
    final=sol.y[:,-1].reshape(n,6);front=1+speed*duration
    fraction=np.clip((front-np.arange(n)*h)/h,0,1);exact=fraction[:,None]*left+(1-fraction[:,None])*right
    before=flux.material_flux.batch_inventory(m,0,length,initial[:,:3],initial[:,3:])['energy'];after=flux.material_flux.batch_inventory(m,0,length,final[:,:3],final[:,3:])['energy']
    work=100*(left[0]-1)*(-left[3])*duration
    # Locate the half-height crossing, without optimizing a shift to fit data.
    cross=np.flatnonzero(final[:,0]<(left[0]+right[0])/2)
    i=int(cross[0]);located=float(np.interp((left[0]+right[0])/2,final[i-1:i+1,0][::-1],x[i-1:i+1][::-1]))
    return dict(cells=n,gradient_mean_error=float(np.mean(abs(final[:,0]-exact[:,0]))),velocity_mean_error=float(np.mean(abs(final[:,3]-exact[:,3]))),gradient_maximum_error=float(np.max(abs(final[:,0]-exact[:,0]))),front_error=float(abs(located-front)),exact_front=front,inferred_front=located,energy_loss=float(before+work-after),exact_entropy_loss=float(loss*duration),entropy_error=float(abs(before+work-after-loss*duration)),rhs_calls=calls)
