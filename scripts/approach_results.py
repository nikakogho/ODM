"""Compare the two integration steps at all sampled masses without interpolating."""
import argparse
from hashlib import sha256
from itertools import product
import json
from math import sqrt
from pathlib import Path

from scripts import approach_range as run

OUTPUT = 'project/approach-results.json'
FILES = (run.a.OUTPUT,run.signed.OUTPUT,run.OUTPUT,'scripts/approach_results.py')
PEOPLE = tuple(range(60,121,10))
SIGNS = (0,1,-1)
STEPS = (.0005,.00025)
LIMITS = run.study.peak.step.LIMITS


def assemble(steady,disturbed,middle):
    endpoint = [dict(r,sign=0) for r in steady if r['scale']==.9]+disturbed
    rows = endpoint+middle
    indexed = {(r['kg'],r['sign'],r['dt']):r for r in rows}
    if len(rows)!=len(indexed) or set(indexed)!=set(product(PEOPLE,SIGNS,STEPS)):
        raise ValueError('Missing or duplicate condition')
    if any(r['kg'] not in (60,120) for r in endpoint) or len(endpoint)!=12:
        raise ValueError('Endpoint ownership changed')
    for (kg,sign,dt),r in indexed.items():
        quiet = indexed[kg,0,dt]
        if (r['request']!=.135 or r['target']!=.5 or r['duration']!=14
                or not r['onlySpeedChanged'] or r.get('observed',.135)!=.135
                or r['masses']['total_mass_kg']!=kg+40
                or abs(r['masses']['lower_mass_kg']-(.55*kg+16))>1e-9):
            raise ValueError('Changed trial')
        if any(quiet[k]!=r[k] for k in ('input_hash','initialization_hash','setting')):
            raise ValueError('Different disturbance start')
        if sign and (not r['audit']['matched_control'] or not r['audit']['common_prefix']):
            raise ValueError('Unmatched disturbance')
    return indexed


def compare(kg,sign,both):
    x,y = both
    delta = lambda key:abs(x[key]-y[key])
    heights = [r['maximum'] for r in both]
    shares = [r['support']['minimum_share'] for r in both]
    passed = [r['execution_completed'] and r['checks']['mission'] and r['numerical']
              and all(r['audit'].values()) and all(v for k,v in r['checks'].items() if k!='matched_start')
              for r in both]
    checks = dict(sameStart=all(x[k]==y[k] for k in ('input_hash','initialization_hash','setting')),
                  sameOutcome=all(x[k]==y[k] for k in ('terminal_state','fault_code','mission_checks')),
                  contact=x['checks']['row_share']==y['checks']['row_share'],
                  rise=delta('final')<=LIMITS['absolute_achieved_rise_difference_m'],
                  tension=delta('peakTension')<=LIMITS['absolute_peak_tension_difference_n'])
    return dict(kg=kg,sign=sign,passed=all(passed) and all(checks.values()),checks=checks,
                peakM=max(heights),share=min(shares),finishS=max(r['end'][0] for r in both),
                finalErrorM=max(abs(r['final']-.5) for r in both),
                peakDeltaM=delta('maximum'),shareDelta=abs(shares[0]-shares[1]),
                riseDeltaM=delta('final'),tensionDeltaN=delta('peakTension'))


def envelope(body):
    """Necessary gear spans if the person alone shares the combined centre and radii."""
    spans = {}
    for part in ('lower','upper'):
        radii = body[part+'_radius_gyration_m']
        half = sum(k*k for k in radii)/2
        variance = [half-k*k for k in radii]
        if min(variance)<0:
            raise ValueError('Inconsistent radii')
        spans[part] = dict(radiusM=radii,varianceM2=variance,
                           minimumSpanMm=[2000*sqrt(v) for v in variance])
    return spans


def report():
    steady,disturbed,middle = [run.read(path) for path in FILES[:3]]
    hashes,_,base = run.inputs()
    if hashes!=middle['hashes'] or run.PLAN!=middle['protocol']:
        raise ValueError('Updated inputs require a new report')
    _,_,references = run.a.inputs()
    same = []
    for kg,cfg in sorted((base|references).items()):
        cfg = run.study.primary.configuration(cfg,40)
        cfg['equipment']['lower_fraction'] = .4
        if cfg['person'].pop('mass_kg')!=kg:
            raise ValueError('Mismatched person')
        cfg.pop('name')
        same.append(cfg)
    if not all(v==same[0] for v in same):
        raise ValueError('Other body inputs changed')
    indexed = assemble(steady['rows'],disturbed['rows'],middle['rows'])
    rows = [compare(kg,sign,[indexed[kg,sign,t] for t in STEPS]) for kg,sign in product(PEOPLE,SIGNS)]
    by_mass = []
    for kg in PEOPLE:
        group = [r for r in rows if r['kg']==kg]
        by_mass.append(dict(kg=kg,passed=sum(r['passed'] for r in group),
                            peakM=max(r['peakM'] for r in group),share=min(r['share'] for r in group),
                            finalErrorM=max(r['finalErrorM'] for r in group)))
    return dict(scope=__doc__,sources={k:sha256((run.ROOT/k).read_bytes()).hexdigest() for k in FILES},
                equipment=40,spans=envelope(same[0]['body']),steps=list(STEPS),minimumShare=LIMITS['minimum_row_share'],limitM=.575,
                rows=rows,byMass=by_mass)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
