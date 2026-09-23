"""Bounded cable/reel/carrier diagnostic campaigns, not person-mission gates."""
import time
import numpy as np
from scipy.integrate import DOP853
from scripts import curved_gravity_flux_candidate as backend
from scripts.curved_cable_equilibrium_oracle import sample


def curved_fixture(n):
    ea,rho,length=10000.,.2,3.
    data=sample(ea,rho,length,n,[1.,-2.,1.],[0.,-9.81,0.],32)
    m=backend.original.Model(material=backend.original.f.Material(ea=ea,density=rho),cells=n,gravity=(0.,-9.81,0.))
    y=backend.original.initial(m,length=length,speed=0.)
    y[8:11]=data['positions'][-1];y[14:14+3*n]=data['gradients'].ravel()
    g=y[14:14+3*n].reshape(n,3);b=np.array(m.gravity)
    carrier=m.dry_mass+rho*(m.total_length-length)
    # Prescribed continuum support forces, not a subtraction of numerical RHS.
    forces=np.array([-data['face_tractions'][0]-carrier*b,data['face_tractions'][-1]-m.hook_mass*b])
    potential=backend.original.f.batch_law(m.material,g)[1]
    drive=float(potential[0]-data['face_tractions'][0]@g[0])
    centers=(np.arange(n)+.5)/n
    y[14+3*n:]=(1e-3*np.sin(np.pi*centers)[:,None]*np.array([1.,0.,-1.])/np.sqrt(2)).ravel()
    return m,y,drive,forces


def integrate(m,y,drive,forces,duration,max_step,tolerance,wall_budget=120.):
    if any(type(v) not in (int,float) or not np.isfinite(v) for v in (duration,max_step,tolerance,wall_budget)) or not 0<duration<=1 or not 0<max_step<=duration or not 1e-12<=tolerance<=1e-6 or not 0<=wall_budget<=600:
        raise ValueError('Explicit bounded campaign duration, timestep, tolerance and wall budget required')
    start=time.perf_counter();size=len(y);calls=0;last_probe=0.
    initial=backend.evaluate(m,y,drive,forces)[1];energy0=initial['energy'];momentum0=initial['momentum']
    external=np.array(m.gravity)*initial['total_mass']+np.sum(forces,axis=0)
    def rhs(t,z):
        nonlocal calls,last_probe
        calls+=1;last_probe=float(t)
        if time.perf_counter()-start>wall_budget or calls>30000:raise RuntimeError('Campaign computation budget reached')
        dy,row=backend.evaluate(m,z[:size],drive,forces)
        return np.r_[dy,row['numerical_energy_defect_rate'],row['external_power']]
    snapshots=[];samples=[];times=np.linspace(0,duration,61);next_sample=0
    def record(t,z):
        physical=z[:size];row=backend.evaluate(m,physical,drive,forces)[1]
        return dict(time_s=float(t),state=physical.tolist(),numerical_defect_J=float(z[-2]),external_work_J=float(z[-1]),
            energy_balance_error_J=float(row['energy']+z[-2]-z[-1]-energy0),
            mechanical_energy_change_less_work_J=float(row['energy']-z[-1]-energy0),
            closure_m=float(np.linalg.norm(row['closure'])),
            momentum_error_kg_m_s=float(np.linalg.norm(row['momentum']-momentum0-t*external)),
            endpoint_tractions_N=row['endpoint_tractions'].tolist(),
            maximum_material_speed_m_s=float(max(np.linalg.norm(physical[14+3*m.cells:].reshape(m.cells,3),axis=1))))
    z0=np.r_[y,0.,0.];snapshots.append(record(0.,z0));refusal=None
    try:
        solver=DOP853(rhs,0.,z0,duration,rtol=tolerance,atol=tolerance*.01,max_step=max_step)
        while solver.status=='running':
            message=solver.step()
            if solver.status=='failed':raise RuntimeError(str(message))
            snapshots.append(record(solver.t,solver.y))
            dense=solver.dense_output()
            while next_sample<len(times) and times[next_sample]<=solver.t:
                samples.append(record(times[next_sample],dense(times[next_sample])));next_sample+=1
        completed=solver.status=='finished'
    except (ValueError,RuntimeError) as exc:
        completed=False;refusal=str(exc)
    maximum=lambda key:max(abs(row[key]) for row in snapshots)
    gates=dict(completed=completed,energy_accounting=maximum('energy_balance_error_J')<=1e-7,
        closure=maximum('closure_m')<=1e-8,momentum=maximum('momentum_error_kg_m_s')<=1e-7,
        bounded_speed=maximum('maximum_material_speed_m_s')<=.01)
    return dict(completed=completed,passed=all(gates.values()),gates=gates,refusal=refusal,
        accepted_end_s=snapshots[-1]['time_s'],last_rhs_probe_s=last_probe,calls=calls,wall_s=time.perf_counter()-start,
        settings=dict(duration_s=duration,max_step_s=max_step,tolerance=tolerance,wall_budget_s=wall_budget),
        maxima={key:maximum(key) for key in ('energy_balance_error_J','closure_m','momentum_error_kg_m_s','maximum_material_speed_m_s')},
        minimum_numerical_defect_J=min(row['numerical_defect_J'] for row in snapshots),
        initial_perturbation_kinetic_energy_J=float(.5*m.material.density*y[6]/m.cells*np.sum(y[14+3*m.cells:]**2)),
        samples=samples,accepted=snapshots)


def slack_sweep():
    m=backend.original.Model(material=backend.original.f.Material(ea=10000.,density=.2),cells=8,gravity=(0.,0.,0.))
    cases=[]
    for strain in (.001,.0001,.00001,0.,-.00001,-.001):
        y=backend.original.initial(m,length=1.,speed=0.,gradient=(1+strain,0.,0.))
        try:
            _,row=backend.evaluate(m,y);out=dict(accepted=True,traction_N=row['endpoint_tractions'].tolist())
        except ValueError as exc:out=dict(accepted=False,refusal=str(exc))
        cases.append(dict(kind='interior-strain',strain=strain,expected_accepted=strain>0,**out))
    y=backend.original.initial(m,length=1.,speed=0.,gradient=(1.001,0.,0.))
    threshold=10./np.sqrt(m.material.ea*m.material.density)
    for fraction in (0.,.5,.9,.99,1.01,1.1):
        z=y.copy();z[11]=-fraction*threshold
        try:
            _,row=backend.evaluate(m,z);out=dict(accepted=True,traction_N=row['endpoint_tractions'].tolist())
        except ValueError as exc:out=dict(accepted=False,refusal=str(exc))
        cases.append(dict(kind='boundary-unloading',fraction=fraction,expected_accepted=fraction<1,**out))
    # Sudden removal of terminal support: genuinely integrate toward loss of tension.
    # Carrier/reel retain their initial prescribed supports. No state resets.
    y[11]=-.1
    transition=integrate(m,y,-10.*1.001+.5*m.material.ea*.001**2,np.array([[-10.,0.,0.],[0.,0.,0.]]),.03,1e-4,1e-8)
    return dict(sweep=cases,sweep_expectations_met=all(c['accepted']==c['expected_accepted'] for c in cases),
                unloading_trajectory=transition,slack_transition_qualified=False)
