"""Attribute refinement discrepancy using saved physical states and capacitance."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r13_powered_material as m
from simulation.src.odm_sim.r13_reporting import dumps

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('campaign',type=Path); parser.add_argument('--output',type=Path,required=True); args=parser.parse_args()
    if args.output.exists(): raise SystemExit('Refusing to overwrite diagnostic')
    inputs=json.loads((args.campaign/'inputs.json').read_text(encoding='utf-8'))
    report=json.loads((args.campaign/'summary.json').read_text(encoding='utf-8')); rows=[]
    for i,case in enumerate(inputs['cases']):
        coarse,fine=report['rows'][i*3+1:i*3+3]; a=np.array(coarse['final']); b=np.array(fine['final'])
        index=len(a)-len(m.ELECTRICAL_FIELDS)-len(m.POWER_FIELDS)+m.ELECTRICAL_FIELDS.index('ocv')
        c=case['model']['circuit']; capacity=c['battery_capacity_ah']*3600/(c['full_voltage']-c['empty_voltage'])
        delta=.5*capacity*(b[index]-a[index])*(b[index]+a[index])
        total=fine['trace'][-1]['energy_error']-coarse['trace'][-1]['energy_error']
        rows.append({'case':case['name'],'coarse_dt':coarse['dt'],'fine_dt':fine['dt'],
                     'ocv_difference_V':float(b[index]-a[index]),'chemical_energy_difference_J':float(delta),
                     'total_balance_difference_J':total,'remaining_difference_J':float(total-delta)})
    result={'rows':rows,'source_hashes':{name:hashlib.sha256((args.campaign/name).read_bytes()).hexdigest() for name in ('inputs.json','summary.json')},
            'scope':'Saved-state attribution, not proof that all energy discrepancies are charge rounding.'}
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(dumps(result),encoding='utf-8'); print(dumps(result))
