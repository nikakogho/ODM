"""Exact physical restart with separately sampled common-clock observations."""
import math
from scripts import artifact_json


def combine(old, new, origin):
    normal=artifact_json.normalize
    if normal(old['final_state'])!=normal(origin):raise ValueError('Exact complete restart state required')
    for key in ('sources','input','model','environment','initial_state','protocol'):
        if normal(old[key])!=normal(new[key]):raise ValueError('Identical continuation '+key+' required')
    if not old['sources_unchanged'] or not new['sources_unchanged']:raise ValueError('Unchanged numerical sources required')
    if new['events'][:len(old['events'])]!=old['events']:raise ValueError('Event prefix required')
    start=origin['drive']['time'];end=new['final_state']['drive']['time']
    if old['accepted_end_s']!=start or new['accepted_end_s']!=end or end<start:raise ValueError('Exact accepted clock required')
    samples=new['uniform_samples']
    if not samples or samples[0]['time_s']!=start:raise ValueError('Initial boundary observation required')
    for key in ('q','v'):
        if normal(samples[0][key])!=normal(origin['drive'][key]):raise ValueError('Boundary observation state required')
    # The saved observation at .36 can be a dense-output sample, while the
    # accepted boundary is .36000000000000015. They are not the same state.
    # Restart from the full accepted state, and keep the original grid sample.
    merged=old['uniform_samples']+samples[1:]
    expected=[i*.01 for i in range(int(math.floor((end+1e-10)/.01))+1)]
    if len(merged)!=len(expected) or any(abs(row['time_s']-t)>1e-9 for row,t in zip(merged,expected)):
        raise ValueError('Complete unique ordered uniform clock required')
    result={**new,'uniform_samples':merged,'intervals':old['intervals']+new['intervals'],
        'peaks':{k:max(old['peaks'].get(k,0.),new['peaks'].get(k,0.)) for k in old['peaks'].keys()|new['peaks'].keys()},
        'wall_s':old['wall_s']+new['wall_s'],'continuation_origin_state':origin}
    result['energy_passed']=result['peaks']['energy_error_J']<=result['energy_gate_J']
    return result


def retain_then_combine(old,new,origin,output):
    """Postprocessing cannot destroy a successfully computed raw suffix."""
    (output/'continuation-raw.json').write_text(artifact_json.dumps(new),encoding='utf-8')
    return combine(old,new,origin)
