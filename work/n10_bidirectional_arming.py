"""Alternative inlet topology on the existing supported arming benchmark."""
import argparse,hashlib,json,time
from pathlib import Path
from unittest.mock import patch
from scripts import artifact_json
from work import n10_arming_screen as arm,n10_bidirectional_inlet as inlet


def run(output):
    if output.exists():raise ValueError('Fresh topology experiment required')
    output.mkdir(parents=True);began=time.perf_counter()
    files=(Path(__file__),Path(inlet.__file__),Path(arm.__file__))
    sources=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    before=sources();contract=dict(scope=__doc__,wrapper_sources=before,
        changed_physics='Caliper supply passage permits reverse flow with actual upstream gas enthalpy. Regulator remains its original one-way model.',
        unchanged='Finite valves, effective area, walls, pressure limits, initial states and original arming comparison gates.',
        limits='External 50 V fixed-housing reference only. Not a finite-battery mission, selected valve, measured flow curve or complete supply topology.')
    (output/'contract.json').write_text(artifact_json.dumps(contract),encoding='utf-8')
    gas=arm.base.bank.supply.gas;original=gas.evaluate;failure=None
    def evaluate(p,state,control,**kw):return inlet.evaluate(original,p,state,control,**kw)
    try:
        with patch.object(gas,'evaluate',evaluate):
            arm.run(output/'arming',3.,10.,1e-7,180.,True)
        result=json.loads((output/'arming'/'summary.json').read_bytes())
    except Exception as error:
        result={};failure=repr(error)
    result.update(wrapper_sources_unchanged=before==sources(),wrapper_restored=gas.evaluate is original,
        wrapper_failure=failure,wrapper_elapsed_s=time.perf_counter()-began,scope=__doc__)
    result['candidate_passed']=failure is None and result.get('numerically_valid',False) and result.get('sources_unchanged',False) and result['wrapper_sources_unchanged'] and result.get('release_ready',False) and result.get('sampled_all_gas_screen_pass',False)
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
