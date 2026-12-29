"""Checks of the recording study against seeds, a separate sampler, saved tables and quoted numbers."""
import csv
import json
import re
import unittest
from collections import Counter
from pathlib import Path

import acquire
import acquire_page
import edge
from offset import study


def table(name):
    with (Path('acquire')/f'{name}.csv').open() as stream:
        return list(csv.DictReader(stream))


def trap(x):
    """The archived law written out by hand, MPa."""
    return 200000*x if x <= .00005 else 10+40000*(x-.00005) if x <= .003 else 128+1500*(x-.003)


class Records(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.phases, cls.records = table('phases'), table('records')

    def test_plan(self):
        self.assertEqual((acquire.SAMPLES, acquire.PHASES, acquire.COUNT, acquire.SEEDS['study']), ((101, 201, 401, 801), 40, 200, 7100000))
        self.assertEqual(Counter(r['family'] for r in self.records), dict.fromkeys(acquire.FAMILIES, 200))
        self.assertEqual([int(r['seed']) for r in self.records], [7100000+10000*f+i for f in range(6) for i in range(200)])
        self.assertEqual(len({(r['samples'], r['phase'], r['zeroed']) for r in self.phases}), 320)

    def test_moved_records_again(self):
        for n, k, zeroed in ((101, 0, 0), (101, 26, 1), (101, 30, 1), (101, 30, 0), (201, 39, 1), (401, 10, 0)):
            step = .008/(n-1)
            xs = [step*(i+k/40) for i in range(n) if step*(i+k/40) <= .008+1e-15]
            x0, y0 = (xs[0], trap(xs[0])) if zeroed else (0, 0)
            r = study([(i, x-x0, trap(x)-y0) for i, x in enumerate(xs, 2)])
            saved = next(p for p in self.phases if (int(p['samples']), float(p['phase']), int(p['zeroed'])) == (n, k/40, zeroed))
            self.assertEqual((r['status'], r['start']['label']), (saved['status'], saved['start']))
            if r['proposal'] is not None:
                self.assertAlmostEqual(r['cells'][r['proposal']]['E_MPa']/float(saved['segment_MPa']), 1, delta=1e-6)

    def test_lost_branch_is_a_straight_line(self):
        # The accepted wrong records equal those of an honest 40 GPa law, sample by sample.
        x0 = .00006
        for i in range(30):
            self.assertAlmostEqual(trap(x0+i*.00008)-trap(x0), 40000*i*.00008, delta=1e-9)

    def test_rounded_records_again(self):
        for f, family in enumerate(acquire.FAMILIES):
            for i in (0, 117):
                points, nodes, info = acquire.curve(family, 7100000+10000*f+i)
                for (x, y), j in zip(points[:40], range(40)):
                    self.assertAlmostEqual(y/info['load_step_MPa'], round(y/info['load_step_MPa']), delta=1e-6)
                    self.assertLessEqual(abs(x-j*info['sampling_step']), info['strain_step']/2+1e-15)
                    self.assertLessEqual(abs(y-acquire.stress(nodes, j*info['sampling_step'])), info['load_step_MPa']/2+1e-9)
                self.assertEqual(len(nodes), 4 if family.startswith('hidden') else 3)
                saved = self.records[200*f+i]
                self.assertEqual({k: str(v) if v is not None else '' for k, v in acquire.judge(points, nodes).items()},
                                 {k: saved[k] for k in ('status', 'start', 'first_MPa', 'segment_MPa', 'wrong', 'warned')})

    def test_scoring(self):
        for r in self.phases+self.records:
            off = r['segment_MPa'] and abs(float(r['segment_MPa'])/float(r['first_MPa'])-1) > .05
            self.assertEqual(r['wrong'], str(int(bool(off))))
        for name, rows, keys in (('phase_summary', self.phases, ['samples', 'zeroed', 'first_branch_seen']), ('summary', self.records, ['family'])):
            rows = [r | dict(wrong=int(r['wrong']), warned=int(r['warned'])) for r in rows]
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in acquire.tally(rows, keys)], table(name))

    def test_quoted_numbers(self):
        article, readme, design = [Path(n).read_text() for n in ('article.md', 'NOTES.md', 'ACQUIRE.md')]
        names = {'complete, fine load': 'Complete, fine stress', 'complete, coarse load': 'Complete, coarse stress', 'complete, coarse strain': 'Complete, coarse strain',
                 'hidden, fine load': 'Hidden steep start, fine stress', 'hidden, coarse load': 'Hidden steep start, coarse stress', 'hidden, coarse strain': 'Hidden steep start, coarse strain'}
        for r in table('summary'):
            self.assertIn(f"| {names[r['family']]} | {r['accepted']} | {r['accepted_wrong']} | {r['conditional']} | {r['declined']} |", article)
            self.assertIn(f"| {r['family']} | {r['accepted']} | {r['accepted_wrong']} | {r['accepted_wrong_silent']} | {r['conditional']} | {r['declined']} |", design)
        bad = [r for r in self.phases if r['status'] == 'accepted']
        self.assertEqual(len(bad), 15)
        self.assertTrue(all((r['samples'], r['zeroed'], r['first_branch_seen'], r['warned'], r['wrong']) == ('101', '1', '0', '0', '1') for r in bad))
        for text, part in ((article, '**In 305 of 320 records the program did not accept 40 GPa.**'), (article, 'In the other 15 it accepted 40 GPa'), (readme, 'In 305 the program did not'), (readme, 'all 15 were accepted'), (readme, 'only 92 of 200 good records')):
            self.assertIn(part, text)
        off = sorted(100*(float(r['segment_MPa'])/float(r['first_MPa'])-1) for r in self.records if r['status'] == 'accepted' and r['wrong'] == '1')
        self.assertEqual([f'{v:.1f}' for v in off], ['6.2', '9.8'])
        groups = acquire_page.bins(self.records)
        self.assertEqual([{k: str(v) for k, v in g.items()} for g in groups], table('rounding'))
        low = [g for g in groups if g['high'] <= .8]
        self.assertIn(f"accepted {sum(g['accepted'] for g in low)} of {sum(g['records'] for g in low)} good records", article)
        self.assertIn(f"Above 2 it accepted none of {groups[-1]['records']}", article)
        self.assertEqual(groups[-1]['accepted'], 0)

    def test_page_and_figures(self):
        self.assertEqual(Path('acquire-demo/index.html').read_text(), Path('acquire.in').read_text().replace('/*DATA*/null', json.dumps(acquire_page.data(), separators=(',', ':'))))
        self.assertEqual(Path('figures/lost.svg').read_text(), acquire_page.lost_figure())
        self.assertEqual(Path('figures/rounding.svg').read_text(), acquire_page.rounding_figure(acquire_page.bins(self.records)))

    def test_later_controls(self):
        first, second = edge.left_over(), edge.speed()
        for name, rows in (('left_over', first), ('speed', second)):
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in rows], table(name))
        a, b = edge.tables(first, second)
        article, design = Path('article.md').read_text(), Path('ACQUIRE.md').read_text()
        for r, unit in zip(a, ('none', '0.1 MPa', '0.5 MPa', '1 MPa', '2 MPa')):
            self.assertRegex(design, rf"\| {re.escape(unit)} \| [^|]+ \| {r['records']} \| {r['accepted_wrong']} \|")
            self.assertEqual(r['silent'], r['accepted_wrong'])
        self.assertIn(f"{a[-1]['accepted_wrong']} of 40 records that began in the second half", article)
        for r in b:
            self.assertIn(f"| {r['recorded_steps']} | {r['used_steps']} | {r['accepted']} | {r['accepted_wrong']} |", design)
        n = [r['accepted'] for r in b]
        self.assertIn(f'accepted {n[0]} with 100 steps, {n[1]} with 200, {n[2]} with 400 and {n[3]} with 800', article)
        self.assertIn(f'brought it back to {n[4]}.', article)
        # Without rounding the blind stretch is the allowance over the first step divided by the slope difference.
        lost = [r['left_on_branch'] for r in first if not r['rounding_MPa'] and r['status'] == 'accepted']
        seen = [r['left_on_branch'] for r in first if not r['rounding_MPa'] and r['status'] != 'accepted']
        limit = .05*40000*.00008/160000
        self.assertTrue(max(lost) < limit <= min(seen)+1e-12)

    def test_statements(self):
        article, page = Path('article.md').read_text(), Path('acquire.in').read_text()
        hidden = [r for r in table('summary') if r['family'].startswith('hidden')]
        self.assertIn(f"For {sum(int(r['declined']) for r in hidden)} of them the program named no modulus, and {sum(int(r['conditional']) for r in hidden)} were conditional", article)
        r = study([(i, x, y) for i, (x, y) in enumerate(edge.zeroed(.000056), 2)])
        self.assertAlmostEqual(200000*(.00255-.002), trap(.00255), delta=1e-9)
        self.assertIn(f"the true slope gives {trap(.00255):.0f} MPa. The record that lost its beginning gives {r['cells'][r['proposal']]['yield_MPa']:.0f} MPa", article)
        self.assertIn(r'\sigma=E\,(\varepsilon-0.002)', article)
        self.assertIn(f'lies {trap(.00008)-40000*.00008:.0f} MPa above a 40 GPa line through zero, and the check allows {.05*40000*.00008:.2f} MPa', article)
        self.assertNotIn('easured data', article)
        self.assertIn('Wrong by a factor of five, with no warning.', page)
        self.assertIn("const wrong=".replace('const ', '')+"r.status==='accepted'&&Math.abs(r.E/200000-1)>.05", page)
        self.assertIn('decision:r.status', page)
        for x, wrong in ((1.045, 0), (1.055, 1), (.945, 1)):
            nodes = [(0., 0.), (.003, 100000*.003), (.008, 100000*.003+10)]
            points = [(i*.00004, acquire.stress(nodes, i*.00004)*x) for i in range(201)]
            self.assertEqual(acquire.judge(points, nodes)['wrong'], wrong)

    def test_local_links(self):
        for name in ('README.md', 'article.md', 'ACQUIRE.md', 'NOTES.md'):
            for link in re.findall(r'\]\(([^)#]+)', Path(name).read_text()):
                if not link.startswith('http'):
                    self.assertTrue(Path(link).exists(), f'{name}: {link}')


if __name__ == '__main__':
    unittest.main()
