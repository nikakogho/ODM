"""Joint harness and gear overlaps on paired dimensions, retaining only totals."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess

from scripts import rig_profiles as rig

ROOT = rig.PROJECT.parent


def batch(rows):
    values = [{k:r[k] for k in rig.MM} for r in rows]
    proc = subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                          input=json.dumps(values, allow_nan=False), text=True,
                          check=True, capture_output=True, timeout=360)
    return json.loads(proc.stdout)


def merge(groups, n):
    out = {}
    for pose in ('standing', 'step', 'quarterPelvis', 'quarterTorso', 'pelvis', 'torso'):
        out[pose] = {}
        for layout in ('pivot', 'trunk'):
            counts = {k:sum(g[pose][layout][k] for g in groups)
                      for k in ('both', 'gearOnly', 'harnessOnly', 'neither')}
            if sum(counts.values()) != n:
                raise ValueError('Wrong total')
            for name in ('waistBody', 'gearWaist', 'gearBody'):
                counts[name] = sum(g[pose][layout][name] for g in groups)
            out[pose][layout] = dict(**counts, harness=counts['both']+counts['harnessOnly'],
                                     gear=counts['both']+counts['gearOnly'], any=n-counts['neither'])
        if out[pose]['pivot']['harness'] != out[pose]['trunk']['harness']:
            raise ValueError('Harness must be identical')
    return out


if __name__ == '__main__':
    records = rig.survey()
    if len(records) != 5428 or rig.report(records) != json.loads((rig.PROJECT/'rig-profiles.json').read_bytes()):
        raise ValueError('Changed dimensions')
    with ThreadPoolExecutor(max_workers=4) as pool:
        groups = list(pool.map(batch, [records[i::4] for i in range(4)]))
    result = merge(groups, len(records))
    old = json.loads((rig.PROJECT/'rig-coverage.json').read_bytes())['overall']
    for pose, reference in [('standing','standing'),('step','rightStep')]:
        if result[pose]['trunk']['gear'] or result[pose]['trunk']['harness'] != old[reference]['counts']['any']:
            raise ValueError('Original controls changed')
    (rig.PROJECT/'fixed-joint.json').write_text(json.dumps(dict(n=len(records), cases=result,
        survey_revision=rig.fit_study.REVISION), indent=2)+'\n', encoding='utf-8', newline='\n')
