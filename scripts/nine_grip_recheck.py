"""Find actual alternatives where changing the wrist lost the forearm bound."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_midpoint as mid, nine_grip as study

b,require,cases = study.b,study.require,study.cases
JS = 'scripts/nine_grip_recheck.js'
OUTPUT = 'project/nine-grip-recheck.json'


def sources():
    pin = mid.sources()
    require(pin==b.read(mid.OUTPUT)['sources'],'Changed midpoint study')
    scan = study.sources()
    require(scan==b.read(study.OUTPUT)['sources'] and all(pin.get(k,v)==v for k,v in scan.items()),
            'Changed hand study')
    return {**pin,**scan,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
            for k in (mid.OUTPUT,study.OUTPUT,JS,'scripts/nine_grip_recheck.py')}}


def report(elbows,folder):
    pin = sources()
    earlier = b.read(elbows/'identity.json')
    raw = b.read(folder/'identity.json')
    require(earlier['sources']==mid.wrist.prev.inputs.sources() and raw['sources']==cases.sources(),
            'Changed studies')
    groups = cases.prior.inputs()[2]
    cases.augment(groups)
    positions, = [g['rows'] for g in groups if g['label']=='firstSingle']
    rows = []
    for kg in (60,90,120):
        file = f'short-{kg}.json'
        for path,identity in ((elbows,earlier),(folder,raw)):
            require(sha256((path/file).read_bytes()).hexdigest()==identity['files'][file],'Changed data')
        payload = b.read(elbows/file)
        data, = [g['data'] for g in b.read(folder/file)['groups'] if g['label']=='firstSingle']
        control = {r['index']:r['hits'] for r in data}
        selected = {x['index']:x for x in b.read(mid.OUTPUT)['rows'] if x['kg']==kg}
        test = dict(chosen=payload['chosen'],radius=payload['radius'],
                    rows=[r for r in positions if r['index'] in selected])
        result = json.loads(subprocess.check_output(['node',JS],cwd=b.ROOT,text=True,timeout=120,
                  input=json.dumps(test,allow_nan=False)))
        for case in result:
            key = case['index']
            for j,label in enumerate(('midpoint','both'),2):
                require(case[label]['code']==control[key][j][0],'Changed initial conflict')
            rows.append(dict(case,kg=kg,before=selected[key]['before'],
                             shared=all(min(c)>=0 for c in control[key])))
    require(pin==sources() and len(rows)==30,'Incomplete recheck')
    return dict(sources=pin,rows=rows,continuousMotion=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('elbows','folder','output'):
        parser.add_argument('--'+name,required=True,type=Path)
    args = parser.parse_args()
    report_data = report(args.elbows,args.folder)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(report_data,stream,allow_nan=False,separators=(',',':'))
        stream.write('\n')
    for key in ('midpoint','both'):
        print(key,[x[key]['deg'] for x in report_data['rows'] if x['before']])
