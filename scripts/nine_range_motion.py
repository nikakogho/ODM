"""Strict paired tall 120 kg replay with a provisional 32 m virtual inventory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import nine_stock_motion as stock

ROOT,read,require = stock.ROOT,stock.read,stock.require
KG,DELTA,EACH = stock.KG,1.476,16.
OUTPUT = 'project/nine-range-motion.json'
base = stock.lighter


def lighter(case):
    # Reuse the same pre-frame point removal and parallel-axis correction.
    # Reassign the virtual allowance before any cable calculation.
    with patch.object(stock,'DELTA',DELTA):
        cfg,m,tips = base(case)
    cfg['cable']['available_length_each_m'] = EACH
    return cfg,m,tips


def simulate(args):
    path,dt,ref = args
    advance = stock.study.r.floor.advance
    extrema = [float('inf'),0.]
    def capture(ctx,m,q,v,paid,*args):
        require(0<paid<=EACH,'Virtual inventory exceeded')
        extrema[0],extrema[1] = min(extrema[0],paid),max(extrema[1],paid)
        return advance(ctx,m,q,v,paid,*args)
    with patch.object(stock.model,'model',lighter),patch.object(stock.study.r.floor,'advance',capture):
        stock.cases.run((path,KG,dt,ref))
    return extrema


def generate(path):
    with patch.multiple(stock,lighter=lighter,simulate=simulate):
        stock.generate(path)


def sources():
    pin = stock.sources()
    require(pin==read(stock.OUTPUT)['sources'],'Different 10 m case')
    for name in (stock.OUTPUT,'project/nine-stock-scope.json','scripts/nine_range_motion.py'):
        pin[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    return pin


def compare(row,original,short):
    # The pre-frame removal point is fixed. First moments relative to the
    # joint therefore interpolate with inventory. Centre positions do not.
    b = row['body']
    for key in ('movingKg','totalKg','lowerKg'):
        require(abs(original['body'][key]-b[key]-DELTA)<1e-10,'Wrong moving mass')
    for key in ('upperKg','upperInertia','upperCentre','ratio','capacityAh'):
        np.testing.assert_allclose(b[key],original['body'][key],atol=1e-10,rtol=0)
    def moment(record):
        body = record['body']
        return np.asarray(body['lowerCentre'])*body['lowerKg']
    f = DELTA/stock.DELTA
    np.testing.assert_allclose(moment(row),(1-f)*moment(original)+f*moment(short),atol=1e-10,rtol=0)


def report(path,control):
    pin = sources()
    require(any(r['carriedM']==2*EACH for r in read('project/nine-stock-scope.json')['rows'])
            and abs((50-2*EACH)*read('project/system-inputs.json')['line']['gramsPerMetre']/1000-DELTA)
            <1e-12,'Changed comparison inventory')
    original = stock.controls(control)
    prior = read(stock.OUTPUT)
    require(original==prior['control'],'Unmatched original controls')
    ref = read(path/'static.json')
    rows = []
    if not ref['stop']:
        with patch.object(stock,'lighter',lighter),stock.analysis(ref):
            for dt,bounds in zip(sorted(stock.cases.STEPS),read(path/'bounds.json'),strict=True):
                row = stock.previous.row(path,ref,dt)
                before, = [r for r in original if r['dt']==dt]
                short, = [r for r in prior['rows'] if r['dt']==dt]
                compare(row,before,short)
                raw = read(stock.cases.filename(path/str(KG),'revised',dt))
                trip = raw['result']['trip']
                require(0<bounds[0]<=bounds[1]<=EACH,'Inventory range')
                for phase in (raw['ascent'],trip):
                    if phase:
                        for x in phase['trace']:
                            paid = (ref['start']['paidMm']-x['actualMm'])/1000
                            require(bounds[0]-1e-10<=paid<=bounds[1]+1e-10,'Lost inventory extrema')
                pause = trip['pause'] if trip else None
                if row['summary']['stage']=='complete':
                    require(pause['count']==round(1/dt)+1 and row['summary']['endS']==24,
                            'Incomplete final hold')
                row.update(paidRangeM=bounds,availableEachM=EACH,pause=pause)
                rows.append(row)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,savedKg=DELTA,control=original,static=ref,rows=rows,
                rangeValidated=None,physicalFit=None,requiredReserveM=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate',type=Path)
    parser.add_argument('--folder',type=Path)
    parser.add_argument('--control',type=Path,default=ROOT/'tmp/tall-533')
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.generate:
        generate(args.generate)
    elif args.folder and args.output:
        result = report(args.folder,args.control)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
    else:
        parser.error('Choose --generate or both --folder and --output')
