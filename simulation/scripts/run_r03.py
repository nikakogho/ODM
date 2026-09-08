"""Friction uncertainty campaign and directly state-derived static visualization."""
import json
import hashlib
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r03_friction as m


def main():
    out=ROOT/'results/r03'; out.mkdir(parents=True,exist_ok=True)
    rows=[]; traces=[]
    for mu in (0,.05,.1,.2,.4,.6):
        static,kinetic=m.Wrap(mu_static=mu,mu_kinetic=.8*mu).capacity(20)
        w1,w2=8.,0.; heat=work=0.; maximum=0.; trace=[]
        for tick in range(1001):
            trace.append([tick*.002,w1,w2,heat])
            if tick==1000: break
            row=m.couple(.1,.2,w1,w2,0,0,static,kinetic,.002)
            w1,w2=row['w1'],row['w2']; heat+=row['heat']; work+=row['work']
            maximum=max(maximum,abs(row['energy_residual']),abs(row['momentum_residual']))
        rows.append({'mu_static':mu,'heat':heat,'relative_speed':w1-w2,'maximum_residual':maximum,
                     'global_energy_residual':.05*w1*w1+.1*w2*w2+heat-3.2})
        traces.append(trace)
    gates={'local_balance':all(r['maximum_residual']<1e-10 for r in rows),
           'global_balance':all(abs(r['global_energy_residual'])<1e-10 for r in rows),
           'zero_friction_no_heat':rows[0]['heat']==0 and rows[0]['relative_speed']==8,
           'positive_heat':all(r['heat']>0 for r in rows[1:]),
           'strong_friction_sticks':abs(rows[-1]['relative_speed'])<1e-12}
    sources={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
             for p in (Path(__file__),ROOT/'src/odm_sim/r03_friction.py')}
    report={'checkpoint':'R03','gates':gates,'passed':all(gates.values()),'rows':rows,'traces':traces,'sources':sources,
            'scope':'constant-inertia two-port friction; quasistatic wrap envelope; provisional coefficients; not yet integrated with distributed arc'}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="470" viewBox="0 0 900 470">',
         '<rect width="900" height="470" fill="white"/>',
         '<g font-family="sans-serif" fill="#17202a"><text x="40" y="30" font-size="20">R03: slip decays into shared motion</text>',
         '<text x="40" y="55">Two free inertias; no motor work. Lost kinetic energy becomes friction heat.</text>',
         '<text x="40" y="80">Relative angular speed (rad/s), versus time (0–2 s)</text>',
         '<path d="M60 100V390H700" stroke="black" fill="none"/>']
    colors=['#555','#0072b2','#009e73','#d55e00','#cc79a7','#7f3c8d']
    for row,trace,color in zip(rows,traces,colors):
        points=' '.join(f'{60+v[0]*320:.2f},{390-(v[1]-v[2])*35:.2f}' for v in trace[::5])
        svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>')
        index=colors.index(color)
        svg.append(f'<text x="715" y="{130+index*30}" fill="{color}">mu={row["mu_static"]:.2f}</text>')
    svg.append('<text x="60" y="415">0 s</text><text x="665" y="415">2 s</text><text x="40" y="450">Illustrative coefficients, not measured rope/guide data. Curves come directly from saved states.</text></g></svg>')
    (out/'slip.svg').write_text('\n'.join(svg),encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'rows':rows}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
