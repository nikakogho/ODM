"""Decision-output refinement/restart seal; does not close historical R gates."""
import argparse,hashlib,json,unittest
from pathlib import Path
import numpy as np
from scripts import artifact_json


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def compare(coarse,fine):
    left=read(coarse/'frames.json');right=read(fine/'frames.json');t=np.array([r['time'] for r in left]);tr=np.array([r['time'] for r in right])
    if abs(t[0]-tr[0])>1e-9 or abs(t[-1]-tr[-1])>1e-9:raise ValueError('Identical trajectory time domain required')
    errors={}
    for name,extract,absolute,relative in (
        ('person_position',lambda r:r['person_y_m'],.002,0.),('person_velocity',lambda r:r['person_speed_m_s'],.005,0.),
        ('carrier_position',lambda r:r['q'][1],.002,0.),('carrier_velocity',lambda r:r['v'][1],.005,0.),
        ('material_length',lambda r:r['q'][6],.002,0.),('material_velocity',lambda r:r['v'][6],.005,0.),
        ('current',lambda r:r['circuit'][0],.2,0.),('endpoint_tension',lambda r:r['line_tensions_N'][-1],2.,.005)):
        a=np.array([extract(r) for r in left]);b=np.interp(t,tr,[extract(r) for r in right]);delta=abs(a-b);limit=absolute+relative*np.maximum(abs(a),abs(b))
        errors[name]=dict(maximum_difference=float(max(delta)),maximum_normalized_error=float(max(delta/limit)),passed=bool(np.all(delta<=limit)))
    A=read(coarse/'summary.json');B=read(fine/'summary.json')
    eventsA=A['controller']['events'];eventsB=B['controller']['events']
    if [r['kind'] for r in eventsA]!=[r['kind'] for r in eventsB]:errors['events']=dict(passed=False,reason='Different event histories')
    else:
        error=max((abs(x['time']-y['time']) for x,y in zip(eventsA,eventsB)),default=0.)
        errors['events']=dict(passed=error<=1e-4,maximum_difference_s=error)
    return dict(passed=all(r['passed'] for r in errors.values()),outputs=errors,
        scope='N-output-v1 decision outputs using common-time saved-state interpolation plus event times; not cable-node spatial qualification')


def continuation(reference,resumed):
    a=read(reference/'final-restart.json')['payload'];b=read(resumed/'final-restart.json')['payload']
    if a['config']!=b['config'] or a['sources']!=b['sources']:raise ValueError('Identical config/source required for continuation')
    aa=a['runtime']['payload']['state'];bb=b['runtime']['payload']['state'];errors={}
    for key in ('q','v','circuit'):
        errors[key]=float(np.max(abs(np.array(aa['drive'][key])-bb['drive'][key])))
    topology=all(aa['drive'][k]==bb['drive'][k] for k in ('bms_open','isolated','mode')) and aa['modes']==bb['modes']
    return dict(passed=max(errors.values())<=1e-8 and topology and abs(aa['drive']['time']-bb['drive']['time'])<=1e-9,
        differences=errors,same_topology=topology,scope='Separate-process continuation through source-bound controller/mechanical/electrical state')


def run(root,output):
    if output.exists():raise ValueError('Fresh output required')
    names=['n05-nominal-v3','n05-nominal-refined-v1','n05-failed-preload-v2','n05-weak-brake-v2','n05-resume-preload-v1','n05-resume-isolation-v1']
    reports={n:read(root/n/'summary.json') for n in names}
    manifests=[r['source_manifest'] for r in reports.values()]
    same_sources=all(m==manifests[0] for m in manifests)
    refinement=compare(root/names[0],root/names[1]);resumes={n:continuation(root/names[0],root/n) for n in names[-2:]}
    output.mkdir(parents=True)
    with (output/'tests.log').open('w',encoding='utf-8') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_n05_replay','scripts.test_n05_mission']))
    qualification=read(root/'n05-interval-qualification-v2/summary.json')
    checks=dict(case_outcomes=all(r['passed'] for r in reports.values()),same_physics_sources=same_sources,
        refinement=refinement['passed'],continuations=all(r['passed'] for r in resumes.values()),
        interval_tests=qualification['passed'] and qualification['sources_unchanged'],export_tests=tests.wasSuccessful())
    result=dict(passed=all(checks.values()),checks=checks,refinement=refinement,continuations=resumes,
        interval_tests=qualification['tests'],additional_tests=tests.testsRun,cases=names,
        scope='N05 guided reduced vertical slice numerical/outcome seal. Browser QA recorded separately; no launch, free suspension, 3D cable qualification or hardware approval.')
    (output/'summary.json').write_text(artifact_json.dumps(result),encoding='utf-8');print(result,flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=Path('work'));p.add_argument('--output',type=Path,required=True);args=p.parse_args();raise SystemExit(0 if run(args.root,args.output)['passed'] else 1)
