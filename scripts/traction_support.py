"""Account for historical interface masses and test their effect on a virtual allocation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from scripts import n02_feasibility as early, traction_ledger as ledger

ROOT,read,kg,require = ledger.ROOT,ledger.read,ledger.kg,ledger.require
OLD = 'work/n10-air-package-screen-v2/candidate.json'
PART = 'simulation/configs/n10-ogura-disconnect-comparator.json'
OUTPUT = 'project/traction-support.json'


def trace(before,after,part):
    def index(rows):
        names = {r['name']:r for r in rows}
        require(len(rows)==len(names),'Duplicate inventory name')
        return names
    old,new = index(before),index(after)
    unit = kg(part['original_units']['weight_lb'] * part['conversion']['lb_to_kg'])
    require(unit==part['candidates'][0]['mass_kg'],'Changed unit conversion')
    result = []
    for side in ('left','right'):
        combined = side+'_hub_bearings_disconnect'
        allowance = side+'_interface_support_allowance'
        previous,retained,added = old[combined],new[allowance],new[combined]
        require(previous['group']=='interfaces' and retained['group']=='interface_support'
                and previous['mass_basis']==retained['mass_basis']=='allocated'
                and previous['mass_kg']==retained['mass_kg']==.75
                and added['group']=='interfaces' and added['mass_basis']=='published_comparator'
                and added['mass_kg']==unit and added['source']==part['candidates'][0]['source'],
                'Interface provenance changed')
        result.append(dict(side=side,retainedKg=retained['mass_kg'],addedKg=unit))
        # The old name was reused for a different entry. Undo that rename before comparing.
        new.pop(combined)
        new[combined] = new.pop(allowance)
    require({k:v['mass_kg'] for k,v in old.items()}=={k:v['mass_kg'] for k,v in new.items()},
            'Other masses changed between inventories')
    return result


def report():
    source = read('project/climb-scope.json')['source']
    entries = trace(read(OLD)['components'],read(source)['components'],read(PART))
    prior = read(ledger.OUTPUT)
    require(prior==ledger.report(),'Changed traction ledger')
    old = prior['archived']
    supports = kg(sum(v['retainedKg'] for v in entries))
    bare = kg(sum(v['addedKg'] for v in entries))
    require(kg(supports+bare)==old['interface']['kg'],'Changed interface subtotal')
    # Read only the two archival allocations. No other component is imported.
    allowances = early.inventory(early.Design(architecture='traction_capstan'),2.49)
    require(allowances['disconnects_and_bearings']==supports,'Changed starting allowance')
    rollers = allowances['traction_and_tail_rollers']
    trial = prior['trialKg']
    cases = []
    for gear in prior['cases']:
        for point in gear['endpoints']:
            counted = point['stressSubtotalKg']
            base = kg(counted-old['interface']['kg']+rollers)
            upper = kg(point['upperSubtotalKg']+old['limits']['kg'])
            rows = []
            for split in point['split']:
                fraction = split['lowerFraction']
                space = kg(trial*(1-fraction)-upper)
                require(space==split['withPriorLimitersKg'],'Allocation changed')
                rows.append(dict(lower=fraction,upperSpaceKg=space,
                                 upperSpaceWithBareKg=kg(space-bare)))
            cases.append(dict(family=gear['name'],gearsKg=point['gearsKg'],
                              remainingWithBothKg=kg(trial-base-bare-supports),
                              remainingWithBareKg=kg(trial-base-bare),
                              remainingBeforeInterfaceKg=kg(trial-base),split=rows))
    files = [OLD,source,PART,ledger.OUTPUT,'scripts/n02_feasibility.py',
             'work/n10_disconnect_package_candidate.py','scripts/traction_support.py']
    return dict(sources={f:sha256((ROOT/f).read_bytes()).hexdigest() for f in files},
                entries=entries,bareKg=bare,allowanceKg=supports,rollersKg=rollers,trialKg=trial,
                cases=cases,installedInterfaceKg=None,confirmedOverlapKg=None,totalKg=None,totalUsd=None)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = report()
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(json.dumps(data,indent=2,allow_nan=False),file=stream)
