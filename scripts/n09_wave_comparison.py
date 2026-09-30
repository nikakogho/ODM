"""Map complete supported wave diagnostics to the existing strict comparator.

No partial-prefix qualification. The adapter's development boolean means
completed source-bound numerical outcome only, not successful device behavior.
"""
from scripts import n09_retrieval_comparison as comparison


def mapped(run):
    if any(run.get(k) is not True for k in ('completed','numerically_reached_outcome','energy_passed','sources_unchanged')) or run.get('outcome')!='horizon':raise ValueError('Complete source-bound wave horizon required')
    p=run['protocol']
    if p['sources']!=run['sources']:raise ValueError('Protocol source drift')
    peaks=dict(run['peaks'])
    peaks['carrier_speed_m_s']=peaks['carrier_velocity_1'];peaks['material_rate_m_s']=peaks['paid_rate_m_s']
    return {**run,'duration_s':p['duration_s'],'campaign_sources':p['sources'],'campaign_sources_unchanged':True,'development_passed':True,'peaks':peaks}


def assess(a,b):
    for key in ('initial_speed_m_s','duration_s','contact_cells','ea_N','error_scale'):
        if a['protocol'][key]!=b['protocol'][key]:raise ValueError('Refinement changes physical/scenario protocol: '+key)
    result=comparison.assess(mapped(a),mapped(b))
    result['outcome_flags_match']=all(a[k]==b[k] for k in ('slack_observed','retaut_observed','outcome'))
    result['passed']=result['passed'] and result['outcome_flags_match']
    return result
