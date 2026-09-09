"""Optional equal-tension equilibrium fixture; not the unequal-load holding case."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy.optimize import minimize
from scipy.linalg import solve_banded
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts import r13_penalty_jacobian_probe as derivatives


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--fixed-endpoints',action='store_true')
    p.add_argument('--refine-leads',action='store_true'); p.add_argument('--meshes',type=int,nargs='+',default=[32,64]); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite equilibrium evidence')
    a.output.mkdir(parents=True); rows=[]
    for mesh in a.meshes:
        path=ROOT/f'simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-{mesh}-initial.json'
        ea=2.5e6; k=1e9; radius=.0325
        if path.exists():
            fixture=json.loads(path.read_text()); c=fixture['cable']; x=np.array(c['points']); ea=c['ea']; fixture_hash=hashlib.sha256(path.read_bytes()).hexdigest(); generated=None
        else:
            if mesh<8: raise ValueError('At least eight elements per turn required')
            angles=np.linspace(0.,12*np.pi,6*mesh+1); vertex_radius=radius/np.cos(np.pi/mesh)
            x=np.column_stack((vertex_radius*np.cos(angles),vertex_radius*np.sin(angles),.0055*(angles/(2*np.pi)-3)))
            first=x[1]-x[0]; first/=np.linalg.norm(first); last=x[-1]-x[-2]; last/=np.linalg.norm(last)
            x=np.vstack((x[0]-.1*first,x,x[-1]+.1*last))
            generated={'turns':6,'elements_per_turn':mesh,'virtual_radius_m':radius,'pitch_m':.0055,'lead_length_m':.1,'ea_N':ea}
            fixture_hash=hashlib.sha256(dumps(generated).encode()).hexdigest()
        if a.fixed_endpoints:
            # Analytic common helix tangent, not the mesh-dependent first chord.
            tangent=np.array([0.,1.,.033/(12*np.pi*radius)]); tangent/=np.linalg.norm(tangent)
            x[0]=np.array([radius,0.,-.0165])-.1*tangent
            x[-1]=np.array([radius,0.,.0165])+.1*tangent
        if a.refine_leads:
            max_length=2*np.pi*radius/mesh
            left=np.linspace(x[0],x[1],int(np.ceil(np.linalg.norm(x[1]-x[0])/max_length))+1)
            right=np.linspace(x[-2],x[-1],int(np.ceil(np.linalg.norm(x[-1]-x[-2])/max_length))+1)
            x=np.concatenate((left[:-1],x[1:-1],right[1:]))
        # Authored new reference lengths: equal 40 N initial axial preload.
        # Endpoints are fixed; unlike the original test, no 1000/40 N pull is applied.
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)/(1+40/ea)
        initial=x.copy(); count=0
        def objective(flat):
            global count
            y=initial.copy(); y[1:-1]=flat.reshape(-1,3)
            f,axial,normal,*_=contact.evaluate(y,rest,ea,k,radius); count+=1
            return axial+normal,-f[1:-1].ravel()
        objective(x[1:-1].ravel()); start=time.perf_counter()
        result=minimize(objective,x[1:-1].ravel(),jac=True,method='L-BFGS-B',options={'maxiter':20000,'maxfun':30000,'ftol':1e-15,'gtol':1e-7,'maxcor':40,'maxls':40})
        x[1:-1]=result.x.reshape(-1,3)
        polish=[]; polish_failure=None
        for iteration in range(50):
            f,axial,normal,*_=contact.evaluate(x,rest,ea,k,radius); residual=float(np.max(np.abs(f[1:-1])))
            polish.append(residual)
            if residual<1e-7: break
            matrix=-derivatives.conservative(x,rest,ea,k,radius)[:,3:-3].copy()
            try: direction=solve_banded((5,5),matrix,f[1:-1].ravel()).reshape(-1,3)
            except Exception as exc: polish_failure=str(exc); break
            for power in range(30):
                proposal=x.copy(); proposal[1:-1]+=direction*2.**(-power)
                fp,ap,np_,*_=contact.evaluate(proposal,rest,ea,k,radius)
                if ap+np_<=axial+normal+1e-16 and np.linalg.norm(fp[1:-1])<np.linalg.norm(f[1:-1]):
                    x=proposal; break
            else: polish_failure='No energy-nonincreasing residual-reducing Newton step'; break
        f,axial,normal,n,t,N=contact.evaluate(x,rest,ea,k,radius)
        row={'mesh':mesh,'fixed_common_endpoints':a.fixed_endpoints,'refined_leads':a.refine_leads,'elapsed_s':time.perf_counter()-start,'optimizer_success':bool(result.success),'message':str(result.message),
             'calls':count,'polish_residuals_N':polish,'polish_failure':polish_failure,'free_force_residual_N':float(np.max(np.abs(f[1:-1]))),'positions':x,'reference_lengths':rest,
             'initial_positions':initial,'endpoint_reactions':-f[[0,-1]],'normal_contacts':int(np.count_nonzero(N)),
             'axial_energy_J':axial,'normal_energy_J':normal,'fixture_sha256':fixture_hash,'generated_geometry_inputs':generated}
        rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('positions','reference_lengths','initial_positions')}),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'contact_sha256':hashlib.sha256(Path(contact.__file__).read_bytes()).hexdigest(),
        'jacobian_sha256':hashlib.sha256(Path(derivatives.__file__).read_bytes()).hexdigest(),
        'scope':'Fixed endpoints, equal authored preload, frictionless equilibrium prerequisite only. No unequal-load retention or powered motion claim.'}))
