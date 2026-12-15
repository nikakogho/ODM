"""Can redistribution of the stored share alone cancel the nominal side bias?"""
import argparse
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

from scripts.nine_lateral_split import ROOT, read, require

OUTPUT = 'project/nine-region-bias.json'
MOTION = 'project/nine-region-motion.json'
REGION = 'project/nine-region.json'
OFFSET = 'project/nine-lateral-split.json'
STOCK = 'project/nine-region-scope.json'


def report():
    pins = {p:sha256((ROOT/p).read_bytes()).hexdigest()
            for p in (MOTION,REGION,OFFSET,STOCK,'scripts/nine_region_bias.py')}
    motion,region,side,stock = map(read,(MOTION,REGION,OFFSET,STOCK))
    width = region['dims'][0]
    mid = width//2
    step = region['stepMm']
    require(region['originMm'][0]==0 and region['offsets'][0]==-mid and width==2*mid,
            'Expected reflected grid')
    occupied = [x for x,_,_ in region['cells']]
    require(motion['gate']['cellsPerSide']==len(occupied) and motion['gate']['accepted']
            and min(occupied)>=0 and max(occupied)<mid,'Unmatched inventory region')
    # Every centre of mass is inside this interval on its own side. Include
    # complete boundary cells, even if a finite load cannot reach an edge.
    lo = (mid-1-max(occupied))*step
    hi = (mid-min(occupied))*step
    bias = side['lateralKgMm']
    rows = []
    for r in motion['rows']:
        control, = [v for v in side['rows'] if (v['kg'],v['dt'])==(r['kg'],r['dt'])]
        require(control['rawHash']==r['controlHash'] and r['capacityThroughS']==24
                and r['availableEachM']==5 and r['trial']['summary']['stop'] is None,
                'Incomplete trajectory')
        require(isclose(r['storedPairM'],10-2*r['trial']['paidRangeM'][0])
                and 0<=r['storedPairM']<=10,'Changed inventory')
        peak = r['storedPairM']*stock['kgPerM']
        correction = (hi-lo)*peak/2
        residual = max(0.,abs(bias)-correction)
        rows.append(dict(kg=r['kg'],dt=r['dt'],peakPairKg=peak,maxCorrectionKgMm=correction,
                         remainingKgMm=residual,requiredDeltaN=residual*.001*9.80665/side['eyeHalfM']))
    require(len(rows)==4 and len({(v['kg'],v['dt']) for v in rows})==4,'Missing endpoint')
    return dict(sources=pins,limitsMm=[lo,hi],lateralKgMm=bias,rows=rows,
                scope='Conditional on the original upper box bias, equal inventory on the two sides, '
                      'symmetric empty enclosures and all other masses centered. Peak storage on each '
                      'run bounds any instant within it. No material density or packing assumed.',
                dynamicBalance=None,measuredOffset=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as fp:
        json.dump(result,fp,allow_nan=False,indent=2)
        fp.write('\n')
    print(result['limitsMm'],result['rows'])
