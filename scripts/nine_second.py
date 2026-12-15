"""Replay the second recorded climb. Retain its single waist estimate separately."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic

from scripts import nine_clip as first

ROOT, read, require = first.ROOT, first.read, first.require
motion, batches = first.motion, first.batches
CLIP = '01_04'
OUTPUT = 'project/nine-second.json'


def sources():
    require(first.sources()==read(first.OUTPUT)['sources'],'Changed first recording')
    files = ['scripts/nine_second.py',first.OUTPUT]
    return {**first.sources(),**{k:sha256((ROOT/k).read_bytes()).hexdigest() for k in files}}


def inputs():
    counts,rows = motion.markers.run.frames()
    require(counts==read('project/pack-frames.json')['schedule'],'Changed frame counts')
    require(set(counts)=={batches.CLIP,CLIP} and counts[CLIP]['incomplete']==116,'Changed coverage')
    prefix = [q for c,i,q in rows if c==batches.CLIP and i%12==0]
    times = [i for c,i,q in rows if c==CLIP]
    poses = [q for c,i,q in rows if c==CLIP]
    sampled = [j for j,t in enumerate(times) if t%12==0]
    require(len(prefix)==313 and len(times)==4182 and times==sorted(set(times)) and
            len(sampled)==349 and times[-1]<4298,'Changed recording times')
    return prefix,times,poses,sampled


def controls(data,first_count,sampled):
    first_study = read(first.OUTPUT)
    first_rows = motion.summarize(data,range(first_count))
    for mode in motion.MODES:
        old = first_study['matched']['agreement'][mode]
        require(first_study['originalOnly'][mode]['either']==0 and
                first_rows[mode]['both']==read(first.axes.OUTPUT)['scheduled']['original'][mode]['both']
                and first_rows[mode]['either']<=old['originalBoth'],'Changed first recording sample')
    selection = list(range(first_count))+[j+first_count for j in sampled]
    combined = motion.summarize(data,selection)
    require(combined==read(motion.OUTPUT)['scheduled'],'Changed scheduled crossings')
    return first_rows


def assemble():
    start = monotonic()
    pin = sources()
    prefix,times,poses,sampled = inputs()
    offset = len(prefix)
    frames = prefix+poses
    test = list(range(offset))+[offset+i for i in sampled]
    data = batches.evaluate(frames,[test],pin,start+590)
    control = controls(data,offset,sampled)
    print('Recovered both recordings on the original schedule',flush=True)
    groups = sorted(set(range(len(frames)))-set(test))
    chunks = [groups[i:i+420] for i in range(0,len(groups),420)]
    rest = batches.evaluate(frames,chunks,pin,start+590)
    for k,v in data.items():
        v.update(rest[k])
        require(set(v)==set(range(len(frames))),'Incomplete replay')
    require(pin==sources(),'Inputs changed')
    print(f'Checked second recording in {monotonic()-start:.1f}s',flush=True)
    return control,times,offset,data


def report():
    pin = sources()
    control,times,offset,data = assemble()
    scheduled = [i+offset for i,t in enumerate(times) if t%12==0]
    between = [i+offset for i,t in enumerate(times) if t%12!=0]
    full = motion.summarize(data,range(offset,offset+len(times)))
    agreement = first.compare(data,times,[offset],motion.IDS)
    sample = motion.summarize(data,scheduled)
    extra = motion.summarize(data,between)
    for mode in motion.MODES:
        require(full[mode]['both']==agreement[mode]['consistent']['drawings']==
                sample[mode]['both']+extra[mode]['both'] and
                sample[mode]['both']==agreement[mode]['consistent']['sampled'],'Broken partition')
    require(pin==sources(),'Sources changed')
    return dict(sources=pin,clip=CLIP,totalTimes=4298,incomplete=116,firstScheduled=control,
                scheduled=sample,between=extra,full=full,agreement=agreement,
                fourthMarker=None,loadedMotion=None,fitVerified=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    result = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        stream.write(result+'\n')
