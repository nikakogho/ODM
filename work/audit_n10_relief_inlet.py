"""Read-only retrospective inlet/chamber audit; no new trajectory qualification."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def audit_samples(samples, supply, limit=100*6894.757293):
    if not samples:
        raise ValueError('Nonempty saved observations required')
    g=supply['caliper']; count=supply['count']; peaks=[-math.inf]*(count+1)
    first=None; last=-math.inf
    for row in samples:
        y=row['state']; t=row['time_s']
        if len(y)!=6+8*count+3 or not all(math.isfinite(v) for v in y+[t]) or t<=last:
            raise ValueError('Complete finite strictly ordered relief observations required')
        last=t
        pressures=[(g['gamma']-1)*y[3]/g['reservoir_volume']]
        for i in range(count):
            j=5+8*i; volume=g['dead_volume']+g['piston_area']*y[j+2]
            if volume<=0:
                raise ValueError('Positive chamber volume required')
            pressures.append((g['gamma']-1)*y[j+1]/volume)
        values=[p-g['ambient_pressure'] for p in pressures]
        if any(not math.isfinite(v) for v in values):
            raise ValueError('Finite reconstructed pressure required')
        # Check the saved display channel separately; it is not our calculator.
        display=[row['manifold_pressure_Pa']]+[c['chamber_pressure_Pa'] for c in row['calipers']]
        if len(display)!=len(pressures) or any(not math.isfinite(a) or abs(a-b)>1e-6 for a,b in zip(display,pressures)):
            raise ValueError('Saved pressure/state mismatch')
        peaks=[max(a,b) for a,b in zip(peaks,values)]
        if max(values)>limit+1e-6 and first is None:
            first=dict(time_s=t,channels=[i for i,v in enumerate(values) if v>limit+1e-6])
    return dict(sample_count=len(samples),peak_manifold_gauge_Pa=peaks[0],
                peak_chamber_gauge_Pa=peaks[1:],first_observed_exceedance=first,
                sampled_pressure_boundary_clear=first is None,
                continuous_pressure_envelope_qualified=False)


def run(parent,output):
    output.mkdir(exist_ok=False)
    protocol=json.loads((parent/'protocol.json').read_bytes()); rows=[]
    files=[Path(__file__),parent/'protocol.json',parent/'summary.json']
    for case in protocol['scenarios']:
        for tol in ('1e-07','1e-08'):
            path=parent/(case['name']+'-'+tol+'.json'); files.append(path)
            result=json.loads(path.read_bytes())
            rows.append(dict(case=case['name'],tolerance=tol,
                historical_chamber_only_pass=result['pressure_envelope_pass'],
                **audit_samples(result['samples'],case['parameters']['supply'])))
    result=dict(scope=__doc__,pressure_limit_gauge_Pa=100*6894.757293,cases=rows,
                sources={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
                hardware_qualified=False,n10_complete=False)
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(rows,indent=2))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('parent',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();run(a.parent,a.output)
