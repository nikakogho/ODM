"""Count overlapping harness failures and the most an isolated fix could recover."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_holdout_joint as independent, nine_trim_stance as floor

joint=independent.earlier
ROOT,read,require=joint.ROOT,joint.read,joint.require
OUTPUT='project/nine-contact-groups.json'


def family(label):
    name=label.split(' / ')[0]
    return name[2:].capitalize() if name.startswith(('L ','R ')) else name


def summarize(flags,eligible):
    ids=set(range(len(flags)))
    require(eligible<=ids,'Unmatched eligibility')
    bad={i for i,row in enumerate(flags) if row}
    def bucket(key):
        labels=[{key(v) for v in row} for row in flags]
        results=[]
        for tag in sorted(set.union(*labels)):
            matched={i for i,v in enumerate(labels) if tag in v}
            isolated={i for i in matched if len(labels[i])==1}
            results.append(dict(label=tag,affected=len(matched),isolated=len(isolated),
                                recoverable=len(eligible&isolated)))
        return results
    hist=[]
    for n in sorted({len(row) for row in flags}):
        group={i for i,v in enumerate(flags) if len(v)==n}
        hist.append(dict(labels=n,drawings=len(group),eligible=len(group&eligible)))
    return dict(drawings=len(flags),geometryMiss=len(bad),eligibleMiss=len(eligible&bad),
                joint=len(eligible-bad),withoutGeometry=len(eligible),multiplicity=hist,
                labels=bucket(str),groups=bucket(family))


def flags_by_mesh(rows):
    labels=set()
    for mesh in ('28','56'):
        for state in rows[mesh]:
            require(not state['hits'],'Equipment conflict needs separate accounting')
            labels.update(joint.pair.select(state))
    return labels


def development(turns,survey,cache):
    raw,_=joint.pair.load(turns)
    sample,masks=joint.pair.masks(turns)
    first=next(joint.study.batches())[1]
    profiles=first['tasks'][:3]+[r['profile'] for r in sample]
    extra=joint.extra_hits(survey,cache,raw,profiles,first['layout'],first['turns'])
    require(not extra['band'] and {k:len(v) for k,v in extra.items()}==read(joint.OUTPUT)['extra'],
            'Check extra band conflicts')
    k=joint.trial.VARIANTS.index('right')
    flags=[flags_by_mesh({n:[s[k] for s in row[n]] for n in ('28','56')}) for row in raw]
    for path,starts in ((survey/'transfer',(0,64)),(cache,(0,44,88))):
        for start in starts:
            rows=json.loads((path/f'{start}.json').read_bytes())['baseline']
            for i,row in enumerate(rows,start):
                flags[i].update(flags_by_mesh({n:[row[n][1][k]] for n in ('28','56')}))
    require({i for i,v in enumerate(flags) if v}==
            set.union(*masks['all','right'],*extra.values()),'Lost joint control')
    ref=read(floor.OUTPUT)
    require(ref['sources']==floor.sources() and read(floor.trim.OUTPUT)['rows']['all']['storage60']==128,
            'Changed storage or floor controls')
    _,frames=floor.stance.controls()
    shifted=[[floor.reframe(frame,k,ref['oldDepthMm'],ref['newDepthMm']) for frame in group]
             for k,group in zip(ref['storedKg'],frames,strict=True)]
    scores=floor.evaluate(sample,shifted)
    eligible={i for i,v in enumerate(scores) if v[0]==60}
    base,=[r for r in ref['rows'] if r['case']=='trimmed']
    require(floor.summary(scores,set(range(128)))==base['all128'] and
            len({i for i in eligible if not flags[i]})==base['matched']['pass60'],'Changed floor results')
    return flags,eligible


def reserved(folder,ten,paired):
    inputs,sample,storage,scores,pins=independent.prepare(ten,paired)
    baseline=read(independent.OUTPUT)
    clear,check=independent.classifications(folder,inputs,sample)
    require(pins==baseline['sources'] and all(baseline[k]==v for k,v in check.items()) and
            independent.combine(clear,storage,scores)['rows']==baseline['rows'],'Lost independent controls')
    flags=[]
    for start,args in inputs:
        raw=json.loads((folder/f'{start}.json').read_bytes())
        require(len(flags)==start,'Changed batch order')
        flags.extend(flags_by_mesh(record) for record in raw['baseline'])
    eligible={i for i in storage['trimmed'] if scores['trimmed'][i][0]==60}
    require(clear=={i for i,row in enumerate(flags) if not row},'Different geometry')
    return flags,eligible


def sources():
    paths=(floor.OUTPUT,joint.OUTPUT,floor.trim.OUTPUT,independent.OUTPUT,joint.pair.OUTPUT,
           'scripts/nine_contact_groups.py','scripts/nine_holdout_joint.py',
           'scripts/nine_region_joint.py','scripts/nine_trim_stance.py')
    return {k:sha256((ROOT/k).read_bytes()).hexdigest() for k in paths}


def report(turns,survey,cache,folder,ten,paired):
    pin=sources()
    rows=dict(development=summarize(*development(turns,survey,cache)),
              independent=summarize(*reserved(folder,ten,paired)))
    require(pin==sources(),'Changed inputs')
    return dict(sources=pin,rows=rows,poses=60,physicalFit=None,actualPacking=None,
                loadedMotion=None,adjustmentVerified=None,
                scope='Each contact is counted once per drawing. Recovery is an upper bound if all '
                      'named contacts vanished with no new failures. Both other checks must already pass.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('turns','survey','cache','folder','ten','paired','output'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh output path')
    result=report(args.turns,args.survey,args.cache,args.folder,args.ten,args.paired)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(result,stream,allow_nan=False,indent=2)
        stream.write('\n')
    print({k:r['groups'] for k,r in result['rows'].items()})
