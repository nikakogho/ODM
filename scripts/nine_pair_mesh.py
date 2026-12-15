"""Cache only local candidate triangles for the paired and single waist channels."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from scripts import nine_stagger as previous

c = previous.c
JS = 'scripts/nine_pair_mesh.js'
CACHE = c.ROOT/'tmp/nine-pair-cache'


def sources():
    pin = previous.sources()
    c.require(pin==c.read(previous.OUTPUT)['sources'], 'Changed placement control')
    files = (JS,'scripts/nine_pair_mesh.py',previous.OUTPUT)
    return {**pin, **{p:sha256((c.ROOT/p).read_bytes()).hexdigest() for p in files}}


def inputs():
    groups, counts = previous.inputs()
    c.require(counts==c.read(previous.OUTPUT)['counts'],'Changed sample')
    first, single, _, _, a = c.run.first.batches.frames()
    _, second, b, _ = c.run.second.inputs()
    digest = c.run.first.batches.digest
    for j,group in enumerate(groups):
        base = group['first']+group['second']+group['extra']
        full = a[j*len(first):(j+1)*len(first)]+a[2*len(first):]+b
        c.require(len(full)==len(first)+len(single)+len(second)==7910,'Changed recording counts')
        # Preserve repeated identical poses by multiplicity.
        from collections import Counter
        included = Counter(map(digest,base))
        extra = []
        for q in full:
            k = digest(q)
            if included[k]:
                included[k]-=1
            else:
                extra.append(q)
        c.require(len(base)+len(extra)==len(full),'Previous sample is not a subset')
        groups[j] = dict(base=base,extra=extra)
    return groups


def build():
    pin = sources()
    groups = inputs()
    CACHE.mkdir(exist_ok=True,parents=True)
    def worker(channel):
        n,j = channel
        payload = dict(n=n,**groups[j])
        token = c.run.first.batches.digest([pin,payload])
        metadata = CACHE/(token+'.json')
        file = CACHE/(token+'.bin')
        if metadata.exists():
            result = json.loads(metadata.read_bytes())
        else:
            tmp = file.with_suffix('.part')
            raw = subprocess.check_output(['node',JS],cwd=c.ROOT,text=True,timeout=420,
                  input=json.dumps(dict(**payload,file=str(tmp)),allow_nan=False))
            result = json.loads(raw)
            tmp.replace(file)
            metadata.write_text(raw,encoding='utf8')
        with file.open('rb') as stream:
            c.require(sha256_stream(stream)==result['sha256'] and file.stat().st_size==72*result['count'],
                      'Changed cached surfaces')
        print(n,j,result['prior'],result['count'],flush=True)
        return dict(grid=n,waistIndex=j,file=str(file),**result)
    with ThreadPoolExecutor(max_workers=4) as pool:
        data = list(pool.map(worker,[(n,j) for n in c.GRIDS for j in (0,1)],timeout=480))
    c.require(pin==sources(),'Inputs changed')
    return data


def sha256_stream(stream):
    h = sha256()
    for chunk in iter(lambda:stream.read(1<<20),b''):
        h.update(chunk)
    return h.hexdigest()


if __name__=='__main__':
    build()
