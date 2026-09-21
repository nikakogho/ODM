"""Three-case saved settling assessment, including all observed load-path bodies."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import settling_trace_audit as audit


def compare(rows):
    if len(rows)!=3 or [(r['cells'],r['tolerance']) for r in rows]!=[(8,1e-7),(16,1e-7),(16,1e-8)]:raise ValueError('Declared mesh and temporal triplet required')
    observations=[audit.inspect(r) for r in rows]
    def observed(row):
        y=np.array([r['physical'] for r in row['samples']]);n=36+6*row['cells'];b=9
        return dict(position=np.c_[y[:,:3],y[:,18:21],y[:,n:n+3]],rotation=np.c_[y[:,3:6],y[:,n+3:n+b]],speed=np.c_[y[:,9:12],y[:,21:24],y[:,n+b:n+b+3],y[:,15]],rotation_rate=np.c_[y[:,12:15],y[:,n+b+3:n+2*b]])
    coarse,fine=map(observed,rows[:2])
    errors={k:float(np.max(abs(coarse[k]-fine[k]))) for k in coarse}
    temporal=float(np.max(abs(np.array([r['physical'] for r in rows[1]['samples']])-np.array([r['physical'] for r in rows[2]['samples']]))))
    checks=dict(probes=all(r['probe_passed'] is True for r in rows),sampled_quiet=all(o['sampled_tail_quiet'] for o in observations),spatial_position=errors['position']<1e-4,spatial_rotation=errors['rotation']<1e-4,spatial_speed=errors['speed']<1e-3,spatial_rotation_rate=errors['rotation_rate']<1e-3,temporal=temporal<1e-4)
    return dict(checks=checks,errors=errors,temporal_full_state=temporal,observations=observations,scope='Same centered assumed receiver fixture; whole saved settling interval mesh/time comparison, sampled final 100ms quietness only. No continuous dwell, brakes, launch, failure or physical validation.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--inputs',type=Path,nargs=3,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    files=[d/'summary.json' for d in a.inputs]+[d/'manifest.json' for d in a.inputs]
    cases=[json.loads(f.read_text()) for f in files[:3]];manifests=[json.loads(f.read_text()) for f in files[3:]]
    parents=[Path(m['parent']) for m in manifests];data=[json.loads(f.read_text()) for f in parents]
    for parent,case in zip(data,cases):
        if parent['cells']!=case['cells'] or parent['tolerance']!=case['tolerance'] or not np.array_equal(parent['samples'][-1]['physical'],case['initial']) or parent['numerical_defect']!=case['initial_defect']:raise ValueError('Exact parent boundary and numerical ledger required')
    normalized=[]
    for r in data:
        model=json.loads(json.dumps(r['model']));model['base']['drive']['mechanical']['cells']=0;normalized.append(model)
    if normalized[0]!=normalized[1] or normalized[1]!=normalized[2]:raise ValueError('Same physical design across meshes')
    a.output.mkdir(parents=True);files+=[Path(__file__),Path(audit.__file__),Path('scripts/test_settling_trace_audit.py'),Path('scripts/test_compare_receiver_settling.py'),*parents]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromNames(['scripts.test_settling_trace_audit','scripts.test_compare_receiver_settling']))
    result=compare(cases);result['checks'].update(tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()))
    result.update(passed=all(result['checks'].values()),tests_run=tests.testsRun,sources=sources)
    (a.output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(result)
