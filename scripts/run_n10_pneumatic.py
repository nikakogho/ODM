"""Source-bound small reference scenarios; no hardware qualification."""
import argparse,json,hashlib,time
from pathlib import Path
from dataclasses import asdict,replace
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_pneumatic as a


def campaign(output):
    if output.exists():raise ValueError('Fresh output required')
    output.mkdir(parents=True)
    paths=[Path(__file__),Path(a.__file__)];source={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    began=time.perf_counter();rows=[]
    p=a.Parameters()
    cases=[('release_then_power_loss',p,85.,a.Control(release=True,powered=False)),
           ('blocked_exhaust',p,85.,a.Control(release=True,powered=False,exhaust_blocked=True)),
           ('supply_stuck_open',p,85.,a.Control(powered=False,supply_stuck_open=True)),
           ('small_reservoir',replace(p,reservoir_volume=.00002),85.,a.Control(powered=False)),
           ('insufficient_initial_pressure',p,30.,a.Control(powered=False)),
           ('larger_release_leak',p,85.,a.Control(release=True,leakage_area=2e-6))]
    for name,p,charge,after in cases:
        state=a.initial(p,charge*6894.757293);base=a.accounted(p,state);mass=sum(state[[0,2,6]])
        history=[];clock=0.;phase_rows=[]
        for phase,control,duration in [('release',a.Control(release=True),.15),('after',after,.3)]:
            sol=solve_ivp(lambda t,y:a.evaluate(p,y,control)[0],(0.,duration),state,method='Radau',rtol=1e-9,atol=1e-12,max_step=.001,dense_output=True)
            if not sol.success:raise RuntimeError(sol.message)
            times=np.unique(np.r_[sol.t,np.linspace(0.,duration,151)])
            for t in times:
                y=sol.sol(t);dy,info=a.evaluate(p,y,control)
                history.append(dict(time_s=float(clock+t),phase=phase,state=y.tolist(),**info,
                                    piston_housing_reaction_N=float(-p.piston_mass*dy[5]),
                                    energy_error_J=a.accounted(p,y)-base,mass_error_kg=float(sum(y[[0,2,6]])-mass)))
            state=sol.y[:,-1];clock+=duration
            phase_rows.append(dict(phase=phase,control=asdict(control),end=a.evaluate(p,state,control)[1],nfev=sol.nfev))
        row=dict(name=name,parameters=asdict(p),initial_charge_psi=charge,phases=phase_rows,
                 max_energy_error_J=max(abs(r['energy_error_J']) for r in history),
                 max_mass_error_kg=max(abs(r['mass_error_kg']) for r in history),
                 peak_housing_reaction_N=max(abs(r['piston_housing_reaction_N']) for r in history),
                 peak_chamber_gauge_psi=max((r['chamber_pressure_Pa']-p.ambient_pressure)/6894.757293 for r in history),
                 peak_reservoir_gauge_psi=max((r['reservoir_pressure_Pa']-p.ambient_pressure)/6894.757293 for r in history),
                 thermal_pressure_rating_confirmed=False,hardware_qualified=False)
        row['conservation_pass']=row['max_energy_error_J']<2e-5 and row['max_mass_error_kg']<1e-11
        rows.append(row)
        (output/(name+'.json')).write_text(json.dumps(dict(summary=row,history=history),indent=2,allow_nan=False),encoding='utf-8')
    final={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    summary=dict(cases=rows,source_manifest=source,sources_unchanged=source==final,elapsed_s=time.perf_counter()-began,
                 scope='Fixed housing pneumatic reference only; not cable/drum join, measured caliper dynamics, supply package or release qualification.')
    (output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(dict(elapsed_s=summary['elapsed_s'],sources_unchanged=summary['sources_unchanged'],
                         results=[dict(name=r['name'],conservation_pass=r['conservation_pass'],final_pad_N=r['phases'][-1]['end']['pad_force_N'],peak_housing_N=r['peak_housing_reaction_N']) for r in rows])))
    if source!=final or not all(r['conservation_pass'] for r in rows):raise RuntimeError('Campaign numerical gate failed')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    campaign(parser.parse_args().output)
