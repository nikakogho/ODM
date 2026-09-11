"""Fixed-brake constrained Radau benchmark; no transition/capture qualification."""
import argparse,json,time,sys,hashlib
from dataclasses import asdict,replace
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_supported_flux_reference import fixture,h
from scripts import flux_hybrid_checkpoint as checkpoint


def run(cells=8,duration=.001,tolerance=1e-9,velocity=0.,method='Radau'):
    m,s=fixture(cells);initial=np.asarray(s.physical).copy();initial[4]=velocity
    n=m.mechanical.cells;initial[14+3*n:14+6*n].reshape(n,3)[:,1]=velocity*(1-(np.arange(n)+.5)/n)
    # Eliminate fixed material length and static reel speed exactly. Their
    # derivatives are constraints, not integrated cancellation residuals.
    active=np.array([i for i in range(len(initial)) if i not in (6,7)]);origin=np.r_[initial[active],0.];calls=0;began=time.perf_counter();minimum_margin=150.
    reference=h.drive.evaluate(m,initial)[1]['accounted']
    def unpack(z):
        y=initial.copy();y[active]=z[:-1];return y
    def rhs(t,increment):
        nonlocal calls,minimum_margin
        calls+=1
        if calls>50000 or time.perf_counter()-began>90:raise RuntimeError(f'Declared implicit reference budget: t={t}, calls={calls}')
        z=origin+increment;parts=(initial[14:14+3*n].reshape(n,3),increment[12:12+3*n].reshape(n,3));dy,row=h.drive.evaluate(m,unpack(z),caps=(0.,150.),selected=(2,0),gradient_parts=parts);minimum_margin=min(minimum_margin,150.-abs(row['port_forces'][1]));return np.r_[dy[active],row['numerical_energy_defect_rate']]
    def jac(t,increment):
        # Perturb on physical scales, not on tiny increment coordinates. Heat
        # and impulse ledgers have zero feedback columns by construction.
        matrix=np.zeros((len(origin),len(origin)));size=14+6*n
        for j,index in enumerate(active):
            if index>=size+6:continue
            delta=1e-6*max(1.,abs(initial[index]+increment[j]));offset=np.zeros_like(origin);offset[j]=delta
            matrix[:,j]=(rhs(t,increment+offset)-rhs(t,increment-offset))/(2*delta)
        return matrix
    sol=solve_ivp(rhs,(0.,duration),np.zeros_like(origin),method=method,jac=jac,rtol=tolerance,atol=tolerance*.01,max_step=duration/5)
    if not sol.success:raise RuntimeError(sol.message)
    end=origin+sol.y[:,-1];state=unpack(end);row=h.drive.evaluate(m,state,caps=(0.,150.))
    return dict(model=asdict(m),method=method,final_state=state.tolist(),duration=duration,tolerance=tolerance,initial_body_velocity=velocity,numerical_defect=float(end[-1]),energy_error=float(row[1]['accounted']+end[-1]-reference),rhs_calls=calls,intervals=len(sol.t)-1,minimum_static_capacity_margin=minimum_margin,elapsed_s=time.perf_counter()-began,scope='Fixed static brake with algebraically eliminated length/speed, pre-attached receiver; no event integration')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--duration',type=float,default=.001);p.add_argument('--velocity',type=float,default=0.);p.add_argument('--method',choices=['Radau','BDF'],default='Radau');a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**checkpoint.sources(),str(Path(__file__).resolve()):hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),str(Path('scripts/run_supported_flux_reference.py').resolve()):hashlib.sha256(Path('scripts/run_supported_flux_reference.py').read_bytes()).hexdigest()}
    rows=[]
    for tol in (1e-8,1e-10):
        try:row=run(duration=a.duration,tolerance=tol,velocity=a.velocity,method=a.method);row['completed']=True
        except Exception as error:row=dict(completed=False,error=repr(error))
        rows.append(row);(a.output/f'{tol}.json').write_text(json.dumps(row,indent=2));print({k:v for k,v in row.items() if k not in ('model','final_state')},flush=True)
    checks=dict(completed=all(r['completed'] for r in rows),sources_unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in sources.items()))
    if checks['completed']:
        delta=float(np.max(abs(np.asarray(rows[0]['final_state'])-rows[1]['final_state'])));checks.update(tolerance_refinement=delta<1e-6,energy=max(abs(r['energy_error']) for r in rows)<1e-6,static_certificate=bool(min(r['minimum_static_capacity_margin'] for r in rows)>0.))
    else:delta=None
    report=dict(passed=all(checks.values()),checks=checks,state_difference=delta,source_manifest=sources)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2));print(report);raise SystemExit(0 if report['passed'] else 1)
