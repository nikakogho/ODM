"""Check speed overlap and timed overload separation without extrapolating losses."""
from hashlib import sha256
import json
from math import pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = 'project/nine-low-speed-inputs.json'


def read(key):
    return json.loads((ROOT/key).read_bytes())


def report():
    inputs = read(INPUT)
    for path,digest in inputs['sources'].items():
        if sha256((ROOT/path).read_bytes()).hexdigest()!=digest:
            raise ValueError('Changed input '+path)
    current,old,sweep = [inputs[k] for k in ('currentCAN20','olderOverload','independentSweep')]
    joint = read('project/joint-inputs.json')['actuator']
    if any(current[k]!=joint[k] for k in ('manualBlob','chineseManualBlob')):
        raise ValueError('Different current manuals')
    if any(data['signedDcW'] is not None for data in (old,sweep)):
        raise ValueError('Revisit signed response evidence')
    rows = []
    for row in read('project/nine-duty.json')['rows']:
        # Only the magnitude band is comparable. No direction or exact tick
        # correspondence follows from a single overload test speed.
        reverse,forward = [b for b in row['speedBands'] if
                           (b['lowerRpm'],b['upperRpm']) in ((-30,-20),(20,30))]
        peak = abs(row['full']['peakNm']['torqueNm'])
        if not (20 < old['speedRpm'] <= 30 and peak < old['minimumTimedLoadNm']):
            raise ValueError('Revisit overload overlap')
        rows.append(dict(kg=row['kg'],dt=row['dt'],peakNm=peak,
                         forwardBandS=forward['seconds'],reverseBandS=reverse['seconds'],
                         bandPeakNm=max(abs(b['peakNm']['torqueNm']) for b in (forward,reverse))))
    return dict(rows=rows,sweepRpm=[p['radS']*30/pi for p in sweep['dynamic']],
                pricedLowSpeedLossW=None,pricedReverseEfficiency=None,compatible=None)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
