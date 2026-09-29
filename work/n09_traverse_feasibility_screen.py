from pathlib import Path
from dataclasses import asdict
import hashlib,itertools,time,unittest
from scripts import n09_traverse_feasibility as f,artifact_json

def main():
    out=Path('work/n09-traverse-feasibility-v1')
    if out.exists():raise ValueError('Fresh screen required')
    out.mkdir(parents=True);paths=[Path(__file__),Path(f.__file__),Path('scripts/test_n09_traverse_feasibility.py')]
    hashes=lambda:{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths};before=hashes();start=time.perf_counter()
    with (out/'tests.log').open('w',encoding='utf-8') as log:tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('scripts.test_n09_traverse_feasibility'))
    if not tests.wasSuccessful() or tests.skipped:raise RuntimeError('Screw screen checks failed')
    rows=[]
    for root,span,fixity,speed,load in itertools.product((.0125,.01288,.013),(.50,.52,.55),f.FIXITY,(.5,13.,17.,20.),(1700.,4000.,5000.)):
        screw=f.Screw(root_diameter_m=root,support_span_m=span,fixity=fixity);rows.append(dict(input=asdict(screw),speed_m_s=speed,load_N=load,result=f.assess(screw,speed,load)))
    summary=dict(cases=len(rows),tests=tests.testsRun,rows=rows,sources=before,sources_unchanged=before==hashes(),wall_s=time.perf_counter()-start,
        reference={name:f.assess(f.Screw(fixity=name),17.,1700.) for name in f.FIXITY},
        evidence_status='Root 12.88 mm is a documented superseded 16x5 class, not a confirmed purchased part. The 12.5-13 mm range is a sensitivity bracket, not measured tolerance.',hardware_qualified=False)
    (out/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8');print(summary['reference'])

if __name__=='__main__':main()
