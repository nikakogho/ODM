"""Replay a single virtual preparation using public inputs, without prior climb traces."""
import argparse
from contextlib import contextmanager
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts import fixed_entry as fixed

entry = fixed.entry
STUDIES = dict(original=entry,distance=fixed.reference,frame=fixed,both=fixed)
INPUTS = 'project/entry-inputs.json'


@contextmanager
def inputs():
    """Expose just the four hash-checked configs using the earlier input reader."""
    d = entry.READ(INPUTS)
    with TemporaryDirectory() as folder:
        roots = {}
        for mode in entry.PLAN['modes']:
            root = Path(folder)/mode
            roots[mode] = root
            (root/'shared').mkdir(parents=True)
            for kg in (60,120):
                cfg = d['endpoints'][str(kg)]
                if mode=='allocated':
                    cfg = dict(cfg,equipment=d['allocated'])
                filename = root/'shared'/f'{kg}-0-250.json'
                filename.write_text(json.dumps(dict(raw=dict(inputs=cfg)),allow_nan=False),encoding='utf8')
                entry.setup(root,mode,kg)  # verifies against the archived input hash
        yield roots


def replay(variant,mode,kg,dt):
    study = STUDIES[variant]
    saved = entry.READ(study.OUTPUT)
    entry.require(saved['sources']==study.sources(),'Changed solver or study')
    expected, = [r for r in saved['rows'] if (r['mode'],r['kg'],r['dt'])==(mode,kg,dt)
                 and r.get('variant',variant)==variant]
    with inputs() as folders:
        job = (folders[mode],mode,kg,dt)
        if study is fixed:
            job += (variant,)
        result = study.batch(job)
    expected.pop('reused',None)
    entry.require(result==expected,'Replay differed from the archived record')
    return result


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--variant',choices=list(STUDIES),default='both')
    parser.add_argument('--mode',choices=entry.PLAN['modes'],default='allocated')
    parser.add_argument('--kg',type=int,choices=entry.PLAN['kg'],default=60)
    parser.add_argument('--dt',type=float,choices=entry.PLAN['dt'],default=.001)
    args = parser.parse_args()
    record = replay(**vars(args))
    print('Matched the archived virtual run',record['endHash'])
