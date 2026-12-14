"""Compare scaled and constant visual envelopes, with held-out panel motion."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median
import math
import json
import subprocess
from scripts import rig_replay as replay

ROOT = replay.ROOT
LAYOUTS = ('pelvis','trunk','fit','pivot','sides')
FIELDS = ('rms','peak','waist','chest')


def evaluate(request):
    result = subprocess.run(['node',str(Path(__file__).with_suffix('.js'))],
                            text=True,input=json.dumps(request,allow_nan=False),
                            capture_output=True,check=True,timeout=480)
    return json.loads(result.stdout)


def stats(values):
    ordered = sorted(values)
    return dict(median=round(median(ordered),4),p95=round(ordered[math.ceil(.95*len(ordered))-1],4),
                maximum=round(ordered[-1],4))


def summary(cases):
    out = dict(n=len(cases))
    for mode in ('scaled','fixed'):
        runs = out[mode] = {}
        for layout in LAYOUTS:
            series = [c[mode][layout] for c in cases]
            result = runs[layout] = {flag:sum(row[flag] for row in series)
                                     for flag in ('body','harness','any')}
            if layout!='sides':
                result.update({key:stats([row[key] for row in series]) for key in FIELDS})
            result['addedVsTorso'] = sum(r['any'] and not case[mode]['trunk']['any']
                                         for r,case in zip(series,cases,strict=True))
    out['changes'] = {}
    for layout in LAYOUTS:
        pairs = [(c['scaled'][layout]['any'],c['fixed'][layout]['any']) for c in cases]
        out['changes'][layout] = dict(added=pairs.count((False,True)),removed=pairs.count((True,False)))
    return out


def verify(run,prior):
    if run['n']!=prior['n']:
        raise ValueError('Mismatched case count')
    for layout in ('pelvis','trunk','sides'):
        for key in ('body','harness','any'):
            if run['scaled'][layout][key]!=prior[layout][key]:
                raise ValueError('Original clearance counts changed')


def report():
    counts,samples=replay.sample()
    frames=[r[2] for r in samples]
    prior=json.loads((ROOT/'project/carried-space.json').read_bytes())
    if counts!=prior['counts'] or len(frames)!=662:
        raise ValueError('Changed schedule')
    ids=list(prior['byProfile'])
    inputs=[dict(frames=frames[i:i+221]) for i in range(0,len(frames),221)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        parts=list(pool.map(evaluate,inputs+[dict(controls=True)]))
    controls=parts.pop()
    if any(list(p)!=ids for p in [*parts,controls]):
        raise ValueError('Unexpected order or missing profile')
    series={k:[v for part in parts for v in part[k]] for k in ids}
    if any(len(s)!=len(samples) for s in series.values()):
        raise ValueError('Incomplete series')
    by_clip={k:summary([r for s in series.values()
                        for r,t in zip(s,samples,strict=True) if t[0]==k]) for k in counts}
    result=dict(referenceStature=1728,standing=summary([s[0] for s in controls.values()]),
                pooled=summary([r for s in controls.values() for r in s[1:]]),
                sampled=summary([r for s in series.values() for r in s]),
                byProfile={k:summary(s) for k,s in series.items()},byRecording=by_clip)
    for group in ('standing','pooled'):
        verify(result[group],prior[group]['primary'])
    verify(result['sampled'],prior['sampled'])
    for group in ('byProfile','byRecording'):
        for k,run in result[group].items():
            verify(run,prior[group][k])
    return result


if __name__=='__main__':
    (ROOT/'project/fixed-motion.json').write_text(json.dumps(report(),indent=2,allow_nan=False)+'\n',
                                                  encoding='utf-8',newline='\n')
