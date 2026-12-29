"""Can the record show the first elastic branch, or only a later straight one?"""
import csv
import json
from pathlib import Path
import random
import tempfile
import unittest

import hidden
from offset import OPEN, read, start, study


def trilinear(n):
    """Noiseless slopes 200, 40 and 1.5 GPa. Knees at strain 0.00005 and 0.003."""
    points = []
    for j in range(n+1):
        a = j*.01/n
        y = 200000*min(a,.00005)+40000*max(0,min(a,.003)-.00005)+1500*max(0,a-.003)
        points.append((j,a,y))
    return points


class HiddenBranch(unittest.TestCase):
    def check(self, n):
        r = study(trilinear(n))
        self.assertEqual(len(trilinear(n)),n+1)
        self.assertNotEqual(r['status'],'accepted')
        self.assertIsNone(r['auto'])
        self.assertTrue(r['warnings'])
        return r

    def test_101_points(self):
        self.check(100)

    def test_201_points(self):
        self.check(200)

    def test_401_points(self):
        self.check(400)

    def test_801_points(self):
        self.check(800)

    def test_conditional_result(self):
        r = self.check(200)
        k = r['conditional']
        self.assertEqual((r['status'],r['start']['label']),('conditional','steeper start'))
        self.assertAlmostEqual(k['segment_MPa'],40000,6)
        # The segment starts 8 MPa above zero. Allowance is 5% of 40 GPa times 0.02%.
        self.assertAlmostEqual(r['start']['load_at_zero_MPa'],8)
        self.assertAlmostEqual(r['start']['allowed_MPa'],.4)
        # 200(x-0.002) meets 8 MPa + 40x (GPa) at 110 MPa. The range must hold it.
        low,high = k['unknown_modulus']['yield_MPa']
        self.assertLessEqual(low,110)
        self.assertGreaterEqual(high,110-1e-9)
        span = r['start']['unresolved'][0]
        self.assertEqual((span['lo'],span['hi'],span['rows']),(0,.00005,[0,1]))

    def test_every_scale(self):
        # No modulus cutoff. The same shape gets the same label at any stiffness.
        for factor in (.01,.3,5,100):
            for n in (100,200):
                r = study([(i,x,factor*y) for i,x,y in trilinear(n)])
                self.assertEqual((r['status'],r['start']['label']),('conditional','steeper start'))


def line(E=40e3, knee=.003, h=1e-4, first=0., load=0.):
    nodes = hidden.build([(E,knee),(E/40,.01)])
    return [(j+1,first+j*h,load+hidden.stress(nodes,first+j*h)) for j in range(80)]


class Start(unittest.TestCase):
    def label(self, rows, **more):
        r = study(rows,**more)
        return r['status'],r['start']['label']

    def test_clean_line_is_accepted(self):
        r = study(line())
        self.assertEqual((r['status'],r['start']['label']),('accepted','start follows segment'))
        self.assertAlmostEqual(r['cells'][r['auto']]['E_MPa'],40000,6)

    def test_same_samples_same_label(self):
        # The second law rises five times as fast, waits, and is back at sample 1.
        plain = [(40e3,.003),(1e3,.01)]
        jump = [(200e3,.00001),(40e3*(1-5*.1)/(1-.1),.0001),*plain]
        a,b = [[(j,j*1e-4,hidden.stress(hidden.build(law),j*1e-4)) for j in range(80)] for law in (plain,jump)]
        self.assertGreater(hidden.stress(hidden.build(jump),.00001),1.9)
        self.assertLess(max(abs(p[2]-q[2]) for p,q in zip(a,b)),1e-12)
        self.assertEqual(self.label(a),self.label(b))
        # A first branch removed before zeroing leaves no trace either.
        whole = hidden.build([(200e3,.0002),(40e3,.0032),(1e3,.02)])
        cut = [(j,j*1e-4,hidden.stress(whole,.0002+j*1e-4)-40) for j in range(80)]
        self.assertEqual(self.label(a),self.label(cut))

    def test_missing_load(self):
        self.assertEqual(self.label(line(load=8.)),('conditional','unseen start'))
        self.assertEqual(self.label(line(first=.0005)),('conditional','unseen start'))
        self.assertEqual(self.label(line(),preload=20.),('conditional','unseen start'))
        # Half a sampling step before the first row is no worse than any other gap.
        self.assertEqual(self.label(line(first=.00005)),('accepted','start follows segment'))
        with self.assertRaises(ValueError):
            study(line(),preload=-1)

    def test_softer_start_warns(self):
        nodes = hidden.build([(20e3,.0003),(40e3,.003),(1e3,.01)])
        r = study([(j,j*1e-4,hidden.stress(nodes,j*1e-4)) for j in range(80)])
        self.assertEqual((r['status'],r['start']['label']),('accepted','softer start'))
        self.assertTrue(any('softer start' in w for w in r['warnings']))

    def test_noise_can_hide_everything(self):
        rows = line(h=2e-5)
        rows = [(i,x,y+(6 if i%2 else -6)) for i,x,y in rows]
        c = dict(lo=.0002,hi=.0012,E_MPa=40e3,b_MPa=0.)
        self.assertIn('start not testable',start(rows,c)['findings'])

    def test_only_downgrades(self):
        for name in hidden.STRATA:
            rows,_ = hidden.sample(name,3,hidden.draw(name,3,7),seed=7)
            a,b = study(rows,first=False),study(rows)
            self.assertEqual(a['proposal'],b['proposal'])
            self.assertIn((a['status'],b['status']),{(a['status'],a['status']),('accepted','conditional')})
            self.assertEqual(b['status']=='conditional',a['status']=='accepted' and b['start']['label'] in OPEN)


class Independent(unittest.TestCase):
    def test_offset_from_the_law(self):
        # Bracket free of knees, so chords follow the law and only arithmetic differs.
        for first,knee,H in ((0.,.0021,900.),(.00003,.0024,2500.)):
            nodes = hidden.build([(180e3,knee),(H,.01)])
            rows = [(j+1,first+j*6e-5,hidden.stress(nodes,first+j*6e-5)) for j in range(130)]
            r = study(rows)
            c = r['cells'][r['auto']]
            self.assertLess(abs(c['yield_MPa']-hidden.exact(nodes)),1e-6)
            # Selected rows lie inside the bounds in the original strain units.
            strain = {i:x for i,x,_ in rows}
            a,b = c['fit_rows']
            self.assertTrue(c['lo']<=strain[a] and strain[b]<=c['hi'])
            self.assertTrue(strain.get(a-1,-1)<c['lo'] and strain[b+1]>c['hi'])

    def test_exact_keeps_the_intercept(self):
        # Second branch: 8 MPa + 40 GPa x. Offset line of that branch meets 1.5 GPa.
        nodes = hidden.build([(200e3,.00005),(40e3,.003),(1.5e3,.01)])
        self.assertAlmostEqual(hidden.exact(nodes),110,9)
        x = (128-4.5-8+80)/38.5e3
        self.assertAlmostEqual(hidden.exact(nodes,1),128+1500*(x-.003),9)

    def test_percent_and_fraction_swapped(self):
        with tempfile.TemporaryDirectory() as d:
            for name,factor,unit in (('a.csv',100,'fraction'),('b.csv',1,'percent')):
                f = Path(d)/name
                f.write_text('x,y\n'+''.join(f'{x*factor!r},{y!r}\n' for _,x,y in line()))
                r = study(read(f,'x','y',unit,'MPa'))
                self.assertIsNone(r['auto'])
                self.assertTrue(r['warnings'])


def short_branch(i):
    """First knee at 0.005 to 0.1 sampling step, 2 to 8 times as steep as the next branch."""
    r = random.Random(f'770001/tiny: knee .005-.1 step/{i}')
    def spread(a,b):
        return a*(b/a)**r.random()
    h,E,ratio,phase,m = spread(2e-5,1e-4),spread(5e3,120e3),spread(2,8),r.random(),spread(.005,.1)
    nodes = hidden.build([(E*ratio,m*h),(E,r.uniform(.0025,.0035)),(E*r.uniform(.005,.03),.012)])
    return [(j+1,(phase+j)*h,hidden.stress(nodes,(phase+j)*h)) for j in range(int(.008/h))],E*ratio


class Limits(unittest.TestCase):
    def test_load_at_zero_alone_finds_a_steeper_start(self):
        # 200 GPa for 0.4 step, then 40 GPa. It leaves 6.4 MPa on the segment's line.
        # With 1 MPa of alternating scatter no single early sample shows that much.
        def rows(first):
            nodes = hidden.build([(first,.00004),(40e3,.003),(1e3,.01)])
            return [(j+1,j*1e-4,hidden.stress(nodes,j*1e-4)+(-1)**j) for j in range(80)]
        self.assertEqual(study(rows(40e3))['status'],'accepted')
        r = study(rows(200e3))
        s = r['start']
        self.assertLess(s['excess_MPa'],3*2**.5*s['noise_MPa'])
        self.assertGreater(s['load_at_zero_MPa'],5)
        self.assertEqual((r['status'],s['findings']),('conditional',['steeper start']))

    def test_percent_read_as_fraction_on_a_dense_record(self):
        # A known gap, pinned so that the documents cannot silently go out of date.
        def read_wrongly(h,noise=0.):
            z = random.Random(f'770004/{h}/{noise}/0')
            with tempfile.TemporaryDirectory() as d:
                f = Path(d)/'a.csv'
                f.write_text('x,y\n'+''.join(f'{100*j*h!r},'
                    f'{200e3*min(j*h,.002)+2e3*max(0,j*h-.002)+(z.gauss(0,noise) if noise else 0)!r}\n'
                    for j in range(int(.004/h))))
                return study(read(f,'x','y','fraction','MPa'))
        for h in (6e-6,5e-6,1e-6):
            r = read_wrongly(h)
            self.assertEqual(r['status'],'accepted')
            self.assertAlmostEqual(r['cells'][r['auto']]['E_MPa'],2000,6)
            self.assertFalse([w for w in r['warnings'] if 'units' in w])
        for h,noise in ((1e-5,0),(8e-6,0),(5e-6,.5)):
            self.assertNotEqual(read_wrongly(h,noise)['status'],'accepted')

    def test_very_short_first_branch(self):
        # Another known gap. Counts quoted in NOTES and METHODS.
        errors,held,warned = [],0,0
        for i in range(150):
            rows,E = short_branch(i)
            r = study(rows)
            held += r['status']=='conditional'
            if r['status']=='accepted':
                errors.append(abs(r['cells'][r['auto']]['E_MPa']/E-1))
                warned += bool(r['warnings'])
        wrong = sum(e>.05 for e in errors)
        self.assertEqual((len(errors),wrong,held,warned),(119,119,31,0))
        self.assertIn(f'accepted on {wrong} of 150 noiseless curves. All {wrong} were wrong, by up to {100*max(errors):.1f}%',
                      Path('NOTES.md').read_text())
        self.assertIn(f'{wrong} were accepted, all with the wrong modulus, by up to {100*max(errors):.1f}%',
                      Path('METHODS.md').read_text())


class Saved(unittest.TestCase):
    def test_grid(self):
        s = json.loads(Path('start/summary.json').read_text())
        with Path('start/grid.csv').open() as f:
            rows = list(csv.DictReader(f))
        numbers = [k for k in hidden.FIELDS if k.endswith('MPa') or k in ('curve','steps','h','phase','ratio')]
        for r in rows:
            r.update({k:float(r[k]) if r[k] else None for k in numbers})
        self.assertEqual(json.loads(json.dumps(hidden.table(rows))),s['strata'])
        self.assertEqual([r['curves'] for r in s['strata']],[200]*16)
        self.assertEqual(s['seed'],9102611)
        t = {r['stratum']:r for r in s['strata']}
        for name in ('resolved','resolved, two knees'):
            self.assertGreaterEqual(t[name]['accepted'],180)
            self.assertLessEqual(t[name]['largest_modulus_error'],.05)
            self.assertGreaterEqual(t[name]['half_step_accepted'],180)
            self.assertEqual(t[name]['half_step_wrong'],0)
        with Path('start/pairs.csv').open() as f:
            pairs = list(csv.DictReader(f))
        self.assertEqual(len(pairs),200)
        for p in pairs:
            self.assertEqual((p['status_plain'],p['label_plain']),(p['status_hidden'],p['label_hidden']))
        # Rebuild one curve per stratum.
        for name in hidden.STRATA:
            i = 17
            old = next(r for r in rows if r['stratum']==name and r['curve']==i)
            new = hidden.one((name,i,s['seed']))
            for k in ('status','label','before','half_status','findings'):
                self.assertEqual(old[k],new[k])
            for k in ('E_fit_MPa','offset_fit_MPa','offset_true_MPa','low_MPa','high_MPa'):
                self.assertEqual(old[k] is None,new[k] is None)
                if new[k] is not None:
                    self.assertAlmostEqual(old[k]/new[k],1,9)

    def test_measured(self):
        s = json.loads(Path('measured/start.json').read_text())
        old = {r['id']:r for r in json.loads(Path('measured/flow.json').read_text())['results']}
        self.assertEqual([r['id'] for r in s['results']],list(old))
        self.assertEqual(len(old),17)
        for q in ('0.6','0.7','0.8'):
            count = {'before':{},'after':{}}
            for r in s['results']:
                d = r['decisions'][q]
                was = old[r['id']]['status'] if q=='0.7' else old[r['id']]['sensitivity'][q]['status']
                self.assertEqual(d['before'],was)
                self.assertEqual(d['after']=='conditional',was=='accepted' and d['start']['label'] in OPEN)
                if d['after']!='conditional':
                    self.assertEqual(d['after'],was)
                for when in count:
                    count[when][d[when]] = count[when].get(d[when],0)+1
            self.assertEqual(count,s['counts'][q])

    def test_earlier_files(self):
        from challenges import BOUNDS, CASES, curve, summarize
        cases = json.loads(Path('hardening/cases.json').read_text())
        for saved in cases:
            r = summarize(study(curve(**CASES[saved['case']]),ratio=saved['stiffness']['loss_ratio'],first=False,**BOUNDS))
            for k,v in r.items():
                self.assertEqual(json.loads(json.dumps(v)),saved[k])
        demo = json.loads(Path('demo/report.json').read_text())
        r = study(read(Path('example.csv'),'extension','load_MPa','fraction','MPa'),first=False)
        self.assertNotIn('start',r)
        for k in ('status','auto','score_only','eligible_count','warnings','stiffness'):
            self.assertEqual(r[k],demo[k])

    def test_pages(self):
        for name,status,label in (('knee','conditional','steeper start'),('clean','accepted','start follows segment'),
                                  ('hardening','ambiguous','no segment')):
            folder = Path('start')/name
            r = json.loads((folder/'report.json').read_text())
            page = (folder/'index.html').read_text()
            self.assertEqual((r['status'],r['start']['label']),(status,label))
            text = page.split('const data=',1)[1]
            self.assertEqual(json.JSONDecoder().raw_decode(text)[0],r)
            for part in Path('start.html').read_text().split('<!--script-->'):
                self.assertIn(part,page)
        manual = r['manual']
        self.assertEqual((manual['fit_rows'],manual['rows']),([1,17],[60,61]))
        self.assertEqual(manual['start']['label'],'start follows segment')
        self.assertIsNone(r['auto'])

    def test_quoted_numbers(self):
        text = Path('NOTES.md').read_text()
        methods = Path('METHODS.md').read_text()
        s = json.loads(Path('start/summary.json').read_text())['strata']
        t = {r['stratum']:r for r in s}
        def total(names,key):
            return sum(t[n][key] for n in names)
        short = ('under 1 step','straddle','1 to 5 steps','5 to 12 steps')
        noisy = ('under 1 step, noise','1 to 5 steps, noise')
        self.assertEqual(total(short,'curves'),800)
        self.assertIn(f"from **{total(short,'before_wrong')} to {total(short,'accepted_wrong')}**",text)
        self.assertEqual(total(noisy,'accepted'),total(noisy,'accepted_wrong'))
        self.assertIn(f"{total(noisy,'before_wrong')} were accepted before and {total(noisy,'accepted_wrong')} still are",text)
        for r in s:
            self.assertIn(f"| {r['stratum']}: {r['law']} | {r['before_accepted']} ({r['before_wrong']}) | "
                          f"{r['accepted']} ({r['accepted_wrong']}) | {r['conditional']} | {r['abstained']} |",methods)
        self.assertIn(f"in {sum(r['range_holds_truth'] for r in s)} of {sum(r['conditional'] for r in s)} conditional",methods)
        self.assertIn(f"up to {100*t['under 1 step, noise']['largest_modulus_error']:.0f}%",methods)
        self.assertIn(f"up to {100*t['mild']['largest_modulus_error']:.0f}%",methods)
        knee = json.loads(Path('start/knee/report.json').read_text())['conditional']
        low,high = knee['unknown_modulus']['yield_MPa']
        self.assertIn(f'{low:.2f}–{high:.2f} MPa',methods)
        self.assertIn(f"{knee['yield_MPa']:.2f} MPa",methods)
        m = json.loads(Path('measured/start.json').read_text())
        for q in ('0.6','0.7','0.8'):
            a,b = m['counts'][q]['before'],m['counts'][q]['after']
            self.assertIn(f"| {q} | {a['accepted']} | {b['accepted']} | {b.get('conditional',0)} | {b['ambiguous']} | {b['insufficient']} |",methods)
        self.assertIn('are 7, 5 and 4',text)
        # The mild group fits the same description of length, so it is quoted and summed.
        mild,both = t['mild'],short+('mild',)
        self.assertIn(f"On {total(both,'curves')} new noiseless curves",text)
        self.assertIn(f"from **{total(both,'before_wrong')} to {total(both,'accepted_wrong')}**",text)
        self.assertIn(f"they fell from {mild['before_wrong']} to {mild['accepted_wrong']}.",text)
        self.assertIn(f"All {t['rezeroed']['accepted_wrong']} of those were accepted with the wrong modulus",text)
        d = {r['id']:r for r in m['results']}
        self.assertIn(f"TS05-1, does start at {d['TS05-1']['first_MPa']:.0f} MPa",text)
        self.assertIn(f"TS08-2 starts at {d['TS08-2']['first_MPa']:.1f} MPa and TS13-3 at {d['TS13-3']['first_MPa']:.1f} MPa",methods)
        held = d['TS13-1']['decisions']['0.7']
        c = held['start']
        self.assertEqual((held['after'],c['label']),('accepted','softer start'))
        level = c['allowed_MPa']-3*(2**.5-1)*c['noise_MPa']
        self.assertIn(f"first sample at {d['TS13-1']['first_MPa']:.2f} MPa under a {level:.1f} MPa allowance",text)
        self.assertIn(f"TS13-1 starts at {d['TS13-1']['first_MPa']:.2f} MPa",methods)
        self.assertIn(f"its allowance is {level:.1f} MPa",methods)
        # Load that the noise term lets through, rebuilt from the saved check.
        root = 2**.5
        for name,first in (('TS05-1',16.0),('TS12-3',.5)):
            d = next(r for r in m['results'] if r['id']==name)['decisions']['0.7']
            c = d['start']
            self.assertEqual(d['after'],'accepted')
            self.assertAlmostEqual(c['first_MPa'],first,0)
            self.assertIn(f"{c['allowed_MPa']-3*(root-1)*c['noise_MPa']:.1f} MPa",methods)


if __name__=='__main__':
    unittest.main()
