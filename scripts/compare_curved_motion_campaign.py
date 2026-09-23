"""Dimensioned common-time comparisons; refuses incomplete or mismatched data."""
import numpy as np


def energy_growth_audit(result):
    initial=result['initial_perturbation_kinetic_energy_J'];defect=result['minimum_numerical_defect_J']
    if not np.isfinite(initial) or initial<=0 or not np.isfinite(defect):raise ValueError('Finite positive initial wave energy and finite defect required')
    growth=max(0.,-defect);allowance=max(1e-10,.01*initial)
    return dict(passed=growth<=allowance,stored_energy_growth_excess_J=growth,allowance_J=allowance,
        ratio_to_initial_wave_energy=growth/initial,
        scope='Post-run non-passivity diagnostic for existing stored energy after external work. Not proof of physical instability or a resolved subcell energy law.')


def compare(a,b,spatial=False):
    if not a.get('completed') or not b.get('completed'):raise ValueError('Completed trajectories required')
    n,m=a['cells'],b['cells']
    if (m!=2*n if spatial else m!=n):raise ValueError('Explicit same or doubled mesh required')
    sa,sb=a['samples'],b['samples']
    if len(sa)!=61 or len(sb)!=61 or [r['time_s'] for r in sa]!=[r['time_s'] for r in sb]:raise ValueError('61 matching physical sample times required')
    times=np.array([r['time_s'] for r in sa])
    if not np.all(np.isfinite(times)) or times[0]!=0 or np.any(np.diff(times)<=0):raise ValueError('Finite strictly increasing clock required')
    ya=np.array([r['state'] for r in sa]);yb=np.array([r['state'] for r in sb])
    if ya.shape!=(61,14+6*n) or yb.shape!=(61,14+6*m) or not np.all(np.isfinite(ya)) or not np.all(np.isfinite(yb)):raise ValueError('Finite complete state traces required')
    ga=ya[:,14:14+3*n].reshape(61,n,3);gb=yb[:,14:14+3*m].reshape(61,m,3)
    va=ya[:,14+3*n:].reshape(61,n,3);vb=yb[:,14+3*m:].reshape(61,m,3)
    if spatial:gb=gb.reshape(61,n,2,3).mean(axis=2);vb=vb.reshape(61,n,2,3).mean(axis=2)
    maximum=lambda x:float(np.max(np.linalg.norm(x,axis=-1)))
    errors=dict(endpoint_position_m=max(maximum(ya[:,:3]-yb[:,:3]),maximum(ya[:,8:11]-yb[:,8:11])),
        material_velocity_m_s=maximum(va-vb),material_gradient=maximum(ga-gb),
        endpoint_traction_N=maximum(np.array([r['endpoint_tractions_N'] for r in sa])-np.array([r['endpoint_tractions_N'] for r in sb])))
    targets=dict(zip(errors,(1e-6,1e-4,1e-5,1e-3) if spatial else (1e-7,1e-6,1e-7,1e-4)))
    return dict(passed=all(errors[k]<=targets[k] for k in errors),errors=errors,targets=targets,
        scope='Sampled dimensioned agreement only; no asymptotic convergence-order claim.')
