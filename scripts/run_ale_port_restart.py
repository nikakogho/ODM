"""Fresh before/after-event held-command restart, including fresh interpreters."""
import argparse,hashlib,json,subprocess,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts import ale_port_checkpoint as c,artifact_json
from scripts.test_carrier_current_join import fixture


def canonical_digest(value):return hashlib.sha256(c.contract.canonical(value).encode()).hexdigest()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output required')
    a.output.mkdir(parents=True);sources={**c.sources(),**{str(f.resolve()):hashlib.sha256(f.read_bytes()).hexdigest() for f in (Path(__file__),Path('scripts/test_ale_port_checkpoint.py'),Path('scripts/test_carrier_current_join.py'))}}
    (a.output/'manifest.json').write_text(artifact_json.dumps(dict(sources=sources,runtime=c.runtime(),scope='Exact same-partition held-command restart before and after brake arrest; no legacy backend upgrade')))
    try:
        m=fixture();initial=c.h.initial(m,speed=.01,gradient=(1.,0.,0.));settings=dict(duty=0.,caps=[0.,1.],connected=True,isolated=False,dump=False,maximum_step=2e-5,tolerance=1e-9,method='DOP853');energy=c.h.accounted(m,initial);rows=[]
        for cut,next_duration in ((.001,.0015),(.0025,.0002)):
            state,_=c.h.advance(m,initial,cut,**settings);doc=c.pack(m,state,settings=settings,energy_reference=energy);serialized=c.contract.canonical(doc)
            direct,_=c.h.advance(m,state,next_duration,**settings);expected=c.pack(m,direct,settings=settings,energy_reference=energy)
            restored,report=c.advance(serialized,next_duration)
            code=f'import sys; from scripts import ale_port_checkpoint as c; print(c.contract.canonical(c.advance(sys.stdin.read(),{next_duration!r})[0]))'
            child=subprocess.run([sys.executable,'-c',code],input=serialized,text=True,capture_output=True,check=True)
            fresh=json.loads(child.stdout);expected_digest=canonical_digest(expected);fresh_digest=canonical_digest(fresh)
            rows.append(dict(cut=cut,duration=next_duration,local_exact=canonical_digest(restored)==expected_digest,fresh_exact=fresh_digest==expected_digest,expected_digest=expected_digest,fresh_digest=fresh_digest,energy_error=report['total_energy_error'],events=len(direct.events),modes=direct.modes))
            (a.output/f'next-{cut}.json').write_text(c.contract.canonical(fresh))
            (a.output/f'cut-{cut}.json').write_text(artifact_json.dumps(doc));print(rows[-1],flush=True)
        with (a.output/'tests.log').open('w') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_ale_port_checkpoint'))
        checks=dict(local_exact=all(r['local_exact'] for r in rows),fresh_exact=all(r['fresh_exact'] for r in rows),energy=max(abs(r['energy_error']) for r in rows)<2e-7,one_event=all(r['events']==1 and r['modes']==(2,0) for r in rows),tests=tests.wasSuccessful(),sources_unchanged=all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==v for f,v in sources.items()))
        report=dict(passed=all(checks.values()),checks=checks,rows=rows,tests_run=tests.testsRun);(a.output/'summary.json').write_text(artifact_json.dumps(report));print(artifact_json.dumps(report));raise SystemExit(0 if report['passed'] else 1)
    except Exception as exc:
        (a.output/'failure.json').write_text(artifact_json.dumps(dict(error=repr(exc))));raise
