"""Save the prior full matched sample locally, with its rebalanced torso frames."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import nine_bend_trade as trade

replay,b,require = trade.replay,trade.b,trade.require
prior,screen,study = replay.prior,replay.screen,replay.study


def sources():
    pin = trade.sources()
    require(pin==b.read(trade.OUTPUT)['sources'],'Changed bend comparison')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (trade.OUTPUT,'scripts/nine_split_inputs.py')}}


def generate(folder,grip):
    pin = sources()
    folder.mkdir()
    baseline = b.read(trade.OUTPUT)
    coverage,rows = study.read(grip)
    eyes,ends,groups,radius = prior.inputs()
    require(replay.cases.augment(groups)==coverage,'Different recording')
    files = {}
    for case in prior.d.prepare():
        shape,base = case[:2]
        kg = base.kg
        def select(table):
            row, = [r for r in table if (r['kg'],r['shape'])==(kg,shape)]
            return row
        control = select(baseline['results'])
        info,trial = replay.refit(case,eyes,ends,baseline['via'])
        require(json.loads(json.dumps(info))==control['geometry'],'Changed balance')
        payload = dict(kg=kg,id=shape,trial=trial,radius=radius,groups=screen.matched(select(rows),groups))
        path = folder/f'{shape}-{kg}.json'
        with path.open('x',encoding='utf8') as stream:
            json.dump(payload,stream,allow_nan=False,separators=(',',':'))
        files[path.name] = sha256(path.read_bytes()).hexdigest()
        print(path.name,flush=True)
    require(len(files)==9 and sources()==pin,'Incomplete cases')
    (folder/'identity.json').write_text(json.dumps(dict(sources=pin,files=files)),encoding='utf8')


def load(folder):
    manifest = b.read(folder/'identity.json')
    require(manifest['sources']==sources(),'Stale inputs')
    files = []
    for name,digest in manifest['files'].items():
        raw = (folder/name).read_bytes()
        require(sha256(raw).hexdigest()==digest,'Changed sample')
        files.append(raw)
    require(len(files)==9,'Missing cases')
    return files


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--grip',type=Path,required=True)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    generate(args.folder,args.grip)
