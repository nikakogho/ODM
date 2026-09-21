"""Compare continuous brake/unload/guard/hold traces across two cable meshes."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import finite_transfer_metrics as metrics,receiver_design_inputs as inputs,artifact_json


def collect(brake,unload,hold):
    if brake['samples'][-1]['physical']!=unload['initial'] or unload['steps'][-1]['physical']!=hold['initial']['physical']:raise ValueError('Exact joined physical boundaries required')
    if abs(unload['steps'][0]['time']-brake['samples'][-1]['time']-.005)>1e-12 or unload['steps'][-1]['time']!=hold['initial']['time']:raise ValueError('Continuous original physical clock required')
    if unload['projection_work']!=brake['projection_work']:raise ValueError('Unload command cannot create projection work')
    if unload['numerical_defect']!=hold['initial']['numerical_defect'] or unload['projection_work']!=hold['initial']['projection_work']:raise ValueError('Exact handover numerical ledgers required')
    if unload['events'][:-1]!=brake['events'] or hold['initial']['events']!=unload['events']:raise ValueError('Joined command/event history required')
    if unload['events'][-1]['kind']!='command' or unload['events'][-1]['time']!=brake['samples'][-1]['time']:raise ValueError('Explicit unload command boundary required')
    return brake['samples']+unload['steps']+hold['samples']


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('coarse','fine'):p.add_argument('--'+name,type=Path,nargs=3,required=True,metavar=('BRAKE','UNLOAD','HOLD'))
    p.add_argument('--origins',type=Path,nargs=2,required=True);p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    origins=[json.loads(f.read_text()) for f in a.origins];normal=[]
    for o in origins:
        m=json.loads(json.dumps(o['model']));m['base']['drive']['mechanical']['cells']=0;normal.append(m)
    if normal[0]!=normal[1] or origins[0]['cells']>=origins[1]['cells']:raise ValueError('Same physical model and increasing mesh count required')
    design,_=inputs.parse(a.design.read_bytes());models=[];traces=[];files=[Path(__file__),Path(metrics.__file__),Path(metrics.carrier.__file__),Path(metrics.carrier.reference.__file__),Path(inputs.__file__),Path(inputs.person_inputs.__file__),Path('scripts/test_finite_transfer_metrics.py'),a.design,*a.origins]
    for dirs,origin in zip((a.coarse,a.fine),origins):
        cases=[]
        for d in dirs:
            if json.loads((d/'summary.json').read_text()).get('probe_passed') is not True:raise ValueError('Passing component probes required')
            cases.append(json.loads((d/'1e-08.json').read_text()));files+=list(d.glob('*.json'))
        m=replace(design,base=replace(design.base,drive=replace(design.base.drive,mechanical=replace(design.base.drive.mechanical,cells=origin['cells']))))
        if json.loads(artifact_json.dumps(asdict(m)))!=origin['model']:raise ValueError('Exact origin design required')
        models.append(m.base.drive.mechanical);traces.append(collect(*cases))
    if len(traces[0])!=len(traces[1]):raise ValueError('Same phases and observation counts required')
    maximum={k:0. for k in metrics.LIMITS};rows=[]
    for arow,brow in zip(*traces):
        if abs(arow['time']-brow['time'])>1e-12 or arow['modes']!=brow['modes']:raise ValueError('Aligned physical time and modes required')
        errors=metrics.compare_states(models[0],arow['physical'],models[1],brow['physical']);maximum={k:max(maximum[k],errors[k]) for k in maximum};rows.append(dict(time=arow['time'],errors=errors))
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};a.output.mkdir(parents=True)
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_finite_transfer_metrics'))
    checks={k:maximum[k]<limit for k,limit in metrics.LIMITS.items()};checks.update(tests=tests.wasSuccessful() and not tests.skipped,sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result=dict(passed=all(checks.values()),checks=checks,maximum_errors=maximum,limits=metrics.LIMITS,samples=len(rows),traces=rows,tests_run=tests.testsRun,sources=sources,scope='Two-mesh dimensional saved-state comparison for this centered assumed design. Common material-label cable positions and cell-average velocity/tension samples; not asymptotic convergence, all wave modes, real hardware or human qualification.')
    (a.output/'summary.json').write_text(artifact_json.dumps(result));print(dict(passed=result['passed'],checks=checks,maximum_errors=maximum));raise SystemExit(0 if result['passed'] else 1)
