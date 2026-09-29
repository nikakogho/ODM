"""Continuous recorded-state replay, reusing the audited N06 geometry renderer."""
import argparse,hashlib,json
from pathlib import Path
from scripts import n06_replay,artifact_json


def export(traces,output):
    if output.exists():raise ValueError('Fresh output required')
    data=dict(schema='n06-replay-v1',cases={},sources={},mission=dict(title='Launch → capture → slack recovery → lift → hold',
        description='One continuous recorded clock. After capture, unilateral launch cradles release as the cable takes weight. Ideal transverse and attitude guides remain: this is not free suspension. The person is 120 kg; equipment geometry and component ratings are provisional.'))
    for name,path in traces.items():
        files=[path/(key+'.json') for key in ('launch-config','summary','frames')]
        config,report,raw=[json.loads(p.read_text(encoding='utf-8')) for p in files]
        scene=n06_replay.scene(config,raw)
        for frame,row in zip(scene['frames'],raw):
            frame.update(travel_m=row['person_travel_m'],speed_m_s=row['person_speed_m_s'],current_A=row['circuit'][0],
                isolated=row.get('isolated',True),support_N=None if 'support_N' not in row else sum(row['support_N'].values()))
        scene.update(label=name,result=dict(numerical_pass=report['numerical_mission_pass'],expected_outcome=report['numerical_mission_pass'],
            error=None if report['numerical_mission_pass'] else 'Recorded mission did not meet all gates',scope=report['scope'],events=[dict(time=r['time'],phase=r['phase']) for i,r in enumerate(raw) if i==0 or r['phase']!=raw[i-1]['phase']]))
        data['cases'][name]=scene
        data['sources'].update({str(p.resolve()):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    template=n06_replay.a.restart.ROOT/'simulation/viewer/n06-launch-template.html'
    for p in (template,Path(__file__),Path(n06_replay.__file__)):data['sources'][str(p.resolve())]=hashlib.sha256(p.read_bytes()).hexdigest()
    text=template.read_text(encoding='utf-8')
    if text.count('__N06_DATA__')!=1:raise ValueError('One data slot')
    output.mkdir(parents=True)
    (output/'replay.json').write_text(artifact_json.dumps(data),encoding='utf-8')
    (output/'replay.html').write_text(text.replace('__N06_DATA__',artifact_json.dumps(data).replace('<','\\u003c')),encoding='utf-8')
    print(dict(cases=list(data['cases']),frames={k:len(v['frames']) for k,v in data['cases'].items()},browser_checked=False));return data


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--nominal',type=Path,required=True);p.add_argument('--miss',type=Path,required=True);p.add_argument('--failed-hold',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    traces={'Nominal continuous mission':args.nominal,'Receiver miss: loading inhibited':args.miss}
    if args.failed_hold:traces['Earlier handover: hold-speed failure']=args.failed_hold
    export(traces,args.output)
