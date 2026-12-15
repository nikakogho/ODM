"""Cross-check the original and diagnostic final seconds against the stored raw file hashes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = (('nine-row-motion','short',60,'short60'),
        ('nine-row-heavy-motion','short',120,'short120'),
        ('nine-tall-motion','tall',60,'tall'),
        ('nine-tall-motion','tall',120,'tall'),
        ('nine-tall-flat','tall',120,'flat'))


def require(test, detail):
    if not test:
        raise ValueError(detail)


def report(paths):
    inputs = {}
    rows = []
    stops = {}
    script = 'scripts/nine_return_matrix.py'
    inputs[script] = sha256((ROOT/script).read_bytes()).hexdigest()
    for name,shape,kg,key in RUNS:
        source = 'project/'+name+'.json'
        raw = (ROOT/source).read_bytes()
        require(inputs.setdefault(source,sha256(raw).hexdigest())==sha256(raw).hexdigest(),source)
        data = json.loads(raw)
        selected = [r for r in data['rows'] if r['case']=='revised' and r.get('kg',data.get('kg'))==kg]
        require(data['shape']==shape and sorted(r['dt'] for r in selected)==[.00025,.0005],name)
        folder = paths[key]/str(kg) if shape=='tall' else paths[key]
        for row in sorted(selected,key=lambda r:r['dt']):
            step = row['dt']
            recorded = (folder/f'revised-{round(step*1e6)}.json').read_bytes()
            require(sha256(recorded).hexdigest()==row['rawHash'],'Unmatched raw result '+name)
            raw_case = json.loads(recorded)
            result = raw_case['result']
            trip = result['trip']
            summary = row['summary']
            require(result['job']==[kg,shape,step,1.9] and result['gearKg']==row['gearKg'] and
                    len(raw_case['rotationRad'])==round(summary['endS']/step)+1 and
                    (row['order'],row['stepMm'],row['planeMm'])==('LBD',10,155 if shape=='short' else 160),
                    'Unmatched body or placement')
            pause = trip.get('pause') if trip else None
            if key=='tall' and kg==120:
                require(summary['stage']=='reading' and summary['endS']==22 and trip is None
                        and summary['stop']=='No unique final equilibrium','Lost rejection')
                stops[step] = row
            else:
                require(summary['stage']=='complete' and not summary['stop'] and trip['end']==24
                        and pause['count']==round(1/step)+1,'Incomplete hold')
                if key=='flat':
                    hold = row['post']['hold']
                    require(row['strictRawHash']==stops[step]['rawHash'] and
                            row['ascentHash']==stops[step]['ascentHash'] and
                            pause['minWallN']==hold['maxWallN']==hold['minWallN']==0 and
                            hold['bothEdgesTicks']==pause['count'],'Diagnostic changed')
                else:
                    require(pause['minWallN']>0,'Wall support interrupted')
            rows.append(dict(shape=shape,kg=kg,diagnostic=key=='flat',stepMs=1000*step,
                             gearKg=row['gearKg'],endS=summary['endS'],freeMs=summary['freeMs'],
                             minWallN=pause['minWallN'] if pause else None,
                             minFloorPercent=summary['lowPercent'],maxFloorPercent=summary['highPercent']))
    require(len(rows)==10 and len({r['gearKg'] for r in rows})==1,'Different equipment masses')
    return dict(sources=inputs,rows=rows,physicalFit=None,rangeValidated=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('short60','short120','tall','flat'):
        parser.add_argument('--'+key,type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report(vars(args))
    with args.output.open('x',encoding='utf8',newline='\n') as output:
        json.dump(result,output,indent=2,allow_nan=False)
        output.write('\n')
