"""Change only the reported sole location in two paired virtual returns."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from scripts import nine_recovery as recovery, nine_stance_cases as stance

s,b,f,require = recovery.s,recovery.b,recovery.f,recovery.require
BIASES = (-2,2)
CASES = ((60,'original'),(120,'earlier'))


def sources():
    pin = recovery.sources()
    require(b.read(recovery.OUTPUT)['sources']==pin,'Changed recovery study')
    return {**pin,**{k:sha256((b.ROOT/k).read_bytes()).hexdigest()
                     for k in (recovery.OUTPUT,'scripts/nine_bias_cases.py')}}


def jobs():
    return [(pair,row,bias) for pair,row in s.baselines()
            if (pair['kg'],pair['name']) in CASES for bias in BIASES]


def execute(args):
    folder,pair,row,bias = args
    solve = s.solve
    observed = []
    def offset(m,cfg,location):
        observed.append(location)
        return solve(m,cfg,location+bias/1000)
    path = folder/str(bias)
    with patch.object(s,'solve',offset):
        stance.execute((path,pair,row))
    result = b.read(f.filename(path,s.case(pair,row)))
    require(observed==[result['observed']['location']],'Change must affect only one reading')
    print('bias mm',bias,result['job'],result['trip']['trace'][-1]['loadN'],flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    args = parser.parse_args()
    pin = sources()
    args.folder.mkdir()
    for bias in BIASES:
        (args.folder/str(bias)).mkdir()
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(execute,[(args.folder,*item) for item in jobs()],timeout=600))
    require(pin==sources(),'Inputs changed')
    (args.folder/'identity.json').write_text(json.dumps(pin),encoding='utf8')
