"""Check the original active-wall preparation before imposing a registered contact pose."""
import argparse
from hashlib import sha256
import json
from math import atan2
from pathlib import Path
from unittest.mock import patch
from scripts import loaded_body as body

ROOT,b,V,inputs = body.ROOT,body.b,body.V,body.inputs
OUTPUT = 'project/loaded-settle.json'


def hashes():
    return {**body.hashes(),'scripts/loaded_settle.py':sha256(Path(__file__).read_bytes()).hexdigest()}


def attempt(base,cfg,data,i,step):
    cfg = dict(cfg,initialization=dict(cfg['initialization'],settle_dt_s=step))
    props = body.properties(cfg,data,i)
    prepared,scope = body.prepare(base,cfg,data[0],props)
    witness = data[2][i]['attempts']['hip'][-1]
    with scope as calls,patch.object(inputs,'adapt',return_value=prepared):
        dynamic,state,eyes,report = inputs.prepare(*base,cfg)
        kin = V._kinematics(dynamic.i22b.i21.a5b.body,state.body_state_26)
        lower,upper = [2*atan2(kin[k][1],kin[k][0]) for k in ('ql','qu')]
        if not min(calls) or report['ready']!=all(report['initialization_gates'].values()):
            raise ValueError('Invalid preparation check')
        setting = {}
        diagnostic = None
        if report['ready']:
            original = b.rebalance
            def capture(s,kin,target,heights,*,pair,setting):
                nonlocal diagnostic
                diagnostic = dict(normalN=target.normal_n,requiredNm=target.moment_about_com_n_m[0],
                    errorsNm=[b.nominal.span.balanced_sum(s,kin,pair,a,target)[0] for a in (-.02,.02)])
                return original(s,kin,target,heights,pair=pair,setting=setting)
            try:
                with patch.object(b,'rebalance',capture):
                    body.world(cfg,dynamic,state,eyes,setting)
            except ValueError as error:
                if str(error)!='Start outside the existing equilibrium screen' or setting.get('matched') is not False:
                    raise
        result = dict(step=step,properties=props,calls=calls,pointErrorM=prepared[3]['initialPointErrorM'],
                      lower=lower,upper=upper,lowerDelta=lower-witness['lowerPitch'],
                      upperDelta=upper-witness['upperPitch'],ready=report['ready'],setting=setting,
                      diagnostic=diagnostic,gates=report['initialization_gates'],audit=report['initial_audit'],
                      settling={k:v for k,v in report['settling'].items() if k!='samples'})
    return result


def report():
    before = hashes()
    data = body.records()
    base,cfg,_,control = body.control()
    print('Centred control matched',flush=True)
    rows = []
    for step in (.001,.0005):
        for i in (0,1):
            row = attempt(base,cfg,data,i,step)
            print(step,i,row['gates'],flush=True)
            rows.append(row)
    if before!=hashes():
        raise ValueError('Changed inputs')
    return dict(sources=before,control=control,rows=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    result = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(result,indent=2,allow_nan=False),file=stream)
