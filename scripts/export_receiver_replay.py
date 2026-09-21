"""Export a bounded continuous recorded chain for the standalone 3D viewer."""
import argparse,hashlib,json,sys,unittest
from pathlib import Path
from dataclasses import replace,asdict
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import receiver_replay_geometry as geometry,receiver_design_inputs as inputs,artifact_json


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('design','origin','settling','brake','unload','hold','template','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    origin,settling,brake,unload,hold=[json.loads(f.read_text()) for f in (a.origin,a.settling,a.brake,a.unload,a.hold)]
    model,doc=inputs.parse(a.design.read_bytes());model=replace(model,base=replace(model.base,drive=replace(model.base.drive,mechanical=replace(model.base.drive.mechanical,cells=origin['cells']))))
    if json.loads(artifact_json.dumps(asdict(model)))!=origin['model']:raise ValueError('Original physical model required')
    boundaries=((origin['samples'][-1]['physical'],settling['initial']),(settling['samples'][-1]['physical'],brake['initial']),(brake['samples'][-1]['physical'],unload['initial']),(unload['steps'][-1]['physical'],hold['initial']['physical']))
    if any(not np.array_equal(x,y) for x,y in boundaries):raise ValueError('Exact continuous physical boundaries required')
    rows=[dict(time=0.,physical=origin['initial'],phase='Initial supported state')]
    for source,label in ((origin['samples'],'Powered rise / attempted stop'),(settling['samples'],'Powered settling'),(brake['samples'],'Brake applying; motor still powered'),(unload['steps'],'Powered motor unloading')):
        rows += [dict(time=r['time'],physical=r['physical'],phase=geometry.brake_phase(r) if source is brake['samples'] else label) for r in source]
    labels=dict(guard='Disconnect guard; still powered',switch='Ideal isolation command',isolated_hold='Isolated brake-only hold')
    rows += [dict(time=r['time'],physical=r['physical'],phase=labels[r['phase']]) for r in hold['samples']]
    if any(b['time']<a['time']-1e-12 for a,b in zip(rows,rows[1:])):raise ValueError('Monotone original time required')
    frames=[geometry.frame(model,r['physical'],r['time'],r['phase']) for r in rows]
    files=[Path(__file__),Path(geometry.__file__),Path(geometry.carrier.__file__),Path(geometry.carrier.reference.__file__),Path(geometry.body.__file__),Path('scripts/test_receiver_replay_geometry.py'),a.design,a.origin,a.settling,a.brake,a.unload,a.hold,a.template]
    sources={str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in files};a.output.mkdir(parents=True)
    data=dict(schema='receiver-state-replay-v1',frames=frames,person_mass_kg=sum(s.mass for s in model.base.person.segments),equipment_mass_kg=model.base.drive.mechanical.carrier.dry_mass,cells=origin['cells'],disconnected=hold['released'],model=asdict(model),sources=sources,scope='Recorded simulation only. Failed early stopping criterion retained; later ideal isolation is a separate phase. Segment axes are orientation glyphs, not measured anatomy. No capture, pressure, finite actuator or human-safety qualification.')
    encoded=artifact_json.dumps(data);template=a.template.read_text(encoding='utf-8')
    if template.count('__ODM_REPLAY_DATA__')!=1:raise ValueError('Exactly one embedded-data placeholder required')
    (a.output/'replay.json').write_text(encoded)
    (a.output/'replay.html').write_text(template.replace('__ODM_REPLAY_DATA__',encoded.replace('<','\\u003c')),encoding='utf-8')
    with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_receiver_replay_geometry'))
    report=dict(passed=tests.wasSuccessful() and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in sources.items()),tests_run=tests.testsRun,frames=len(frames),start_s=frames[0]['time'],end_s=frames[-1]['time'],sources=sources,scope='Read-only geometry export and exact physical boundary checks. Browser/UI verification is separate; not a new physics calculation.')
    (a.output/'summary.json').write_text(artifact_json.dumps(report));print(dict(passed=report['passed'],frames=len(frames)));raise SystemExit(0 if report['passed'] else 1)
