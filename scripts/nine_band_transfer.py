"""Single-frame transfer of the recorded hand conflict to the 128 drawings."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_band_survey as survey, nine_band_replay as replay

ROOT,read,require = survey.ROOT,survey.read,survey.require
OUTPUT = 'project/nine-band-transfer.json'
PRESETS = survey.PRESETS
CLIP,FRAME = '01_04',3817
WORKER = survey.WORKER.replace("'gear',part.index]", "'gear',part.index,null]").replace(
    "const record=category=>choice.events.push([index,n,'LR'[side],category,v.name]);", r"""
    function record(category){
      let depth=null;
      if(category==='body'||category==='harness'){
        let lo=0,hi=Math.min(...b.half);
        for(let j=0;j<28;j++){
          const cut=(lo+hi)/2;
          if(carried.crosses({...b,half:b.half.map(v=>v-cut)},v))lo=cut;
          else hi=cut;
        }
        depth=Math.floor(lo*mm*1e6)/1e6;
      }
      choice.events.push([index,n,'LR'[side],category,v.name,depth]);
    }""")


def inputs():
    source = read(replay.OUTPUT)
    chosen,records,_ = replay.setup()
    require(chosen==source['chosen'] and replay.DIGEST(records)==source['omittedHash'],'Changed selection')
    hit = records[source['testedFrames']-1]
    require((hit['clip'],hit['frame'])==(CLIP,FRAME),'Wrong source frame')
    trial = survey.audit.joint.pair.cases
    args = survey.audit.guard.inputs([hit])
    refs = args.pop('tasks')
    args['tests'] = chosen
    profiles = [r['profile'] for r in trial.prior.sample()]
    return refs,profiles,args


def generate(folder):
    folder.mkdir()
    refs,profiles,args = inputs()
    trial = survey.audit.joint.pair.cases
    def batch(i):
        tasks = profiles[i:i+64]
        req = dict(args,tasks=(refs if i==0 else [])+tasks)
        overlay = json.loads(subprocess.check_output(['node','-e',WORKER],cwd=ROOT,text=True,
                                                     input=json.dumps(req,allow_nan=False),timeout=60))
        baseline = json.loads(subprocess.check_output(['node','-e',trial.WORKER],cwd=ROOT,text=True,
                input=json.dumps(dict(args,tasks=tasks),allow_nan=False),timeout=150))
        with (folder/f'{i}.json').open('x',encoding='utf8',newline='\n') as out:
            json.dump(dict(digest=replay.DIGEST(req),worker=sha256((WORKER+trial.WORKER).encode()).hexdigest(),
                           overlay=overlay,baseline=baseline),out,allow_nan=False)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(batch,(0,64)))


def sources():
    pins = {}
    for study in (survey,replay):
        src = study.sources()
        require(read(study.OUTPUT)['sources']==src,'Different comparison')
        for k,v in src.items():
            require(pins.setdefault(k,v)==v,'Conflicting sources')
    for k in (survey.OUTPUT,replay.OUTPUT,'scripts/nine_band_transfer.py'):
        pins[k] = sha256((ROOT/k).read_bytes()).hexdigest()
    return pins


def histogram(rows):
    freq = Counter((r['priorClear'],r['nearest'],tuple(r['clear'])) for r in rows)
    return [dict(priorClear=prior,nearest=choice,clear=list(clear),count=count)
            for (prior,choice,clear),count in sorted(freq.items())]


def report(folder,turns):
    pin = sources()
    previous,source = read(survey.OUTPUT),read(replay.OUTPUT)
    refs,profiles,args = inputs()
    joint = survey.audit.joint
    trial = joint.pair.cases
    sample,masks = joint.pair.masks(turns)
    tables = joint.earlier.intervals(sample)
    gear,harness = masks['all','right']
    good = {i for i,t in enumerate(tables['both','base']) if t==60 and i not in gear|harness}
    original,_ = joint.pair.load(turns)
    controls,rows,extra = [],[],{}
    for i in (0,64):
        sheet = json.loads((folder/f'{i}.json').read_bytes())
        tasks = profiles[i:i+64]
        req = dict(args,tasks=(refs if i==0 else [])+tasks)
        require(sheet['digest']==replay.DIGEST(req) and
                sheet['worker']==sha256((WORKER+trial.WORKER).encode()).hexdigest(),'Changed replay')
        overlay = sheet['overlay']
        if i==0:
            controls,overlay = overlay[:3],overlay[3:]
        for j,(p,r,b) in enumerate(zip(tasks,overlay,sheet['baseline'],strict=True),i):
            require(sample[j]['profile']==p and r['plane']==sample[j]['planeMm']==b['plane']
                    and r['stature']==p['stature'] and r['poses']==1 and
                    tuple(r['events'])==PRESETS,'Changed drawings')
            labels = set()
            for mesh in ('28','56'):
                require(len(b[mesh])==2 and b[mesh][0]==original[j][mesh][0],'Standing mismatch')
                state = b[mesh][1][trial.VARIANTS.index('right')]
                labels.update(joint.pair.select(state))
                labels.update(state['hits'])
            if labels:
                extra[j] = sorted(labels)
            r.update(priorClear=j in good,nearest=survey.nearest(p['stature'],previous['referenceStatures']),
                     clear=list(PRESETS))
            rows.append(r)
    require(histogram(rows)==previous['rows'] and previous['extraHarness']['affected']==0,
            'Changed original cohort or earlier control')
    for k,r,prior in zip(PRESETS,controls,source['rows'],strict=True):
        require(prior['shape']==k and r['stature']==previous['referenceStatures'][k],'Changed preset')
        expected = []
        for e in prior['events']:
            require((e['clip'],e['frame'],e['poseDigest'])==
                    (CLIP,FRAME,replay.DIGEST(args['turns'][0])),'Changed positive frame')
            for mesh,label in ((28,'coarse'),(56,'fine')):
                expected.append([0,mesh,'L','body','L hand',e[label]['hits']['L / L hand']])
        require(r['events'][k]==expected,'Lost hand control')
    def select(r,mesh=None):
        return [k for k in PRESETS if not any(mesh is None or e[1] in (0,mesh) for e in r['events'][k])]
    for r in rows:
        r['clear'] = select(r)
    meshes = {str(n):survey.summary([dict(r,clear=select(r,n)) for r in rows]) for n in (28,56)}
    misses = {}
    for k in PRESETS:
        reasons = Counter()
        depths = []
        for r in rows:
            reasons.update({side+' / '+kind+' / '+str(part) for _,_,side,kind,part,_ in r['events'][k]})
            depths.extend(e[5] for e in r['events'][k] if e[5] is not None)
        misses[k] = dict(reasons=dict(sorted(reasons.items())),
                         insetRangeMm=[min(depths),max(depths)] if depths else None,
                         disagree=sum((k in select(r,28))!=(k in select(r,56)) for r in rows))
    kept = [r for i,r in enumerate(rows) if i not in extra]
    baseline = dict(affected=len(extra),lostFromPrior=len(good&set(extra)),
                    labels=dict(sorted(Counter(k for v in extra.values() for k in v).items())),
                    afterBaseline=survey.summary(kept)['prior'])
    require(pin==sources(),'Changed sources')
    return dict(sources=pin,controls=controls,clip=CLIP,frame=FRAME,poses=1,
                referenceStatures=previous['referenceStatures'],rows=histogram(rows),
                summary=survey.summary(rows),byMesh=meshes,misses=misses,extraHarness=baseline,
                scope='Single deliberately selected failure frame. The earlier 58 storage samples passed '
                      'for every height. Prior refers to the previous 108 fit and standing passes.',
                loadedMotion=None,physicalFit=None,adjustmentVerified=None,continuousClearance=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--turns',type=Path)
    parser.add_argument('--output',type=Path)
    args = parser.parse_args()
    if args.output is None:
        generate(args.folder)
    else:
        if args.output.exists() or not args.turns:
            parser.error('Use a fresh output path and the original turns folder')
        result = report(args.folder,args.turns)
        with args.output.open('x',encoding='utf8',newline='\n') as fp:
            json.dump(result,fp,indent=2,allow_nan=False)
            fp.write('\n')
