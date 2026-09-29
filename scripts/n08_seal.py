"""Seal completion of the fidelity assessment, not qualification of every model."""
import argparse,hashlib,json
from pathlib import Path
from scripts import n08_decision as decision,artifact_json
from scripts.n08_cable_outputs import KINDS


def audit_campaign(root):
    summary=decision.read(root/'summary.json');expected={f'{kind}-{n}' for kind in KINDS for n in (1,8,16,32)}
    names=[r['name'] for r in summary['cases']]
    if len(names)!=len(expected) or set(names)!=expected:raise ValueError('Complete unique N08 scenario/mesh manifest required')
    if not summary['sources_unchanged'] or not all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in summary['sources'].items()):raise ValueError('Source-frozen physics required')
    rows=[decision.read(root/(name+'.json')) for name in names]
    if not all(r['completed'] and r['passed'] and r['extrema']['energy_error_J']<=r['energy_gate_J'] for r in rows):raise ValueError('An unqualified numerical case cannot be used as a fidelity reference')
    parameters={(r['config']['ea_N'],r['config']['density_kg_m'],r['config']['viscosity_N_s']) for r in rows}
    if len(parameters)!=1:raise ValueError('One material setting per campaign')
    return dict(cases=len(rows),material=list(next(iter(parameters))),wall_s=sum(r['wall_s'] for r in rows),source_current=True)


def run(roots,nominal,refined,stiff_refined,regression,output):
    if output.exists():raise ValueError('Fresh output required')
    audits={str(root):audit_campaign(root) for root in roots}
    expected={(ea,rho,0.) for ea in (10000.,250000.,2500000.) for rho in (.015,.03)}|{(250000.,.015,eta) for eta in (2.,20.)}
    actual={tuple(r['material']) for r in audits.values()}
    if len(roots)!=8 or actual!=expected:raise ValueError('Full stated material sensitivity manifest required')
    tests=decision.read(regression/'summary.json')
    if not tests['passed'] or not tests['sources_unchanged']:raise ValueError('Successful source-frozen focused tests required')
    for path,digest in tests['source_manifest'].items():
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:raise ValueError('Regression source changed: '+path)
    results=[decision.campaign(root,refined if root.resolve()==nominal.resolve() else None) for root in roots]
    stiff_root=next(root for root in roots if audits[str(root)]['material']==[2500000.,.015,0.])
    supplemental=decision.compare(decision.read(stiff_root/'abrupt_stop-16.json'),decision.read(stiff_refined/'abrupt_stop-16.json'))
    for result in results:
        if Path(result['campaign']).resolve()==stiff_root.resolve():
            row=next(r for r in result['decisions'] if r['kind']=='abrupt_stop');row['temporal']['16_supplement']=supplemental
            if not supplemental['passed']:row['decision']='inconclusive: stiff-stop force also fails temporal refinement'
    paths=[p for root in (*roots,refined,stiff_refined) for p in root.glob('*.json')]+[regression/'summary.json',Path(__file__),Path(decision.__file__)]
    hashes={str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    report=dict(assessment_complete=True,all_physics_regimes_qualified=False,full_system_qualified=False,campaigns=audits,
        cases=sum(r['cases'] for r in audits.values()),temporal_cases=13,tests=tests['tests_run'],decisions=results,
        retained_stiff_stop_temporal_failure=supplemental,historical_nodal_velocity_gate='still failed',sources=hashes,
        scope='N08 engineering-output fidelity decision checkpoint. Missing outputs and inconclusive regimes explicitly remain N09-N14 obligations.')
    output.mkdir(parents=True);(output/'summary.json').write_text(artifact_json.dumps(report),encoding='utf-8')
    print({k:v for k,v in report.items() if k not in ('decisions','sources','retained_stiff_stop_temporal_failure','campaigns')});return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,action='append',required=True)
    for key in ('nominal','refined','stiff-refined','regression','output'):p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args();run(args.campaign,args.nominal,args.refined,args.stiff_refined,args.regression,args.output)
