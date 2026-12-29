"""Two controls added after the first result. How little of a steep branch is still seen, and what faster sampling does."""
import csv
import math
from pathlib import Path
import random

from acquire import END, FIXTURE, judge
from hidden import build, stress

NODES = build(FIXTURE)
STEP = END/100
BEND = FIXTURE[0][1]
SEED, RECORDS = 7300000, 60


def zeroed(first, unit=0.):
    """101 samples of the archived trap, stress rounded, then set to zero at the first sample."""
    read = lambda x: round(stress(NODES, x)/unit)*unit if unit else stress(NODES, x)
    points = [(first+i*STEP, read(first+i*STEP)) for i in range(101) if first+i*STEP <= END+1e-15]
    return [(x-first, y-points[0][1]) for x, y in points]


def left_over():
    """First samples on the steep branch: the last tenth without rounding, the upper half with it."""
    rows = [dict(rounding_MPa=0., first_strain=BEND*(.9+.001*k)) for k in range(100)]
    rows += [dict(rounding_MPa=u, first_strain=BEND*(.5+k/80)) for u in (.1, .5, 1., 2.) for k in range(40)]
    return [r | dict(left_on_branch=BEND-r['first_strain'], **{k: v for k, v in judge(zeroed(r['first_strain'], r['rounding_MPa']), NODES).items()
                                                             if k in ('status', 'start', 'wrong', 'warned')}) for r in rows]


def speed():
    """Good records with stress rounded to 3 MPa, sampled at four rates, and the fastest thinned to every fourth sample."""
    out = []
    for i in range(RECORDS):
        rng = random.Random(SEED+i)
        E, knee = rng.uniform(60000, 210000), rng.uniform(.0028, .0038)
        nodes, shift = build([(E, knee), (rng.uniform(.005, .05)*E, END)]), rng.uniform(0, 3)
        read = lambda x: math.floor((stress(nodes, x)+shift)/3)*3-math.floor(shift/3)*3
        for n in (100, 200, 400, 800):
            points = [(END*k/n, float(read(END*k/n))) for k in range(n+1)]
            for kept, use in ((n, points), (200, points[::4])) if n == 800 else ((n, points),):
                r = judge(use, nodes)
                out.append(dict(seed=SEED+i, recorded_steps=n, used_steps=kept, status=r['status'], wrong=r['wrong']))
    return out


def save(name, rows):
    with (Path('acquire')/name).open('w', newline='') as stream:
        w = csv.DictWriter(stream, rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def tables(first, second):
    a = [dict(rounding_MPa=u, records=len(x), accepted_wrong=sum(r['status'] == 'accepted' and r['wrong'] for r in x),
              silent=sum(r['status'] == 'accepted' and r['wrong'] and not r['warned'] for r in x))
         for u in (0., .1, .5, 1., 2.) for x in [[r for r in first if r['rounding_MPa'] == u]]]
    b = [dict(recorded_steps=n, used_steps=k, records=len(x), accepted=sum(r['status'] == 'accepted' for r in x),
              accepted_wrong=sum(r['status'] == 'accepted' and r['wrong'] for r in x))
         for n, k in ((100, 100), (200, 200), (400, 400), (800, 800), (800, 200)) for x in [[r for r in second if (r['recorded_steps'], r['used_steps']) == (n, k)]]]
    return a, b


if __name__ == '__main__':
    first, second = left_over(), speed()
    save('left_over.csv', first)
    save('speed.csv', second)
    for t in tables(first, second):
        print(*t, sep='\n')
    lost = [r['left_on_branch'] for r in first if r['rounding_MPa'] == 0 and r['status'] == 'accepted']
    print('silent from', max(lost), 'strain left. Allowance / excess slope:', .05*40000*STEP/160000)
