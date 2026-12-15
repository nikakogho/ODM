"""Test one unchanged shared region on 128 archived drawings at selected poses."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from math import isclose, prod
from pathlib import Path
import subprocess

from scripts import nine_band_transfer as previous

survey,replay = previous.survey,previous.replay
base = replay.prior.base
ROOT,read,require = replay.ROOT,replay.read,replay.require
OUTPUT = 'project/nine-region-transfer.json'
REGION = 'project/nine-region.json'
POSES = [('synthetic',0),('01_04',3817),('01_04',3818)]+[('01_02',i) for i in replay.prior.cut.FRAMES]
KINDS = ('body','ends','harness','gear','guard')


def worker():
    # Preserve #624's original marking and gear test. Flush masks after every
    # pose so the two mesh resolutions can be compared on matching frames.
    code = base.WORKER.split('      if(index===729)')[0]
    old = '    let before;'
    require(code.count(old)==1 and code.endswith('      }\n'),'Changed field worker')
    code = code.replace(old,'    out.byMesh[n]=[];')
    return code + """
      out.byMesh[n].push([body,ends,harness,gear,uncertain].map(mask));
      for(const ids of [body,ends,harness,gear,uncertain])ids.clear();
    });
  }
  return out;
}
""" + (ROOT/'scripts/nine_region_transfer.js').read_text(encoding='utf8')


WORKER = worker()
HASH = sha256(WORKER.encode()).hexdigest()


def batches():
    chosen,rows,hit = replay.setup()
    old = read(replay.OUTPUT)
    require(old['chosen']==chosen and replay.DIGEST(rows)==old['omittedHash'],'Changed frame set')
    lookup = {(r['clip'],r['frame']):r['pose'] for r in rows}
    lookup['synthetic',0] = None
    missing = [k for k in POSES if k not in lookup]
    require(len(missing)==7 and ('01_02',hit['frame']) in missing,'Changed band frames')
    lookup.update({(r['clip'],r['frame']):r['pose'] for r in replay.prior.prior.records()
                   if (r['clip'],r['frame']) in missing})
    args = base.args_for('short',[lookup[k] for k in POSES])
    sample = survey.audit.joint.pair.cases.prior.sample()
    refs = [base.args_for(name,[])['tasks'][0] for name in replay.SHAPES]
    profiles = refs+[r['profile'] for r in sample]
    require(len(profiles)==131,'Changed sample')
    for i in range(0,len(profiles),22):
        yield i,dict(args,tasks=profiles[i:i+22])


def generate(folder):
    folder.mkdir()
    def batch(item):
        i,args = item
        result = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,timeout=240,text=True,
                            input=json.dumps(args,allow_nan=False)))
        with (folder/f'{i}.json').open('x',encoding='utf8',newline='\n') as fp:
            json.dump(dict(digest=replay.DIGEST(args),worker=HASH,rows=result),fp,allow_nan=False)
        print(i,len(result),flush=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(batch,batches()))


def mirrored(cells,dims):
    nx,ny,nz = dims
    require(nx>0 and nx%2==0 and ny>0 and nz>0 and cells,'Bad field')
    left = right = 0
    for x,y,z in cells:
        require(0<=x<nx//2 and 0<=y<ny and 0<=z<nz,'Bad cell')
        offset = nx*(y+ny*z)
        left |= 1<<(offset+x)
        right |= 1<<(offset+nx-1-x)
    require(left.bit_count()==right.bit_count()==len(cells) and not left&right,'Repeated cell')
    return left,right


def classify(pair,coarse,fine):
    left,right = pair
    region = left|right
    flags = set()
    for tag,mesh in (('28',coarse),('56',fine)):
        for kind in KINDS[:-1]:
            overlap = mesh[kind]&region
            if overlap:
                flags.update(('surface',kind,tag))
                if overlap&left:
                    flags.add('left')
                if overlap&right:
                    flags.add('right')
                if overlap&coarse[kind]&fine[kind]:
                    flags.add('confirmed')
    if not flags:
        flags.add('guardOnly' if region&(coarse['guard']|fine['guard']) else 'clear')
    return flags


def combined(poses):
    flags = set().union(*poses)
    if 'surface' in flags:
        flags.discard('guardOnly')
    if len(flags)>1:
        flags.discard('clear')
    return flags


def count(items):
    keys = ('surface','confirmed','guardOnly','clear',*KINDS[:-1],'left','right','28','56')
    counts = Counter(flag for item in items for flag in item)
    require(sum(counts[k] for k in ('surface','guardOnly','clear'))==len(items),'Unclassified drawing')
    return dict(drawings=len(items),**{k:counts[k] for k in keys})


def prior_ids(turns):
    joint = survey.audit.joint
    sample,masks = joint.pair.masks(turns)
    tables = joint.earlier.intervals(sample)
    gear,harness = masks['all','right']
    prior = {i for i,t in enumerate(tables['both','base']) if t==60 and i not in gear|harness}
    require([len(prior&set(range(i,i+64))) for i in (0,64)]==[53,55],'Changed prior selection')
    return sample,prior


def decode(row):
    def unpack(bits):
        result = dict(zip(KINDS,(int(v,16) for v in bits),strict=True))
        require(all(0<=v<1<<prod(base.DIMS) for v in result.values()),'Out-of-field index')
        return result
    return [(unpack(a),unpack(b)) for a,b in zip(row['byMesh']['28'],row['byMesh']['56'],strict=True)]


def raw(folder,turns):
    sample,prior = prior_ids(turns)
    data,tasks = [],[]
    for i,args in batches():
        tasks.extend(args['tasks'])
        batch = json.loads((folder/f'{i}.json').read_bytes())
        require(batch['worker']==HASH and batch['digest']==replay.DIGEST(args),'Changed replay')
        for p,row in zip(args['tasks'],batch['rows'],strict=True):
            if len(data)>=3:
                require(p==sample[len(data)-3]['profile'],'Different drawing order')
            require(set(row['byMesh'])=={'28','56'},'Missing mesh')
            frames = decode(row)
            require(len(frames)==len(POSES),'Missing frame')
            data.append(frames)
    require(len(data)==131,'Missing drawings')
    old = dict(tasks=tasks[3:],turns=[args['turns'][1]],layout=args['layout'],
               tests=read(replay.OUTPUT)['chosen'])
    return data,prior,old


def paired(data,prior,args,region):
    old = json.loads(subprocess.check_output(['node','-e',previous.WORKER],cwd=ROOT,timeout=120,
                     input=json.dumps(args,allow_nan=False),text=True))
    before = read(previous.OUTPUT)
    flags = []
    for i,r in enumerate(old):
        flags.append(dict(priorClear=i in prior,
                          nearest=survey.nearest(r['stature'],before['referenceStatures']),
                          clear=[k for k in survey.PRESETS if not r['events'][k]]))
    require(previous.histogram(flags)==before['rows'],'Changed earlier crossings')
    pair = mirrored(region['cells'],region['dims'])
    seen = [classify(pair,*d[1]) for d in data[3:]]
    def compare(ids):
        earlier = {j for j in ids if not flags[j]['clear']}
        now = {j for j in ids if 'surface' in seen[j]}
        unknown = {j for j in ids if 'guardOnly' in seen[j]}
        return dict(bothBlocked=len(earlier&now),recovered=len(earlier-now),newlyLost=len(now-earlier),
                    bothClear=len(ids-earlier-now),recoveredGuardOnly=len(earlier&unknown),
                    bothClearGuardOnly=len(unknown-earlier))
    return dict(all=compare(set(range(128))),prior=compare(prior))


def summarize(data,prior,region):
    field = read(base.OUTPUT)
    require(all(region[k]==field[k] for k in ('dims','stepMm','originMm','offsets')),'Changed grid')
    pair = mirrored(region['cells'],region['dims'])
    flags = [[classify(pair,*frame) for frame in drawing] for drawing in data]
    for drawing in flags:
        drawing.append(combined(drawing))
    result = []
    for j,name in enumerate([*range(len(POSES)),'all']):
        rows = [drawing[j] for drawing in flags]
        result.append(dict(pose=name,controls=count(rows[:3]),all=count(rows[3:]),
                           prior=count([rows[i+3] for i in prior])))
    require(not result[-1]['controls']['surface'],'Reference drawing conflict')
    return result


def sources():
    pins = {}
    for ref in (previous.OUTPUT,replay.OUTPUT,REGION):
        for k,v in read(ref)['sources'].items():
            require(pins.setdefault(k,v)==v,'Different source '+k)
    for path in (previous.OUTPUT,replay.OUTPUT,base.OUTPUT,REGION,'scripts/nine_region_transfer.js',
                 'scripts/nine_region_transfer.py','scripts/nine_band_transfer.py',
                 'scripts/nine_lower_map.py','scripts/nine_lower_map.js'):
        digest = sha256((ROOT/path).read_bytes()).hexdigest()
        require(pins.setdefault(path,digest)==digest,'Stale control '+path)
    for k,v in pins.items():
        require(sha256((ROOT/k).read_bytes()).hexdigest()==v,'Changed evidence '+k)
    return pins


def report(folder,turns):
    pin = sources()
    region = read(REGION)
    require(region['neighbors']==6 and region['unknown'] and region['gridPoses']==7912
            and isclose(region['perSideL'],len(region['cells'])*region['stepMm']**3/1e6),
            'Different region')
    prior = read(previous.OUTPUT)
    require((prior['clip'],prior['frame'])==POSES[1] and prior['summary']['prior']['drawings']==108,
            'Different counterexample')
    data,good,args = raw(folder,turns)
    result = summarize(data,good,region)
    joint = paired(data,good,args,region)
    require(pin==sources(),'Inputs changed')
    return dict(sources=pin,workerHash=HASH,poses=[dict(clip=k,frame=v) for k,v in POSES],
                cellsPerSide=len(region['cells']),perSideL=region['perSideL'],rows=result,paired=joint,
                scope='One unchanged region on 128 drawings, 108 earlier passes and three separate controls. '
                      'Confirmed means both meshes mark the same cell, category and pose. '
                      'Guard-only flags use a body bounding box and do not establish containment.',
                actualPacking=None,adjustmentVerified=None,loadedMotion=None,physicalFit=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--turns',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if not args.turns or args.output.exists():
            parser.error('Supply the original turn records and a fresh output path')
        result = report(args.folder,args.turns)
        with args.output.open('x',encoding='utf8',newline='\n') as stream:
            json.dump(result,stream,allow_nan=False,indent=2)
            stream.write('\n')
