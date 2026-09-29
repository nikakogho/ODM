"""Source-frozen supported direct-route lift/stop numerical campaign.

Four prospective 6.2 s cases: 16 contact cells, tighter time control, 32 and
48 contact cells. Each uses the same 50 mm commanded lift, actual current,
finite receiver, owned physical material route and explicit body supports.
The old guide-angle failure is not waived. This is not a complete N09 seal.
"""
from pathlib import Path
import argparse,hashlib,json,time
from scripts import artifact_json,n09_retrieval_comparison as comparison
from work import n09_direct_probe as probe,n09_direct_clearance as clearance

CASES=(('base16',16,1e-6),('time16',16,1e-7),('space32',32,1e-6),('space48',48,1e-6))


def retain_then_screen(result,path):
    """Persist physical output before a fallible geometric/reporting step."""
    if path.exists():raise ValueError('Fresh raw trajectory required')
    path.write_text(json.dumps(artifact_json.normalize(result),separators=(',',':'),allow_nan=False),encoding='utf-8')
    crossings=[]
    for frame in result['frames']:
        screen=clearance.inspect(dict(input=result['input'],model=result['model'],state=dict(drive=dict(q=frame['q']))))
        if not screen['static_route_screen_passed']:crossings.append(dict(time_s=frame['time_s'],screen=screen))
    return crossings

def sources():
    paths=[Path(__file__).resolve(),Path(clearance.__file__).resolve(),Path(clearance.drum.__file__).resolve(),Path(comparison.__file__).resolve()]
    return {**probe.sources(),**{p.relative_to(probe.initial.a.restart.ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',choices=[c[0] for c in CASES]);args=p.parse_args()
    if args.output.exists():raise ValueError('Fresh campaign required')
    args.output.mkdir(parents=True);before=sources();began=time.perf_counter()
    cases=CASES if args.case is None else tuple(c for c in CASES if c[0]==args.case)
    (args.output/'protocol.json').write_text(artifact_json.dumps(dict(cases=cases,duration_s=6.2,per_case_budget_s=1500.,sources=before,scope=__doc__)),encoding='utf-8')
    results={};failure=None
    for name,cells,tol in cases:
        print(dict(start_case=name,wall_s=time.perf_counter()-began),flush=True)
        try:r=probe.run(cells,6.2,tol)
        except Exception as error:r=dict(completed=False,failure=repr(error))
        r['campaign_sources']=before;r['campaign_sources_unchanged']=before==sources()
        if r['completed']:
            rise=r['frames'][-1]['outputs']['person_displacement_m'];isolated=any(e['event']=='drive_isolated' for e in r['events'])
            r['development_checks']=dict(complete=True,energy=r['energy_passed'],source=r['sources_unchanged'] and r['campaign_sources_unchanged'],
                preload=r['control']['released'],isolated=isolated,travel=abs(rise-.05)<=.01,hold_speed=isolated and r['peak_isolated_person_speed_m_s']<=.005)
            # Screen every saved 20 ms accepted boundary; this is not swept
            # continuous-time solid collision or a cable contact replacement.
            try:
                crossings=retain_then_screen(r,args.output/(name+'-raw.json'))
                r['saved_frame_clearance_failures']=crossings;r['development_checks']['saved_frame_clearance']=not crossings
            except Exception as error:
                r['postprocess_failure']=repr(error);r['development_checks']['saved_frame_clearance']=False
            r['development_passed']=all(r['development_checks'].values())
        else:r['development_passed']=False
        (args.output/(name+'.json')).write_text(json.dumps(artifact_json.normalize(r),separators=(',',':'),allow_nan=False),encoding='utf-8')
        results[name]=r;print(dict(case=name,completed=r['completed'],development_passed=r['development_passed'],failure=r.get('failure'),checks=r.get('development_checks')),flush=True)
        if not r['development_passed']:failure='Complete development prerequisite failed: '+name;break
    comparisons={}
    for name,x,y in [('time16','base16','time16'),('space16_32','base16','space32'),('space32_48','space32','space48')]:
        if x in results and y in results and results[x]['development_passed'] and results[y]['development_passed']:comparisons[name]=comparison.assess(results[x],results[y])
    summary=dict(completed_cases=list(results),failure=failure,comparisons=comparisons,
        required_numerical_comparisons_passed=len(comparisons)==3 and all(r['passed'] for r in comparisons.values()),
        sources=before,sources_unchanged=before==sources(),full_mission_qualified=False,N09_complete=False,wall_s=time.perf_counter()-began,scope=__doc__)
    (args.output/'summary.json').write_text(artifact_json.dumps(summary),encoding='utf-8')
    print({k:v for k,v in summary.items() if k not in ('sources','comparisons')},flush=True)

if __name__=='__main__':main()
