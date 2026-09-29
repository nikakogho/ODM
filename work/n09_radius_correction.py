"""Source-frozen radius-map correction, checks and fresh open-frame hold."""
import hashlib,json,time,unittest,warnings
from dataclasses import asdict
from pathlib import Path
from scripts import n04_model as a,artifact_json
from work.n09_route_development import supported_hold as hold,supported_initial as initial,route_clearance


def main():
    out=Path('work/n09-radius-correction-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();began=time.perf_counter();sources=a.source_manifest()
    names=['scripts.test_n04_model','scripts.test_n09_open_frame','scripts.test_n09_route_clearance','scripts.test_n09_routed_initial','scripts.test_n09_initialized_bdf','scripts.test_n09_held_block']
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(names))
    if not tested.wasSuccessful() or tested.skipped:raise RuntimeError('Regression failed or skipped; inspect receipt')
    results=[]
    with warnings.catch_warnings():
        warnings.simplefilter('error',RuntimeWarning)
        for cells,tol in ((16,1e-6),(16,1e-7),(32,1e-6)):
            r=hold.run(.02,tol,cells,.001 if tol==1e-6 else .0005,open_frame=True)
            name=f'hold{cells}-{tol:g}.json';(out/name).write_text(artifact_json.dumps(r),encoding='utf-8')
            row={k:r[k] for k in ('passed','completed','sources_unchanged','failure','peaks','wall_s')};row['file']=name;results.append(row);print(row,flush=True)
    c,m,e,s,fixed,report=initial.fixture(16,open_frame=True)
    state=dict(input=c,model=asdict(m),state=asdict(s));(out/'state.json').write_text(artifact_json.dumps(state),encoding='utf-8')
    clearance=route_clearance.inspect(out/'state.json')
    old=json.loads(Path('work/n09-open-frame-join-v1/state.json').read_text())['model']['mechanical']
    oldradius=(old['core_radius']**2+old['diameter']**2*(old['total_length']-8.)/(4*old['width']*old['packing']))**.5
    nowradius=a.d.ports.radius(m.mechanical,8.);load=report['total_mass_kg']*9.81
    result=dict(tests=tested.testsRun,cases=results,sources=sources,sources_unchanged=sources==a.source_manifest(),
        passed=all(x['passed'] and x['sources_unchanged'] for x in results),clearance=clearance,report=report,
        radius_at_8m_m=dict(historical=float(oldradius),corrected=float(nowradius)),
        static_zero_fleet_torque_at_8m_Nm=dict(historical=float(load*oldradius),corrected=float(load*nowradius)),
        wall_s=time.perf_counter()-began,limits='Local mapping/initialization recheck only; N05-N09 affected mission receipts remain historical until replayed under corrected geometry')
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print({k:v for k,v in result.items() if k not in ('sources','report','clearance','cases')},flush=True)


if __name__=='__main__':main()
