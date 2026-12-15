"""Export matching short and tall views using the middle drawing as a control."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_turn_view as view

ROOT, read, require = view.ROOT, view.read, view.require
OUTPUT = 'project/nine-named-views.json'
PLANES = {'short':155,'tall':160}


def sources():
    return {**view.sources(), **{name:sha256((ROOT/name).read_bytes()).hexdigest()
            for name in (view.OUTPUT,'scripts/nine_named_views.py')}}


def export(name, turns, layout):
    profile, = [p for p in read(view.PROFILES)['profiles'] if p['id']==name]
    # Change only the expected profile ID. Preserve the bounds, normals,
    # topology, highlight, box checks and three silhouette tests in the worker.
    check = "p.id==='middle'"
    require(view.WORKER.count(check)==1,'Changed profile check')
    worker = view.WORKER.replace(check,'p.id==='+json.dumps(name))
    inputs = dict(tasks=[profile],turns=turns,layout=layout)
    data = json.loads(subprocess.check_output(['node','-e',worker],cwd=ROOT,timeout=60,
                       input=json.dumps(inputs,allow_nan=False),text=True))
    return dict(order='LBD',stepMm=10,**data)


def report():
    pin = sources()
    original = read(view.OUTPUT)
    require(original['sources']==view.sources(),'Stale middle drawing')
    turns = []
    for record,group in zip(original['poses'][1:],view.pair.scheduled(),strict=True):
        pose = group[record['scheduledIndex']]
        require(pose['scheduled'] and pose['group']==record['id'] and
                pose['clip']==record['clip'],'Changed turn')
        turns.append(dict(q=pose['pose'],**{k:v for k,v in record.items() if k!='meshes'}))
    layout = view.pair.prior.rows.geometry('LBD',10)
    control = export('middle',turns,layout)
    require(control=={k:v for k,v in original.items() if k not in ('sources','scope')},
            'Failed to reproduce middle drawing')
    result = {}
    for name,plane in PLANES.items():
        data = export(name,turns,layout)
        require(data['planeMm']==plane and data['profile']==name and
                data['palette']==control['palette'] and data['grid']==control['grid'],
                'Unexpected profile geometry')
        for pose,base in zip(data['poses'],control['poses'],strict=True):
            require(pose['id']==base['id'] and pose['meshes']!=base['meshes'],'Reused middle mesh')
        result[name] = dict(data,scope=original['scope'].replace('middle drawing',name+' drawing'))
    require(pin==sources(),'Changed view inputs')
    return dict(sources=pin,**result)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(data,stream,separators=(',',':'),allow_nan=False)
        stream.write('\n')
