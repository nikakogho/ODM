"""Fixed-brake constrained Radau benchmark; no transition/capture qualification."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_supported_flux_reference import fixture,h
from scripts import flux_hybrid_checkpoint as checkpoint
from scripts import passive_rate_quadrature as quadrature


def run(cells=8,duration=.001,tolerance=1e-9,velocity=0.,method='Radau',capacity=150.):
    if any(type(v) not in (float,int) or not np.isfinite(v) for v in (duration,tolerance,velocity,capacity)) or duration<=0 or capacity<0 or not 1e-12<=tolerance<=1e-3 or method not in ('Radau','BDF'):raise ValueError('Finite bounded benchmark inputs and solver')
    m,s=fixture(cells);initial=np.asarray(s.physical).copy();initial[4]=velocity
    n=m.mechanical.cells;initial[14+3*n:14+6*n].reshape(n,3)[:,1]=velocity*(1-(np.arange(n)+.5)/n)
    # Eliminate fixed material length and static reel speed exactly. Their
    # derivatives are constraints, not integrated cancellation residuals.
    modes=h.drive.evaluate(m,initial,caps=(0.,capacity))[1]['modes'];fixed=(6,7) if modes[1]==0 else ()
    size=14+6*n;active=np.array([i for i in range(size+6) if i not in fixed]);origin=initial[active];calls=0;began=time.perf_counter();minimum_margin=capacity if modes[1]==0 else None;phase='integration';phase_calls=dict(integration=0,quadrature=0);gradient_index=int(np.where(active==14)[0][0])
    reference=h.drive.evaluate(m,initial)[1]['accounted']
    def unpack(z):
        y=initial.copy();y[active]=z;return y
    def evaluate(t,increment,probe=True):
        nonlocal calls,minimum_margin
        calls+=1
        phase_calls[phase]+=1
        if phase_calls[phase]>50000 or time.perf_counter()-began>90:raise RuntimeError(f'Declared implicit reference budget: phase={phase}, t={t}, calls={phase_calls}')
        z=origin+increment;parts=(initial[14:14+3*n].reshape(n,3),increment[gradient_index:gradient_index+3*n].reshape(n,3));dy,row=h.drive.evaluate(m,unpack(z),caps=(0.,capacity),selected=modes,event_probe=probe,gradient_parts=parts)
        if minimum_margin is not None and not probe:minimum_margin=min(minimum_margin,capacity-abs(row['port_forces'][1]))
        return dy,row
    def rhs(t,increment):return evaluate(t,increment)[0][active]
    def jac(t,increment):
        # Perturb on physical scales, not on tiny increment coordinates. Heat
        # and impulse ledgers have zero feedback columns by construction.
        matrix=np.zeros((len(origin),len(origin)));size=14+6*n
        for j,index in enumerate(active):
            if index>=size+6:continue
            delta=1e-6*max(1.,abs(initial[index]+increment[j]));offset=np.zeros_like(origin);offset[j]=delta
            matrix[:,j]=(rhs(t,increment+offset)-rhs(t,increment-offset))/(2*delta)
        return matrix
    sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,jac=jac,rtol=tolerance,atol=tolerance*.01,max_step=duration/5,dense_output=True)
    if not sol.success:raise RuntimeError(sol.message)
    phase='quadrature'
    for t,increment in zip(sol.t,sol.y.T):evaluate(float(t),increment,probe=False)
    def ledger_rate(t):
        dy,row=evaluate(t,sol.sol(t),probe=False);return np.r_[dy[size+6:],row['numerical_energy_defect_rate']]
    ledgers=np.zeros(12)
    for a,b in zip(sol.t[:-1],sol.t[1:]):ledgers+=quadrature.integrate(ledger_rate,float(a),float(b),(*range(9),10),atol=1e-12*(b-a)/duration)
    state=unpack(origin+sol.y[:,-1]);state[size+6:]+=ledgers[:-1];row=h.drive.evaluate(m,state,caps=(0.,capacity),selected=modes)
    return dict(model=asdict(m),method=method,brake_capacity=capacity,modes=modes,final_state=state.tolist(),duration=duration,tolerance=tolerance,initial_body_velocity=velocity,numerical_defect=float(ledgers[-1]),energy_error=float(row[1]['accounted']+ledgers[-1]-reference),rhs_calls=calls,phase_calls=phase_calls,intervals=len(sol.t)-1,minimum_static_capacity_margin=minimum_margin,elapsed_s=time.perf_counter()-began,scope='Fixed brake mode, static coordinates eliminated only when appropriate, positive passive quadrature, pre-attached receiver; no event localization. Accepted nodes and quadrature samples must satisfy the chosen mode.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.001);p.add_argument('--velocity',type=float,default=0.);p.add_argument('--capacity',type=float,default=150.);p.add_argument('--method',choices=['Radau','BDF'],default='Radau');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path('scripts/run_supported_flux_reference.py').resolve()):hashlib.sha256(Path('scripts/run_supported_flux_reference.py').read_bytes()).hexdigest()}
    sources[str(Path(quadrature.__file__).resolve())]=hashlib.sha256(Path(quadrature.__file__).read_bytes()).hexdigest()
    rows=[]
    for tol in (1e-8,1e-10):
        try:row=run(duration=a.duration,tolerance=tol,velocity=a.velocity,method=a.method,capacity=a.capacity);row['completed']=True
        except Exception as error:row=dict(completed=False,error=repr(error))
        rows.append(row);(a.output/f'{tol}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k not in ('model','final_state')},flush=True)
    checks=dict(completed=all(r['completed'] for r in rows),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    if checks['completed']:
        delta=float(np.max(abs(np.asarray(rows[0]['final_state'])-rows[1]['final_state'])));checks.update(tolerance_refinement=delta<1e-6,energy=max(abs(r['energy_error']) for r in rows)<1e-6,static_certificate=all(r['minimum_static_capacity_margin'] is None or r['minimum_static_capacity_margin']>0. for r in rows))
    else:delta=None
    report=dict(passed=all(checks.values()),checks=checks,state_difference=delta,source_manifest=sources)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
