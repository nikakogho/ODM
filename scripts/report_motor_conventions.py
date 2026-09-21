"""Record current branch versus prior published-curve assumptions without changing either."""
import argparse, hashlib, json, sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'simulation/src'))
from odm_sim import r08_circuit
from scripts import motor_convention_audit as audit


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    scenario=Path('simulation/scenarios/stage_03_electrical_1d.json'); m=json.loads(scenario.read_text())['motor'];c=r08_circuit.Circuit()
    files=[Path(__file__),Path(audit.__file__),Path(r08_circuit.__file__),scenario,Path('scripts/test_motor_convention_audit.py')]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    args=dict(voltage=48.,resistance=c.motor_resistance,kt=c.kt,viscous=c.viscous)
    comparisons=[]
    for name,ref in m['curve_validation_points'].items():
        predicted=audit.point(**args,rpm=ref['speed_rpm'],resistance_convention='equivalent_terminal')
        comparisons.append(dict(name=name,published=ref,proxy=predicted,differences=dict(current_A=predicted['current_A']-ref['current_A'],shaft_torque_Nm=predicted['shaft_torque_Nm']-ref['torque_N_m']),allowed_for_design=False))
    a.output.mkdir(parents=True)
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_motor_convention_audit'))
    report=dict(analysis_passed=tests.wasSuccessful(),hardware_validated=False,source_manifest=sources,tests_run=tests.testsRun,proxy_parameters=args,proxy_no_load=audit.no_load(**args),published_no_load=dict(rpm=m['no_load_speed']['value'],current_A=m['no_load_current']['value']),prior_stage3_parameters={k:m[k] for k in ('published_phase_resistance','equivalent_resistance','equivalent_back_emf_constant','published_torque_constant','inductance')},comparisons=comparisons,scope='Motor-only constant-48V steady scalar reciprocal model. Excludes ESC, battery, gearbox and controller. Does not establish current convention equivalence, continuous ratings, measured thermal loss or a refitted motor. No existing physics changed.')
    report['sources_unchanged']=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items())
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(report)
    raise SystemExit(0 if report['analysis_passed'] and report['sources_unchanged'] else 1)
