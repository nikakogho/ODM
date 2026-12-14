"""Compare original and extra virtual sizes on two recorded climbs, with one standing choice."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from scripts import clip_run

ROOT, menu = clip_run.ROOT, clip_run.fallback.menu
METRICS = ('path','edge')
EPS = menu.EPS


def hashes():
    return {**clip_run.hashes(),'scripts/path_clips.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def status(row,stat='v'):
    changes = [row[k]['next'][stat]-row[k]['base'][stat] for k in METRICS]
    if max(changes)<-EPS:
        return 'better'
    if min(changes)>EPS:
        return 'worse'
    if max(changes)>EPS:
        return 'mixed'
    return 'tieOrNoLoss'


def outcomes(rows,stat='v'):
    c = Counter(status(r,stat) for r in rows)
    return dict(n=len(rows),bothBetter=c['better'],eitherWorse=c['worse']+c['mixed'],
                bothWorse=c['worse'],tieOrNoLoss=c['tieOrNoLoss'])


def improves(row,stat='v'):
    return status(row,stat)=='better'


def loses(row,stat='v'):
    return status(row,stat) in ('worse','mixed')


def names(items):
    return dict(sorted(Counter(items).items()))


def stats(v):
    return menu.stats(menu.np.asarray(v))


def summarize_segment(rows):
    if len({r['n'] for r in rows})!=1:
        raise ValueError('Mismatched sample counts')
    segment = dict(times=rows[0]['n'],peak=outcomes(rows),timeP95=outcomes(rows,'p95'),
                   peakLossButP95Gain=sum(loses(r) and improves(r,'p95') for r in rows),
                   peakGainButP95Loss=sum(improves(r) and loses(r,'p95') for r in rows))
    for k in METRICS:
        data = [r[k] for r in rows]
        before,after = ([r[which]['v'] for r in data] for which in ('base','next'))
        diff = [b-a for a,b in zip(before,after,strict=True)]
        group = segment[k] = dict(before=stats(before),after=stats(after),lowerBound=stats([r['floor'] for r in data]),
                                  peakIncreased=sum(v>EPS for v in diff),peakDecreased=sum(v<-EPS for v in diff),
                                  changeRange=[round(min(diff),5),round(max(diff),5)])
        for key in ('base','next'):
            group[key] = {attr:names(r[key][attr] for r in data) for attr in ('panel','group','sign')}
        group['worseBySign'] = names(r['next']['sign'] for r in data if r['next']['v']>r['base']['v']+EPS)
        group['worseByPanel'] = names(r['next']['panel'] for r in data if r['next']['v']>r['base']['v']+EPS)
    return segment


def paired(rows,clips):
    result = dict(library=outcomes([r['representative'] for r in rows]),
                  pooled=summarize_segment([r['all'] for r in rows]),
                  clips={c:summarize_segment([r['clips'][c] for r in rows]) for c in clips})
    paired = result['paired'] = dict(
        libraryGainToLoss=sum(improves(r['representative']) and loses(r['all']) for r in rows),
        libraryLossToGain=sum(loses(r['representative']) and improves(r['all']) for r in rows),
        gainBothClips=sum(all(improves(r['clips'][c]) for c in clips) for r in rows),
        lossBothClips=sum(all(loses(r['clips'][c]) for c in clips) for r in rows),
        lossEitherClip=sum(any(loses(r['clips'][c]) for c in clips) for r in rows),
        pooledGainWithClipLoss=sum(improves(r['all']) and any(loses(r['clips'][c]) for c in clips) for r in rows),
        consistentGain=sum(all(improves(r['clips'][c],s) for c in clips for s in ('v','p95')) for r in rows))
    if paired['gainBothClips']+paired['lossEitherClip']>len(rows):
        raise ValueError('Inconsistent group intersection')
    return result


def summarize(data):
    before,counts,groups = data
    if before!=clip_run.hashes() or len(counts)!=2 or set(groups)!=set(clip_run.GROUPS):
        raise ValueError('Stale replay')
    old = json.loads((ROOT/'project/path-fallback.json').read_bytes())['half20Axis']['ends']
    out = dict(sources=hashes(),schedule=counts,n=old['switched'])
    for key,rows in groups.items():
        for r in rows:
            if (r['choice']['extra']!=clip_run.GROUPS[key] or not improves(r['standing']) or
                    r['representative']['n']!=16 or r['all']['n']!=662 or
                    any(r['clips'][c]['n']!=v['kept'] for c,v in counts.items())):
                raise ValueError('Invalid replay')
            for k in METRICS:
                for which in ('base','next'):
                    if r['all'][k][which]['v']!=max(r['clips'][c][k][which]['v'] for c in counts):
                        raise ValueError('Pooled extreme mismatch')
        section = out[key] = paired(rows,counts)
        if any(section['library'][name]!=v for name,v in old['motion']['byDirection'][key].items()):
            raise ValueError('Representative comparison changed')
    flat = [r for rows in groups.values() for r in rows]
    if len(flat)!=out['n']:
        raise ValueError('Incomplete group')
    out['combined'] = paired(flat,counts)
    return out


def report():
    before = hashes()
    out = summarize(clip_run.compute())
    if hashes()!=before:
        raise ValueError('Changed sources')
    return out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new destination')
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
