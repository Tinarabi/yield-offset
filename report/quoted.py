"""Collect every number quoted in the documents, from the saved results. Run from the repository root: python report/quoted.py [--check]

Values that no saved file holds come from the study's own program on its own simulated material, or from the
report tables that figures.py writes with that program.
"""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import acquire
import edge
import test_start
from hidden import build, exact, stress
from offset import study


def rows(name):
    with Path(name).open() as stream:
        return list(csv.DictReader(stream))


N = {}


def add(key, text, what, file):
    N[key] = dict(text=text, what=what, file=file)


NODES = build(acquire.FIXTURE)
(E1, BEND), (E2, _), (E3, END) = acquire.FIXTURE
STEP = END/100
P, S, R, L = 'acquire/phases.csv', 'acquire/summary.csv', 'acquire/rounding.csv', 'acquire/left_over.csv'

# The material and the check.
add('material', f'{E1/1000:.0f} GPa, {100*BEND:g}%, {E2/1000:.0f} GPa, {100*(acquire.FIXTURE[1][1]):g}%, {E3/1000:g} GPa, {100*END:g}%', 'slopes and knees of the simulated material', 'acquire.py')
add('step', f'{100*STEP:g}%', 'strain between samples with 101 samples', 'acquire.py')
add('first excess', f'{stress(NODES, STEP)-E2*STEP:.0f} MPa, {.05*E2*STEP:.2f} MPa', 'second sample above the 40 GPa line through zero, and the allowance over the first step', 'offset.py')
add('blind', f'{100*.05*E2*STEP/(E1-E2):.4f}%, {(E1-E2)/1000:.0f} GPa, {100*STEP/40:g}%', 'steep strain that goes unseen, difference of the slopes, and step of the design positions', 'edge.py')


def judged(first, zeroed):
    xs = [first+i*STEP for i in range(101) if first+i*STEP <= END+1e-15]
    x0, y0 = (first, stress(NODES, first)) if zeroed else (0., 0.)
    r = study([(i, x-x0, stress(NODES, x)-y0) for i, x in enumerate(xs, 2)])
    return r['cells'][r['proposal']]


cut = judged(.000056, True)
add('offset', f'{exact(NODES, 0):.0f} MPa, {cut["yield_MPa"]:.0f} MPa, 0.2%', 'offset stress of the law, and read from the record that lost its beginning, 0.2% offset', 'hidden.py')
add('cut start', f'{100*.000056:.4f}%', 'first sample of the drawn cut record', 'test_acquire.py')
k = json.loads(Path('start/knee/report.json').read_text())['conditional']
low, high = k['unknown_modulus']['yield_MPa']
add('range', f'{low:.2f} to {high:.2f} MPa, {k["yield_MPa"]:.2f} MPa', 'conditional range for the hidden knee page, and the segment alone', 'start/knee/report.json')

# The moved records.
phases = rows(P)
status = Counter(r['status'] for r in phases)
accepted = [r for r in phases if r['status'] == 'accepted']
assert len(accepted) == 15 and all((r['samples'], r['zeroed'], r['first_branch_seen'], r['warned'], r['wrong']) == ('101', '1', '0', '0', '1') for r in accepted)
assert accepted == [r for r in phases if r['samples'] == '101' and r['zeroed'] == '1' and r['first_branch_seen'] == '0']
add('moved', f'{len(phases)}, {len(phases)-len(accepted)}, {len(accepted)}, {status["conditional"]}, {status["ambiguous"]}', 'moved records, not accepted, accepted, conditional, without a modulus', P)
for r in rows('acquire/phase_summary.csv'):
    add(f"phase {r['samples']} {r['zeroed']} {r['first_branch_seen']}", f"{r['records']}, {r['accepted']}, {r['accepted_wrong']}, {r['conditional']}, {r['declined']}", 'records, accepted, wrong, conditional, no modulus', 'acquire/phase_summary.csv')
before = sum(int(p['samples']) == 101 and p['zeroed'] == '1' and p['first_branch_seen'] == '1' for p in phases)
add('positions', f'{before}, {len(accepted)}, {before+len(accepted)}, {len(phases)//8}', 'positions before and after the bend with 101 samples', P)
kept = sum(r['zeroed'] == '0' for r in phases)
add('kept', f'{kept}', 'records that kept their zero, none accepted', P)

# The random records.
summary = {r['family']: r for r in rows(S)}
for name, r in summary.items():
    add(f'family {name}', f"{r['records']}, {r['accepted']}, {r['accepted_wrong']}, {r['accepted_wrong_silent']}, {r['conditional']}, {r['declined']}", 'records, accepted, wrong, silent, conditional, no modulus', S)
hidden = [r for name, r in summary.items() if name.startswith('hidden')]
add('hidden total', f"{sum(int(r['records']) for r in hidden)}, {sum(int(r['accepted']) for r in hidden)}, {sum(int(r['declined']) for r in hidden)}, {sum(int(r['conditional']) for r in hidden)}", 'records with a steeper start: all, accepted, no modulus, conditional', S)
records = rows('acquire/records.csv')
off = sorted(100*(float(r['segment_MPa'])/float(r['first_MPa'])-1) for r in records if r['status'] == 'accepted' and r['wrong'] == '1')
add('two wrong', f'{off[0]:.1f}% and {off[1]:.1f}%, {off[0]:.0f}% and {off[1]:.0f}%', 'errors of the two wrong acceptances', 'acquire/records.csv')
add('record count', f'{len(records):,}, {len(records)}', 'random records', 'acquire/records.csv')
bins = rows(R)
low_bins = [g for g in bins if float(g['high']) <= .8]
add('ratio', f"{sum(int(g['accepted']) for g in low_bins)} of {sum(int(g['records']) for g in low_bins)}, {bins[-1]['records']}, {sum(int(g['records']) for g in bins)}, 0.8, 2", 'good records accepted below a ratio of 0.8, records above 2, and all grouped', R)

# The later controls.
first, second = rows(L), rows('acquire/speed.csv')
for u in (0., .1, .5, 1., 2.):
    x = [r for r in first if float(r['rounding_MPa']) == u]
    bad = sum(r['status'] == 'accepted' and r['wrong'] == '1' for r in x)
    add(f'rounded {u:g}', f'{u:g} MPa, {bad} of {len(x)}', 'wrong acceptances before the bend at this stress rounding', L)
for n, used in ((100, 100), (200, 200), (400, 400), (800, 800), (800, 200)):
    x = [r for r in second if (int(r['recorded_steps']), int(r['used_steps'])) == (n, used)]
    add(f'speed {n} {used}', f"{sum(r['status'] == 'accepted' for r in x)} of {len(x)}, {n}, {used}, {sum(r['status'] == 'accepted' and r['wrong'] == '1' for r in x)}", 'records accepted at this sampling rate, and wrong ones', 'acquire/speed.csv')

# The earlier test.
start = json.loads(Path('start/summary.json').read_text())
T = {r['stratum']: r for r in start['strata']}
for name, r in T.items():
    add(f'earlier {name}', f"{r['before_accepted']} ({r['before_wrong']}), {r['accepted']} ({r['accepted_wrong']}), {r['conditional']}, {r['abstained']}", 'accepted (wrong) before and now, conditional, abstained', 'start/summary.json')
five = ('under 1 step', 'straddle', '1 to 5 steps', '5 to 12 steps', 'mild')
noisy = ('under 1 step, noise', '1 to 5 steps, noise')
total = lambda names, key: sum(T[n][key] for n in names)
add('curves', f"{total(five, 'curves'):,}, {total(five, 'before_wrong')}, {total(five, 'accepted_wrong')}", 'noiseless curves with a steeper first branch, wrong before and now', 'start/summary.json')
add('noisy', f"{total(noisy, 'curves')}, {total(noisy, 'before_wrong')}, {total(noisy, 'accepted_wrong')}", 'noisy hidden branches, accepted wrong before and now', 'start/summary.json')
conditional = sum(r['conditional'] for r in start['strata'])
add('range holds', f"{sum(r['range_holds_truth'] for r in start['strata'])}, {conditional}", 'conditional curves whose range held the law, of all conditional', 'start/summary.json')
pairs = rows('start/pairs.csv')
assert all((p['status_plain'], p['label_plain']) == (p['status_hidden'], p['label_hidden']) and p['status_plain'] == 'accepted' for p in pairs)
add('pairs', f'{len(pairs)}', 'pairs of materials with the same samples, all given the same decision and accepted', 'start/pairs.csv')

# Very short first pieces and the wrong unit, both pinned by the study's tests.
short = rows('report/data/17-short.csv')
acc = [float(r['modulus_error_pct']) for r in short if r['decision'] == 'accepted']
add('short', f"{len(acc)} of {len(short)}, {max(acc):.1f}%, {len(short)-len(acc)}", 'very short first pieces accepted wrongly, largest error, conditional', 'report/data/17-short.csv')


def unit_read(h):
    """The case of test_percent_read_as_fraction_on_a_dense_record, without noise."""
    r = study([(j, 100*j*h, 200e3*min(j*h, .002)+2e3*max(0, j*h-.002)) for j in range(int(.004/h))])
    return r['status'], r['cells'][r['proposal']]['E_MPa'] if r['proposal'] is not None else None


assert all(unit_read(h)[0] == 'accepted' and abs(unit_read(h)[1]-2000) < 1e-3 for h in (6e-6, 5e-6, 1e-6))
assert all(unit_read(h)[0] != 'accepted' for h in (8e-6, 1e-5))
add('unit', '2 GPa, 1 GPa, 200 GPa, 0.2%, 0.4%, 6×10⁻⁶, 5×10⁻⁶, 1×10⁻⁶, 8×10⁻⁶, 1×10⁻⁵', 'percent declared as fraction: apparent modulus, warning threshold, law, and true strain steps', 'test_start.py')

# Recorded specimens.
m = json.loads(Path('measured/start.json').read_text())
for q in ('0.6', '0.7', '0.8'):
    a, b = m['counts'][q]['before'], m['counts'][q]['after']
    add(f'specimens {q}', f"{q}, {b.get('accepted', 0)}, {a.get('accepted', 0)}", 'ratio, specimens accepted with and without the start check', 'measured/start.json')
D = {r['id']: r for r in m['results']}
root = 2**.5
level = {n: D[n]['decisions']['0.7']['start']['allowed_MPa']-3*(root-1)*D[n]['decisions']['0.7']['start']['noise_MPa'] for n in ('TS05-1', 'TS12-3')}
add('specimens', f"{m['specimens']}, {level['TS05-1']:.0f} and {level['TS12-3']:.0f} MPa, {D['TS05-1']['first_MPa']:.0f} MPa", 'specimens, load that the noise term would let through on two of them, and the first stress of TS05-1', 'measured/start.json')

add('tests', '55', 'automated tests of the study and of this report', 'test_report.py')

settings = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '10', '12', '16', '20', '30', '40', '50', '60', '70', '80', '81', '90', '95', '100', '101', '150', '160',
            '200', '201', '250', '400', '401', '600', '800', '801', '1,000', '1200', '1,200', '3.11', '1.05', '1.4', '0.1', '0.5', '0.005', '0.08', '0.26', '0.28', '0.38',
            '210', '0.002', '0.01', '12', '17', '21', '34', '609', '2005', '016', '21993433', '4.0', '590', '0.03', '99']
text = json.dumps(dict(note='Every number quoted in README.md, article.md and report/*.md. Settings are fixed inputs and counts by design.', settings=settings, numbers=N), indent=1, ensure_ascii=False)+'\n'
if '--check' in sys.argv:
    assert Path('report/numbers.json').read_text() == text, 'report/numbers.json is out of date'
else:
    Path('report/numbers.json').write_text(text)
print(len(N), 'numbers')
