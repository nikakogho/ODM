"""Postprocess complete routed runs without reinterpreting failed trajectories.

The additional event/peak gates are the existing N-output-v1 limits. They
supplement common-clock vector histories, not replace them. A matching peak
does not establish peak timing; a matching event count does not establish order.
"""
import copy,math
from work.n09_routed_retrieval_campaign import compare


def complete(run):
    required=('completed','energy_passed','sources_unchanged','campaign_sources_unchanged','development_passed')
    if any(run.get(k) is not True for k in required):raise ValueError('Complete source-bound development trajectory required')
    end=run['duration_s'];samples=run['uniform_samples']
    if not math.isfinite(end) or end<=0 or not math.isfinite(run['accepted_end_s']) or abs(run['accepted_end_s']-end)>1e-9:raise ValueError('Full duration required')
    if len(samples)!=round(end/.01)+1:raise ValueError('Complete 10 ms observation clock required')
    if any(not math.isfinite(s['time_s']) or abs(s['time_s']-i*.01)>1e-9 for i,s in enumerate(samples)):raise ValueError('Complete 10 ms observation clock required')
    names=None
    for sample in samples:
        outputs=sample.get('outputs')
        if not isinstance(outputs,dict) or not outputs:raise ValueError('Complete numeric output samples required')
        if names is None:names=set(outputs)
        if set(outputs)!=names:raise ValueError('Stable output schema required')
        if any(type(x) not in (int,float) or not math.isfinite(x) for x in outputs.values()):raise ValueError('Finite numeric output samples required')


def assembly_frame(run):
    """Undo a declared numerical origin translation for position comparisons.

    Force/velocity components and orientations are unchanged by translation.
    Do not modify the retained trajectory or align away an actual motion error.
    """
    shift=run.get('report',{}).get('world_translation_m',[0.,0.,0.])
    if not isinstance(shift,(list,tuple)) or len(shift)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in shift):raise ValueError('Finite declared frame translation required')
    result={**run,'uniform_samples':[]}
    for sample in run['uniform_samples']:
        output=dict(sample['outputs'])
        for prefix in ('person_position','carrier_position','hook_position'):
            for j in range(3):
                key=prefix+'_'+str(j)
                if key in output:output[key]-=shift[j]
        result['uniform_samples'].append({**sample,'outputs':output})
    return result


def assess(A,B):
    complete(A);complete(B)
    if A['duration_s']!=B['duration_s']:raise ValueError('Matching complete durations required')
    if A['sources']!=B['sources'] or A['campaign_sources']!=B['campaign_sources']:raise ValueError('Identical campaign and physical source snapshots required')
    def physical_config(run):
        c=copy.deepcopy(run['input']);c['cable'].pop('cells',None);c['cable'].pop('partition',None)
        return c
    if physical_config(A)!=physical_config(B):raise ValueError('Refinement cannot change physical inputs')
    histories=compare(assembly_frame(A),assembly_frame(B))
    ea=A['events'];eb=B['events'];sequence=[e['event'] for e in ea]==[e['event'] for e in eb]
    events=[]
    if sequence:
        for x,y in zip(ea,eb):
            delta=abs(x['time_s']-y['time_s'])
            events.append(dict(event=x['event'],difference_s=delta,gate_s=.0001,passed=delta<=.0001))
    peaks={}
    for key,absolute,relative in [('guide_force_norm_N',2.,.005),('receiver_force_norm_N',2.,.005),
            ('current_A',.2,0.),('person_speed_m_s',.005,0.),('carrier_speed_m_s',.005,0.),
            ('material_rate_m_s',.005,0.),('guide_surface_speed_m_s',.005,0.)]:
        x=A['peaks'][key];y=B['peaks'][key]
        if not all(math.isfinite(z) and z>=0 for z in (x,y)):raise ValueError('Finite nonnegative absolute peaks required')
        gate=absolute+relative*max(x,y);delta=abs(x-y)
        peaks[key]=dict(difference=delta,gate=gate,passed=delta<=gate)
    return dict(histories=histories,event_sequence_passed=sequence,events=events,peaks=peaks,
        passed=histories['passed'] and sequence and all(e['passed'] for e in events) and all(p['passed'] for p in peaks.values()),
        scope='Numerical history, event-time and accepted-step/midpoint peak comparison. No restart, physical route or full mission qualification.')
