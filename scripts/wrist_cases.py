"""Check the adverse wrist cases at three circumferential mesh resolutions."""
from pathlib import Path
import json
import subprocess

from scripts import wrist_between as study


def report():
    source = json.loads((study.ROOT/'project/wrist-between.json').read_bytes())
    if source['source'] != study.rig.source.PLAN['files']:
        raise ValueError('Wrong recordings')
    samples = {(r['clip'],r['frame']):r for r in study.inputs()}
    cases = []
    for clip, section in source['byClip'].items():
        rows = section['all']['newCases']
        if len(rows)!=section['all']['wholeChanges']['added']:
            raise ValueError('Incomplete adverse set')
        for case in rows:
            sample = samples[clip,case['frame']]
            if sample['flagged']!=case['flagged']:
                raise ValueError('Unexpected span flag')
            cases.append(dict(clip=clip,**case))
    request = [{**samples[c['clip'],c['frame']], **c} for c in cases]
    process = subprocess.run(['node',str(Path(__file__).with_suffix('.js'))],
                             text=True, input=json.dumps(request,allow_nan=False),
                             capture_output=True,check=True,timeout=120)
    for case,detail in zip(cases,json.loads(process.stdout),strict=True):
        if detail['28']['original']['any'] or not detail['28']['midpoint']['any']:
            raise ValueError('Adverse case did not reproduce')
        case['detail'] = detail
    return dict(cases=cases, persistent=sum(all(not pair['original']['any'] and pair['midpoint']['any']
                for pair in c['detail'].values()) for c in cases))


if __name__=='__main__':
    (study.ROOT/'project/wrist-cases.json').write_text(json.dumps(report(),indent=2)+'\n',
                                                       encoding='utf-8',newline='\n')
