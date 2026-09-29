"""Join recorded histories only when physical state and clock are identical."""
import argparse,hashlib,json,copy
from pathlib import Path
import numpy as np
from scripts import artifact_json


def join_frames(prefix,suffix):
    if not prefix or not suffix:raise ValueError('Both physical histories required')
    left=prefix[-1];right=suffix[0]
    if left['time']!=right['time']:raise ValueError('Clock reset or gap at join')
    for key in ('q','v','circuit'):
        if not np.array_equal(left[key],right[key]):raise ValueError('Physical state reset at join: '+key)
    result=copy.deepcopy(prefix[:-1]+suffix)
    if any(b['time']<=a['time'] for a,b in zip(result,result[1:])):raise ValueError('Nonmonotonic recorded clock')
    return result


def export(source,output):
    if output.exists():raise ValueError('Fresh output required')
    report=json.loads((source/'summary.json').read_text(encoding='utf-8'));history=report['prehistory'];launch=Path(history['source'])
    raw_bytes=(launch/'frames.json').read_bytes()
    if hashlib.sha256(raw_bytes).hexdigest()!=history['frames_sha256']:raise ValueError('Launch-history integrity mismatch')
    prefix=json.loads(raw_bytes);files=[source/'summary.json',launch/'frames.json',launch/'config.json']
    if report.get('outcome')=='loading_inhibited':
        merged=copy.deepcopy(prefix);merged[-1]['phase']='loading_inhibited_after_'+merged[-1]['phase']
    else:
        suffix=json.loads((source/'frames.json').read_text(encoding='utf-8'));files.append(source/'frames.json');merged=join_frames(prefix,suffix)
    q0=merged[0]['q'];person_y_index=len(q0)-7
    for row in merged:
        row['person_travel_m']=row['q'][person_y_index]-q0[person_y_index]
        row['person_speed_m_s']=row['v'][person_y_index]
    hashes={str(path.resolve()):hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    result=dict(schema='n07-continuous-recorded-trace-v1',first_time_s=merged[0]['time'],last_time_s=merged[-1]['time'],
        frames=len(merged),join_time_s=history['join_time'],no_state_or_clock_reset=True,sources=hashes,
        numerical_mission_pass=report['passed'],scope=report['scope'])
    output.mkdir(parents=True)
    for name,obj in (('frames',merged),('summary',result),('launch-config',json.loads((launch/'config.json').read_text(encoding='utf-8')))):
        (output/(name+'.json')).write_text(artifact_json.dumps(obj),encoding='utf-8')
    print({k:v for k,v in result.items() if k!='sources'},flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();export(args.source,args.output)
