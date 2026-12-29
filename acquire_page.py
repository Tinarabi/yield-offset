"""Figures and the local experiment for ACQUIRE.md. Standard library only."""
import csv
import json
from pathlib import Path

from acquire import END, FIXTURE, SAMPLES
from hidden import build, stress
from offset import study

STARTS = 10                       # starting points per sampling step on the page
EDGES = (0, .2, .4, .8, 1.2, 2, 99)
INK, BAD, GOOD, SOFT = '#13374a', '#b03e1a', '#007668', '#5b7280'


def table(name):
    with (Path('acquire')/f'{name}.csv').open() as stream:
        return list(csv.DictReader(stream))


def record(n, k, zeroed):
    """Samples of the archived trap, the first one moved by k tenths of a step."""
    nodes, step = build(FIXTURE), END/(n-1)
    law = [(step*(k/STARTS+i), stress(nodes, step*(k/STARTS+i))) for i in range(n) if step*(k/STARTS+i) <= END+1e-15]
    x0, y0 = law[0] if zeroed else (0., 0.)
    return [(x-x0, y-y0) for x, y in law], x0, y0


def decisions():
    out = {}
    for n in SAMPLES:
        for k in range(STARTS):
            for zeroed in (0, 1):
                points, x0, y0 = record(n, k, zeroed)
                r = study([(i, x, y) for i, (x, y) in enumerate(points, 2)])
                c = r['cells'][r['proposal']] if r['proposal'] is not None else None
                out[f'{n} {k} {zeroed}'] = dict(status=r['status'], start=r['start']['label'], x0=x0, y0=y0,
                                                E=c and c['E_MPa'], b=c and c['b_MPa'], rows=c and c['fit_rows'], yield_MPa=c and c['yield_MPa'])
    return out


def load_ratio(r):
    """Rounding step of the load over the load gained per sample on the first branch."""
    return float(r['load_step_MPa'])/(float(r['first_MPa'])*float(r['sampling_step']))


def bins(rows):
    x = [(load_ratio(r), r['status']) for r in rows if r['family'] in ('complete, fine load', 'complete, coarse load')]
    return [dict(low=a, high=b, records=sum(a <= u < b for u, _ in x),
                 **{s: sum(a <= u < b and v in t for u, v in x) for s, t in
                    (('accepted', ('accepted',)), ('conditional', ('conditional',)), ('declined', ('ambiguous', 'insufficient')))})
            for a, b in zip(EDGES, EDGES[1:])]


def svg(w, h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{label}" font-family="sans-serif" '
            f'font-size="15" fill="{INK}"><rect width="{w}" height="{h}" fill="#fff"/>{body}</svg>\n')


def lost_figure():
    """The same material recorded twice. Only the moment of zeroing differs."""
    nodes, out = build(FIXTURE), ''
    for p, (title, k, zeroed) in enumerate((('Zero set before loading', 0, 0), ('Zero set at the first sample', 7, 1))):
        points, x0, y0 = record(101, k, zeroed)
        X, Y = (lambda x: 70+p*380+300*x/.0004), (lambda y: 290-230*y/24)
        out += f'<text x="{X(0)}" y="28" font-weight="bold">{title}</text>'
        for y in (0, 8, 16, 24):
            out += f'<path d="M{X(0)} {Y(y):.1f}h300" stroke="#dde2e7"/><text x="{X(0)-8}" y="{Y(y)+5:.1f}" text-anchor="end">{y}</text>'
        for x in (0, .0002, .0004):
            out += f'<text x="{X(x)}" y="312" text-anchor="middle">{100*x:.2f}</text>'
        start = nodes[1]
        if zeroed:
            law = [(0, 0), (.0004, .0004*40000)]
        else:
            law = [(0, 0), start, (.0004, stress(nodes, .0004))]
        out += f'<polyline points="{" ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in law)}" fill="none" stroke="{SOFT}" stroke-width="3"/>'
        out += '' if zeroed else f'<text x="{X(.00006)}" y="{Y(6):.1f}" fill="{SOFT}">200 GPa up to 0.005%</text>'
        out += ''.join(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="6"/>' for x, y in points if x <= .0004+1e-12)
        r = study([(i, x, y) for i, (x, y) in enumerate(points, 2)])
        text = {'conditional': 'conditional: the start is steeper', 'accepted': 'accepted at 40 GPa, no warning'}[r['status']]
        out += f'<text x="{X(.0001)}" y="{Y(1.2):.1f}" fill="{BAD if zeroed else GOOD}" font-weight="bold">{text}</text>'
        out += f'<text x="{X(.0002)}" y="338" text-anchor="middle">Strain (%)</text>'
    out += f'<text x="16" y="50">MPa</text><text x="390" y="52" text-anchor="middle" fill="{SOFT}">line: material, circles: samples</text>'
    return svg(780, 352, 'Two records of one simulated material. On the left the line leaves the origin at 200 GPa and bends before the second sample, and the result is conditional. On the right the record begins after the bend and is set to zero, looks perfectly straight at 40 GPa and is accepted.', out)


def rounding_figure(groups):
    out, colours = '<text x="60" y="28" font-weight="bold">Complete records, all of them good (%)</text>', dict(accepted=GOOD, conditional='#d99a4e', declined='#9aa8b0')
    for i, g in enumerate(groups):
        x, y = 70+i*108, 270.
        for s, c in colours.items():
            h = 215*g[s]/g['records']
            y -= h
            out += f'<rect x="{x}" y="{y:.1f}" width="84" height="{h:.1f}" fill="{c}"/>'
            if h > 20:
                out += f'<text x="{x+42}" y="{y+h/2+5:.1f}" text-anchor="middle" fill="{"#fff" if s == "accepted" else INK}">{100*g[s]/g["records"]:.0f}</text>'
        name = f'over {g["low"]:g}' if g['high'] == EDGES[-1] else f'{g["low"]:g} to {g["high"]:g}'
        out += f'<text x="{x+42}" y="290" text-anchor="middle">{name}</text><text x="{x+42}" y="309" text-anchor="middle" fill="{SOFT}" font-size="13">n = {g["records"]}</text>'
    out += '<text x="390" y="335" text-anchor="middle">Stress rounding unit / stress gained per sample</text>'
    for i, (s, c) in enumerate(colours.items()):
        out += f'<rect x="{410+i*118}" y="16" width="14" height="14" fill="{c}"/><text x="{429+i*118}" y="28">{s}</text>'
    return svg(780, 350, 'Stacked bars. The accepted share of good records falls from nearly all when the rounding unit is small to none when it exceeds twice the stress gained per sample.', out)


def data():
    return dict(end=END, law=build(FIXTURE), samples=list(SAMPLES), starts=STARTS, decisions=decisions())


if __name__ == '__main__':
    for folder in ('figures', 'acquire-demo'):
        Path(folder).mkdir(exist_ok=True)
    groups = bins(table('records'))
    with Path('acquire/rounding.csv').open('w', newline='') as stream:
        w = csv.DictWriter(stream, groups[0], lineterminator='\n')
        w.writeheader()
        w.writerows(groups)
    Path('figures/lost.svg').write_text(lost_figure())
    Path('figures/rounding.svg').write_text(rounding_figure(groups))
    Path('acquire-demo/index.html').write_text(Path('acquire.in').read_text().replace('/*DATA*/null', json.dumps(data(), separators=(',', ':'))))
    print(*groups, sep='\n')
