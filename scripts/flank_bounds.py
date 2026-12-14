"""Allow boxes anywhere alongside the torso. Retain conflicts at shared points."""
from itertools import permutations
from math import fsum
from scripts import lateral_bounds as old,flank_maps as maps

# Cell lower corners in the positive half of the torso frame. These were
# chosen after inspecting the forward extremes. Any points give valid
# inequalities. They only improve the bound if multiple groups need them.
POINTS = [((222,354,-112),(1,2,5,6)),((23,139,210),(0,8,9))]


def placements(item,prefix):
    pair = len(item['indices'])==2
    result = []
    for x,y,z in sorted(set(permutations(item['dims']))):
        # The older function anchors the top and front at y=420, z=350.
        # Growing the map backwards preserves both coordinates.
        for candidate in old.possible(prefix,(x if pair else x/2,y,z),1,pair):
            result.append(dict(mm=[x,y,z],y=candidate['y'],z=candidate['z']))
    if not result:
        raise ValueError('No possible placement for group '+str(item['id']))
    return result


def options(items,prefix):
    seen = {}
    for item in items:
        key = (len(item['indices']),item['dims'])
        if key not in seen:
            seen[key] = placements(item,prefix)
        yield seen[key]


def charge(rows):
    # At most one group's interior may contain this point. Grant that
    # privilege to whichever group stands to gain the largest mass moment.
    losses = [max(0,v['best']-v['without'])*v['kg'] for v in rows]
    return fsum(losses)-max(losses)


def envelope(grid,half,scale=1.):
    if grid.shape!=maps.SHAPE or not 0<half<=grid.shape[0]:
        raise ValueError('Changed volume')
    if scale not in (1.,.95,.9):
        raise ValueError('Unknown size comparison')
    items = old.search.inventory()
    for item in items:
        item['dims'] = tuple(scale*v for v in item['dims'])
    prefix = old.integrals(grid[:half])
    groups = []
    for item,choices in zip(items,options(items,prefix),strict=True):
        bounds = {k:[min(t[k][0] for t in choices),max(t[k][1] for t in choices)] for k in ('y','z')}
        groups.append(dict(group=item['id'],kg=item['kg'],orientations=choices,**bounds))
    used,charges = set(),[]
    for point,ids in POINTS:
        x,y,z = point
        if x>=half:
            continue
        if used.intersection(ids):
            raise ValueError('Double counting')
        used.update(ids)
        # Add one occupied cell to the integral image. A placement
        # missing the point cannot contain that whole cell.
        tail = prefix[x+1:,y+151:,z+421:]
        tail += 1
        rows = []
        for i,choices in zip(ids,options([items[i] for i in ids],prefix),strict=True):
            rows.append(dict(group=i,kg=items[i]['kg'],best=groups[i]['z'][1],
                             without=max(t['z'][1] for t in choices)))
        tail -= 1
        charges.append(dict(point=[v+.5 for v in point],rows=rows,lossKgMm=charge(rows)))
    kg = fsum(v['kg'] for v in groups)
    coords = {k:[fsum(t['kg']*t[k][j] for t in groups)/kg for j in (0,1)] for k in ('y','z')}
    initial = coords['z'][1]
    coords['z'][1] -= fsum(row['lossKgMm'] for row in charges)/kg
    return dict(kg=kg,width=2*half,scale=scale,groups=groups,individualMax=initial,conflicts=charges,**coords)
