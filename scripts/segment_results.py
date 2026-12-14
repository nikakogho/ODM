"""Reconcile each signed case with its quiet start and its second integration step."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch
from scripts import segment_cases as cases

ROOT = cases.ROOT
PLAN = cases.PLAN


def assess(rows,pair):
    if not all(v.get('execution_completed') for v in rows):
        return 'incomplete'
    if not (pair.get('agreement') and pair.get('same_start') and all(
            v['numerical'] and v.get('audit') and all(v['audit'].values()) for v in rows)):
        return 'unverified'
    if not pair['both_missions_passed']:
        return 'mission'
    if any(v.get('frameError') for v in rows):
        return 'unverified'
    if not pair['meets_share_at_both']:
        return 'contact'
    # matched_start compares against the old 66.743 kg archive. Matched quiet
    # controls and the paired steps are independently required above.
    if not all(all(ok for k,ok in v['checks'].items() if k!='matched_start') for v in rows):
        return 'other'
    return 'met'


def report(folder):
    grid,bases,metadata = cases.inputs()
    if json.loads((folder/'inputs.json').read_bytes())!=metadata:
        raise ValueError('Inputs changed since collection')
    info = cases.inventory.report()
    rows,pairs = [],[]
    for person in PLAN['peopleKg']:
        for label,f in cases.fractions().items():
            data = {}
            for item in grid:
                key,frac,(kg,sign,dt,_,total,*_) = item
                if (person,label)!=(kg,key):
                    continue
                path = folder/cases.filename(item)
                result = json.loads(path.read_bytes()) if path.is_file() else dict(error='Missing result')
                if 'row' in result:
                    v = result['row']
                    if v['kg']!=kg or v['equipment_kg']!=total or frac!=f:
                        raise ValueError('Changed mass')
                data[f,dt,sign] = result
            base = bases[person]
            expected = cases.primary.configuration(base,info['equipmentKg'])
            expected['equipment']['lower_fraction'] = f
            lower = person*PLAN['personLower']+info['scenarios'][label]['otherKg']
            for sign in PLAN['signs']:
                keys = [(f,dt,sign) for dt in PLAN['steps']]
                with patch.object(cases.replay,'allocation',cases.allocation):
                    group = [cases.study.summarize(k,data,base,{}) for k in keys]
                for key,row in zip(keys,group,strict=True):
                    row.update(assignment=label,kg=person)
                    if row.get('execution_completed'):
                        case = data[key]['row']['case']
                        row['timing'] = {field:case.get(field) for field in (
                            'first_sampled_loss_s','first_sensor_fault_s','first_frame_fault_s',
                            'first_over_limit_s','peak_sampled_rad','peak_time_s','through_s')}
                        row['frameError'] = case.get('frame_audit',{}).get('error')
                        row['audit']['only_fraction_changed'] = row['input_hash']==cases.primary.b.digest(expected)
                        row['audit']['segment_sum'] = abs(row['masses']['lower_mass_kg']-lower)<1e-8
                rows.extend(group)
                pair = cases.study.pair(group,[data[k].get('compact') for k in keys])
                status = assess(group,pair)
                pair.update(assignment=label,kg=person,sign=sign,status=status,
                            terminalFaults=[v.get('fault_code') for v in group],
                            frameErrors=[v.get('frameError') for v in group],
                            minimum=[(v.get('support') or {}).get('minimum_share') for v in group])
                pairs.append(pair)
    if len(rows)!=PLAN['cases']:
        raise ValueError('Missing slots')
    return dict(sources=metadata,reducerSha256=sha256(Path(__file__).read_bytes()).hexdigest(),rows=rows,pairs=pairs)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh path')
    result = report(args.folder)
    with args.output.open('x',encoding='utf-8',newline='\n') as f:
        print(json.dumps(result,indent=2,allow_nan=False),file=f)
