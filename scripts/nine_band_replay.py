"""Replay the single height-adjusted pair through the remaining motion frames."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_band_adjust as adjust, nine_band_pair as prior

ROOT,read,require = prior.ROOT,prior.read,prior.require
OUTPUT = 'project/nine-band-replay.json'
WORKER = prior.guard.WORKER.split('function run(p){')[0]+(ROOT/'scripts/nine_band_replay.js').read_text()
DIGEST = prior.base.transfer.digest
SHAPES = prior.base.transfer.SHAPES
BLOCK = 512


def setup():
    model = read(adjust.OUTPUT)
    require(model==adjust.report() and model['selected']=='height','No qualifying height pair')
    source = read(prior.OUTPUT)
    require(model['results']['height']['litres']>=source['lowestSampledL'] and source['gridPoses']==741,
            'No qualifying volume')
    keys = {(source['extraClip'],i) for i in source['extraFrames']}
    allrows = prior.prior.records()
    rows = [r for r in allrows if (r['clip'],r['frame']) not in keys]
    require(len(keys)==7 and len(rows)==7171 and
            len(set((r['clip'],r['frame']) for r in allrows))==7178,'Different frames')
    control, = [r for r in allrows if (r['clip'],r['frame'])==('01_02',1318)]
    return model['chosen'],rows,control


def args_for(shape,rows,pair):
    args = prior.base.args_for(shape,[r['pose'] for r in rows])
    args['tests'] = dict(pair=pair)
    return args


def compute(args):
    out = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,timeout=240,
                     input=json.dumps(args,allow_nan=False),text=True))
    return dict(worker=sha256(WORKER.encode()).hexdigest(),digest=DIGEST(args),out=out)


def positive(control):
    old = compute(args_for('tall',[control],read(prior.guard.OUTPUT)['pair']))
    event, = old['out']['events']
    require(event['common']==['L / L thigh band'],'Lost original crossing')
    source, = [r for r in read(prior.guard.OUTPUT)['rows'] if r['shape']=='tall']
    for row,key in zip(source['rows'],('coarse','fine'),strict=True):
        idx, = [i for i,e in enumerate(row['events']) if (e['clip'],e['frame'])==('01_02',1318)]
        require(event[key]['hits'][event['common'][0]]==row['shrinkMm'][idx],'Changed original depth')
    return dict(clip=control['clip'],frame=control['frame'],shape='tall',**event)


def generate(folder,chosen,rows):
    folder.mkdir()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0,len(rows),BLOCK):
            batch = rows[start:start+BLOCK]
            def calculate(shape):
                return compute(args_for(shape,batch,chosen[shape]))
            parts = list(pool.map(calculate,SHAPES))
            n = min(part['out']['tested'] for part in parts)
            if n<len(batch):
                batch = batch[:n]
                parts = list(pool.map(calculate,SHAPES))
                require(all(p['out']['tested']==n for p in parts),'Unstable prefix')
            for part in parts:
                key = str(start)+'-'+part['out']['shape']+'.json'
                with (folder/key).open('x',encoding='utf8',newline='\n') as f:
                    json.dump(part,f,allow_nan=False)
            events = [e for part in parts for e in part['out']['events']]
            print(start+n,events[:2],flush=True)
            if any(e['common'] or e['gear'] for e in events):
                break


def sources():
    pins = dict(read(prior.OUTPUT)['sources'])
    for name,value in read(adjust.OUTPUT)['sources'].items():
        require(pins.setdefault(name,value)==value,'Conflicting inputs')
    for name in (prior.OUTPUT,adjust.OUTPUT,'scripts/nine_band_replay.py','scripts/nine_band_replay.js'):
        pins[name] = sha256((ROOT/name).read_bytes()).hexdigest()
    for name,value in pins.items():
        require(sha256((ROOT/name).read_bytes()).hexdigest()==value,'Changed source '+name)
    return pins


def earlier(rows):
    keys = {(r['clip'],r['frame']) for r in rows}
    full = prior.base.trim.prior.records(True)
    extra = [r for r in full if (r['clip'],r['frame']) not in keys]
    require(len(extra)==739 and len({(r['clip'],r['frame']) for r in full})==7910 and
            [r for r in full if (r['clip'],r['frame']) in keys]==rows,'Lost recordings')
    step, = [p for p in read('project/rig-poses.json')['poses'] if p['id']=='right-step']
    return [dict(clip='synthetic',frame=0,pose=None),dict(clip='synthetic',frame=1,pose=step)]+extra


def process(folder,chosen,rows):
    output = []
    worker = sha256(WORKER.encode()).hexdigest()
    for name in SHAPES:
        out = dict(shape=name,tested=0,gearChecks=0,events=[],
                   rows=[dict(mesh=n,counts=Counter(),broad=Counter()) for n in (28,56)])
        for start in range(0,len(rows),BLOCK):
            data = json.loads((folder/(str(start)+'-'+name+'.json')).read_bytes())
            result = data['out']
            n = result['tested']
            require(0<n<=min(BLOCK,len(rows)-start) and name==result['shape'] and
                    data['worker']==worker and data['digest']==DIGEST(args_for(name,rows[start:start+n],chosen[name])),
                    'Stale replay block')
            require(result['gearChecks']==18*n,'Missing gear check')
            out['tested'] += n
            out['gearChecks'] += result['gearChecks']
            for mesh,current in zip(out['rows'],result['rows'],strict=True):
                require(current['mesh']==mesh['mesh'] and len(current['counts'])==30 and
                        set(current['counts'].values())=={2*n},'Lost surfaces')
                for k in ('counts','broad'):
                    mesh[k].update(current[k])
            for event in result['events']:
                require(0<=event['index']<n,'Wrong event')
                event['index'] += start
                record = rows[event['index']]
                event.update(clip=record['clip'],frame=record['frame'],poseDigest=DIGEST(record['pose']))
                out['events'].append(event)
            if n<BLOCK or not (folder/(str(start+BLOCK)+'-'+name+'.json')).exists():
                break
        output.append(out)
    total = output[0]['tested']
    stops = [e['index'] for out in output for e in out['events'] if e['common'] or e['gear']]
    require(all(out['tested']==total for out in output) and
            (min(stops)==total-1 if stops else total==len(rows)),'Inconsistent stop')
    return output,total,bool(stops)


def report(folder,generate_missing=False):
    pin = sources()
    chosen,rows,control = setup()
    old = positive(control)
    if generate_missing and not folder.exists():
        generate(folder,chosen,rows)
    output,total,stop = process(folder,chosen,rows)
    grid,checked = [],0
    if not stop:
        before = earlier(rows)
        cache = folder/'grid'
        if generate_missing and not cache.exists():
            generate(cache,chosen,before)
        grid,checked,stop = process(cache,chosen,before)
    done = total==len(rows) and checked==741
    quiet = done and not any(r['events'] for r in output+grid)
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,chosen=chosen,litres=read(adjust.OUTPUT)['results']['height']['litres'],
                control=old,omittedFrames=len(rows),testedFrames=total,
                counts=Counter(r['clip'] for r in rows[:total]),rows=output,
                gridPoses=741,gridTested=checked,gridRows=grid,complete=done,clear=quiet,stopped=stop,
                gridCounts=Counter(r['clip'] for r in before[:checked]) if checked else {},
                workerHash=sha256(WORKER.encode()).hexdigest(),
                omittedHash=DIGEST(rows),gridHash=DIGEST(before) if checked else None,
                scope='Fixed boxes per drawing. Recordings first, then the earlier 739 recordings '
                      'and two synthetic poses as a separate group. Stop at a shared crossing or gear overlap.',
                continuousClearance=None,loadedMotion=None,physicalFit=None,donningRule=None,actualPacking=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--generate',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result = report(args.folder,args.generate)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
        stream.write('\n')
