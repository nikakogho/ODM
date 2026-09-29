"""Fresh same-mass open-frame candidate equilibrium and actual solid screen."""
from pathlib import Path
from dataclasses import asdict
import unittest,hashlib
from scripts import artifact_json,n09_open_frame
from work.n09_route_development import supported_initial as initial,route_clearance as clearance


def main():
    out=Path('work/n09-open-frame-join-v1')
    if out.exists():raise ValueError('Fresh output required')
    out.mkdir();sources={**initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    with (out/'tests.log').open('w',encoding='utf-8') as log:
        tested=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n09_open_frame','scripts.test_n09_spool_route','scripts.test_n09_routed_initial']))
    if not tested.wasSuccessful() or tested.skipped:raise RuntimeError('Regression failed or skipped')
    try:
        c,m,e,s,fixed,report=initial.fixture(16,open_frame=True)
        result=dict(completed=True,input=c,model=asdict(m),environment=asdict(e),state=asdict(s),fixed=fixed,report=report,sources=sources,tests=tested.testsRun)
        result['sources_unchanged']=sources=={**initial.sources(),__file__:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        (out/'state.json').write_text(artifact_json.dumps(result),encoding='utf-8')
        screen=clearance.inspect(out/'state.json')
        # Guide block is handled by its contact surface, not its occupied box.
        # This test is only static outer cable vs equipment bars/proxies.
        result=dict(completed=True,sources_unchanged=result['sources_unchanged'],tests=tested.testsRun,
            report=report,clearance=screen,static_equipment_proxy_intersections=len(screen['intersections']),
            physical_route_complete=False,reason='Internal spooling route, moving clearances and frame load paths remain unqualified')
    except Exception as error:result=dict(completed=False,failure=repr(error),sources=sources)
    (out/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':main()
