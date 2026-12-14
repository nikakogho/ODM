"""Independent upper bound for any nonoverlapping placement in the rear surface search."""
from itertools import product
import numpy as np
from scripts import rear_search as search

PLANE = -148.
SLOPE = .057
STEP = 8
# One point may lie inside at most one positive-half box.
X = np.arange(2.25,310,STEP)
Y = np.arange(-146.75,420,STEP)


def fixed(items,j):
    front = [v for v in items if v['key'] not in search.KEYS]
    remaining = round(24-sum(v['kg'][j] for v in items),8)
    return sum(v['kg'][j]*(v['centre'][2]+SLOPE*v['centre'][1])
               for v in front)+remaining*(350+SLOPE*420)


def tables(grid,margin,j):
    base = search.reference()
    for key in search.KEYS:
        boxes = [v for v in base if v['key']==key]
        kg = sum(v['kg'][j] for v in boxes)
        v = search.options(grid,boxes,margin)
        top = kg*.5*(v[:,2]+v[:,5]+SLOPE*(v[:,1]+v[:,4]))
        # Sliding a volume back can take its front face to the plane.
        # If already entirely to one side, allow its full score for free.
        free = np.where((v[:,2]<PLANE)&(v[:,5]>PLANE),top-kg*(v[:,5]-PLANE),top)
        lower = float(free.max())
        ix = (top>lower)
        cuts = np.stack([np.searchsorted(axis,v[ix,k],side='right' if k<2 else 'left')
                         for axis,k in ((X,0),(Y,1),(X,3),(Y,4))])
        yield key,lower,top[ix],cuts


def scores(table,prices):
    _,lower,values,(x,y,a,b) = table
    prefix = np.pad(prices,((1,0),(1,0))).cumsum(0).cumsum(1)
    return values-(prefix[a,b]-prefix[x,b]-prefix[a,y]+prefix[x,y])


def certify(grid,margin,j,points):
    costs = np.zeros((len(X),len(Y)))
    for i,k,v in points:
        if v<0 or not np.isfinite(v) or costs[i,k]:
            raise ValueError('Invalid point price')
        costs[i,k] = v
    charged = {}
    for table in tables(grid,margin,j):
        key,lower,_,_ = table
        charged[key] = float(scores(table,costs).max(initial=lower))
    bound = (sum(charged.values())+costs.sum()+fixed(search.reference(),j))/24
    return dict(upper=float(bound+1e-6),groups=charged,points=points)


def optimize(grid,margin,j):
    from scipy.optimize import linprog
    from scipy.sparse import csr_matrix
    data = list(tables(grid,margin,j))
    costs = np.zeros((len(X),len(Y)))
    variables = 4+costs.size
    limits = [v[1] for v in data]
    rows,seen,targets = [],set(),[]
    for _ in range(100):
        old = len(rows)
        for g,table in enumerate(data):
            _,lower,v,cuts = table
            excess = scores(table,costs)-limits[g]
            ids = np.flatnonzero(excess>1e-5)
            if not len(ids):
                continue
            # Add a few separated violations at a time. The final proof does
            # not use solver tolerances or require convergence.
            blocks = 0
            for idx in ids[np.argsort(-excess[ids])]:
                x,y,a,b = cuts[:,idx]
                tag = (g,x,y,a,b,float(v[idx]))
                if tag in seen:
                    continue
                seen.add(tag)
                col = [g]+[4+i*len(Y)+k for i,k in product(range(x,a),range(y,b))]
                rows.append(col)
                targets.append(-v[idx])
                blocks += 1
                if blocks>=12:
                    break
        if len(rows)==old:
            break
        starts = np.cumsum([0]+[len(v) for v in rows])
        mat = csr_matrix((-np.ones(starts[-1]),np.concatenate(rows),starts),shape=(len(rows),variables))
        lp = linprog(np.ones(variables),A_ub=mat,b_ub=targets,
                     bounds=[(t[1],None) for t in data]+[(0,None)]*costs.size,method='highs')
        if not lp.success:
            raise ValueError(lp.message)
        limits = lp.x[:4]
        costs = lp.x[4:].reshape(costs.shape)
    points = [[int(i),int(k),round(float(costs[i,k]),7)] for i,k in zip(*np.where(costs>1e-7))]
    return certify(grid,margin,j,points)
