"""Does the start check survive the way a record is taken? Simulated curves with a known first branch. See ACQUIRE.md."""
import argparse
import csv
import json
import math
from pathlib import Path
import random

from hidden import build, exact, stress
from offset import study

END = .008
SAMPLES = (101, 201, 401, 801)
PHASES = 40                       # equally spaced starting points within one sampling step
FIXTURE = [(200000., .00005), (40000., .003), (1500., END)]
COUNT = 200
SEEDS = dict(pilot=7000000, study=7100000)
FAMILIES = {
    'complete, fine load': (False, (.1, .5), None), 'complete, coarse load': (False, (1., 5.), None),
    'complete, coarse strain': (False, (.1, .5), (.05, .5)),
    'hidden, fine load': (True, (.1, .5), None), 'hidden, coarse load': (True, (1., 5.), None),
    'hidden, coarse strain': (True, (.1, .5), (.05, .5)),
}


def judge(points, nodes):
    """Decision on one record, scored against the law that made it."""
    r = study([(i, x, y) for i, (x, y) in enumerate(points, 2)])
    first = nodes[1][1]/nodes[1][0]
    shown = r['cells'][r['proposal']] if r['proposal'] is not None else None
    E = shown['E_MPa'] if shown else None
    return dict(status=r['status'], start=r['start']['label'], first_MPa=first, segment_MPa=E,
                wrong=int(E is not None and abs(E/first-1) > .05), warned=int(bool(r['start']['findings'])))


def phases():
    """The archived trap, with the first sample moved through one step and the record either kept or set to zero."""
    nodes = build(FIXTURE)
    for n in SAMPLES:
        step = END/(n-1)
        for k in range(PHASES):
            offset = step*k/PHASES
            law = [(offset+i*step, stress(nodes, offset+i*step)) for i in range(n) if offset+i*step <= END+1e-15]
            for zeroed in (0, 1):
                x0, y0 = law[0] if zeroed else (0., 0.)
                yield dict(samples=n, phase=k/PHASES, zeroed=zeroed, first_sample=offset,
                           first_branch_seen=int(offset < FIXTURE[0][1]), **judge([(x-x0, y-y0) for x, y in law], nodes))


def curve(family, seed):
    """One record: law, sampling step and rounding all drawn from the seed."""
    hidden, load, strain = FAMILIES[family]
    rng = random.Random(seed)
    n = round(math.exp(rng.uniform(math.log(150), math.log(1000))))
    step = END/n
    E = rng.uniform(60000, 210000)
    knee = rng.uniform(.0028, .0038)
    late = (rng.uniform(.005, .05)*E, END)
    # A steeper start of 1 to 5 steps, or a first branch from the origin to the knee.
    pieces = [(E*rng.uniform(2, 6), rng.uniform(1, 5)*step)] if hidden else []
    nodes = build(pieces+[(E, knee), late])
    q = rng.uniform(*load)
    r = step*rng.uniform(*strain) if strain else 0.
    xs = [i*step for i in range(n+1)]
    points = [(round(x/r)*r if r else x, round(stress(nodes, x)/q)*q) for x in xs]
    return points, nodes, dict(samples=n+1, load_step_MPa=q, strain_step=r, sampling_step=step)


def families(phase, count):
    for f, family in enumerate(FAMILIES):
        for i in range(count):
            points, nodes, info = curve(family, SEEDS[phase]+10000*f+i)
            yield dict(family=family, seed=SEEDS[phase]+10000*f+i, **info, **judge(points, nodes))


def tally(rows, keys):
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)
    out = []
    for g, rs in groups.items():
        count = lambda test: sum(map(test, rs))
        out.append(dict(zip(keys, g)) | dict(
            records=len(rs), accepted=count(lambda r: r['status'] == 'accepted'),
            accepted_wrong=count(lambda r: r['status'] == 'accepted' and r['wrong']),
            accepted_wrong_silent=count(lambda r: r['status'] == 'accepted' and r['wrong'] and not r['warned']),
            conditional=count(lambda r: r['status'] == 'conditional'),
            declined=count(lambda r: r['status'] not in ('accepted', 'conditional'))))
    return out


def save(path, rows):
    with path.open('w', newline='') as stream:
        w = csv.DictWriter(stream, rows[0], lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot', action='store_true', help='15 records per family on pilot seeds, printed only')
    parser.add_argument('--part', choices=('phases', *FAMILIES), help='compute one part and keep it in local/acquire/')
    args = parser.parse_args()
    if args.pilot:
        for r in tally(families('pilot', 15), ['family']):
            print(r)
        raise SystemExit
    cache = Path('local/acquire')
    cache.mkdir(parents=True, exist_ok=True)
    rows = {}
    for part in [args.part] if args.part else ('phases', *FAMILIES):
        file = cache/(part.replace(', ', '-').replace(' ', '-')+'.json')
        if not file.exists():
            f = list(FAMILIES).index(part) if part != 'phases' else None
            got = list(phases()) if part == 'phases' else [
                dict(family=part, seed=SEEDS['study']+10000*f+i, **info, **judge(points, nodes))
                for i in range(COUNT) for points, nodes, info in [curve(part, SEEDS['study']+10000*f+i)]]
            file.write_text(json.dumps(got))
        rows[part] = json.loads(file.read_text())
    if not args.part:
        Path('acquire').mkdir(exist_ok=True)
        trap, records = rows.pop('phases'), sum(rows.values(), [])
        tables = dict(phases=trap, phase_summary=tally(trap, ['samples', 'zeroed', 'first_branch_seen']),
                      records=records, summary=tally(records, ['family']))
        for name, table in tables.items():
            save(Path('acquire')/f'{name}.csv', table)
        for r in tables['phase_summary']+tables['summary']:
            print(r)
