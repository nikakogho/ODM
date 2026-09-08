"""Isolated preflight, NOT a Stage12A-3 integrated-physics seal."""
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import stage12a3_endpoint_ports as m


def main():
    files=[Path(__file__),ROOT/'src/odm_sim/stage12a3_endpoint_ports.py',ROOT/'src/odm_sim/stage12a2_energy_ports.py',ROOT/'src/odm_sim/stage10a_flexible_cable_benchmarks.py',ROOT/'tests/test_stage12a3_endpoint_ports.py',ROOT/'tests/test_stage10a_flexible_cable_benchmarks.py']
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    before={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in ('simulation.tests.test_stage12a3_endpoint_ports','simulation.tests.test_stage10a_flexible_cable_benchmarks'))
    log=io.StringIO(); result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    a=m.Endpoint((0,0,0)); b=m.Endpoint((.9,0,0),(2,0,0))
    mismatch={law:m.distributed_endpoints(a,b,[],[],[1.],100.,10.,force_law=law)['segment_tensions_n'][0] for law in ('legacy','taut_only_candidate')}
    passed=result.wasSuccessful() and not result.skipped and all(sha(ROOT/p)==h for p,h in before.items())
    report={'status':'ENDPOINT_PREFLIGHT_PASSED_NOT_INTEGRATED' if passed else 'ENDPOINT_PREFLIGHT_FAILED','tests_run':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'source_manifest':before,'hardware_predictive':False,'timeline_enabled':False,'stage12a3_complete':False,'random_reduced_endpoint_states':5000,'random_distributed_states':2000,'distributed_force_laws_per_state':2,'slack_example_tension_n':mismatch,'unresolved':['dynamic slack pickup and mesh/timestep convergence','payout and cable mass/strain-energy transport','guide/termination dynamics inside timeline','measured damping and stiffness, including slack behavior']}
    out=ROOT/'results/stage_12a3/endpoint_preflight'; out.mkdir(parents=True,exist_ok=True)
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (out/'tests.log').write_text(log.getvalue(),encoding='utf-8')
    print(json.dumps(report,indent=2)); return 0 if passed else 1


if __name__=='__main__': raise SystemExit(main())
