"""Bounded bidirectional ALE reel trials with numerical defect kept separate."""
import argparse,json,hashlib,sys,time
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ale_flux_reel as j


def case(n,speed,tolerance=1e-9,boost=(0.,0.,0.),dt_scale=1.):
    m=j.Model(cells=n);y=j.initial(m,speed=speed,velocity=boost);g=y[14:14+3*n].reshape(n,3);g[:,1]=.01*np.cos(2*np.pi*(np.arange(n)+.5)/n);y[8:11]=y[:3]+y[6]/n*sum(g)
    before=j.evaluate(m,y)[1];minimum=0.;start=time.perf_counter();calls=0
    def rhs(t,z):
        nonlocal minimum,calls
        calls+=1
        if calls>100000:raise RuntimeError('Declared RHS budget')
        dy,row=j.evaluate(m,z[:-2]);minimum=min(minimum,row['numerical_energy_defect_rate']);return np.r_[dy,row['numerical_energy_defect_rate'],row['external_power']]
    result=solve_ivp(rhs,(0.,.05),np.r_[y,0.,0.],rtol=tolerance,atol=tolerance*.01,method='DOP853',max_step=dt_scale*.05/n/(np.sqrt(m.material.ea/m.material.density)+abs(speed)))
    if not result.success:raise RuntimeError(result.message)
    final=result.y[:-2,-1];after=j.evaluate(m,final)[1]
    return dict(cells=n,speed=speed,tolerance=tolerance,boost=boost,elapsed_s=time.perf_counter()-start,rhs_calls=calls,final_state=final.tolist(),energy_residual=float(after['energy']+result.y[-2,-1]-result.y[-1,-1]-before['energy']),numerical_energy_defect=float(result.y[-2,-1]),minimum_trial_defect_rate=minimum,momentum_error=float(max(abs(after['momentum']-before['momentum']))),closure_error=float(max(abs(after['closure']))),total_mass=after['total_mass'])


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    paths=(Path(__file__),Path(j.__file__),Path(j.f.__file__),Path(j.storage.__file__));manifest={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    rows=[case(n,speed) for speed in (-.2,.2) for n in (8,16,32,64)]
    refined=case(64,.2,dt_scale=.5);refined['dt_scale']=.5;rows.append(refined);baseline=rows[7]
    tolerance_error=float(max(abs(np.array(baseline['final_state'])-refined['final_state'])))
    checks=dict(energy=max(abs(r['energy_residual']) for r in rows)<1e-8,momentum=max(r['momentum_error'] for r in rows)<1e-10,closure=max(r['closure_error'] for r in rows)<1e-10,tolerance=tolerance_error<1e-6,nonnegative_net_defect=min(r['numerical_energy_defect'] for r in rows)>-1e-10,sources_unchanged=manifest=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
    report=dict(passed=all(checks.values()),checks=checks,tolerance_error=tolerance_error,rows=rows,source_manifest=manifest,scope='50 ms translating constant-radius reel, ideal outlet, soft cable; net defect only is gated, instantaneous numerical passivity not claimed. No harness, actual current, receiver or long duty.')
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('rows','source_manifest')});print([{k:r[k] for k in ('cells','speed','energy_residual','numerical_energy_defect','minimum_trial_defect_rate','elapsed_s')} for r in rows]);raise SystemExit(0 if report['passed'] else 1)
