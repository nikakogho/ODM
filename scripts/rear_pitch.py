"""Necessary static depth for the short 60 kg example, in drawing mm.

The lower 16 kg stays centred. Relax the 20 mm midpoint disc in strips
and retain the +/- .02 rad contact setting window of the earlier study.
"""
from functools import lru_cache
from hashlib import sha256
from math import cos, hypot, isfinite
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts import cargo_pitch as cargo

pitch, pb = cargo.pitch, cargo.pb
V = pitch.V


def hashes():
    return {**cargo.hashes(), 'scripts/rear_pitch.py': sha256(Path(__file__).read_bytes()).hexdigest()}


def force_limits(f, hmin, hmax):
    """Enclose the symmetric support equations used in posture_balance.support."""
    # H = vertical gap, D = depth gap, L = length. Both contacts are active.
    # D = h H/(H+a), N = W h/(H+a), L = rest/(1-c/H).
    # L >= H gives L >= rest+c. D <= h then gives the first lower bound on H.
    a = f.weight / f.law.wall_stiffness_n_per_m
    c = f.weight / (2*f.k)
    dx = f.end[0]-f.eye[0]
    rad = (f.rest+c)**2-dx**2-hmax**2
    if not (np.all(hmin > 0) and np.all(hmin <= hmax) and np.all(rad > c*c)):
        raise ValueError('Support interval changed')
    lower = np.sqrt(rad)
    upper = f.rest/(1-c/lower)
    # L decreases with H, while D increases with both h and H.
    dmin = hmin*lower/(lower+a)
    dmax = hmax*upper/(upper+a)
    top = np.sqrt(upper**2-dx**2-dmin**2)
    bottom = np.sqrt((f.rest/(1-c/upper))**2-dx**2-dmax**2)
    if not (np.all(top >= bottom) and np.all(bottom > c)):
        raise ValueError('Invalid vertical gap bounds')
    return f.weight*hmin/(top+a)-1e-8, f.weight*hmax/(bottom+a)+1e-8


def torque_floor(params, steps=4096, strips=128):
    """Return lower pitch cells and a lower bound on required joint torque."""
    f, mid, radius, cap, fraction, neutral, lo, hi = params
    angles = np.linspace(lo, hi, steps+1)
    left, right = angles[:-1, None], angles[1:, None]
    width = right-left
    sn, cs = np.sin(left), np.cos(left)
    # World-space depth offset of the midpoint. For each strip allow the
    # largest favourable vertical offset anywhere in that strip.
    dz = np.linspace(-radius, radius, strips+1)
    closest = np.maximum(0, np.maximum(dz[:-1], -dz[1:]))
    dy = np.sqrt(np.maximum(0, radius**2-closest**2))
    lever = V.sub(mid, f.eye)
    variation = hypot(*lever[1:])*width
    h = f.end[2]-f.law.wall_plane_z_m+lever[1]*sn+lever[2]*cs
    low, high = force_limits(f, h-variation+dz[:-1], h+variation+dz[1:])
    if not (np.all(low > 0) and np.all(high <= cap+1e-7)):
        raise ValueError('Outside original contact bounds')
    arm = -lever[1]*cs+lever[2]*sn+variation+dy
    # Relax negative load differences to zero. The maximum wall moment
    # lies at a force endpoint or the breakpoint of the two difference caps.
    diff = np.maximum(0, -f.law.wall_stiffness_n_per_m*f.span/2*np.sin(left-neutral-.02))

    def wall(normal):
        return normal*arm+np.minimum(fraction*normal, diff)*f.span/2

    knee = np.clip(diff/fraction, low, high)
    best = np.maximum(wall(knee), np.maximum(wall(low), wall(high))).max(axis=1, keepdims=True)
    base = V.sub(V.scale(f.joint, f.upper), f.eye)
    external = best+f.weight*(base[1]*sn+base[2]*cs+hypot(*base[1:])*width)
    return left[:, 0], right[:, 0], -external[:, 0]-1e-7


@lru_cache(maxsize=1)
def _inputs(key):
    ref, = [row for row in cargo.references() if row['kg'] == 60]
    profile, = [p for p in cargo.model.profiles() if p['id'] == 'short']
    with patch.object(cargo.model, 'configuration', cargo.configuration), \
            patch.dict(pitch.bounds.PLAN, midpointRadiusM=cargo.RADIUS_M):
        params = pitch.contact(ref)
    if key != tuple(sorted(hashes().items())):
        raise ValueError('Changed static inputs')
    return ref, profile, params, torque_floor(params)


def necessary(ref, profile, origin, params, cells, ymin, ymax):
    f = params[0]
    left, right, torque = cells
    shift = V.sub(profile[origin], profile['waist'])
    g, mass = ref['gravity'], cargo.BOX['kg']
    if f.kg != 60 or mass != 24 or ref['upperKg'] != 51 or ref['lowerKg'] != 49:
        raise ValueError('Unexpected mass allocation')

    def moment(axis, value):
        return g*(27*f.original[axis]+mass*(value+shift[axis])/1000)

    # At equilibrium S(u-l) = A sin(u)+B cos(u). The previous outer
    # window remains valid since outside it the spring dominates gravity.
    a = moment(1, ymax)
    b_abs = max(abs(moment(2, z)) for z in cargo.BOX['z'])
    limit = pitch.bounds.PLAN['upperWindowRad']
    k, stop, extra = f.jointLaw
    max_lower = max(abs(left[0]), abs(right[-1]))
    if not (0 < moment(1, ymin) <= a < k*cos(max_lower) and max_lower < stop and extra >= 0
            and limit < 1.57 and pitch.bounds.spring(f, limit-max_lower) > hypot(a, b_abs)
            and np.max(abs(torque)) < k*stop):
        raise ValueError('Unverified gravity or joint range')
    # The minimum allowed relative angle q=torque/k is on the linear branch.
    # For fixed l, B=(S(u-l)-A sin u)/cos u increases with u. Its derivative
    # times cos² u is >= k*(cos u+(u-l)sin u)-A >= k*cos l-A > 0.
    # Extra stiffness can only help since |l|<stop and u is positive here.
    q = torque/k
    upper = right+q
    if not (np.all(left+q > 0) and np.all(upper < limit)):
        raise ValueError('Angle sign or range changed')
    numerator = torque-a*np.sin(upper)
    lower_b = numerator/np.where(numerator < 0, np.cos(upper), 1.)
    depth = (float(np.min(lower_b))-moment(2, 0))*1000/(mass*g)
    return dict(origin=origin, minDepthMm=round(depth-.0001, 6))


def limits(ymin=-150, ymax=420):
    if not (isfinite(ymin) and isfinite(ymax) and -150 <= ymin <= ymax <= 420):
        raise ValueError('Height outside original upper-centre envelope')
    ref, profile, params, cells = _inputs(tuple(sorted(hashes().items())))
    return [necessary(ref, profile, origin, params, cells, ymin, ymax) for origin in ('waist', 'hip')]
