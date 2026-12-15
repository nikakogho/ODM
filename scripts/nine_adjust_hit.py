"""Show the taller drawing's hand crossing at the recorded stop."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_adjust_view as adjusted, nine_band_view as band, nine_band_replay as replay

ROOT, read, require = adjusted.ROOT, adjusted.read, adjusted.require
OUTPUT = 'project/nine-adjust-hit.json'
CLIP, FRAME = '01_04', 3817
HIT = 'L / L hand'


def sources():
    pins = adjusted.sources()
    require(pins==read(adjusted.OUTPUT)['sources'],'Changed adjustment projection')
    current = replay.sources()
    require(current==read(replay.OUTPUT)['sources'],'Changed recorded stop')
    for key,digest in current.items():
        require(pins.setdefault(key,digest)==digest,'Conflicting source '+key)
    for key in (adjusted.OUTPUT,replay.OUTPUT,'scripts/nine_band_view.py','scripts/nine_adjust_hit.py'):
        pins[key] = sha256((ROOT/key).read_bytes()).hexdigest()
    return pins


def worker(pair,shrink):
    # The band scene exporter checks both mesh resolutions before projection.
    code = band.worker(pair,shrink)
    for old,new in (("record.id==='band'","record.id==='adjust-hit'"),
                    ("hits[0].name==='L thigh band'","hits[0].name==='L hand'")):
        require(code.count(old)==1,'Changed source exporter')
        code = code.replace(old,new)
    return code


def report():
    pin = sources()
    archive = read(replay.OUTPUT)
    chosen,records,_ = replay.setup()
    require(archive['omittedHash']==replay.DIGEST(records) and archive['chosen']==chosen
            and archive['stopped'] and not archive['clear'],'Changed replay')
    events = {}
    for row in archive['rows']:
        for event in row['events']:
            if (event['clip'],event['frame'])==(CLIP,FRAME) and event['common']==[HIT]:
                events[row['shape']] = event
    require(set(events)=={'middle','tall'} and all(
        events['tall'][key]['hits'][HIT]>events['middle'][key]['hits'][HIT]
        for key in ('coarse','fine')),'Changed hand comparison')
    target = events['tall']
    record = records[target['index']]
    require((record['clip'],record['frame'])==(CLIP,FRAME)
            and replay.DIGEST(record['pose'])==target['poseDigest'],'Wrong frame')
    pair = chosen['tall']
    args = replay.args_for('tall',[record],pair)
    result = replay.compute(args)
    check, = result['out']['events']
    require(result['worker']==archive['workerHash'] and result['out']['gearChecks']==18
            and all(check[k]==target[k] for k in ('gear','common','coarse','fine')),
            'Lost contact evidence')
    shrink = {28:check['coarse']['hits'][HIT],56:check['fine']['hits'][HIT]}
    inputs = dict(tasks=args['tasks'],turns=[dict(id='adjust-hit',q=record['pose'])],layout=args['layout'])
    scene = json.loads(subprocess.check_output(['node','-e',worker(pair,shrink)],cwd=ROOT,
                       timeout=60,input=json.dumps(inputs,allow_nan=False),text=True))
    stand,hit = scene['poses']
    for pose in (stand,hit):
        for mesh in pose['lowerPair']:
            mesh.update(color='#497dde',name=mesh['name'].replace('lower','adjusted'))
    reference = read(adjusted.high.positions.sides.named.OUTPUT)['tall']['poses'][0]
    require(stand['meshes']==reference['meshes'] and
            stand['lowerPair']==read(adjusted.OUTPUT)['variants']['tall'][0]['meshes'],
            'Moved standing scene')
    meshes = hit['meshes']+hit['lowerPair']
    hand, = [v for v in meshes if v['name']=='L hand']
    hand['color'] = '#cd452b'
    require(len(meshes)==49 and hit['id']=='adjust-hit' and pin==sources(),'Incomplete scene')
    return dict(sources=pin,conflict=dict(id='adjust-hit',profile='tall',clip=CLIP,
                                        frame=FRAME,meshes=meshes))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output path')
    result = report()
    with args.output.open('x',encoding='utf8',newline='\n') as out:
        json.dump(result,out,separators=(',',':'),allow_nan=False)
        out.write('\n')
