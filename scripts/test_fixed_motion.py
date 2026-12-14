"""Offline checks for the two rear panel transforms and their control summaries."""
import json
from pathlib import Path
from statistics import median
import subprocess
import unittest

try:
    import numpy as np
except ImportError:
    np = None


ROOT = Path(__file__).resolve().parents[1]
LAYOUTS = ('pelvis', 'trunk', 'fit', 'pivot', 'sides')
MODES = ('scaled', 'fixed')
FLAGS = ('any', 'body', 'harness')


def node(source):
    return json.loads(subprocess.check_output(
        ['node', '-e', source], cwd=ROOT, timeout=120))


def summarize(rows):
    """Rebuild the published statistics without the report generator."""
    n = len(rows)
    result = dict(n=n, changes={})
    for layout in LAYOUTS:
        sets = {}
        for mode in MODES:
            data = [r[mode][layout] for r in rows]
            sets[mode] = {i for i, d in enumerate(data) if d['any']}
            entry = {key: sum(d[key] for d in data) for key in FLAGS}
            entry['addedVsTorso'] = sum(not rows[i][mode]['trunk']['any'] for i in sets[mode])
            if layout != 'sides':
                for key in ('rms', 'peak', 'waist', 'chest'):
                    values = sorted(d[key] for d in data)
                    entry[key] = dict(median=round(median(values), 4),
                                      p95=round(values[n - 1 - n // 20], 4),
                                      maximum=round(values[-1], 4))
            result.setdefault(mode, {})[layout] = entry
        result['changes'][layout] = dict(added=len(sets['fixed'] - sets['scaled']),
                                         removed=len(sets['scaled'] - sets['fixed']))
    return result


def panel_points(strips):
    mesh = np.asarray(strips).reshape(2, 9, 5, 3)
    return mesh[:, (0, 8), 2].reshape(4, 3), mesh[:, 1:8].reshape(70, 3)


def kabsch(x, y):
    a, b = x.mean(axis=0), y.mean(axis=0)
    u, _, vt = np.linalg.svd((x - a).T @ (y - b))
    correction = np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))])
    rotation = vt.T @ correction @ u.T
    return rotation, b - rotation @ a


def nearest(points, boxes):
    distances = []
    for box in boxes:
        local = (points - box['center']) @ np.asarray(box['axes']).T
        outside = np.maximum(0, np.abs(local) - box['half'])
        distances.append(np.linalg.norm(outside, axis=1))
    return np.min(distances, axis=0)


class FixedMotion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.controls = node("""
            const {batch}=require('./scripts/fixed_motion');
            const {standing}=require('./desk/rig-model');
            const {poses}=require('./project/rig-poses');
            process.stdout.write(JSON.stringify(batch([standing(), ...poses])));
        """)

    def test_exact_controls_and_original_counts(self):
        current = json.loads((ROOT / 'project/fixed-motion.json').read_bytes())
        prior = json.loads((ROOT / 'project/carried-space.json').read_bytes())
        self.assertEqual(len(self.controls), 13)
        for series in self.controls.values():
            self.assertEqual(len(series), 17)
        for group, sl in [('standing', slice(0, 1)), ('pooled', slice(1, None))]:
            actual = summarize([r for series in self.controls.values() for r in series[sl]])
            self.assertEqual(actual, current[group], group)
            original = prior[group]['primary']
            self.assertEqual(actual['n'], original['n'])
            for layout in ('pelvis', 'trunk', 'sides'):
                for flag in FLAGS:
                    self.assertEqual(actual['scaled'][layout][flag], original[layout][flag])

    @unittest.skipIf(np is None, 'Kabsch cross-check requires NumPy')
    def test_all_pooled_transforms_and_held_out_motion(self):
        # Read full strips so selection of endpoints and held-out vertices is independent.
        groups = node("""
            const m=require('./desk/rig-model'), b=require('./desk/rig-bands');
            const f=require('./desk/fixed'), c=require('./desk/carried');
            const {profiles}=require('./project/rig-profiles'), {poses}=require('./project/rig-poses');
            const strips=s=>['L back','R back'].map(n=>s.panels.find(p=>p.name===n).positions);
            process.stdout.write(JSON.stringify(profiles.map(p=>{
                const edges=b.reference(p);
                const draw=q=>b.shoulders(b.simulate(p,q,{},edges),m.shape(p,q),-1);
                const ref=f.reference(p), base=draw(m.standing());
                const sizes=[1,1728/p.stature];
                return {id:p.id,start:strips(base),origin:ref.g.spine.o,
                    boxes:sizes.map(size=>c.boxes(ref.g,'pelvis',size)),
                    rows:poses.map(q=>{
                        const scene=draw(q), pts=f.sample(scene), t=f.fit(ref.points.ends,pts.ends);
                        return {strips:strips(scene),translation:t.move([0,0,0]),
                            axes:[[1,0,0],[0,1,0],[0,0,1]].map(t.rotate),
                            boxes:sizes.map(size=>[false,true].map(pivot=>f.follow(ref,pts,size,pivot)))};
                    })};
            })));
        """)
        self.assertEqual([g['id'] for g in groups], list(self.controls))

        def close(a, b):
            np.testing.assert_allclose(a, b, rtol=0, atol=1e-8)

        for group in groups:
            start, held = panel_points(group['start'])
            origin = np.array(group['origin'])
            self.assertEqual(len(group['rows']), 16)
            for i, row in enumerate(group['rows'], 1):
                with self.subTest(profile=group['id'], pose=i):
                    end, moved = panel_points(row['strips'])
                    rot, shift = kabsch(start, end)
                    js = np.array(row['axes']).T
                    close(np.linalg.det(js), 1)
                    close(js.T @ js, np.eye(3))
                    close(js, rot)
                    close(row['translation'], shift)
                    for j, mode in enumerate(MODES):
                        base = group['boxes'][j]
                        height = 2 * base[0]['half'][1]
                        for k, layout in enumerate(('fit', 'pivot')):
                            offset = shift if layout == 'fit' else origin - rot @ origin
                            for box, actual in zip(base, row['boxes'][j][k], strict=True):
                                close(actual['center'], rot @ box['center'] + offset)
                                close(actual['axes'], np.asarray(box['axes']) @ rot.T)
                                close(actual['half'], box['half'])
                            # Compare predicted world positions directly to the 70 new vertices.
                            errors = np.linalg.norm(moved - (held @ rot.T + offset), axis=1)
                            result = self.controls[group['id']][i][mode][layout]
                            close(result['rms'], 100 * np.sqrt(np.mean(errors ** 2)) / height)
                            close(result['peak'], 100 * errors.max() / height)
                            # Move endpoints back into the standing frame to measure gap changes.
                            gaps = nearest((end - offset) @ rot, base) - nearest(start, base)
                            close(result['waist'], 100 * max(0, *gaps[::2]) / height)
                            close(result['chest'], 100 * max(0, *gaps[1::2]) / height)


if __name__ == '__main__':
    unittest.main()
