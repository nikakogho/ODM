"""Actual-current direct-exit route using the existing lifecycle and Radau RHS.

Supported axial retrieval only. Not free suspension, launch, route clearance,
complete numerical qualification, parts rating or a 40 kg equipment pass.
"""
from pathlib import Path
import argparse,hashlib
from scripts import n09_direct_initial as initial,n05_stiff_interval as stiff,artifact_json
from work.n09_route_development import retrieve_probe as probe
from work import n09_routed_retrieval_campaign as observe


def sources():
    paths=[Path(__file__).resolve(),Path(probe.__file__).resolve(),Path(observe.__file__).resolve(),Path(stiff.__file__).resolve(),Path(probe.lifecycle.__file__).resolve(),
        *[initial.a.restart.ROOT/'scripts'/name for name in ('n09_free_error_scales.py','n09_free_pose_cable_tangent.py','n09_free_pose_structured.py','n09_brake_only_tangent.py','n09_brake_error_scales.py','n09_brake_branch_tangent.py','n09_branch_guide_tangent.py')]]
    return {**initial.sources(),**{p.relative_to(initial.a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def run(cells=16,duration=6.2,tolerance=1e-6,*,resume_context=None,on_boundary=None):
    samples=[];hold={'speed':0.};original_advance=stiff.advance;original_solve=stiff.solve_ivp
    def solve(fun,span,state,**kwargs):return original_solve(fun,span,state,**{**kwargs,'method':'Radau'})
    try:
        stiff.advance=observe.observer(original_advance,samples,hold);stiff.solve_ivp=solve
        result=probe.run(duration,cells,tolerance,budget=1500.,fixture_factory=initial.fixture,source_factory=sources,
            resume_context=resume_context,on_boundary=on_boundary)
    finally:stiff.advance=original_advance;stiff.solve_ivp=original_solve
    result.update(scope=__doc__,uniform_samples=samples,actual_solver='Radau',peak_isolated_person_speed_m_s=hold['speed'])
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cells',type=int,default=16);p.add_argument('--duration',type=float,default=6.2)
    p.add_argument('--tolerance',type=float,default=1e-6);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh output required')
    try:result=run(args.cells,args.duration,args.tolerance)
    except Exception as error:result=dict(completed=False,failure=repr(error))
    args.output.mkdir(parents=True);(args.output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result.get(k) for k in ('completed','failure','accepted_end_s','energy_passed','sources_unchanged','wall_s')},flush=True)
    raise SystemExit(0 if result['completed'] and result.get('sources_unchanged') and result.get('energy_passed') else 1)
