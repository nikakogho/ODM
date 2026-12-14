"""Reconcile wearable equipment scenarios without assigning masses to unresolved items."""
import argparse
from collections import Counter
import json
from math import fsum, isclose
from pathlib import Path

from scripts import climb_scope, mass_bridge, site_boundary

ROOT = climb_scope.ROOT
DRIVE, POWER = site_boundary.DRIVE, site_boundary.POWER
PEOPLE = (60, 90, 120)
FILES = {'scope':'project/climb-scope.json', 'oldBoundary':'project/site-boundary.json',
         'ledger':'project/mass-bridge.json', 'owned':'project/mass-evidence.json',
         'simulation':'project/body-balance.json'}


def kg(value):
    return round(value, 9)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def lines(rows):
    """Count the archived group entries exactly once, including every proxy copy."""
    groups = {'motor':'Motor family','gear':'Drive class','limiter':'Limiter proxy',
              'drum':'Drum estimate','disc':'Disc estimate','caliper':'Caliper class',
              'battery':'Power allowance','esc_cooling':'Controller and cooling allowance',
              'wiring_sensors_contactors_remote':'Other electrical allowance'}
    selected = {name:[] for name in groups}
    for row in rows:
        g = row['group']
        if g not in climb_scope.GROUPS[DRIVE] | climb_scope.GROUPS[POWER]:
            continue
        key = row['name'] if g=='electrical' else g
        require(key in selected and row['owner']=='equipment','Unreviewed group')
        selected[key].append(row)
    result = []
    for key,items in selected.items():
        require(items and len({(v['mass_kg'],v['mass_basis']) for v in items})==1,
                'Mixed or missing mass proxy')
        entry = items[0]
        result.append(dict(label=groups[key], group=DRIVE if entry['group'] in climb_scope.GROUPS[DRIVE] else POWER,
                           qty=len(items), unitKg=kg(entry['mass_kg']), kg=kg(fsum(v['mass_kg'] for v in items)),
                           basis=entry['mass_basis']))
    return result


def owned_check(owned, inventory, pair):
    def quantities(items):
        return Counter((r['name'],r['qty']) for r in items)
    items = owned['items']
    require(quantities(items)==quantities(inventory),'Order quantities changed')
    require(owned['measuredTotalKg'] is None and all(v['measuredUnitKg'] is None for v in items),
            'New measurements require a fresh reconciliation')
    motor, = [r for r in items if r['name']=='Flipsky 63100 140KV']
    require(pair['label']=='Motor family' and motor['qty']==pair['qty']
            and pair['unitKg']==motor['referenceUnitKg'] and pair['kg']==owned['modelMotorPairKg'],
            'Motor allocation mismatch')
    return dict(asOf=owned['asOf'],units=sum(v['qty'] for v in items),measuredUnits=0,
                motorReferenceAlreadyIncludedKg=pair['kg'],measuredTotalKg=None)


def totals(mass):
    return [dict(personKg=v, equipmentKg=mass, combinedKg=kg(v+mass) if mass is not None else None)
            for v in PEOPLE]


def report():
    docs = {k:climb_scope.read(v) for k,v in FILES.items()}
    raw = mass_bridge.read_sources()
    rows = raw['inventory']['components']
    ledger = mass_bridge.reconcile(raw)
    require(ledger==docs['ledger'],'Original ledger mismatch')
    scope = climb_scope.compare(rows,ledger)
    require(scope==docs['scope'],'Retained scope mismatch')
    boundary = site_boundary.compare(scope)
    require(boundary==docs['oldBoundary'],'Historical site partition mismatch')
    comparison = boundary['comparisonKg']
    require(comparison in [v['equipmentKg'] for v in ledger['scenarios']],'Missing comparison')
    groups = {g['name']:g for g in scope['carrierGroups']}
    entries = lines(rows)
    for key in (DRIVE,POWER):
        selected = [e for e in entries if e['group']==key]
        require(sum(v['qty'] for v in selected)==groups[key]['rows']
                and isclose(fsum(v['kg'] for v in selected),groups[key]['kg'],rel_tol=0,abs_tol=2e-9),
                'Quantity or subtotal mismatch')
    allowed = [r for r in boundary['scenarios'] if {DRIVE,POWER} <= set(r['carriedGroups'])]
    require(len(allowed)==1 and not allowed[0]['siteGroups']
            and scope['retainedKg']==allowed[0]['carriedKg'],'Unexpected site credit')
    bundled = kg(groups[DRIVE]['kg'] + groups[POWER]['kg'])
    retained = scope['retainedKg']
    residual = kg(retained-bundled)
    harness,line = scope['harnessKg'],scope['variableLineKg']
    controls = [r for r in docs['simulation']['rows'] if r['sign']==0]
    require(sorted(r['kg'] for r in controls)==list(range(60,121,10))
            and all(isclose(r['reference']['masses']['total_mass_kg']-r['kg'],scope['originalKg'],
                            rel_tol=0,abs_tol=1e-8) for r in controls),'Simulation comparison changed')
    owned = docs['owned']
    evidence = owned_check(owned,climb_scope.read(owned['inventorySource'])['inventory'],entries[0])
    scenarios = dict(historicalTrial=totals(comparison), retained=totals(retained),
                     historicalSimulation=totals(scope['originalKg']), actual=totals(None))
    return dict(scope='Drive and power travel with the person. Archived groups are estimates only.',
                sources=FILES,componentDigest=scope['componentDigest'],owned=evidence,
                driveKg=groups[DRIVE]['kg'],powerKg=groups[POWER]['kg'],driveAndPowerKg=bundled,
                driveAndPowerEntries=entries,otherRetainedKg=residual,harnessAllowanceKg=harness,
                lineAllowanceKg=line,otherCarrierKg=kg(residual-harness-line),retainedKg=retained,
                historicalComparisonKg=comparison, gapAboveComparisonKg=kg(retained-comparison),
                differenceAfterDriveAndPowerKg=kg(comparison-bundled),
                differenceAfterHarnessAndLineKg=kg(comparison-bundled-harness-line),
                scenarios=scenarios,wearableKg=None,siteKg=None,
                unresolved=['Current drive and energy inventory and measured masses',
                            'Electronics bundles and potential overlap with owned items',
                            'Current body interface and additional contact equipment',
                            'Replacement preattached connection, independent restraint and site provision',
                            'Travelling line fraction and site versus carried allocation for other functions',
                            'Mass distribution and centre of mass'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    data = json.dumps(report(),indent=2,allow_nan=False)
    with args.output.open('x',encoding='utf-8',newline='\n') as stream:
        print(data,file=stream)
