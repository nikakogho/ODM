"""Fail-closed local numerical audit for the fixed-carrier Coulomb experiment."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np

FIELDS=('angle_rad','omega_rad_s','heat_J','numerical_loss_J','shaft_work_J','external_work_J',
        'energy_defect_J','maximum_displacement_m','maximum_tension_N','maximum_element_normal_force_N','angular_defect_Nms')
CORE=('r13_monolithic_coulomb.py','r13_monolithic_jacobian.py','r13_discrete_gradient_contact.py',
      'r13_incremental_discrete_gradient.py','r13_penalty_jacobian_probe.py','r13_radau_rotor.py')


def finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def valid(row):
    try:
        if row['failure'] is not None or row['restart_exact'] is not True: return False
        dt,duration,tolerance=row['dt'],row['duration'],row['root_tolerance_m_s']
        if not all(finite(x) and x>0 for x in (dt,duration,tolerance)): return False
        trace=row['trace']; count=round(duration/dt)
        if count<1 or len(trace)!=count or abs(count*dt-duration)>1e-12: return False
        for index,point in enumerate(trace):
            if not finite(point['time']) or abs(point['time']-(index+1)*dt)>1e-12: return False
            if not all(finite(point[key]) for key in FIELDS): return False
            work=abs(point['shaft_work_J'])+abs(point['external_work_J'])
            if abs(point['energy_defect_J'])>1e-7+1e-4*work: return False
            if abs(point['angular_defect_Nms'])>1e-7: return False
        for field in ('heat_J','numerical_loss_J'):
            values=[0.]+[point[field] for point in trace]
            if any(b<a-1e-12 for a,b in zip(values,values[1:])): return False
        for field in ('maximum_tension_N','maximum_element_normal_force_N','maximum_displacement_m'):
            if any(point[field]<0 for point in trace): return False
        for field,other in (('angle','angle_rad'),('omega','omega_rad_s'),('heat_J','heat_J'),('numerical_loss_J','numerical_loss_J'),('shaft_work_J','shaft_work_J'),('external_work_J','external_work_J')):
            if not finite(row[field]) or row[field]!=trace[-1][other]: return False
        root=row['maximum_root_residual_m_s']
        if not finite(root) or not 0<=root<=tolerance: return False
        if row['numerical_loss_J']>1e-7+.01*(abs(row['shaft_work_J'])+abs(row['external_work_J'])): return False
        # These outputs are required for independent field inspection, even
        # though the audit compares dimension-independent observable metrics.
        x=np.asarray(row['final_positions'],dtype=float); v=np.asarray(row['final_velocity'],dtype=float)
        if x.ndim!=2 or x.shape[1]!=3 or v.shape!=x.shape or not np.all(np.isfinite(x)) or not np.all(np.isfinite(v)): return False
        return type(row['mesh']) is int and row['mesh']>=2
    except (KeyError,TypeError,ValueError,OverflowError): return False


def metrics(row):
    trace=row['trace']
    return dict(angle=row['angle'],final_spin=row['omega'],heat=row['heat_J'],shaft_work=row['shaft_work_J'],
                peak_spin=max(abs(p['omega_rad_s']) for p in trace),
                peak_tension=max(p['maximum_tension_N'] for p in trace),
                peak_displacement=max(p['maximum_displacement_m'] for p in trace))


def compare(a,b):
    if not valid(a) or not valid(b): return dict(passed=False,reason='Incomplete or invalid input row')
    ma,mb=metrics(a),metrics(b)
    errors={k:abs(ma[k]-mb[k])/max(abs(mb[k]),1e-20) for k in ma}
    # Compare the coarse saved grid against linear interpolation of the finer
    # grid. This supplements, rather than replaces, extrema/final comparisons.
    trajectory={}
    for key in ('angle_rad','omega_rad_s','heat_J','maximum_tension_N'):
        aa=np.array([p[key] for p in a['trace']]); bb=np.array([p[key] for p in b['trace']])
        aligned=np.interp([p['time'] for p in a['trace']],[p['time'] for p in b['trace']],bb)
        trajectory[key]=float(np.max(abs(aa-aligned))/max(float(np.max(abs(bb))),1e-20))
    return dict(passed=all(x<.01 for x in (*errors.values(),*trajectory.values())),relative_errors=errors,trajectory_relative_errors=trajectory)


def audit(reports):
    provenance=bool(reports); signatures=[]; rows=[]
    try:
        for report in reports:
            provenance &= report['sources_unchanged'] is True and report['fixture_unchanged'] is True
            provenance &= report['method']=='monolithic-endpoint-coulomb-discrete-gradient'
            source={key.replace('\\','/'):value for key,value in report['source_manifest'].items()}
            provenance &= len(source)==len(report['source_manifest'])
            hashes={name:source['scripts/'+name] for name in CORE}
            values=[report['fixture_sha256'],*hashes.values()]
            provenance &= all(type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in values)
            parameters=report['physical_parameters']
            provenance &= bool(parameters) and parameters.get('friction_law')=='endpoint Coulomb disk, no velocity smoothing'
            signatures.append(json.dumps([hashes,report['fixture_sha256'],parameters,report['tail_force_N'],report['amplitude_Nm']],sort_keys=True))
            rows.extend(report['rows'])
    except (KeyError,TypeError,ValueError): provenance=False
    comparisons=[]; ids=[]
    try:
        ids=[(r['mesh'],r['dt'],r['root_tolerance_m_s'],r['duration']) for r in rows]
        for kind in ('timestep','spatial','root_tolerance'):
            groups={}
            for row in rows:
                fixed={'timestep':(row['mesh'],row['root_tolerance_m_s'],row['duration']),
                       'spatial':(row['dt'],row['root_tolerance_m_s'],row['duration']),
                       'root_tolerance':(row['mesh'],row['dt'],row['duration'])}[kind]
                groups.setdefault(fixed,[]).append(row)
            key={'timestep':lambda r:-r['dt'],'spatial':lambda r:r['mesh'],'root_tolerance':lambda r:-r['root_tolerance_m_s']}[kind]
            for group in groups.values():
                ordered=sorted(group,key=key)
                for a,b in zip(ordered,ordered[1:]):
                    result=compare(a,b)
                    comparisons.append(dict(kind=kind,first=[a['mesh'],a['dt'],a['root_tolerance_m_s']],second=[b['mesh'],b['dt'],b['root_tolerance_m_s']],**result))
    except (KeyError,TypeError,ValueError): provenance=False
    gates=dict(provenance=bool(provenance),same_fixture_and_equations=bool(signatures) and len(set(signatures))==1,
               unique_cases=bool(ids) and len(ids)==len(set(ids)),all_rows_valid=bool(rows) and all(valid(r) for r in rows))
    for kind in ('timestep','spatial','root_tolerance'):
        selected=[c for c in comparisons if c['kind']==kind]
        gates[kind+'_one_percent']=bool(selected) and all(c['passed'] for c in selected)
    return dict(gates=gates,passed=all(gates.values()),comparisons=comparisons,
                scope='Local fixed-carrier numerical audit only. No body, drivetrain, inventory, hardware or R13 qualification.')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',required=True,type=Path); p.add_argument('reports',nargs='+',type=Path)
    args=p.parse_args()
    if args.output.exists(): p.error('Refusing overwrite')
    raw=[path.read_bytes() for path in args.reports]; report=audit([json.loads(b) for b in raw])
    args.output.mkdir(parents=True)
    for i,b in enumerate(raw): (args.output/f'input-{i}.json').write_bytes(b)
    report['inputs']={str(path):hashlib.sha256(b).hexdigest() for path,b in zip(args.reports,raw)}
    report['inputs_unchanged']=all(b==path.read_bytes() for b,path in zip(raw,args.reports))
    report['passed'] &= report['inputs_unchanged']
    (args.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(json.dumps(report['gates'],indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
