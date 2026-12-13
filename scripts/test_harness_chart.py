import json
import unittest

from scripts import harness_chart as c


class Chart(unittest.TestCase):
    def test_against_printed_contours(self):
        # Independently solve the four printed equations at p=0.5.
        for source, heights in [('FEMALE', range(120, 201, 2)), ('MALE', range(140, 221, 2))]:
            for h in heights:
                if source == 'FEMALE':
                    low, high = (9.714-.011*h)/.156, (16.807+.292*h)/.654
                else:
                    low, high = (22.427-.033*h)/.239, (25.249-.065*h)/.117
                for limit, labels in ((low, 'SM'), (high, 'ML')):
                    m = int(round(limit*10))
                    for sign, expected in zip([-1, 1], labels):
                        self.assertEqual(c.chart(source, m+sign, h*10), expected)

    def test_integer_boundary_and_domains(self):
        self.assertEqual(c.shortcut('MALE', 700), 'SM')
        self.assertEqual(c.shortcut('FEMALE', 970), 'ML')
        self.assertEqual(c.chart('FEMALE', 510, 1590), 'S')
        self.assertEqual(c.chart('FEMALE', 511, 1584), 'SM')
        with self.assertRaises(ValueError):
            c.chart('MALE', 600, 1399)
        with self.assertRaises(ValueError):
            c.region(-1, -2)

    def test_ties_and_tail_spans(self):
        dims = (500,)*6
        rec = c.analyse('MALE', [(700, 1750, dims), (1130, 1700, dims)])
        self.assertEqual((rec['min_changed'],rec['max_changed']), (0,2))
        self.assertIsNone(c.spans([dims]*29))
        self.assertEqual(set(c.spans([(i,)*6 for i in range(1,31)]).values()), {24})

    def test_counts_from_all_cells(self):
        data = json.loads((c.ROOT/'project/harness-chart.json').read_bytes())
        self.assertEqual(data['chart_pdf_sha256'], c.PLAN['pdf_sha256'])
        self.assertEqual(data['survey_revision'], c.fit_study.REVISION)
        for name, row in data['files'].items():
            pairs = {tuple(k.split(' to ')):v for k,v in row['chart_to_shortcut'].items()}
            self.assertEqual(sum(pairs.values()), row['n'])
            self.assertEqual(sum(v for (a,b),v in pairs.items() if not set(a)&set(b)), row['min_changed'])
            self.assertEqual(sum(v for (a,b),v in pairs.items() if a!=b), row['max_changed'])
            for k,r in row['regions'].items():
                self.assertEqual(r['n'], sum(v for (a,b),v in pairs.items() if a==k))
                self.assertEqual(r['span_mm'] is None,r['n']<30)
        for k,v in data['summary'].items():
            self.assertEqual(v,sum(d[k] for d in data['files'].values()))
        self.assertEqual(data['summary'],dict(n=5428,boundary_n=15,min_changed=89,max_changed=104,sensitive_n=208))
