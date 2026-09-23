"""Source-frozen reconstruction stress campaign; no time integration."""
import argparse,json,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.curved_cell_reconstruction import reconstruct
from scripts.curved_cable_equilibrium_oracle import sample
from scripts.run_selected_regression import sources


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Fresh output required')
    before=sources();start=time.perf_counter();cases=[]
    fixtures=[]
    for ea,rho,length,p in ((2.5e6,.015,1.,[600,800,0]),(10000.,.2,3.,[1,-2,1])):
        for n in (8,16,32,64):fixtures.append((ea,rho,length,n,p,[0.,-9.81,0.]))
    rng=np.random.default_rng(3004)
    for _ in range(100):
        ea=float(10**rng.uniform(4,7));rho=float(10**rng.uniform(-2,0));length=float(10**rng.uniform(-1,1))
        direction=rng.normal(size=3);direction/=np.linalg.norm(direction)
        gravity=rng.normal(size=3);gravity*=9.81/np.linalg.norm(gravity)
        # Avoid tension zero crossings without restricting world orientation.
        p=direction*max(float(10**rng.uniform(0,3)),2*rho*9.81*length)
        fixtures.append((ea,rho,length,2,p.tolist(),gravity.tolist()))
    for index,(ea,rho,length,n,p,gravity) in enumerate(fixtures):
        data=sample(ea,rho,length,n,p,gravity,32)
        for i,g in enumerate(data['gradients']):
            expected=data['face_tractions'][i:i+2]
            row=dict(fixture=index,cell=i,ea_N=ea,density_kg_m=rho,length_m=length,cells=n,traction_N=p,gravity_m_s2=gravity)
            try:
                out=reconstruct(g,ea,rho,length/n,gravity)
                error=float(np.max(np.linalg.norm(out['face_tractions']-expected,axis=1)))
                target=max(2e-6,1e-7*float(np.max(np.linalg.norm(expected,axis=1))))
                row.update(accepted=True,passed=error<=target,traction_error_N=error,traction_target_N=target,
                    average_error=out['average_error'],quadrature_error=out['quadrature_error'],evaluations=out['evaluations'])
            except ValueError as exc:row.update(accepted=False,passed=False,refusal=str(exc))
            cases.append(row)
    report=dict(passed=all(row['passed'] for row in cases) and before==sources(),
        sources_unchanged=before==sources(),source_manifest=before,seed=3004,cases=cases,
        elapsed_s=time.perf_counter()-start,scope='Local static taut reconstruction only. Seeded sample campaign, not exhaustive parameter coverage, live dynamics, true slack or hardware validation.')
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(dict(passed=report['passed'],cases=len(cases),refusals=sum(not c['accepted'] for c in cases),failures=sum(not c['passed'] for c in cases),elapsed_s=report['elapsed_s']))
    raise SystemExit(0 if report['passed'] else 1)
