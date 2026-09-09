"""Fail-closed audit of completed rotor campaign evidence; no physics changes."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def row_status(row):
    trace=row.get('trace',[])
    complete=bool(trace) and row.get('failure') is None and row.get('restart_exact') is True
    complete=complete and abs(trace[-1]['time']-row['duration'])<=1e-12
    finite=bool(trace) and all(math.isfinite(float(value)) for item in trace for value in item.values() if isinstance(value,(int,float)))
    energy=bool(trace) and all(abs(t['energy_closure_J'])<=1e-7+1e-4*abs(t['shaft_work_J']) for t in trace)
    identity=bool(trace) and all(abs(t['energy_closure_J']-t['quadrature_J'])<=1e-7 for t in trace)
    heat=[0.]+[t['heat_J'] for t in trace]
    passive=all(b>=a-1e-12 for a,b in zip(heat,heat[1:]))
    return {'complete':complete,'finite':finite,'physical_energy_closure':energy,'bookkeeping_identity':identity,'passive':passive}


def metrics(row):
    trace=row['trace']
    return {'angle':abs(row['angle']),'final_spin':abs(row['omega']),
            'peak_spin':max(abs(t['omega_rad_s']) for t in trace),
            'peak_displacement':max(t['maximum_displacement_m'] for t in trace),
            'heat':trace[-1]['heat_J'],'work':trace[-1]['shaft_work_J']}


def comparison(first,second):
    if not all(row_status(first).values()) or not all(row_status(second).values()): return {'passed':False,'reason':'incomplete or invalid input row'}
    if first['duration']!=second['duration'] or first['amplitude_Nm']!=second['amplitude_Nm']: return {'passed':False,'reason':'different duration or forcing'}
    a=metrics(first); b=metrics(second)
    errors={key:abs(a[key]-b[key])/max(abs(b[key]),1e-20) for key in a}
    return {'passed':all(e<.01 for e in errors.values()),'relative_errors':errors}


def audit(paths):
    reports=[json.loads(p.read_text()) for p in paths]; rows=[r for report in reports for r in report['rows']]
    guards=all(report.get('sources_unchanged') is True and isinstance(report.get('source_manifest'),dict) for report in reports)
    methods={report.get('method','unspecified') for report in reports}; comparisons=[]
    for kind in ('temporal','spatial'):
        groups={}
        for row in rows:
            key=(row['amplitude_Nm'],row['duration'],row['mesh'] if kind=='temporal' else row['dt'])
            groups.setdefault(key,[]).append(row)
        for group in groups.values():
            ordered=sorted(group,key=lambda r:-r['dt'] if kind=='temporal' else r['mesh'])
            for first,second in zip(ordered,ordered[1:]):
                if first['dt']==second['dt'] and first['mesh']==second['mesh']: raise ValueError('duplicate case identity')
                comparisons.append({'kind':kind,'first':[first['mesh'],first['dt']],'second':[second['mesh'],second['dt']],**comparison(first,second)})
    gates={'source_guards':guards,'single_method':len(methods)==1,'valid_rows':bool(rows) and all(all(row_status(r).values()) for r in rows),
           'temporal_comparisons':any(c['kind']=='temporal' for c in comparisons),'spatial_comparisons':any(c['kind']=='spatial' for c in comparisons),
           'one_percent_refinement':bool(comparisons) and all(c['passed'] for c in comparisons)}
    return {'gates':gates,'passed':all(gates.values()),'rows':[{'mesh':r['mesh'],'dt':r['dt'],**row_status(r)} for r in rows],
            'comparisons':comparisons,'inputs':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
            'scope':'Numerical fixed-carrier audit only; no physical-data or supported-chain qualification.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('reports',type=Path,nargs='+'); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    report=audit(a.reports); a.output.mkdir(parents=True)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report['gates'],indent=2))
