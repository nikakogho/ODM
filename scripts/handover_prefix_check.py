"""Ensure observation-window/fault comparisons do not change the physical prefix."""
import numpy as np


def compare(first,second):
    if first['initial']!=second['initial']:raise ValueError('Same complete initial checkpoint required')
    a=[r for r in first['samples'] if r['phase']=='guard'];b=[r for r in second['samples'] if r['phase']=='guard']
    if len(a)<13 or len(a)>len(b):raise ValueError('Complete short observation prefix required')
    for x,y in zip(a,b):
        if x['time']!=y['time'] or not np.array_equal(x['physical'],y['physical']) or any(x[k]!=y[k] for k in ('modes','numerical_defect','projection_work')):raise ValueError('Observation policy must not alter prior physical evolution')
    return dict(exact_prefix_samples=len(a),scope='Bitwise saved physical/clock/ledger prefix equality; supervisor decisions may differ. No physical equivalence claimed after switching.')
