import tempfile
import unittest
from pathlib import Path
from offset import fit, read, branch, study


def bilinear(b=0):
    return [(i+2, i/10000, b+min(20*i,400+(i-20))) for i in range(101)]


class Offset(unittest.TestCase):
    def test_exact_last_sample(self):
        rows = [(i,i/10000,210000*min(i/10000,.002)+1.2) for i in range(41)]
        p = fit(rows,0,.001)
        self.assertEqual(p["rows"],[39,40])
        self.assertAlmostEqual(p["yield_MPa"],421.2)

    def test_exact(self):
        for b in (0, 7):
            p = fit(bilinear(b), .0003, .0018)
            x = .002+.002*200000/190000
            self.assertLess(abs(p['yield_MPa']-(400+b+10000*(x-.002))),1e-8)
            self.assertEqual(p['rows'], [43,44])
            self.assertAlmostEqual(p['strain'], x)

    def test_units(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'data.csv'
            f.write_text('x,y\n'+''.join(f'{x*100},{y*1e6}\n' for _,x,y in bilinear()))
            points = read(f,'x','y','percent','Pa')
            self.assertAlmostEqual(fit(points,.0003,.0018)['yield_MPa'],421.05263158)
            with self.assertRaises(ValueError):
                read(f,'x','z','percent','Pa')
            with self.assertRaises(ValueError):
                read(f,'x','y','percent','kPa')

    def test_ambiguity(self):
        a = bilinear()
        self.assertEqual(fit(a[:40],.0003,.0018)['crossings'],0)
        a[44] = (46,.0044,510)
        self.assertEqual(fit(a,.0003,.0018)['crossings'],2)

    def test_breaks(self):
        for bad in ((32,0,45),(32,float('nan'),45),(32,.4,45)):
            a = bilinear()
            a[30] = bad
            self.assertEqual(len(branch(a)[0]),30)
        with self.assertRaises(ValueError):
            study(a[:2])

    def test_xlsx(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'data.xlsx'
            with zipfile.ZipFile(f,'w') as z:
                z.writestr('xl/workbook.xml','<book xmlns:r="urn:id"><sheet name="foil" r:id="id1"/></book>')
                z.writestr('xl/_rels/workbook.xml.rels','<Relationships><rel Id="id1" Target="worksheets/1.xml"/></Relationships>')
                z.writestr('xl/sharedStrings.xml','<sst><si><t>y</t></si></sst>')
                z.writestr('xl/worksheets/1.xml','''<worksheet><sheetData>
                    <row r="1"><c r="A1" t="inlineStr"><is><t>x</t></is></c><c r="C1" t="s"><v>0</v></c></row>
                    <row r="2"><c r="A2"><v>1</v></c><c r="C2"><v>23</v></c></row>
                    </sheetData></worksheet>''')
            self.assertEqual(read(f,'x','y','percent','MPa','foil'),[(2,.01,23)])
            with self.assertRaises(ValueError):
                read(f,'x','y','percent','MPa','missing')

    def test_determinism(self):
        self.assertEqual(study(bilinear()),study(bilinear()))
        self.assertGreater(study(bilinear(),delta=.003)['cells'][0]['yield_MPa'],421)

    def test_replicates(self):
        from compare import compare
        reports=[]
        for i,b in enumerate((0,2,10,12)):
            r=study(bilinear(b))
            r.update(sha256=str(i),config=dict(specimen=i,material='A',convention='engineering',
                     kind='synthetic',temperature_C=20+10*(i//2),rate_per_s=.001))
            reports.append(r)
        self.assertAlmostEqual(compare(reports,4)['second_minus_first_MPa'],10)
        with self.assertRaises(ValueError):
            compare(reports+reports[:1],4)

class Series(unittest.TestCase):
    def test_column_mapping(self):
        from measured import blocks
        rows=[(1,{'B':'HCT590X'}),(2,{'D':'Spannung σ','E':'Dehnung ε'}),
              (3,{'D':'Mpa','E':'%'}),(4,{'D':'320','E':'0.2'}),(5,{})]
        self.assertEqual(next(blocks(rows,1))[2],[(4,.002,320.)])
        rows[2][1]['E']='fraction'
        with self.assertRaises(ValueError):
            next(blocks(rows,1))


class Eligibility(unittest.TestCase):
    def test_plastic_trap_and_early_manual(self):
        from challenges import curve, BOUNDS
        from offset import screen
        points = curve()
        result = study(points, **BOUNDS)
        rank = result['cells'][result['score_only']]
        self.assertAlmostEqual(rank['E_MPa'], 3000)
        self.assertIn('extends beyond early stiffness limit', rank['reasons'])
        self.assertEqual(rank['crossing_status'], 'no_crossing')
        self.assertEqual(result['status'], 'ambiguous')
        self.assertIsNone(result['auto'])
        self.assertTrue(result['warnings'])
        manual = fit(points,.00005,.0009)
        self.assertEqual(screen(points,manual,result['stiffness']), [])
        self.assertEqual(manual['rows'], [60,61])
        # Solve the two straight lines using the independent hardening law.
        x = (197-manual['b_MPa']+.002*manual['E_MPa'])/(manual['E_MPa']-3000)
        self.assertLess(abs(manual['yield_MPa']-(197+3000*x)),1e-8)

    def test_neighboring_cases(self):
        from challenges import curve, BOUNDS, CASES
        for name,args in CASES.items():
            for ratio in (.6,.7,.8):
                r = study(curve(**args),ratio=ratio,**BOUNDS)
                with self.subTest(case=name,ratio=ratio):
                    if name in ('steep','toe'):
                        self.assertEqual(r['status'],'accepted')
                        self.assertLess(r['cells'][r['auto']]['hi'],args['knee'])
                    else:
                        self.assertIsNone(r['auto'])
                        self.assertTrue(r['warnings'])
                    if name=='sparse':
                        self.assertEqual(r['status'],'insufficient')
                    if name=='toe':
                        self.assertTrue(r['stiffness']['possible_toe'])
                    if name=='reversal':
                        self.assertTrue(all(x[-1]=='after break' for x in r['log'][13:]))

    def test_eligibility_does_not_optimize_crossing(self):
        plain = bilinear()
        short = study(plain[:39])
        self.assertEqual(short['status'],'no_crossing')
        self.assertEqual(short['proposal'],study(plain)['proposal'])
        plain[44] = (46,.0044,510)
        multi = study(plain)
        self.assertEqual(multi['status'],'multiple_crossings')
        for r in short,multi:
            self.assertIsNone(r['auto'])
            self.assertTrue(r['warnings'])

    def test_flat_stiffness_and_scale(self):
        flat = study([(i,i/10000,.3*i+197) for i in range(101)])
        self.assertEqual(flat['status'],'ambiguous')
        self.assertIn('no resolved stiffness loss',flat['reasons'][flat['score_only']])
        for scale in [.001,1,100]:
            r = study([(i,x,scale*y) for i,x,y in bilinear()])
            self.assertEqual(r['status'],'accepted')
            self.assertAlmostEqual(r['cells'][r['auto']]['yield_MPa']/scale,421.05263158)

    def test_span_and_endpoint_sensitivity(self):
        from offset import screen
        pts = [(i,i*.0001,20*i) for i in range(6)]
        evidence = dict(boundary_strain=.0015,reference_MPa=200000)
        c = fit(pts,0,.001)
        self.assertIn('insufficient strain span',screen(pts,c,evidence))
        pts[-1] = (5,.0005,130)
        c = fit(pts,0,.0005)
        self.assertIn('sensitive to endpoint removal',screen(pts,c,evidence))

    def test_archived_specimen_and_flow(self):
        import json
        r = json.loads(Path('measured/flow.json').read_text())['results']
        self.assertEqual(len({x['id'] for x in r}),17)
        self.assertEqual(sum(x['locked_status']=='unique' for x in r),12)
        for x in r:
            self.assertEqual(x['status']=='accepted',bool(x['auto']))
            if not x['auto']:
                self.assertTrue(x['warnings'])
        first = next(x for x in r if x['id']=='TS05-1')
        self.assertEqual(first['locked']['rows'], [15,16])
        self.assertLess(abs(first['locked']['yield_MPa']-378.104903),1e-6)
        self.assertIn('extends beyond early stiffness limit',first['locked']['reasons'])

    def test_wrong_pressure_unit_is_flagged(self):
        right = [(i+2,i/10000,min(20.*i,400+(i-20))) for i in range(101)]
        note = 'check metal modulus units'
        self.assertNotIn(note,study(right)['warnings'])
        for scale in (1e-6,1e-3,20):
            self.assertIn(note,study([(i,x,y*scale) for i,x,y in right])['warnings'])

    def test_rejected_window_is_labelled(self):
        from report import render
        # Curved from the start, so that every grid window is rejected but still crosses.
        pts = [(i+2,i/20000,400*(i/200)**.3) for i in range(201)]
        r = study(pts)
        self.assertIsNone(r['auto'])
        self.assertIsNotNone(r['cells'][r['score_only']]['yield_MPa'])
        r.update(config=dict(convention='engineering',kind='synthetic'))
        with tempfile.TemporaryDirectory() as tmp:
            render(r,Path(tmp))
            svg = (Path(tmp)/'curve.svg').read_text()
        self.assertIn('Rejected fit, no estimate',svg)
        self.assertNotIn('Selected fit',svg)
