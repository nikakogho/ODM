"""Separate numerical, mesh and friction-regularization gates; fail closed."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def status(row):
    try:
        trace=row['trace']
        finite=bool(trace) and all(math.isfinite(float(t[k])) for t in trace for k in
            ('time','angle_rad','omega_rad_s','maximum_displacement_m','heat_J','shaft_work_J','energy_closure_J'))
        times=[0.]+[t['time'] for t in trace]
        complete=finite and row['failure'] is None and row['restart_exact'] is True and abs(times[-1]-row['duration'])<=1e-12
        clock=all(b>a for a,b in zip(times,times[1:]))
        energy=bool(trace) and all(abs(t['energy_closure_J'])<=1e-7+1e-4*abs(t['shaft_work_J']) for t in trace)
        heat=[0.]+[t['heat_J'] for t in trace]
        passive=all(b>=a-1e-12 for a,b in zip(heat,heat[1:]))
        endpoints=bool(trace) and row['angle']==trace[-1]['angle_rad'] and row['omega']==trace[-1]['omega_rad_s']
        return all((finite,complete,clock,energy,passive,endpoints))
    except (KeyError,TypeError,ValueError): return False


def metrics(row):
    t=row['trace']
    return {'angle':row['angle'],'final_spin':row['omega'],
            'peak_spin':max(abs(x['omega_rad_s']) for x in t),
            'peak_displacement':max(x['maximum_displacement_m'] for x in t),
            'heat':t[-1]['heat_J'],'work':t[-1]['shaft_work_J']}


def audit(reports):
    rows=[r for report in reports for r in report.get('rows',[])]
    signatures=[json.dumps({'fixture':r.get('fixture_sha256'),'parameters':r.get('physical_parameters')},sort_keys=True) for r in reports]
    provenance=bool(reports) and all(r.get('sources_unchanged') is True and bool(r.get('source_manifest')) and isinstance(r.get('source_manifest'),dict)
        and r.get('method')=='radau-regularized' and bool(r.get('physical_parameters')) and bool(r.get('fixture_sha256'))
        and r.get('fixture_unchanged',True) is True for r in reports)
    comparisons=[]
    def tolerance(r): return (r['rtol'],tuple(sorted(r['absolute_tolerances'].items())))
    def identity(r): return (r['mesh'],r['dt'],r['epsilon'],tolerance(r))
    duplicates=False
    try:
        ids=[(r['duration'],r['pulse_duration'],r['amplitude_Nm'],identity(r)) for r in rows]
        duplicates=len(ids)!=len(set(ids))
        for kind in ('tolerance','macro','spatial','regularization'):
            groups={}
            for r in rows:
                common=(r['duration'],r['pulse_duration'],r['amplitude_Nm'])
                fixed={'tolerance':(r['mesh'],r['dt'],r['epsilon']),
                       'macro':(r['mesh'],r['epsilon'],tolerance(r)),
                       'spatial':(r['dt'],r['epsilon'],tolerance(r)),
                       'regularization':(r['mesh'],r['dt'],tolerance(r))}[kind]
                groups.setdefault(common+fixed,[]).append(r)
            for group in groups.values():
                key={'tolerance':lambda r:-r['rtol'],'macro':lambda r:-r['dt'],
                     'spatial':lambda r:r['mesh'],'regularization':lambda r:-r['epsilon']}[kind]
                ordered=sorted(group,key=key)
                for a,b in zip(ordered,ordered[1:]):
                    passed=status(a) and status(b); errors={}
                    if kind=='tolerance':
                        passed=passed and b['rtol']<a['rtol'] and all(b['absolute_tolerances'][k]<=v for k,v in a['absolute_tolerances'].items())
                    if passed:
                        ma,mb=metrics(a),metrics(b)
                        errors={k:abs(ma[k]-mb[k])/max(abs(mb[k]),1e-20) for k in ma}
                        passed=all(v<.01 for v in errors.values())
                    comparisons.append({'kind':kind,'first':identity(a),'second':identity(b),'passed':bool(passed),'relative_errors':errors})
    except (KeyError,TypeError,ValueError): provenance=False
    gates={'provenance':provenance,'same_physical_fixture':bool(signatures) and len(set(signatures))==1,
           'no_duplicate_cases':not duplicates,'all_rows_valid':bool(rows) and all(status(r) for r in rows)}
    for kind in ('tolerance','macro','spatial','regularization'):
        relevant=[c for c in comparisons if c['kind']==kind]
        gates[kind+'_one_percent']=bool(relevant) and all(c['passed'] for c in relevant)
    return {'gates':gates,'passed':all(gates.values()),'comparisons':comparisons,
            'scope':'Fixed-carrier numerical experiment only. No drivetrain, supported-body or physical-data qualification.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',required=True,type=Path); p.add_argument('reports',nargs='+',type=Path); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    result=audit([json.loads(path.read_text()) for path in a.reports])
    result['inputs']={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in a.reports}
    a.output.mkdir(parents=True); (a.output/'summary.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result['gates'],indent=2))
