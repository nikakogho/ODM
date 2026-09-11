"""Sparse Radau candidate for the periodic spatial material-flux equations."""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.sparse import lil_matrix
from scripts import spatial_material_flux as f


def sparsity(n):
    if type(n) is not int or n<2:raise ValueError('At least two periodic cells')
    pattern=lil_matrix((6*n,6*n),dtype=int)
    for i in range(n):
        for j in ((i-1)%n,i,(i+1)%n):pattern[6*i:6*i+6,6*j:6*j+6]=1
    return pattern.tocsr()


def derivative(material,length,values,reference=None):
    delta=np.asarray(values).reshape((-1,6));base=np.zeros_like(delta) if reference is None else np.asarray(reference).reshape(delta.shape)
    y=base+delta;n=len(y);g=y[:,:3];stress,_,wave=f.batch_law(material,g);s=np.linalg.norm(g,axis=1)
    def difference(offset):return np.roll(base,offset,axis=0)-base+np.roll(delta,offset,axis=0)-delta
    left=difference(1);right=difference(-1);dg=right[:,:3]-left[:,:3]
    gl=np.roll(g,1,axis=0);sl=np.roll(s,1);sr=np.roll(s,-1);taut=(sl>1)&(sr>1)
    dp=np.roll(stress,-1,axis=0)-np.roll(stress,1,axis=0)
    ds=np.sum(dg*(np.roll(g,-1,axis=0)+gl),axis=1)/(sr+sl)
    dp[taut]=material.ea*((1-1/sr[taut,None])*dg[taut]+gl[taut]*(ds[taut]/(sl[taut]*sr[taut]))[:,None])
    al=np.maximum(wave,np.roll(wave,1));ar=np.maximum(wave,np.roll(wave,-1))
    change=(al[:,None]*left+ar[:,None]*right)/(2*length/n)
    change[:,:3]+=(right[:,3:]-left[:,3:])/(2*length/n)
    change[:,3:]+=dp/(2*material.density*length/n)
    return change.ravel()


def jacobian(material,length,values):
    """Exact piecewise-smooth Jacobian away from the slack/taut kink."""
    y=np.asarray(values).reshape((-1,6));n=len(y);h=length/n;g=y[:,:3]
    _,_,wave=f.batch_law(material,g);lengths=np.linalg.norm(g,axis=1)
    matrices=[]
    for gradient,s in zip(g,lengths):
        tangent=material.ea*((1-1/s)*np.eye(3)+np.outer(gradient,gradient)/s**3) if s>1 else np.zeros((3,3))
        matrix=np.zeros((6,6));matrix[:3,3:]=-np.eye(3);matrix[3:,:3]=-tangent/material.density;matrices.append(matrix)
    result=lil_matrix((6*n,6*n));identity=np.eye(6)
    for i in range(n):
        left=(i-1)%n;right=(i+1)%n;al=max(wave[left],wave[i]);ar=max(wave[i],wave[right]);rows=slice(6*i,6*i+6)
        for j,block in ((left,(matrices[left]+al*identity)/(2*h)),(i,-(al+ar)*identity/(2*h)),(right,(-matrices[right]+ar*identity)/(2*h))):
            cols=slice(6*j,6*j+6);result[rows,cols]=result[rows,cols]+block
    return result.tocsc()


def solve(material,length,g,v,duration,tolerance=1e-10,maximum_calls=20000):
    if not np.isfinite(duration) or duration<=0 or not np.isfinite(tolerance) or not 0<tolerance<=1e-6 or type(maximum_calls) is not int or maximum_calls<=0:raise ValueError('Bounded implicit integration inputs')
    f.batch_inventory(material,0.,length,g,v);g=np.asarray(g);v=np.asarray(v);initial=np.column_stack((g,v)).ravel();calls=0
    def rhs(time,increment):
        nonlocal calls
        calls+=1
        if calls>maximum_calls:raise RuntimeError('Declared sparse flux RHS budget')
        return derivative(material,length,increment,initial)
    solution=solve_ivp(rhs,(0.,duration),np.zeros_like(initial),method='Radau',rtol=tolerance,atol=tolerance*1e-2,jac=lambda time,increment:jacobian(material,length,initial+increment),max_step=duration/10)
    if not solution.success:raise RuntimeError(solution.message)
    final=(initial+solution.y[:,-1]).reshape((-1,6));before=f.batch_inventory(material,0.,length,g,v);after=f.batch_inventory(material,0.,length,final[:,:3],final[:,3:])
    energies=[f.batch_inventory(material,0.,length,*((initial+solution.y[:,i]).reshape((-1,6))[:,j:j+3] for j in (0,3)))['energy'] for i in range(len(solution.t))]
    return final[:,:3],final[:,3:],dict(rhs_calls=calls,accepted_intervals=len(solution.t)-1,numerical_energy_defect=before['energy']-after['energy'],maximum_saved_energy_increase=float(max(np.diff(energies),default=0.)),momentum_residual=float(np.max(abs(after['momentum']-before['momentum']))),scope='Periodic candidate only. Spatial numerical diffusion remains; no moving outlet or full system.')
