"""One budget-reviewed exact-state continuation of an incomplete direct case.

Original failure remains retained. Same sources, equations, inputs, controller,
energy origin and events; no equilibrium reset or interpolation of restart state.
"""
from pathlib import Path
from dataclasses import replace,asdict
import argparse,json,hashlib,time
from scripts import n09_direct_checkpoint as cp,n09_lifecycle_checkpoint as lifecycle,artifact_json
from work import n09_direct_probe as probe,n09_direct_retrieval_campaign as campaign


def combine(old,new,origin):
    normal=artifact_json.normalize
    for key in ('sources','input','model','environment','initial_state'):
        if normal(old[key])!=normal(new[key]):raise ValueError('Identical continuation '+key+' required')
    if normal(old['final_state'])!=normal(origin) or normal(old['frames'][-1])!=normal(new['frames'][0]):raise ValueError('Exact complete-state/frame join required')
    if normal(new['events'][:len(old['events'])])!=normal(old['events']):raise ValueError('Event history prefix required')
    if not old['sources_unchanged'] or not new['sources_unchanged']:raise ValueError('Unchanged sources required')
    if old['accepted_end_s']!=new['frames'][0]['time_s']:raise ValueError('Exact shared clock required')
    result={**new,'frames':old['frames']+new['frames'][1:],'uniform_samples':old['uniform_samples']+new['uniform_samples'][1:],
        'intervals':old['intervals']+new['intervals'],'peaks':{k:max(old['peaks'].get(k,0.),new['peaks'].get(k,0.)) for k in old['peaks'].keys()|new['peaks'].keys()},
        'peak_isolated_person_speed_m_s':max(old['peak_isolated_person_speed_m_s'],new['peak_isolated_person_speed_m_s']),
        'wall_s':old['wall_s']+new['wall_s']}
    result['energy_passed']=result['peaks']['energy_error_J']<=result['energy_gate_J']
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh continuation required')
    old=json.loads(args.input.read_text());before=campaign.sources()
    if old['completed'] or old.get('failure')!="RuntimeError('Routed retrieval development case review budget')":raise ValueError('Only the explicit whole-case review-budget stop is admitted')
    if old['sources']!=probe.sources() or old['campaign_sources']!=before or not old['sources_unchanged'] or not old['campaign_sources_unchanged'] or not old['energy_passed']:raise ValueError('Source-identical admissible partial trajectory required')
    args.output.mkdir();began=time.perf_counter()
    protocol=dict(input_sha256=hashlib.sha256(args.input.read_bytes()).hexdigest(),sources=before,start_s=old['accepted_end_s'],target_s=old['duration_s'],
        additional_case_budget_s=1500.,total_wall_review_s=3200.,scope=__doc__,instrumentation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'protocol.json').write_text(artifact_json.dumps(protocol),encoding='utf-8')
    m,e,template,_=cp.a.build(old['input']);mm=m.mechanical
    receiver=cp.a.e.Spring(cp.a.e.Point('world',(0.,0.,0.)),cp.a.e.Point('hook'),0.,100000.,100.)
    e=cp.a.restart.restore(cp.legacy.native_template(replace(e,base=replace(e.base,springs=(*e.base.springs,receiver)))),old['environment'])
    template=replace(template,modes=(0,0));s=cp.a.restart.restore(cp.legacy.native_template(template),old['final_state']);start=cp.a.restart.restore(cp.legacy.native_template(template),old['initial_state'])
    fixed=(0,2,3,4,5,mm.size-8,mm.size-6,mm.size-5,mm.size-4,mm.size-3);base=cp.a.energy(m,e,start)
    context=(old['input'],m,e,s,fixed,old['report'],start,base,old['control'],old['events'])
    encoded=lifecycle.pack(context,old['tolerance']);(args.output/'checkpoint.json').write_text(encoded,encoding='utf-8');context,tol=lifecycle.unpack(encoded)
    # V1 lifecycle packets regenerate configuration-only report metadata.
    # Preserve this source-bound run's declared numerical origin translation.
    context=(*context[:5],old['report'],*context[6:])
    y,rhs,_=cp.a.d.interval(m,s.drive,environment=e,fixed=fixed,isolated=s.drive.isolated,_event_probe=True);rhs(y)
    warm=time.perf_counter()-began
    new=probe.run(old['cells'],old['duration_s'],tol,resume_context=context)
    (args.output/'continuation-raw.json').write_text(artifact_json.dumps(new),encoding='utf-8')
    result=combine(old,new,asdict(s));result.update(campaign_sources=before,campaign_sources_unchanged=before==campaign.sources(),
        continuation_provenance=protocol,explicit_restart_warmup_s=warm,scope=__doc__)
    result['wall_s']+=warm;isolated=any(e['event']=='drive_isolated' for e in result['events'])
    result['development_checks']=dict(complete=result['completed'],energy=result['energy_passed'],source=result['sources_unchanged'] and result['campaign_sources_unchanged'],
        preload=result['control']['released'],isolated=isolated,travel=abs(result['frames'][-1]['outputs']['person_displacement_m']-.05)<=.01,
        hold_speed=isolated and result['peak_isolated_person_speed_m_s']<=.005,total_review_budget=result['wall_s']<=3200.)
    crossings=campaign.retain_then_screen(result,args.output/'combined-raw.json');result['saved_frame_clearance_failures']=crossings
    result['development_checks']['saved_frame_clearance']=not crossings;result['development_passed']=all(result['development_checks'].values())
    (args.output/'combined.json').write_text(artifact_json.dumps(result),encoding='utf-8')
    print({k:result[k] for k in ('completed','failure','development_checks','development_passed','accepted_end_s','wall_s')},flush=True)


if __name__=='__main__':main()
