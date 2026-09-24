"""Independent small-motion normal-mode diagnostic; not a nonlinear solver."""
import numpy as np
from scipy.linalg import eigh


def matrices(n):
    # Analytical equilibrium used only in this linear diagnostic. Do not raise
    # the nonlinear nodal model's 512-cell domain limit to run a modal study.
    if type(n) is not int or not 2<=n<=2048:raise ValueError('Diagnostic mesh 2..2048 required')
    length=3.;ea=10000.;rho=.2;h=length/n
    traction=np.array([1.,-2.,1.])-rho*((np.arange(n)+.5)*h)[:,None]*np.array([0.,-9.81,0.])
    gradients=traction/np.linalg.norm(traction,axis=1)[:,None]+traction/ea
    positions=np.vstack((np.zeros(3),h*np.cumsum(gradients,axis=0)))
    mass=np.full(n+1,rho*h);mass[[0,-1]]/=2;mass[[0,-1]]+=(40.,.45)
    stiffness=np.zeros((3*(n+1),3*(n+1)))
    for i,edge in enumerate(np.diff(positions,axis=0)):
        ell=np.linalg.norm(edge);u=edge/ell
        block=ea/h*np.outer(u,u)+ea*(ell/h-1)/ell*(np.eye(3)-np.outer(u,u))
        a=slice(3*i,3*i+3);b=slice(3*i+3,3*i+6)
        stiffness[a,a]+=block;stiffness[b,b]+=block
        stiffness[a,b]-=block;stiffness[b,a]-=block
    return positions,np.repeat(mass,3),stiffness


def trajectory(n,times):
    positions,mass,k=matrices(n);root=np.sqrt(mass)
    values,vectors=eigh(k/root[:,None]/root[None,:])
    if min(values)<-1e-12*max(values):raise ValueError('Indefinite tangent stiffness')
    omega=np.sqrt(np.maximum(values,0.))
    velocity=(.001*np.sin(np.pi*np.arange(n+1)/n)[:,None]*np.array([0.,1.,0.])).ravel()
    coefficients=vectors.T@(root*velocity)
    phase=np.asarray(times)[:,None]*omega
    v=(np.cos(phase)*coefficients)@vectors.T/root
    q=((np.asarray(times)[:,None]*np.sinc(phase/np.pi))*coefficients)@vectors.T/root
    return q.reshape(-1,n+1,3),v.reshape(-1,n+1,3)


if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    from scripts.run_selected_regression import sources
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--meshes',nargs='+',type=int,default=[8,16,32,64,128,256]);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    if any(type(n) is not int or not 2<=n<=2048 for n in a.meshes) or any(b!=2*c for c,b in zip(a.meshes,a.meshes[1:])):p.error('Consecutive doubled diagnostic meshes in 2..2048 required')
    before=sources();rows=[];previous=None;t=np.linspace(0,1.2,201)
    norm=lambda x:float(np.max(np.linalg.norm(x,axis=-1)))
    for n in a.meshes:
        q,v=trajectory(n,t);row=dict(cells=n)
        if previous is not None:row.update(displacement_difference_m=norm(q[:,::2]-previous[0]),velocity_difference_m_s=norm(v[:,::2]-previous[1]))
        if n<=128:
            root=Path('work/r30-resolved-cable-campaign-v1' if n<64 else 'work/r30-resolved-cable-campaign-v4')
            data=json.loads((root/f'in-plane-{n}-0.4.json').read_text())
            x=np.array(data['sample_states']).reshape(201,2,n+1,3)
            row['nonlinear_linear_velocity_difference_m_s']=norm(x[:,1]-v)
        rows.append(row);previous=(q,v);print(row,flush=True)
    a.output.mkdir(parents=True)
    (a.output/'summary.json').write_text(json.dumps(dict(rows=rows,source_manifest=before,sources_unchanged=before==sources(),scope='Linearization diagnostic only; not nonlinear trajectory qualification.'),indent=2),encoding='utf-8')
