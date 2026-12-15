"""Exact whole-cell storage bounds in a sampled rectangular grid."""
from math import isfinite, prod


def _longest_run(bits):
    """Lowest start and length of a longest consecutive run of set bits."""
    width = 0
    while bits:
        starts = bits
        bits &= bits >> 1
        width += 1
    return (starts & -starts).bit_length()-1, width


def _largest(rows, ny, nz, offset=0, centred=False):
    # For each z slab, intersect the free x columns on each y row. Any
    # rectangular box with given y,z extents can use at most one x run.
    # Taking the longest run for every rectangle is therefore exact.
    best = None
    runs = {}
    for z0 in range(nz):
        through = rows[z0].copy()
        for z1 in range(z0+1,nz+1):
            if z1 > z0+1:
                for y in range(ny):
                    through[y] &= rows[z1-1][y]
            if centred and z0+z1 != nz:
                continue
            for y0 in range(ny):
                bits = through[y0]
                for y1 in range(y0+1,ny+1):
                    bits &= through[y1-1]
                    if not bits:
                        break
                    if centred and y0+y1 != ny:
                        continue
                    if bits not in runs:
                        runs[bits] = _longest_run(bits)
                    start, width = runs[bits]
                    volume = (y1-y0)*(z1-z0)*width
                    if best is None or volume >= -best[0]:
                        x0 = start+offset
                        candidate = (-volume, [x0,y0,z0], [x0+width,y1,z1])
                        if best is None or candidate < best:
                            best = candidate
    if best is None:
        return None
    neg_cells, lo, hi = best
    return dict(lo=lo, hi=hi, cells=-neg_cells)


def solve(dims, blocked, step_mm):
    """Return rectangular placements in global, half-open cell coordinates.

    A reflected pair has equal volumes and opposite offsets from the grid
    centre. The lateral case also centres each member in y and z. The
    independent upper bound drops both restrictions and permits an empty
    side. Resolve ties by (lo, hi) on the lower-x member, or on each member
    separately for the independent bound. Faces may touch.
    """
    if not isinstance(dims,(list,tuple)) or len(dims)!=3 or any(
            type(v) is not int or v<=0 for v in dims) or dims[0]%2:
        raise ValueError('Expected three positive integer dimensions with even x count')
    if type(step_mm) not in (int,float) or not isfinite(step_mm) or step_mm<=0:
        raise ValueError('Expected a positive finite cell spacing in mm')
    if not isinstance(blocked,(list,tuple,set,frozenset,range)):
        raise ValueError('Expected a collection of blocked cell indices')
    nx,ny,nz = dims
    size, half = prod(dims), nx//2
    full = (1<<half)-1
    left, right, joint = ([[full]*ny for _ in range(nz)] for _ in range(3))
    seen = set()
    for i in blocked:
        if type(i) is not int or not 0<=i<size or i in seen:
            raise ValueError('Invalid or duplicate blocked index')
        seen.add(i)
        z, rem = divmod(i, nx*ny)
        y, x = divmod(rem, nx)
        if x < half:
            left[z][y] &= ~(1<<x)
        else:
            right[z][y] &= ~(1<<(x-half))
            x,y,z = nx-1-x,ny-1-y,nz-1-z
        # A cell in the left half is usable for the pair only when both
        # it and its central reflection are free.
        joint[z][y] &= ~(1<<x)

    def summary(boxes):
        cells = sum(b['cells'] for b in boxes)
        return dict(cells=cells,litres=cells*step_mm**3/1_000_000,boxes=boxes)

    def pair(centred):
        first = _largest(joint,ny,nz,centred=centred)
        if first is None:
            return summary([])
        # When lo+hi equals the grid dimension in y and z, the central
        # reflection and the x-only reflection give exactly the same box.
        second = dict(lo=[n-h for n,h in zip(dims,first['hi'],strict=True)],
                      hi=[n-l for n,l in zip(dims,first['lo'],strict=True)],
                      cells=first['cells'])
        return summary([first,second])

    independent = [_largest(left,ny,nz), _largest(right,ny,nz,offset=half)]
    return dict(reflected=pair(False),lateral=pair(True),
                independent=summary([b for b in independent if b is not None]))
