"""Fail-closed full-pulse audit for the distinct unsmoothed Radau candidate."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r1303_cable_field_audit import compare_fields
from simulation.scripts.run_regression import manifest

CORE=('r1303_radau_coulomb.py','r13_penalty_jacobian_probe.py','r13_monolithic_coulomb.py',
      'r13_bordered_radau.py','r13_radau_rotor.py','r13_monolithic_jacobian.py')
FIELDS=('angle_rad','omega_rad_s','heat_J','shaft_work_J','external_work_J','energy_balance_remainder_J',
        'angular_balance_remainder_Nms','maximum_tension_N','maximum_displacement_m',
        'maximum_element_normal_force_N','maximum_element_friction_force_N')
PHYSICAL=dict(ea_N=2.5e6,line_normal_stiffness_N_m2=1e9,contact_radius_m=.0325,friction_coefficient=.2,rotor_inertia_kg_m2=.002,
              line_density_kg_m=.015,endpoint_added_mass_kg=.01,pinned_nodes=[0],tail_force_N=40.,torque_amplitude_Nm=5.,
              carrier='fixed infinite z-axis cylinder',friction_law='stage Coulomb disk, no velocity smoothing')


def finite(v): return type(v) in (float,int) and math.isfinite(v)


def valid(row):
    try:
        if row['failure'] is not None or row['restart_exact'] is not True: return False
        dt,duration,tol=(row[k] for k in ('dt','duration','root_tolerance_m_s'))
        if not all(finite(v) and v>0 for v in (dt,duration,tol)): return False
        if duration!=.01 or duration!=row['forcing_duration'] or tol>1e-9: return False
        # This seal is for the declared 10 ms pulse, not a relabeled prefix or loose root.
        count=round(duration/dt); trace=row['trace']
        if count<2 or len(trace)!=count or abs(count*dt-duration)>1e-12: return False
        prior=0.
        for i,p in enumerate(trace):
            if not finite(p['time']) or abs(p['time']-(i+1)*dt)>1e-12 or not all(finite(p[k]) for k in FIELDS): return False
            if p['heat_J']<prior-1e-12: return False
            prior=p['heat_J']; work=abs(p['shaft_work_J'])+abs(p['external_work_J'])
            if abs(p['energy_balance_remainder_J'])>1e-7+1e-4*work or abs(p['angular_balance_remainder_Nms'])>1e-8: return False
            if any(p[k]<0 for k in ('maximum_tension_N','maximum_displacement_m','maximum_element_normal_force_N','maximum_element_friction_force_N')): return False
        for field,key in (('angle','angle_rad'),('omega','omega_rad_s'),('heat_J','heat_J'),('shaft_work_J','shaft_work_J'),
                          ('external_work_J','external_work_J'),('energy_balance_remainder_J','energy_balance_remainder_J'),
                          ('angular_balance_remainder_Nms','angular_balance_remainder_Nms')):
            if not finite(row[field]) or row[field]!=trace[-1][key]: return False
        root=row['maximum_root_residual_m_s']
        if not finite(root) or not 0<=root<=tol: return False
        x=np.asarray(row['final_positions'],dtype=float); v=np.asarray(row['final_velocity'],dtype=float); guess=np.asarray(row['final_stage_guess'],dtype=float)
        stages=row.get('stages',2)
        if type(stages) is not int or stages not in (2,3): return False
        if x.ndim!=2 or x.shape[1]!=3 or len(x)<2 or v.shape!=x.shape or guess.shape!=(stages,2*x.size+4): return False
        if any(not np.all(np.isfinite(a)) for a in (x,v,guess)): return False
        saved_v=guess[-1,:x.size].reshape(x.shape).copy(); saved_v[0]=0.
        if not np.array_equal(saved_v,v) or guess[-1,2*x.size+1]/PHYSICAL['contact_radius_m']!=row['omega']: return False
        return type(row['mesh']) is int and row['mesh']>=2
    except (KeyError,TypeError,ValueError,OverflowError): return False


def compare(a,b,fa,fb):
    if not valid(a) or not valid(b): return dict(passed=False,reason='Invalid or incomplete full pulse')
    def metrics(r):
        return dict(angle=r['angle'],final_spin=r['omega'],heat=r['heat_J'],shaft_work=r['shaft_work_J'],
                    peak_spin=max(abs(p['omega_rad_s']) for p in r['trace']),peak_tension=max(p['maximum_tension_N'] for p in r['trace']),
                    peak_displacement=max(p['maximum_displacement_m'] for p in r['trace']))
    aa,bb=metrics(a),metrics(b); errors={k:abs(aa[k]-bb[k])/max(abs(bb[k]),1e-20) for k in aa}; histories={}
    for key in ('angle_rad','omega_rad_s','heat_J','maximum_tension_N'):
        first=np.array([p[key] for p in a['trace']]); second=np.array([p[key] for p in b['trace']])
        aligned=np.interp([p['time'] for p in a['trace']],[p['time'] for p in b['trace']],second)
        histories[key]=float(max(abs(first-aligned))/max(float(max(abs(second))),1e-20))
    fields=compare_fields(a['final_positions'],a['final_velocity'],fa['positions'],fa['reference_lengths'],
                          b['final_positions'],b['final_velocity'],fb['positions'],fb['reference_lengths'])
    return dict(passed=all(v<.01 for v in (*errors.values(),*histories.values())) and fields['passed'],
                relative_errors=errors,trajectory_relative_errors=histories,local_fields=fields)


def audit(reports,fixtures):
    rows=[]; row_fixtures={}; signatures=[]; provenance=bool(reports) and len(reports)==len(fixtures)
    try:
        for report,fixture in zip(reports,fixtures):
            stages=report.get('stages',2)
            provenance &= type(stages) is int and stages in (2,3)
            method=('two' if stages==2 else 'three')+'-stage-radau-iia-unsmoothed-coulomb'
            provenance &= report['sources_unchanged'] is True and report['fixture_unchanged'] is True and report['method']==method
            source={k.replace('\\','/'):v for k,v in report['source_manifest'].items()}; provenance &= len(source)==len(report['source_manifest'])
            factor=report['factor_solver']
            provenance &= factor in ('full-border','compact-identity-elimination')
            required=CORE+(('r1304_compact_factor.py',) if factor=='compact-identity-elimination' else ())
            hashes={name:source['scripts/'+name] for name in required}; values=[report['fixture_sha256'],*hashes.values()]
            provenance &= all(type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v) for v in values)
            parameters=report['physical_parameters']; provenance &= all(parameters.get(k)==v for k,v in PHYSICAL.items())
            signatures.append(json.dumps([hashes,report['fixture_sha256'],parameters,stages,method,factor],sort_keys=True))
            ff={r['mesh']:r for r in fixture['rows']}; provenance &= len(ff)==len(fixture['rows'])
            for row in report['rows']:
                rows.append(row); row_fixtures[id(row)]=ff[row['mesh']]
                provenance &= row.get('stages',2)==stages
                provenance &= np.shape(row['final_positions'])==np.shape(ff[row['mesh']]['positions'])
    except (KeyError,TypeError,ValueError): provenance=False
    comparisons=[]; ids=[]
    try:
        ids=[(r['mesh'],r['dt'],r['root_tolerance_m_s'],r['duration']) for r in rows]
        for kind in ('timestep','spatial','root_tolerance'):
            groups={}
            for r in rows:
                fixed={'timestep':(r['mesh'],r['root_tolerance_m_s'],r['duration']),
                       'spatial':(r['dt'],r['root_tolerance_m_s'],r['duration']),
                       'root_tolerance':(r['mesh'],r['dt'],r['duration'])}[kind]
                groups.setdefault(fixed,[]).append(r)
            key={'timestep':lambda r:-r['dt'],'spatial':lambda r:r['mesh'],'root_tolerance':lambda r:-r['root_tolerance_m_s']}[kind]
            for group in groups.values():
                ordered=sorted(group,key=key)
                for a,b in zip(ordered,ordered[1:]):
                    comparisons.append(dict(kind=kind,first=[a['mesh'],a['dt'],a['root_tolerance_m_s']],second=[b['mesh'],b['dt'],b['root_tolerance_m_s']],
                                            **compare(a,b,row_fixtures[id(a)],row_fixtures[id(b)])))
    except (KeyError,TypeError,ValueError): provenance=False
    gates=dict(provenance=bool(provenance),same_fixture_and_equations=bool(signatures) and len(set(signatures))==1,
               unique_cases=bool(ids) and len(ids)==len(set(ids)),all_rows_valid=bool(rows) and all(valid(r) for r in rows))
    for kind in ('timestep','spatial','root_tolerance'):
        selected=[c for c in comparisons if c['kind']==kind]; gates[kind+'_one_percent']=bool(selected) and all(c['passed'] for c in selected)
    return dict(passed=all(gates.values()),gates=gates,comparisons=comparisons,scope='Full fixed-carrier numerical pulses only; independent reference and full regression remain separate R13.04 obligations.')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--output',type=Path,required=True); p.add_argument('reports',type=Path,nargs='+'); a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); snapshots={}; reports=[]; fixtures=[]
    for path in a.reports:
        raw=path.read_bytes(); report=json.loads(raw); fp=path.parent/'input-fixture.json'; fr=fp.read_bytes()
        if hashlib.sha256(fr).hexdigest()!=report['fixture_sha256']: p.error('Fixture digest mismatch')
        snapshots[path]=raw; snapshots[fp]=fr; reports.append(report); fixtures.append(json.loads(fr))
    result=audit(reports,fixtures); result['sources_unchanged']=before==manifest(); result['source_manifest']=before
    result['inputs_unchanged']=all(p.read_bytes()==raw for p,raw in snapshots.items()); result['passed'] &= result['sources_unchanged'] and result['inputs_unchanged']
    a.output.mkdir(parents=True)
    for i,(path,raw) in enumerate(snapshots.items()): (a.output/f'input-{i}.json').write_bytes(raw)
    result['inputs']={str(path):hashlib.sha256(raw).hexdigest() for path,raw in snapshots.items()}
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n'); print(json.dumps(result['gates'],indent=2))
    return 0 if result['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
