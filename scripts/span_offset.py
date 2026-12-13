"""Intersection of idealized pressure-split constraints on the saved paths."""
from hashlib import sha256
import json
from pathlib import Path

from scripts import span_bounds as bounds

DIR = bounds.ROOT/'work/span-offset-v1'
LIMITS = bounds.study.nominal.LIMITS


def constraint(frame, tau, law):
    a,b = frame['low_n'],frame['high_n']
    total = a+b
    gap = frame['high_contact'][1]-frame['low_contact'][1]
    # Weighted mean relative to the lower contact before the common vertical offset.
    needed = (b*gap+tau)/total
    cap = law['normal_capacity']*LIMITS['maximum_utilization']/2
    min_share = max(LIMITS['minimum_row_share'],1-cap/total)
    absolute = frame['low_contact'][1]-frame['com'][1]+needed
    if abs(absolute)>law['contact_half_height']*LIMITS['maximum_utilization'] or min_share>.5:
        raise ValueError('No solution independent of translation')
    return needed-gap*(1-min_share),needed-gap*min_share


def intersection(series):
    lower = max(series,key=lambda row:row['min_m'])
    upper = min(series,key=lambda row:row['max_m'])
    lo,hi = lower['min_m'],upper['max_m']
    return dict(lower=lower,upper=upper,feasible=lo<=hi,original_included=lo<=0<=hi)


def report():
    src = bounds.STUDY/'summary.json'
    if json.loads(src.read_bytes())!=bounds.report():
        raise ValueError('Force comparison changed')
    paths = [src,DIR/'protocol.json',Path(__file__)]
    files = {p.relative_to(bounds.ROOT).as_posix():sha256(p.read_bytes()).hexdigest() for p in paths}
    law = bounds.study.span_replay.contact_law()
    runs = json.loads(bounds.REPLAY.read_bytes())['runs']
    records = []
    for run in runs:
        kg = run['person_kg']
        amplitude = kg*bounds.study.GRAVITY*bounds.study.PLAN['equivalent_offset_m']
        for f in run['frames']:
            for sign in (-1,0,1):
                tau = sign*amplitude*bounds.study.wave(f['t'])
                lo,hi = constraint(f,tau,law)
                records.append(dict(kg=kg,t_s=f['t'],sign=sign,min_m=lo,max_m=hi))
    joint = intersection(records)
    # In the zero case, an unchanged push at the old compression has an added moment F*offset.
    return dict(scope=__doc__,hashes=files,checks=len(records),ideal=joint,
                unchanged_pressures_at_zero=dict(only_offset_m=0.,
                    compatible_with_ideal=joint['original_included']),
                per_mass=[intersection([r for r in records if r['kg']==run['person_kg']]) for run in runs])


if __name__=='__main__':
    data = report()
    with (DIR/'summary.json').open('x',encoding='utf-8',newline='\n') as out:
        print(json.dumps(data,indent=2,allow_nan=False),file=out)
    print(data['ideal'])
