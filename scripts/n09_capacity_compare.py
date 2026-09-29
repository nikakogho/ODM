"""Fixed-protocol end-stop history, event and peak comparisons."""
import copy
import numpy as np


def compare(a,b):
    for r in (a,b):
        if not all(r.get(k) for k in ('completed','passed','sources_unchanged')):raise ValueError('Complete conservative source-frozen cases required')
        times=np.array([v['time_s'] for v in r['frames']])
        if len(times)!=101 or not np.all(np.isfinite(times)) or not np.allclose(times,np.linspace(0.,r['duration_s'],101),atol=1e-12,rtol=0):raise ValueError('Complete common output clock')
    ca,cb=copy.deepcopy(a['input']),copy.deepcopy(b['input']);ca['input']['cable'].pop('cells');cb['input']['cable'].pop('cells')
    if ca!=cb or a['sources']!=b['sources'] or a['duration_s']!=b['duration_s']:raise ValueError('Same physical case and sources required')
    checks={}
    for key,gate,vector,nested in [('endpoint_position_m',.002,True,False),('endpoint_velocity_m_s',.005,True,False),('stop_force_N',2.,False,True),('compression_m',.002,False,True)]:
        def values(r):return np.array([(v['outputs'] if nested else v)[key] for v in r['frames']])
        x,y=values(a),values(b)
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):raise ValueError('Finite histories required')
        error=np.linalg.norm(x-y,axis=1) if vector else abs(x-y)
        limit=gate+.005*np.maximum(abs(x),abs(y)) if key=='stop_force_N' else np.full(len(x),gate)
        checks[key]=dict(maximum=float(max(error)),maximum_budget_ratio=float(max(error/limit)),passed=bool(np.all(error<=limit)))
    for key,gate in [('stop_force_N',2.),('compression_m',.002)]:
        x,y=a['peaks'][key],b['peaks'][key];error=abs(x-y);limit=gate+(.005*max(x,y) if key=='stop_force_N' else 0.)
        checks['peak_'+key]=dict(maximum=error,maximum_budget_ratio=error/limit,passed=error<=limit)
    for name in ('stop_entry','reversal'):
        x=[v['time_s'] for v in a['events'] if v['name']==name];y=[v['time_s'] for v in b['events'] if v['name']==name]
        if len(x)!=1 or len(y)!=1:raise ValueError('Exactly one required transition witness')
        error=abs(x[0]-y[0]);checks[name]=dict(maximum_s=error,maximum_budget_ratio=error/.0001,passed=error<=.0001)
    return dict(passed=all(v['passed'] for v in checks.values()),checks=checks,
        scope='Finite end-stop/reversal component outputs only; not routed mission or hardware end-stop suitability')
