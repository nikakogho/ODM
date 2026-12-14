"""Optimistic joint depth moment for three groups of virtual front cells.

Cell endpoints bound the lower corner. On any axis A can sit before B if
low_A + size_A <= high_B. Equality allows touching. Separations for different
pairs and the favourable depth extremes need not occur simultaneously.
"""
from bisect import bisect_right
from functools import lru_cache
from itertools import combinations
from math import isfinite


def _cell(row, pair):
    low, high, mm = (tuple(map(float, row[k])) for k in ('low', 'high', 'mm'))
    if (row['pair'] != pair or any(len(v) != 3 for v in (low, high, mm))
            or not all(map(isfinite, low + high + mm)) or min(mm) <= 0
            or any(not 0 <= h - l <= 1 for l, h in zip(low, high))
            or low[0] < 0 or (not pair and high[0] != 0)):
        raise ValueError('Unexpected front cell')
    # The pair is mirrored about x=0. Both members can clear a centred
    # single laterally iff its half width is no larger than high_x.
    x = high[0] if pair else mm[0] / 2
    return high[2] + mm[2] / 2, x, low[1] + mm[1], high[1], low[2] + mm[2], high[2]


class _Prefix:
    """A bit per electronics cell, with the most valuable cell in the high bit."""
    def __init__(self, values):
        groups = {}
        for i, v in enumerate(values):
            groups[v] = groups.get(v, 0) | (1 << i)
        self.keys = sorted(groups)
        self.masks = [0]
        for v in self.keys:
            self.masks.append(self.masks[-1] | groups[v])

    def through(self, value):
        return self.masks[bisect_right(self.keys, value)]


def solve(motors, electronics, motor_cap, electronics_cap):
    """Return kg mm bounds for each subset in front. Other positions use caps.

    The two singles have the same cell list. A null bound means no admissible
    front combination survived even the pairwise relaxation. A finite answer
    is only an upper bound, never a placement witness.
    """
    motor_cap, electronics_cap = float(motor_cap), float(electronics_cap)
    if not all(map(isfinite, (motor_cap, electronics_cap))):
        raise ValueError('Nonfinite cap')
    singles = sorted(_cell(row, False) for row in electronics)
    pair = sorted((_cell(row, True) for row in motors), reverse=True)
    all_bits = (1 << len(singles)) - 1
    x, y_end, neg_y_start, z_end, neg_z_start = (
        _Prefix(sign * cell[k] for cell in singles)
        for k, sign in ((1, 1), (2, 1), (3, -1), (4, 1), (5, -1)))

    def depth(bits):
        return singles[bits.bit_length() - 1][0]

    # Use tenths of kg so integer and half-mm input depths sum exactly.
    def joint(a, b):
        l, h = sorted((depth(a), depth(b)))
        return 8*l + 12*h

    # Two centred singles can separate only along y or z. Every compatible
    # pair has a separating threshold at the least possible far face of
    # one member. Intersecting both masks with the motor mask preserves
    # the exact pairwise test for all three groups.
    cuts = []
    for end, neg_start in ((y_end, neg_y_start), (z_end, neg_z_start)):
        for t in end.keys:
            a, b = end.through(t), neg_start.through(-t)
            if b:
                cuts.append((joint(a, b), a, b))
    cuts.sort(reverse=True)

    @lru_cache(maxsize=2048)
    def best_two(allowed):
        best = None
        for bound, a, b in cuts:
            if best is not None and bound <= best:
                break
            left, right = a & allowed, b & allowed
            if left and right:
                score = joint(left, right)
                if best is None or score > best:
                    best = score
        return best

    # Compute the two single-plus-motor branches and triple in one pass.
    one = {8: None, 12: None}
    both, triple = best_two(all_bits), None
    if singles:
        top = depth(all_bits)
        for z, far_x, ey, sy, ez, sz in pair:
            base = 28*z
            need_one = any(v is None or base + w*top > v for w, v in one.items())
            need_two = both is not None and (triple is None or base + both > triple)
            if not need_one and not need_two:
                break
            allowed = (x.through(far_x) | y_end.through(sy) | neg_y_start.through(-ey)
                       | z_end.through(sz) | neg_z_start.through(-ez))
            if not allowed:
                continue
            best = depth(allowed)
            if need_one:
                for w, v in one.items():
                    score = base + w*best
                    if v is None or score > v:
                        one[w] = score
            if need_two and (triple is None or base + 20*best > triple):
                value = best_two(allowed)
                if value is not None and (triple is None or base + value > triple):
                    triple = base + value

    groups = ('motor', 'controller', 'other')
    weights = dict(zip(groups, (28, 8, 12)))
    scores = {(): 0., ('motor',): 28*pair[0][0] if pair else None,
              ('controller',): 8*depth(all_bits) if singles else None,
              ('other',): 12*depth(all_bits) if singles else None,
              ('motor', 'controller'): one[8], ('motor', 'other'): one[12],
              ('controller', 'other'): both, groups: triple}
    branches = []
    for size in range(4):
        for front in combinations(groups, size):
            remaining = sum(weights[k]*(motor_cap if k == 'motor' else electronics_cap)
                            for k in groups if k not in front)
            score = scores[front]
            branches.append(dict(front=list(front), possible=score is not None,
                                 bound=None if score is None else (score + remaining)/10))
    return dict(best=max(r['bound'] for r in branches if r['possible']),
                allThreePossible=triple is not None, branches=branches)
