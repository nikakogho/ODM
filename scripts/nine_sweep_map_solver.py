"""Exact cell counts on a sampled occupancy grid. No inference between poses."""
from math import isfinite, prod


def _largest_component(dims, occupied):
    nx, ny, nz = dims
    remaining = set(range(nx*ny*nz)) - occupied
    largest = 0
    while remaining:
        stack = [remaining.pop()]
        count = 0
        while stack:
            i = stack.pop()
            count += 1
            # Check coordinates before moving to avoid wrapping through a row.
            for stride, size in ((1, nx), (nx, ny), (nx*ny, nz)):
                position = (i // stride) % size
                if position and i-stride in remaining:
                    remaining.remove(i-stride)
                    stack.append(i-stride)
                if position+1 < size and i+stride in remaining:
                    remaining.remove(i+stride)
                    stack.append(i+stride)
        largest = max(largest, count)
    return largest


def solve(dims, blocked, step_mm):
    """Count face-connected space and find largest solid free boxes and cubes.

    Cell (x,y,z) has index x + nx*(y + ny*z). Bounds are half-open.
    Return the lexicographically first (lo, hi) among all maximum placements.
    Ties count those placements including the selected one. An empty free
    set has no placement and null bounds.
    """
    if not isinstance(dims, (tuple, list)) or len(dims) != 3 or any(
            type(v) is not int or v <= 0 for v in dims):
        raise ValueError('Expected three positive integer grid dimensions')
    if type(step_mm) not in (float, int) or not isfinite(step_mm) or step_mm <= 0:
        raise ValueError('Expected positive finite grid spacing in millimetres')
    nx, ny, nz = dims
    total = prod(dims)
    occupied = set()
    if not isinstance(blocked, (tuple, list, set, frozenset, range)):
        raise ValueError('Expected a collection of blocked cell indices')
    for index in blocked:
        if type(index) is not int or not 0 <= index < total or index in occupied:
            raise ValueError('Invalid or repeated blocked cell index')
        occupied.add(index)

    box = dict(cells=0, lo=None, hi=None, ties=0)
    cube = dict(box, sideCells=0)

    def consider(best, lo, hi, cells, placements=1):
        if cells < best['cells']:
            return
        if cells > best['cells']:
            best.update(cells=cells, lo=lo, hi=hi, ties=0)
        elif (lo, hi) < (best['lo'], best['hi']):
            best.update(lo=lo, hi=hi)
        best['ties'] += placements

    # Each possible y-z rectangle defines a row of free x columns.
    # A maximum box occupies a full consecutive run. A cube also needs
    # a square cross-section and can slide along any sufficiently long run.
    rows = [[0]*ny for _ in range(nz)]
    for i in occupied:
        rows[i//(nx*ny)][(i//nx)%ny] |= 1 << (i%nx)
    for z0 in range(nz):
        through = [0]*ny
        for z1 in range(z0+1, nz+1):
            for y in range(ny):
                through[y] |= rows[z1-1][y]
            for y0 in range(ny):
                mask = 0
                for y1 in range(y0+1, ny+1):
                    mask |= through[y1-1]
                    height, depth = y1-y0, z1-z0
                    x0 = 0
                    for x in range(nx+1):
                        if x != nx and not mask & (1 << x):
                            continue
                        width = x-x0
                        if width:
                            lo = [x0, y0, z0]
                            consider(box, lo, [x, y1, z1], width*height*depth)
                            if height == depth and width >= height:
                                consider(cube, lo, [x0+height, y1, z1], height**3,
                                         width-height+1)
                        x0 = x+1
    cube['sideCells'] = cube['hi'][0]-cube['lo'][0] if cube['cells'] else 0
    for shape in (box,cube):
        shape['litres'] = shape['cells'] * step_mm**3 / 1_000_000
    return dict(freeCells=total-len(occupied),
                largestComponentCells=_largest_component(dims, occupied),
                box=box, cube=cube)
