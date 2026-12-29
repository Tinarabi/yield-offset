"""Build the saved start pages and the opening figure from fixed curves."""
import hashlib
from pathlib import Path

from challenges import BOUNDS, curve
from hidden import build, stress
from offset import branch, fit, screen, start, study
from report import render

# Slopes 200, 40 and 1.5 GPa. The first knee falls inside the first of 100 steps.
LAW = [(200e3,.00005),(40e3,.003),(1.5e3,.01)]
# The same later branches without the short first one.
PLAIN = [(40e3,.003),(1.5e3,.01)]
PAGES = [('Hidden knee','knee'),('Clean start','clean'),('Hardening trap','hardening')]


def records():
    grid = [j*.01/100 for j in range(101)]
    for name,law in (('knee',LAW),('clean',PLAIN)):
        yield name,[(j,x,stress(build(law),x)) for j,x in enumerate(grid)],{},None
    yield 'hardening',curve(),BOUNDS,(.00005,.0009)


def figure(points, r, path):
    """First 0.03% strain of the hidden knee. The law is known because it is simulated."""
    c = r['cells'][r['proposal']]
    X,Y = (lambda x:70+520*x/.0003),(lambda y:290-230*y/20)
    law = ' '.join(f'{X(x):.1f},{Y(y):.1f}' for x,y in [(0,0),(.00005,10),(.0003,20)])
    gap = c['start']['unresolved'][0]
    dots = ''.join(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="6" fill="#13374a"/>' for _,x,y in points if x<=.0003+1e-12)
    ticks = ''.join(f'<path d="M70 {Y(y)}H590" stroke="#dde2e7"/><text x="60" y="{Y(y)+5}" text-anchor="end">{y}</text>' for y in (0,5,10,15,20))
    ticks += ''.join(f'<text x="{X(x/1e4)}" y="312" text-anchor="middle">{x/100:.2f}</text>' for x in (0,1,2,3))
    path.write_text(f'''<svg viewBox="0 0 640 350" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Stress in MPa against strain from 0 to 0.03 percent. Four samples. The simulated law bends inside the first step, and the fitted 40 GPa line starts 8 MPa above zero." font-family="sans-serif" font-size="16" fill="#13374a">
<rect width="640" height="350" fill="#fff"/>
<text x="14" y="26">Stress / MPa</text><text x="330" y="26" text-anchor="middle" font-weight="bold">simulated, 101 samples</text>
{ticks}
<rect x="{X(gap['lo'])}" y="60" width="{X(gap['hi'])-X(gap['lo']):.1f}" height="230" fill="#b5521f" opacity=".16"/>
<text x="80" y="54" fill="#8a3a10">not resolved</text>
<path d="M{X(0)} {Y(c['b_MPa']):.1f}L{X(.0003)} {Y(c['b_MPa']+c['E_MPa']*.0003):.1f}" stroke="#1c9a80" stroke-width="7" opacity=".55"/>
<polyline points="{law}" fill="none" stroke="#b03e1a" stroke-width="2.5" stroke-dasharray="7 4"/>
{dots}
<text x="330" y="200" fill="#007668">wide line: 40 GPa fit</text>
<text x="330" y="226" fill="#b03e1a">dashed: law, 200 GPa to 0.005%</text>
<text x="330" y="252">circles: recorded samples</text>
<text x="330" y="340" text-anchor="middle">Strain / %</text></svg>
''')


def main():
    for name,points,bounds,bound in records():
        r = study(points,**bounds)
        if bound:
            loading,_ = branch(points)
            r['manual'] = fit(loading,*bound)
            screen(loading,r['manual'],r['stiffness'])
            r['manual']['start'] = start(loading,r['manual'])
        r.update(config=dict(specimen=dict((b,a) for a,b in PAGES)[name],convention='engineering',
                             kind='synthetic',source='show.py'),
                 pages=[[a,None if b==name else f'../{b}/index.html'] for a,b in PAGES],
                 sha256=hashlib.sha256(repr(points).encode()).hexdigest())
        render(r,Path('start')/name)
        if name=='knee':
            figure(points,r,Path('start/figure.svg'))


if __name__=='__main__':
    main()
