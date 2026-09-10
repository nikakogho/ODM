"""Explain the unchanged mesh gate; never reinterpret its pass/fail result."""
import argparse,json
from pathlib import Path
import numpy as np


def diagnose(a,b):
    rows=[]
    for key in ('q','v'):
        values=[];names=None
        for report in (a,b):
            m=report['model']['mechanical'];s=report['final_state']['hybrid']['drive'];n=m['cells'];tail=len(s[key])-2
            labels=['chassis_x','chassis_y','chassis_z','chassis_rot_x','chassis_rot_y','chassis_rot_z','payout_length']
            indices=list(range(7))
            extra=list(range(7+3*n,tail));labels += [f'body_coordinate_{i}' for i in range(len(extra))]+['motor_angle','gear_angle'];indices +=extra+[tail,tail+1]
            if names is not None and names!=labels:raise ValueError('Matching body layout required')
            names=labels;values.append(np.array(s[key])[indices])
        for name,x,y in zip(names,*values):rows.append(dict(quantity=name if key=='q' else name+'_rate',coarse=float(x),fine=float(y),absolute_error=float(abs(x-y))))
    return dict(coordinates=rows,largest=sorted(rows,key=lambda r:r['absolute_error'],reverse=True)[:5],scope='Diagnostic decomposition only; original numerical gates remain unchanged')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('coarse',type=Path);p.add_argument('fine',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    result=diagnose(*[json.loads(path.read_text()) for path in (a.coarse,a.fine)]);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result['largest'])
