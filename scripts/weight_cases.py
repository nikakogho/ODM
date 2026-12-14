"""Reweight archived volume bounds without moving mass between body segments."""
from hashlib import sha256
from math import fsum
from scripts import pair_report as pairs, pack_uncertainty as earlier

prior,ROOT = pairs.prior,pairs.ROOT
pitch = prior.pitch
# The two caliper groups share one uncertain mass estimate. The two
# electrical allowances have different evidence and vary separately.
LABELS = ('motor','gear','limiter','drum','disc','caliper','battery',
          'esc_cooling','wiring_sensors_contactors_remote')
IDS = ((0,),(1,),(2,),(3,),(4,),(5,6),(7,),(8,),(9,))
STRESS = tuple(sorted({0.,*(s*t for s in (-1,1) for t in earlier.STRESS)}))


def hashes():
    return {**pairs.hashes(),**{k:sha256((ROOT/k).read_bytes()).hexdigest()
            for k in ('scripts/weight_cases.py','scripts/pack_uncertainty.py',pairs.OUTPUT,pairs.PROOF)}}


def sources():
    runs = pitch.m.read(prior.OUTPUT)
    mesh = pitch.m.read(pairs.OUTPUT)
    if (mesh['sources']!=pairs.hashes() or runs['sources']!=prior.hashes()
        or mesh['proofSha']!=sha256((ROOT/pairs.PROOF).read_bytes()).hexdigest()):
        raise ValueError('Changed clearance results')
    groups = prior.bounds.old.search.inventory()
    rows = prior.bounds.old.search.volume.entries()
    for name,ids in zip(LABELS,IDS,strict=True):
        def key(row):
            return row['name'] if row['group']=='electrical' else row['group']
        indices = sorted(i for j in ids for i in groups[j]['indices'])
        if indices!=[i for i,v in enumerate(rows) if key(v)==name]:
            raise ValueError('Changed categories')
    if [g['kg'] for g in groups]!=[t['kg'] for t in runs['cases']['wide']['groups']]:
        raise ValueError('Changed mass ledger')
    return runs['cases'],mesh


def designs(runs,mesh):
    # Only one category is resized. The forward battery and rear battery
    # cases are distinct and may change order when weights change.
    yield 'original',[(runs['wide'],(),{})]
    for name in ('five','ten'):
        for label,ids in zip(LABELS,IDS,strict=True):
            key = ids[0]
            caps = {key:-85} if key in (1,2,7) else {}
            regions = [(runs[name],ids,caps)]
            if key==7 and name=='ten':
                b = mesh['battery']
                regions.append((runs[name],ids,{0:b['motorUpperMm'],7:b['upperMm'],8:0,9:0}))
            yield label+'-'+name,regions


def masses(base,changes):
    if set(changes)-set(LABELS) or any(abs(q)>.25 for q in changes.values()):
        raise ValueError('Outside mass study')
    return [base['groups'][i]['kg']*(1+changes.get(label,0))
            for label,ids in zip(LABELS,IDS,strict=True) for i in ids]


def envelope(base,regions,weights):
    def region(alt,ids,caps):
        rows = [b if i in ids else a for i,(a,b) in enumerate(zip(base['groups'],alt['groups'],strict=True))]
        kg = fsum(weights)
        def moment(axis,j):
            return fsum(t[axis][j]*w for t,w in zip(rows,weights,strict=True))
        peak = [min(r['z'][1],caps.get(i,350)) for i,r in enumerate(rows)]
        forward = fsum(w*z for w,z in zip(weights,peak,strict=True))
        penalties = []
        used = set()
        for a,b in zip(base['conflicts'],alt['conflicts'],strict=True):
            if a['point']!=b['point']:
                raise ValueError('Unmatched shared points')
            losses = []
            for u,v in zip(a['rows'],b['rows'],strict=True):
                i = u['group']
                if i!=v['group'] or i in used:
                    raise ValueError('Double counting a conflict')
                used.add(i)
                other = (v if i in ids else u)['without']
                losses.append(weights[i]*max(0,peak[i]-other))
            penalties.append(fsum(losses)-max(losses))
        zmax = (forward-fsum(penalties))/kg
        return dict(kg=kg,y=[moment('y',0)/kg,moment('y',1)/kg],z=[moment('z',0)/kg,zmax],
                    penaltiesKgMm=penalties)
    return max((region(*args) for args in regions),key=lambda t:t['z'][1])


def reference(ref,kg):
    # Retain the nominal support geometry, including its line length and
    # contact-adjustment window. The archived matched flag belongs to
    # that control alone. Never assume a new equilibrium was found.
    return {**ref,'upperKg':.45*ref['kg']+kg}
